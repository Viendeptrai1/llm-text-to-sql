# Kết quả trên ViBIRD dev (chưa fine-tune)

Các kết quả chính chạy ngày 19/11/2026, một lần trên tập báo cáo sau khi đã chốt mô hình ([chon-mo-hinh.md](chon-mo-hinh.md)) và thiết kế phản hồi thực thi phiên bản 2 ([phan-hoi-thuc-thi.md](phan-hoi-thuc-thi.md)). Không dùng dev để chọn mô hình hay phương pháp. Lần thử Qwen 14B bổ sung sau đó được ghi riêng ở mục 8.

Các số dưới đây giữ nguyên là **kết quả lịch sử chưa fine-tune**. Thí nghiệm
[SFT trực tiếp tiếng Việt](../notebooks/train/ke-hoach-fine-tuning.md) chưa chạy.
Các bảng này, kể cả đối chứng tiếng Anh, không phải kết quả SFT hay baseline
matched trên 551 tune với toàn bộ mô tả cột. Dev của thí nghiệm SFT chỉ chạy sau
khi chốt checkpoint và cấu hình trên tune.


- **Tập:** ViBIRD dev (1.534 câu, 11 database; BIRD không công bố test nên dev đóng vai tập kiểm tra). Không lọc câu nào.
- **Mô hình:** Qwen2.5-Coder-7B-Instruct và Gemma 4 E4B-it (revision cố định trong `configs/models.yaml`), 1 × L4, vLLM 0.34.0, bf16, greedy, tắt chế độ suy nghĩ.
- **Phương pháp:** zero-shot; phản hồi thực thi v2 (`exec_feedback`, kích hoạt khi lỗi hoặc rỗng, gợi ý giá trị + gợi ý schema, tối đa 2 vòng).
- **Ngôn ngữ:** câu hỏi tiếng Việt (kết quả chính) và câu hỏi tiếng Anh gốc (đối chứng, cùng database và gold).
- **Code:** commit `e7d08fc` (ghi trong `run_config.json` của từng lần chạy).
- **Kiểm tra bộ chấm:** chạy SQL gold đạt 99,87% (ViBIRD dev, 2 câu gold quá 30 giây).

Số liệu gốc: `outputs/vibird-dev-{vi,en}/<mô hình>/<phương pháp>/`; tổng hợp: `outputs/final/report.json` (dựng lại bằng `uv run python scripts/report_final.py`).

## Bảng tổng hợp mô hình và phương pháp

Điểm **EX (%)**, dùng câu hỏi tiếng Việt và toàn bộ 1.534 câu của ViBIRD dev. Dự án không có split test; dev được dùng để báo cáo.

| Mô hình | Phương pháp | ViBIRD dev |
|---|---|---:|
| **Qwen2.5-Coder-7B** | L0 · Zero-shot | 47,59 |
| | L1 · Tự xem lại mọi câu | 46,61 |
| | L2 · Tự xem lại có chọn lọc* | 48,50 |
| | L3 · Chỉ báo tín hiệu | 49,15 |
| | L4 · Phản hồi thực thi đầy đủ | 51,56 |
| **Gemma 4 E4B** | L0 · Zero-shot | 51,37 |
| | L1 · Tự xem lại mọi câu | 53,46 |
| | L2 · Tự xem lại có chọn lọc* | 53,26 |
| | L3 · Chỉ báo tín hiệu | 54,63 |
| | L4 · Phản hồi thực thi đầy đủ | **56,58** |
| **Qwen2.5-14B AWQ** | L0 · Zero-shot | 45,76 |
| | L1 · Tự xem lại mọi câu | — |
| | L2 · Tự xem lại có chọn lọc* | — |
| | L3 · Chỉ báo tín hiệu | — |
| | L4 · Phản hồi thực thi đầy đủ | 52,93 |

**Cách hiểu các phương pháp:**

- **L0:** sinh SQL một lần, không sửa bằng phản hồi.
- **L1:** yêu cầu mô hình tự xem lại mọi câu, không đưa thông tin thực thi.
- **L2:** chỉ tự xem lại khi SQL lỗi hoặc trả về rỗng/NULL; không đưa nội dung
  thực thi cho mô hình. *Điểm L2 được suy ra từ các lần thử L1 đã lưu, không phải
  một lần chạy độc lập.*
- **L3:** khi SQL lỗi hoặc trả về rỗng/NULL, chỉ báo rằng kết quả có dấu hiệu sai.
- **L4:** khi SQL lỗi hoặc trả về rỗng/NULL, cung cấp phản hồi chi tiết và gợi ý
  giá trị/schema nếu có; tối đa hai vòng sửa.

