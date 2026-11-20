# Thiết kế phản hồi thực thi (lúc suy luận)

Tài liệu này mô tả module phản hồi thực thi: nó làm gì, có những thành phần nào bật tắt được, và cần đo gì khi chạy ablation. Code nằm ở [src/vitext2sql/feedback.py](../src/vitext2sql/feedback.py) (phần tạo phản hồi, không gọi mô hình) và hàm `exec_feedback` trong [src/vitext2sql/methods/__init__.py](../src/vitext2sql/methods/__init__.py) (vòng lặp sửa).

## Ý tưởng

Mô hình sinh SQL như zero-shot. Hệ thống chạy câu SQL đó trên database, xem chuyện gì xảy ra, và nếu kết quả đáng ngờ thì gửi lại cho mô hình một thông điệp mô tả kết quả để nó sửa. Phản hồi chỉ được tạo từ database và từ chính câu SQL của mô hình, không bao giờ từ SQL chuẩn.

## Phân loại kết quả thực thi

Mỗi lần chạy được xếp vào một trong năm trạng thái:

| Trạng thái | Nghĩa |
|---|---|
| `error` | SQLite báo lỗi (sai cú pháp, sai tên bảng hoặc cột), hoặc câu trả lời không chứa SQL |
| `timeout` | Chạy quá thời gian cho phép |
| `empty` | Chạy được nhưng trả về 0 dòng |
| `null` | Chạy được nhưng mọi ô đều là NULL |
| `ok` | Chạy được và có dữ liệu |

`ok` không có nghĩa là đúng: câu SQL có thể chạy ra kết quả hợp lý mà vẫn trả lời sai câu hỏi.

## Năm trục thiết kế

Mỗi trục là một tham số của `FeedbackConfig` và một cờ dòng lệnh. Mỗi dòng trong bảng ablation là một tổ hợp giá trị của các trục này. Trục gợi ý schema được thêm ở phiên bản 2.

| Trục | Cờ | Giá trị | Mặc định |
|---|---|---|---|
| Điều kiện kích hoạt | `--fb-trigger` | `error`, `empty`, `always` | `empty` |
| Gợi ý giá trị | `--fb-value-hints` / `--no-fb-value-hints` | bật, tắt | bật |
| Gợi ý schema (phiên bản 2) | `--fb-schema-hints` / `--no-fb-schema-hints` | bật, tắt | bật (tắt = phiên bản 1.1) |
| Số dòng kết quả cho mô hình xem | `--fb-rows` | 0, 1, 2, ... | 0 |
| Số vòng sửa tối đa | `--fb-rounds` | 0, 1, 2, ... | 2 |

### Điều kiện kích hoạt

Ba mức lồng nhau, mức sau bao gồm mức trước:

- `error`: chỉ phản hồi khi trạng thái là `error` hoặc `timeout`.
- `empty`: thêm `empty` và `null`.
- `always`: thêm cả `ok`. Mô hình được xem kết quả và được hỏi kết quả đó có trả lời đúng câu hỏi không. Mức này bắt buộc `--fb-rows` lớn hơn 0.

### Gợi ý giá trị

Khi kết quả là `empty` hoặc `null`, nguyên nhân thường gặp là một chuỗi trong điều kiện lọc không khớp với giá trị lưu trong database (`'human'` so với `'Human'`, `'Female'` so với `'F'`). Module tìm các phép so sánh dạng `cột = 'chuỗi'` trong câu SQL của mô hình, xác định cột đó thuộc bảng nào (có xử lý bí danh), rồi kiểm tra chuỗi có tồn tại trong cột không. Nếu không, nó tìm giá trị gần giống theo thứ tự:

1. Giống nhau nếu bỏ qua hoa thường và khoảng trắng đầu cuối.
2. Chứa chuỗi đó.
3. Gần giống về mặt ký tự (sai chính tả, viết tắt).
4. Nếu không có gì gần giống, đưa vài giá trị mẫu của cột.
5. Nếu bảng không có dòng nào, báo thẳng là bảng rỗng, để mô hình hiểu kết quả rỗng là hợp lý. Một số database của Spider có bảng không chứa dữ liệu.

Việc tìm phép so sánh dùng biểu thức chính quy, không dùng bộ phân tích SQL. Những trường hợp nó không nhận ra được (chuỗi đứng bên trái, phần tử thứ hai trở đi trong `IN (...)`) sẽ không có gợi ý, nhưng không gây lỗi.

### Gợi ý schema (phiên bản 2)

Khi câu SQL lỗi vì một tên không có trong schema, thông báo lỗi của SQLite chỉ nói tên đó không tồn tại. Vòng 1 cho thấy đây là nhóm lỗi còn sót nhiều nhất sau khi sửa (`no such column`: Qwen2.5-Coder còn 15 câu trên ViSpider và 28 câu trên ViBIRD): mô hình gắn cột vào nhầm bảng (`T2.stars` trong khi `stars` thuộc bảng `Vote`) rồi đoán tên khác qua từng vòng, hoặc xoá luôn điều kiện chứa cột đó. Gợi ý schema được tính từ database, không dùng mô hình và không dùng gold:

- `no such column: T2.x`: bảng ứng với bí danh `T2` không có cột `x`; các bảng có cột `x`; danh sách cột của bảng đó (tối đa 30).
- `no such column: x` (không có tiền tố): các bảng có cột `x`, nhắc JOIN bảng đó và ghi tiền tố.
- Không bảng nào có cột `x`: các tên cột gần giống nhất (theo ký tự) kèm bảng chứa chúng.
- `no such table: t`: các tên bảng gần giống.
- `ambiguous column name: x`: các bảng trong câu SQL cùng có cột `x`, nhắc ghi tiền tố.

Ví dụ thật (Qwen2.5-Coder, ViSpider `tune`): với `SELECT e.FirstName, e.SupportRepId FROM Employee e JOIN Customer c ...` và lỗi `no such column: e.SupportRepId`, mô hình nhận được "Table Employee (alias e) has no column SupportRepId. Tables that have it: Customer." cùng danh sách cột của `Employee`.

Khi viết phần này, phát hiện và sửa một lỗi của phiên bản 1: biểu thức nhận diện bảng đọc từ khoá `JOIN` là bí danh trong `FROM a JOIN b` (không có bí danh) nên bỏ sót bảng `b`, làm gợi ý giá trị thiếu với các câu dạng này. Bản đã sửa gọi là phiên bản 1.1; so sánh gợi ý schema được làm giữa 1.1 và 2 chạy trong cùng một phiên.

### Số dòng kết quả

Khi lớn hơn 0 và trạng thái là `ok`, thông điệp phản hồi kèm tên cột và vài dòng đầu của kết quả. Thông điệp của các trạng thái còn lại không phụ thuộc tham số này (xem mục "Một lần chạy cho nhiều cấu hình").

### Số vòng sửa

Mỗi vòng là một lần gọi mô hình thêm. `--fb-rounds 0` cho kết quả giống hệt zero-shot.

## Vòng lặp

1. Gọi mô hình như zero-shot, lấy câu SQL.
2. Chạy câu SQL, xác định trạng thái.
3. Nếu trạng thái không thuộc điều kiện kích hoạt: dừng (`accepted`).
4. Nếu đã hết số vòng: dừng (`max_rounds`).
5. Tạo thông điệp phản hồi, gửi tiếp vào cùng cuộc hội thoại, lấy câu SQL mới.
6. Nếu câu mới giống hệt câu cũ: dừng (`unchanged`). Đây cũng là cách mô hình xác nhận kết quả là đúng.
7. Nếu câu mới trùng với một câu đã thử trước đó: dừng (`repeated`). Mô hình đang đi vòng tròn, chạy tiếp chỉ lặp lại đúng đoạn hội thoại cũ.
8. Quay lại bước 2.

Câu SQL được nộp là câu mô hình dừng lại ở đó (câu cuối cùng, hoặc câu cũ mà nó quay về). Ngoại lệ: nếu câu đó chạy lỗi mà có lần thử khác chạy được, nộp lần thử chạy được gần nhất, để một lần sửa hỏng không làm kết quả tệ hơn lúc chưa sửa.

Với `empty` và `null`, thông điệp nói rõ mô hình có thể giữ nguyên câu SQL nếu chắc chắn kết quả rỗng là đáp án đúng, vì có những câu hỏi mà đáp án đúng là rỗng.

## Dữ liệu ghi lại

Nguyên tắc: ghi dữ liệu thô ở mức từng lần gọi mô hình và từng lần thử, mọi chỉ số tính sau từ log. Không chỉ số nào cần gọi lại mô hình.