Dấu **—** nghĩa là chưa chạy, không phải điểm 0. In đậm điểm cao nhất trong những cấu hình đã có. Hai mô hình đầu dùng L4 trong bảng chính ở mục 1; các đối chứng L1–L3 có ở [`outputs/controls/report.json`](../outputs/controls/report.json).
Qwen 14B là lần thử bổ sung sau khi đã xem dev, dùng T4, AWQ và context 4.096,
khác thiết lập L4/bf16 của hai mô hình trước; xem giới hạn ở mục 8.
Hai câu gold ViBIRD dev quá thời gian vẫn nằm trong mẫu số.

## 1. Kết quả chính (câu hỏi tiếng Việt)

EX (%) và khoảng tin cậy 95% (Wilson).

| Mô hình | Phương pháp | ViBIRD dev |
|---|---|---|
| Qwen2.5-Coder-7B | Zero-shot | 47,59 [45,1–50,1] |
| | + Phản hồi thực thi | 51,56 [49,1–54,1] |
| Gemma 4 E4B | Zero-shot | 51,37 [48,9–53,9] |
| | + Phản hồi thực thi | **56,58** [54,1–59,0] |

### Phản hồi so với zero-shot (McNemar chính xác, từng câu)

| Mô hình | Tập | Sửa đúng | Sửa hỏng | Tăng EX | p |
|---|---|---|---|---|---|
| Qwen2.5-Coder | ViBIRD dev | 66 | 5 | +3,98 | < 0,001 |
| Gemma 4 | ViBIRD dev | 83 | 3 | +5,22 | < 0,001 |

Phản hồi thực thi tăng EX có ý nghĩa thống kê ở cả hai mô hình trên ViBIRD dev.

### Hai mô hình

Gemma 4 E4B hơn Qwen2.5-Coder-7B trên ViBIRD dev: zero-shot +3,78 điểm (p = 0,003); có phản hồi +5,02 điểm (p < 0,001). Trên `tune` lịch sử, Qwen2.5-Coder hơn Gemma 4 trên ViBIRD (p = 0,02), nên thứ tự theo ViBIRD không giữ nguyên khi sang dev. Lựa chọn mô hình ban đầu dựa trên cả hai bộ, không riêng ViBIRD.

## 2. Chi phí

| Mô hình | Tập | Phương pháp | Lần gọi/câu | Token vào/câu | Token ra/câu | Thời gian mô hình/câu (s) |
|---|---|---|---|---|---|---|
| Qwen2.5-Coder | ViBIRD dev | zero-shot | 1,00 | 961 | 56 | 6,6 |
| | | phản hồi | 1,30 | 1.319 | 79 | 9,2 |
| Gemma 4 | ViBIRD dev | zero-shot | 1,00 | 1.094 | 77 | 5,3 |
| | | phản hồi | 1,24 | 1.423 | 99 | 7,2 |

Thời gian mỗi câu là độ trễ tính cả thời gian chờ trong hàng đợi khi chạy 64 yêu cầu song song. Phản hồi tốn thêm 24–30% lời gọi; toàn bộ lần chạy lịch sử 24 cấu hình trên hai bộ (kể cả tiếng Anh) dùng khoảng 2 compute unit Colab, không phải chi phí riêng của ViBIRD.

## 3. Phân tích bộ phản hồi (câu hỏi tiếng Việt)

Các cấu hình yếu hơn được suy ra từ cùng lần chạy (`vits-analyze`).

| Mô hình | Tập | Lần thử đầu | Chỉ khi lỗi (2 vòng) | Lỗi + rỗng, 1 vòng | Lỗi + rỗng, 2 vòng | Oracle |
|---|---|---|---|---|---|---|
| Qwen2.5-Coder | ViBIRD dev | 47,72 | 50,07 (36/0) | 51,30 | 51,56 (59/0) | 51,56 |
| Gemma 4 | ViBIRD dev | 51,11 | 53,19 (32/0) | 56,06 | 56,58 (84/0) | 56,58 |

Trong ngoặc: sửa đúng / sửa hỏng so với lần thử đầu. Oracle: tỉ lệ câu có ít nhất một lần thử đúng. Lần thử đầu lệch tới 0,3 điểm so với lần chạy zero-shot riêng vì vLLM không hoàn toàn tất định khi gom batch.

- **Phản hồi khi lỗi không làm hỏng câu đúng** trong hai lần chạy và đã cho khoảng một nửa mức tăng.
- **Phản hồi khi kết quả rỗng (kèm gợi ý giá trị)** cho phần còn lại; trên ViBIRD dev không làm hỏng câu nào so với lần thử đầu.
- **Vòng thứ hai** thêm 0,26 điểm cho Qwen và 0,52 điểm cho Gemma.

`scripts/check_gold.py` không phát hiện câu ViBIRD dev nào có gold lọc theo giá trị lưu ở dạng khác. Hai câu gold quá thời gian vẫn nằm trong mẫu số; kết quả chính không lọc dev.

## 4. Loại lỗi của câu SQL được nộp