Mỗi dòng trong `predictions.jsonl`:

| Trường | Nội dung |
|---|---|
| `sql` | Câu SQL được nộp |
| `sql_initial` | Câu SQL zero-shot ban đầu |
| `stop` | Lý do dừng: `accepted`, `unchanged`, `repeated`, `max_rounds` |
| `answer_attempt` | Lần thử mà mô hình dừng lại |
| `chosen_attempt` | Lần thử được nộp (khác `answer_attempt` khi dùng câu dự phòng) |
| `llm_calls` | Số lần gọi mô hình |
| `prompt_sha` | Mã băm của prompt đầu tiên, để phát hiện prompt bị đổi giữa các lần chạy |
| `trace` | Một phần tử cho mỗi câu SQL đã thử |
| `calls` | Một phần tử cho mỗi lần gọi mô hình |

Mỗi phần tử của `trace`: `sql`, `status`, `error`, `n_rows`, `columns`, `result_hash` (mã băm của tập kết quả, để so các lần thử với nhau mà không lưu kết quả), `exec_seconds`, `hints` và `feedback` đã gửi.

Mỗi phần tử của `calls`: `raw` (câu trả lời nguyên văn), `prompt_tokens`, `completion_tokens`, `finish_reason` (`length` nghĩa là câu trả lời bị cắt), `seconds`. `calls[i]` sinh ra `trace[i]`. Nếu lần gọi cuối trả lại nguyên câu cũ thì nó không có phần tử `trace` tương ứng.

`run_config.json` có thêm danh sách `invocations`, mỗi lần chạy lệnh thêm một phần tử: thời điểm, mã commit git, có thay đổi chưa commit hay không, endpoint, tên mô hình phía server, revision và tham số request.

## Một lần chạy cho nhiều cấu hình

Vì giải mã tham lam và các mức kích hoạt lồng nhau, một lần chạy với `always` và số vòng lớn chứa sẵn kết quả của các cấu hình yếu hơn:

- Ít vòng hơn: lấy đoạn đầu của `trace`.
- `error` hoặc `empty`: đi cùng đường với `always` cho tới lần thử đầu tiên mà mức đó không kích hoạt, rồi dừng ở đó.

Điều này đúng vì thông điệp phản hồi cho `error`, `timeout`, `empty`, `null` không phụ thuộc `--fb-rows` hay mức kích hoạt. Có test kiểm tra tính chất này.

Vậy với mỗi mô hình chỉ cần hai lần chạy (bật và tắt gợi ý giá trị) là đủ số liệu cho toàn bộ lưới mức kích hoạt và số vòng. Giới hạn: vLLM không tất định tuyệt đối khi gom batch, nên cần chạy thật một cấu hình yếu để kiểm tra số suy ra có khớp không.

## Chỉ số

`vits-analyze` chấm mọi lần thử trong `trace` rồi xuất `attempts.jsonl` và `analysis.json`:

| Nhóm | Chỉ số |
|---|---|
| Hiệu quả | EX trước và sau phản hồi, số câu sửa đúng, số câu sửa hỏng, cho từng mức kích hoạt và từng số vòng |
| Thống kê | Khoảng tin cậy 95% của EX (Wilson); giá trị p của kiểm định McNemar trên cặp sửa đúng và sửa hỏng |
| Giúp ở đâu | Bảng chéo trạng thái của lần thử đầu với đúng/sai trước và sau; EX theo `sql_class`, độ khó, cách dịch |
| Gợi ý giá trị | Trong các câu có lần thử đầu rỗng: bao nhiêu câu có gợi ý, bao nhiêu câu sửa được |
| Chi phí | Số lần gọi, token vào và ra, thời gian mỗi câu; số token cho mỗi câu sửa đúng ròng |
| Hành vi | Phân bố lý do dừng, số lần dùng câu dự phòng, số câu trả lời bị cắt, số lần sửa đổi SQL mà kết quả không đổi, prompt dài nhất |
| Trần trên | Tỉ lệ câu có ít nhất một lần thử đúng |

```bash
uv run vits-analyze outputs/<...>/exec_feedback-<cấu hình>/predictions.jsonl
```

## Cách chạy

```bash
uv run vits-run --dataset vispider --split train --shuffle 0 --limit 100 \
  --model qwen2.5-coder-7b --method exec_feedback \
  --fb-trigger always --fb-rows 5 --fb-rounds 4
```

`--shuffle 0` xáo thứ tự câu hỏi với seed cố định trước khi cắt bằng `--limit`, để mẫu thử trải trên nhiều database.

Thư mục kết quả tự gắn tên cấu hình, ví dụ `exec_feedback-always-hints-rows5-r4`, nên các cấu hình khác nhau không ghi đè lên nhau.

Chạy thử bằng Ollama trên máy cá nhân:

```bash
uv run vits-run ... --base-url http://localhost:11434/v1 --served-model qwen2.5-coder:7b
```

Ollama mặc định chỉ dùng ngữ cảnh 4096 token và cắt bớt prompt dài mà không báo, nên chỉ dùng để thử nhanh với database nhỏ. Số liệu báo cáo phải lấy từ vLLM.

## Chạy thử ban đầu

Thử trên mẫu `bird-dev-00759` với Qwen2.5-Coder-7B (bản Q4 qua Ollama). Câu zero-shot có hai lỗi: lọc `race = 'human'` trong khi database lưu `'Human'`, và lấy màu da thay vì màu tóc.

| Cấu hình | Số lần gọi | Kết quả |
|---|---|---|
| `error` | 1 | Sai. Câu SQL không báo lỗi nên không có phản hồi. |
| `empty`, tắt gợi ý | 2 | Sai. Mô hình được báo 0 dòng nhưng trả lại nguyên câu cũ. |
| `empty`, bật gợi ý | 2 | Sai. Sửa được `'Human'`, còn lỗi lấy nhầm cột. |
| `always`, 5 dòng | 3 | Đúng. Sau khi xem kết quả toàn `No Colour`, mô hình sửa nốt lỗi cột. |

Với hai mẫu mà zero-shot đã đúng (`spider-train-00001`, `bird-dev-00741`), cấu hình `always` giữ nguyên câu SQL. Đây mới là ba mẫu, chỉ đủ để xác nhận module chạy đúng thiết kế, chưa nói được gì về mức cải thiện.

## Vòng 1 trên tập `tune` (17/11/2026)

Phiên bản thiết kế 1 (như mô tả ở trên), hai mô hình đã chọn ([chon-mo-hinh.md](chon-mo-hinh.md)), Colab L4, vLLM, greedy. Mỗi mô hình chạy hai lần `always`, 5 dòng, tối đa 4 vòng: có và không có gợi ý giá trị. Các mức kích hoạt và số vòng nhỏ hơn được suy ra từ cùng lần chạy. Bảng dưới lấy 2 vòng (vòng 3–4 gần như không thêm gì, có lúc làm giảm).

| Cấu hình (2 vòng) | Qwen2.5-Coder ViSpider | Qwen2.5-Coder ViBIRD | Gemma 4 ViSpider | Gemma 4 ViBIRD | Số lần gọi/câu |
|---|---|---|---|---|---|
| Không phản hồi (lần thử đầu) | 76,15 | 59,11 | 77,80 | 54,64 | 1,00 |
| `error` | 78,35 (12/0) | 61,07 (11/0) | 77,98 (1/0) | 56,25 (9/0) | 1,00–1,10 |
| `empty`, không gợi ý | 78,35 (12/0) | 61,25 (11/0) | 78,90 (8/2) | 57,68 (16/0) | 1,09–1,23 |
| `empty`, có gợi ý | **80,00** (24/3) | 60,18 (15/9) | 79,82 (16/5) | 56,96 (22/9) | 1,09–1,21 |
| `always`, có gợi ý | 78,17 (25/14) | 58,39 (18/22) | **80,92** (25/8) | 56,61 (31/20) | 2,2–2,4 |
| `always`, không gợi ý | 75,96 (13/14) | 59,64 (15/13) | 80,00 (15/3) | 56,79 (23/12) | 2,2–2,4 |

Trong ngoặc: số câu sửa đúng / sửa hỏng so với lần thử đầu. Lần thử đầu lệch 0,2–0,4 điểm so với lần chạy zero-shot riêng vì vLLM không hoàn toàn tất định khi gom batch. Chi tiết: `outputs/*-train.tune-vi/<model>/exec_feedback-*/analysis.json`.

Nhận xét:

- **`error` luôn có lợi và không làm hỏng câu nào** (Qwen: +2,2 / +2,0 điểm, p = 0,001 ở cả hai bộ). Gemma 4 gần như không viết SQL lỗi trên ViSpider nên ở đó không có gì để sửa.
- **Gợi ý giá trị giúp rõ trên ViSpider** (Qwen: 24 sửa đúng / 3 hỏng, p < 0,001).
- **Trên ViBIRD, các câu "bị gợi ý làm hỏng" là lỗi của gold.** 22 câu ViBIRD `tune` có gold trả về rỗng hoặc NULL; ở 9 câu, gold dùng giá trị không có trong database (thường chép từ `evidence`, ví dụ `'Little Mermaid'` trong khi database lưu `'The Little Mermaid'`, `'Noviomagus'` thay vì `'NOVIOMAGUS'`). Gợi ý đưa mô hình tới giá trị thật nên câu trả lời có đáp án, còn EX lại thưởng cho kết quả rỗng của gold. 17/18 câu "sửa hỏng" ở hai mô hình rơi vào 9 câu này. Bỏ 9 câu đó ra, `empty` + gợi ý là tốt nhất ở cả hai mô hình (Qwen 60,98 so với 60,62 không gợi ý; Gemma 57,89 so với 56,99). Danh sách: `outputs/model_selection/gold_empty_tune.json`. ViSpider `tune` không có câu nào như vậy.
- **`always` (cho mô hình tự kiểm tra kết quả) phụ thuộc mô hình**: gần như không có lợi với Qwen (sửa được bao nhiêu thì hỏng bấy nhiêu), có lợi với Gemma 4 trên ViSpider ở 2 vòng (80,92; 25/8, p = 0,005) nhưng tụt khi cho 4 vòng, và luôn tốn gấp đôi số lần gọi.
- **Hai vòng là đủ.**

Hướng cho phiên bản 2: giữ `empty` + gợi ý giá trị, 2 vòng làm cấu hình chính; `always` chỉ giữ làm ablation.

Đã quyết định (17/11/2026): loại khỏi `fit` và `tune` các câu mà đáp án gold rỗng sai lý do (`scripts/check_gold.py`, xem README). `tune` của ViBIRD còn 551 câu (bỏ đúng 9 câu trên); `tune` của ViSpider không đổi. Các so sánh từ phiên bản 2 trở đi dùng `tune` mới. Dev/test giữ nguyên; khi báo cáo, tách riêng nhóm câu gold rỗng để giải thích.

## Vòng 2: gợi ý schema (17–18/11/2026)

Cấu hình chính (`empty`, gợi ý giá trị, 2 vòng), chạy trực tiếp (không suy ra), `tune` mới (ViBIRD 551 câu). Phiên bản 1.1 (tắt gợi ý schema) và 2 (bật) chạy trong cùng một phiên Colab L4, nên chênh lệch chỉ do gợi ý schema. McNemar so từng câu giữa 1.1 và 2.

| | Lần thử đầu | 1.1 | 2 | Chỉ 2 đúng / chỉ 1.1 đúng | p |
|---|---|---|---|---|---|
| Qwen2.5-Coder ViSpider | 75,96 | 79,82 | **80,92** | 6 / 0 | **0,031** |
| Qwen2.5-Coder ViBIRD | 58,62 | 60,80 | **62,43** | 9 / 0 | **0,004** |
| Gemma 4 ViSpider | 77,25 | 79,27 | 79,27 | 1 / 1 | 1,0 |
| Gemma 4 ViBIRD | 53,90 | 57,89 | 57,71 | 1 / 2 | 1,0 |

Số lần gọi mô hình mỗi câu không đổi (1,08–1,19). Lần thử đầu lệch tới 0,6 điểm giữa các lần chạy vì vLLM không hoàn toàn tất định khi gom batch.

- Với Qwen2.5-Coder, gợi ý schema sửa thêm 3 (ViSpider) và 9 (ViBIRD) câu lỗi so với 1.1, không làm hỏng câu nào: ở mức chỉ phản hồi khi lỗi, số câu sửa được trên ViBIRD tăng từ 10 lên 19.
- Gemma 4 gần như không viết SQL lỗi tên cột, nên không có gì để gợi ý schema sửa; kết quả không đổi trong sai số.
- So với zero-shot (lần thử đầu), phiên bản 2 tăng Qwen2.5-Coder +5,0 (ViSpider) và +3,8 (ViBIRD), Gemma 4 +2,0 và +3,8–4,0 điểm, với khoảng 1,1–1,2 lần gọi mỗi câu.