| Mô hình | Tập | Zero-shot: không chạy được | Phản hồi: không chạy được |
|---|---|---|---|
| Qwen2.5-Coder | ViBIRD dev | 172 (146 `no such column`) | 22 |
| Gemma 4 | ViBIRD dev | 100 (78 `no such column`) | 13 |

Phản hồi đưa tỉ lệ câu chạy được lên khoảng 98,6–99,2%. Câu còn sai sau phản hồi phần lớn là câu chạy được nhưng sai nghĩa (ViBIRD dev: 450/743 câu sai của Qwen2.5-Coder có lần thử đầu đã chạy ra kết quả).

## 5. Theo độ khó

**ViBIRD dev** (nhãn độ khó của BIRD):

| Mô hình | Phương pháp | simple (925) | moderate (464) | challenging (145) |
|---|---|---|---|---|
| Qwen2.5-Coder | Zero-shot | 55,14 | 37,28 | 32,41 |
| | Phản hồi | 59,03 | 40,52 | 39,31 |
| Gemma 4 | Zero-shot | 57,30 | 44,61 | 35,17 |
| | Phản hồi | 62,05 | 49,78 | 43,45 |


## 6. Khoảng cách tiếng Việt – tiếng Anh

| Mô hình | Tập | Zero-shot vi | Zero-shot en | Khoảng cách | Phản hồi vi | Phản hồi en |
|---|---|---|---|---|---|---|
| Qwen2.5-Coder | ViBIRD dev | 47,59 | 52,80 | −5,22 | 51,56 | 57,30 |
| Gemma 4 | ViBIRD dev | 51,37 | 54,56 | −3,19 | 56,58 | 59,52 |

- Zero-shot tiếng Việt thấp hơn tiếng Anh 5,22 điểm EX ở Qwen và 3,19 điểm ở Gemma; khác biệt có ý nghĩa thống kê (p ≤ 0,003).
- Với phản hồi, câu hỏi tiếng Việt vượt mức zero-shot của tiếng Anh ở Gemma, nhưng chưa đạt mức đó ở Qwen. Khoảng cách ngôn ngữ vẫn còn.

## 7. Ghi chú khi viết báo cáo

- EX ở đây so tập dòng kết quả theo định nghĩa của BIRD; khi so với bài báo khác, ghi rõ bộ chấm và tập dữ liệu.
- Bảng chính dùng toàn bộ câu, không loại câu gold có vấn đề.
- Gemma 4 có 2 câu trả lời bị cắt ở giới hạn 1.024 token trên ViBIRD dev (mỗi phương pháp); các lần chạy khác không có.

## 8. Thử bổ sung Qwen2.5-14B-Instruct-AWQ

Đây là lần thử bổ sung sau các kết quả trên, không thuộc thí nghiệm chọn 12 mô hình
trên `tune` hay bảng kết quả chính ở mục 1. Chỉ chạy câu hỏi tiếng Việt, không fine-tune, với
zero-shot và phản hồi thực thi v2 trên toàn bộ ViBIRD dev:

| Tập | Số câu | Zero-shot: đúng / tổng | EX | Phản hồi: đúng / tổng | EX |
|---|---:|---:|---:|---:|---:|
| ViBIRD dev | 1.534 | 702 / 1.534 | 45,76% | 812 / 1.534 | 52,93% |

Mỗi cấu hình có đủ prediction, không trùng ID hay thiếu câu. Hai câu gold ViBIRD
dev quá 30 giây vẫn nằm trong mẫu số. Có một câu trả lời bị cắt ở giới hạn 1.024
token trong mỗi cấu hình của ViBIRD dev.

Server có sẵn dùng một Tesla T4, vLLM 0.31.0, AWQ, float16, context 4.096 token
và `revision=main`; cache `main` lúc kiểm tra là `539535859b135b0244c91f3e59816150c8056698`,
nhưng server không báo hash cố định đã nạp. Giải mã dùng temperature 0, tối đa
1.024 token và repetition penalty 1,05. Trong các lượt lịch sử đã chạy, prompt dài nhất
là 2.849 token, vừa context cùng giới hạn đầu ra. Preflight riêng ViBIRD dev đo
prompt zero-shot ban đầu dài nhất 2.240 token, không có prompt ban đầu nào vượt
context khi cộng 1.024 token đầu ra; preflight không kiểm tra các vòng sửa.

So với bảng chính, mô hình lớn hơn, dùng AWQ, GPU và phiên bản vLLM khác, context
nhỏ hơn và có thể có tham số sinh mặc định khác. Vì đây là lần thử sau khi đã
xem dev, không dùng các số này để chọn mô hình hay điều chỉnh phương pháp.
Dữ liệu gốc nằm trong `outputs/vibird-dev-vi/qwen2.5-14b-awq/`;
thông tin kiểm tra context ở `outputs/model_selection/qwen2.5-14b-awq-preflight.json`.