Quyết định: phiên bản 2 là thiết kế mặc định (`schema_hints` bật).

Câu còn sai sau phiên bản 2 phần lớn (70–85%) là câu chạy được nhưng sai nghĩa. Cấu hình chính không phản hồi những câu này; muốn chạm tới chúng phải cho mô hình tự kiểm tra kết quả (`always`, vòng 1 cho thấy lợi ít, tuỳ mô hình, tốn gấp đôi) hoặc thay đổi chính mô hình (fine-tune).

## Đối chứng: thông tin thực thi có thật sự cần không (19/11/2026)

Câu hỏi: phần tăng có đến từ thông tin thực thi, hay chỉ vì mô hình được làm thêm một lần? Trục `--fb-content` biến cùng vòng lặp thành các đối chứng, xếp thành một "thang thông tin" (tối đa 2 vòng ở mọi nấc):

| Nấc | Cấu hình | Khi nào gọi lại | Mô hình được biết gì |
|---|---|---|---|
| L0 | `zero_shot` | không | |
| L1 | `--fb-trigger always --fb-content none` | mọi câu | không gì cả: "xem lại câu SQL" (không dùng thực thi, kể cả quy tắc chọn câu chạy được) |
| L2 | suy ra từ L1, mức `empty` | câu lỗi hoặc rỗng | không gì cả (cùng lời nhắn với L1) |
| L3 | `--fb-content signal` | câu lỗi hoặc rỗng | chỉ biết "kết quả cho thấy câu SQL chưa đúng" |
| L4 | phiên bản 2 (`empty-hints-schema-rows0-r2`) | câu lỗi hoặc rỗng | lỗi, số dòng, gợi ý giá trị, gợi ý schema |

Lời nhắn của L1/L2 và L3 giống hệt nhau bất kể câu SQL lỗi, rỗng hay chạy được (có test). Chạy trên `tune` và dev/test trong một phiên Colab L4, commit `b56536f`; L4 trên `tune` được chạy lại trong cùng phiên (thư mục `...-rerun`), L4 trên dev/test lấy từ lần chạy ngày 19/11. Tổng hợp: `uv run python scripts/report_controls.py` → `outputs/controls/report.json`.

EX (%) trên các tập báo cáo:

| Mô hình | Tập | L0 | L1 | L2 | L3 | L4 |
|---|---|---|---|---|---|---|
| Qwen2.5-Coder | ViSpider dev | 70,60 | 70,60 | 71,28 | 70,41 | **72,53** |
| | ViSpider test | 72,05 | 72,52 | 72,52 | 72,71 | **74,85** |
| | ViBIRD dev | 47,59 | 46,61 | 48,50 | 49,15 | **51,56** |
| Gemma 4 | ViSpider dev | 72,82 | 74,66 | 74,18 | **74,76** | 74,47 |
| | ViSpider test | 76,80 | 78,06 | 77,88 | 77,97 | **79,46** |
| | ViBIRD dev | 51,37 | 53,46 | 53,26 | 54,63 | **56,58** |
| Lần gọi/câu | | 1,0 | 2,1–2,3 | 1,1–1,3 | 1,1–1,3 | 1,1–1,3 |

- L4 hơn mọi đối chứng có ý nghĩa (McNemar, p < 0,001) ở ViSpider test và ViBIRD dev cho cả hai mô hình. Trên ViSpider dev: Qwen L4 hơn L1 (p = 0,02) và L3 (p = 0,003), chưa hơn L2 có ý nghĩa (p = 0,09); Gemma L1–L3 ngang L4.
- Tự xem lại (L1) phụ thuộc mô hình: Qwen không tăng (ViBIRD dev giảm 1 điểm), Gemma tăng 1,3–2,1 điểm (p ≤ 0,009) nhưng tốn gấp đôi lần gọi.
- Trên ViBIRD dev, phần nội dung phản hồi (L3 → L4) thêm 2,4 điểm (Qwen) và 2,0 điểm (Gemma); biết câu nào cần sửa (L0 → L2) thêm 0,9 và 1,9; được báo là sai (L2 → L3) thêm 0,7 và 1,4.

## Ablation nội dung phản hồi trên dev/test (20/11/2026)

Thang thông tin gộp ba thành phần của bước L3 → L4: thông báo lỗi, gợi ý giá trị và gợi ý schema. Để tách chúng, bốn biến thể của phiên bản 2 được chạy trên các tập báo cáo. Bốn biến thể cùng kích hoạt `empty`, tối đa 2 vòng, không cho xem dòng kết quả, và chỉ khác nhau ở thông điệp. Mỗi mô hình chạy trên một máy Colab L4 riêng, cả bốn biến thể cùng một phiên; code ở commit `cdca6d8`. Cấu hình chính đã chốt từ trước, nên đây chỉ là phân tích, không dùng để chọn gì trên dev/test. Tổng hợp: `uv run python scripts/report_hint_ablation.py` → `outputs/hint_ablation/report.json`.

| Mô hình | Tập | Zero-shot | Không gợi ý | + giá trị | + schema | Cả hai (v2, chạy lại) |
|---|---|---:|---:|---:|---:|---:|
| Qwen2.5-Coder | ViSpider dev | 70,60 | 72,24 | 72,63 | 71,86 | 72,44 |
| | ViSpider test | 72,05 | 73,31 | 74,62 | 73,50 | 74,90 |
| | ViBIRD dev | 47,59 | 50,33 | 51,37 | 50,78 | 51,89 |
| Gemma 4 | ViSpider dev | 72,82 | 74,66 | 74,66 | 74,85 | 74,66 |
| | ViSpider test | 76,80 | 78,57 | 79,51 | 78,67 | 79,41 |
| | ViBIRD dev | 51,37 | 55,22 | 56,39 | 55,67 | 56,91 |

- **Không gợi ý** (chỉ thông báo lỗi của SQLite hoặc câu báo "trả về 0 dòng") hơn zero-shot có ý nghĩa ở cả 6 tổ hợp (p ≤ 0,001). Riêng phần này chiếm 44–100% mức tăng của v2.
- **Gợi ý giá trị** thêm khoảng 1–1,3 điểm, có ý nghĩa trên ViSpider test và ViBIRD dev ở cả hai mô hình (so với không gợi ý: p ≤ 0,004; v2 so với chỉ schema: p ≤ 0,026). Trên ViSpider dev, số câu sửa đúng gần bằng số câu sửa hỏng (19/15 và 21/21), do SQL chuẩn lỗi trên tập này.
- **Gợi ý schema** dùng một mình không có ý nghĩa ở tổ hợp nào (p ≥ 0,09). Thêm vào sau gợi ý giá trị, nó cho khoảng +0,5 điểm trên ViBIRD dev, luôn theo chiều có lợi (12/4 và 11/3), nhưng p chỉ là 0,06–0,08.
- Bản v2 chạy lại lệch tới 0,4 điểm so với lần chạy ngày 19/11 (ví dụ Qwen trên ViBIRD dev: 51,89 so với 51,56), do vLLM không hoàn toàn tất định.

**Gợi ý nào đi kèm câu sửa được** (`scripts/report_hint_attribution.py`). Số liệu lấy từ nhật ký của lần chạy v2, gộp cả 6 tổ hợp. Đây là tương quan, không phải nhân quả.

| Lần thử đầu | Thông điệp có | Số câu | Sửa đúng | Sửa hỏng |
|---|---|---:|---:|---:|
| lỗi | gợi ý schema | 345 | 111 (32%) | 0 |
| lỗi | chỉ thông báo lỗi | 49 | 26 (53%) | 0 |
| rỗng | gợi ý giá trị | 459 | 173 (38%) | 44 |
| rỗng | không có gợi ý | 317 | 29 (9%) | 1 |

## Giới hạn và việc chưa làm

- Prompt phản hồi mới là bản đầu tiên. Khi chỉnh phải chỉnh trên phần tách từ train, không dùng dev.
- `always` tốn ít nhất một lần gọi thêm cho mọi câu và làm hỏng nhiều câu đúng ở Qwen (xem vòng 1).
- Tên cột trong kết quả không cho biết cột đến từ lần JOIN nào (ví dụ `colour` có thể là màu tóc hoặc màu da), nên mô hình vẫn phải tự suy ra.
- Phản hồi thực thi lúc huấn luyện chưa được thiết kế.
