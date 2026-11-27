# Chương 3. Phương pháp

Chương này mô tả kiến trúc hệ thống thực nghiệm và hai hướng cải thiện LLM mở cỡ nhỏ trên bài toán Text-to-SQL tiếng Việt với bộ dữ liệu ViBIRD: **phản hồi thực thi lúc suy luận** (mục 3.4) và **tinh chỉnh có giám sát bằng QLoRA** (mục 3.6). Các phương pháp đối chứng gồm thang thông tin L0–L4 và few-shot (mục 3.5) dùng chung hạ tầng ở các mục 3.1–3.3 và vòng lặp sửa ở mục 3.4.

## 3.1. Tổng quan hệ thống

Mỗi lần chạy thực nghiệm đều đi qua cùng một quy trình khép kín (Hình 3.1):

1. Đọc danh sách câu hỏi và kiến thức ngoài của tập cần chạy trên ViBIRD, kèm đường dẫn tới file cơ sở dữ liệu SQLite tương ứng.
2. Với mỗi câu hỏi, gọi một phương pháp suy luận (zero-shot, few-shot, phản hồi thực thi L1–L4, trên mô hình gốc hoặc mô hình đã nạp adapter SFT). Phương pháp dựng prompt, gửi yêu cầu tới mô hình ngôn ngữ, có thể thực thi thử SQL trên cơ sở dữ liệu và trả về câu SQL cuối cùng kèm toàn bộ nhật ký.
3. Ghi kết quả từng câu vào `predictions.jsonl` ngay khi hoàn thành.
4. Chấm độ chính xác thực thi (EX): chạy câu SQL dự đoán và SQL chuẩn trên cùng cơ sở dữ liệu SQLite, so sánh tập dòng kết quả rồi tổng hợp vào `results.jsonl`, `metrics.json` và `analysis.json`.

![Kiến trúc hệ thống thực nghiệm Text-to-SQL tiếng Việt trên ViBIRD](../hinh/hinh-3-1-kien-truc-he-thong.png)

**Hình 3.1.** Kiến trúc hệ thống thực nghiệm trên ViBIRD với hai hướng cải thiện độc lập nhưng kết hợp được: phản hồi thực thi lúc suy luận và tinh chỉnh có giám sát QLoRA.

Hệ thống tuân thủ bốn nguyên tắc thiết kế:

- **Một hàm chạy SQL duy nhất:** Mọi câu SQL, dù phục vụ tạo phản hồi hay chấm điểm, đều đi qua cùng hàm `executor.execute()` (mục 3.2). Điều mô hình nhận được trong vòng sửa khớp hoàn toàn với điều bộ chấm quan sát.
- **Không bao giờ đọc SQL chuẩn trong quá trình suy luận:** SQL chuẩn chỉ xuất hiện ở bước chấm EX (và ở bước đóng gói dữ liệu huấn luyện từ tập `fit`). Phản hồi thực thi chỉ sử dụng cơ sở dữ liệu mục tiêu và chính câu SQL mà mô hình vừa viết.
- **Lưu toàn bộ dữ liệu thô:** Mỗi lần gọi mô hình (prompt, câu trả lời nguyên văn, số token vào/ra, thời gian, cờ cắt cụt) và mỗi lần thử SQL (truy vấn, trạng thái, thông báo lỗi, số dòng, mã băm tập kết quả, gợi ý và thông điệp phản hồi) đều được lưu lại. Mọi phép phân tích hậu kỳ và cấu hình suy ra ở Chương 4 được tính lại trực tiếp từ nhật ký mà không cần gọi lại mô hình.
- **Chạy tiếp an toàn khi bị ngắt:** Chạy lại cùng lệnh sẽ bỏ qua các câu đã có trong `predictions.jsonl`. Câu nào bị lỗi kết nối hoặc không tách được SQL vẫn nằm trong mẫu số và bị tính sai, ngăn việc một lần chạy dở dang làm sai lệch tỷ lệ EX.

Trong nhóm thí nghiệm trên mô hình gốc (**Điều kiện A**), các mô hình được phục vụ bằng vLLM (Kwon et al., 2023) qua giao diện tương thích OpenAI, gửi đồng thời 64 câu hỏi để vLLM gom batch trên GPU L4. Cấu hình từng mô hình (định danh Hugging Face, mã commit cố định, độ dài ngữ cảnh, tham số sinh) nằm trong một file duy nhất (`configs/models.yaml`) dùng chung cho cả phía phục vụ và phía gọi mô hình. Trong nhóm thí nghiệm trước/sau tinh chỉnh SFT (**Điều kiện B**), mô hình được phục vụ tuần tự qua Transformers + PEFT NF4/fp16 với kiểm tra mã băm SHA-256 của adapter trước mỗi lượt chạy (`--expect-adapter`).

## 3.2. Thực thi SQL an toàn

Câu SQL do mô hình sinh ra là đầu vào không đáng tin: có thể sai cú pháp, truy vấn nhầm tên, hoặc tạo phép nối chéo tiêu tốn nhiều phút. Hàm `executor.execute()` xử lý theo năm cơ chế:

- **Chế độ chỉ đọc:** Cơ sở dữ liệu SQLite luôn mở với cờ `mode=ro` qua URI, từ chối mọi thao tác ghi hoặc sửa đổi lược đồ (`INSERT`, `UPDATE`, `DELETE`, `DROP`).
- **Giới hạn thời gian theo đồng hồ thực:** Khi bật giới hạn thời gian (30 giây trong Điều kiện A), SQLite gọi hàm kiểm tra tiến trình sau mỗi 10.000 lệnh máy ảo và ngắt ngay truy vấn quá hạn. Cơ chế này chặn được các phép nối chéo bị treo mà không cần giết tiến trình chính. Trong Điều kiện B (đánh giá SFT), giới hạn thời gian được tắt (`--timeout none`) theo chính sách đánh giá riêng và được ghi rõ trong metadata của từng lần chạy.
- **Trả về cấu trúc lỗi thay vì ném ngoại lệ:** Mọi trường hợp chạy thành công, báo lỗi hoặc quá thời gian đều trả về cùng một đối tượng `ExecResult` chứa trạng thái thành công, danh sách dòng và tên cột, thông báo lỗi nguyên văn của SQLite, cờ quá thời gian và thời gian chạy.
- **Chỉ chạy một câu lệnh:** Sau bước tách SQL (mục 3.3), chỉ câu lệnh đầu tiên được gửi vào SQLite.
- **Chịu được dữ liệu không chuẩn UTF-8:** Các chuỗi byte lỗi mã hóa trong cơ sở dữ liệu được thay bằng ký tự thay thế để không làm vỡ luồng thực thi.

Khi chạy SQL để phục vụ phản hồi (không phải để chấm EX), hàm cho phép giới hạn số dòng đọc về bộ nhớ (`max_rows`), tránh tình trạng một câu truy vấn thiếu điều kiện `WHERE` kéo hàng triệu dòng gây tràn RAM. Ở bước chấm EX, kết quả của SQL chuẩn được lưu đệm trong bộ nhớ phiên chạy nên mỗi câu SQL chuẩn chỉ cần chạy một lần.

## 3.3. Baseline zero-shot

Baseline zero-shot gọi mô hình đúng một lần với hội thoại hai lượt (`system` và `user`).

**Tin nhắn hệ thống** giữ nguyên bằng tiếng Anh cho mọi mô hình để tương thích tốt nhất với năng lực tuân thủ chỉ dẫn SQL đã tiền huấn luyện:

> You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. The question may be in Vietnamese; table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a \`\`\`sql code block.

Chỉ dẫn này nêu rõ hai đặc thù của bài toán ViBIRD: câu hỏi có thể bằng tiếng Việt, nhưng tên bảng, tên cột và giá trị lưu trữ phải giữ đúng ngôn ngữ gốc trong lược đồ.

**Tin nhắn người dùng** ở Điều kiện A gồm ba phần theo thứ tự:

1. **Lược đồ (`Database schema:`):** Các câu lệnh `CREATE TABLE` trích trực tiếp từ `sqlite_master` của file SQLite (giữ nguyên khóa chính, khóa ngoại, tên cột có khoảng trắng hoặc ký tự đặc biệt), không chèn dòng dữ liệu mẫu.
2. **Kiến thức ngoài (`External knowledge:`):** Chuỗi `evidence` tiếng Việt đi kèm câu hỏi (khi câu hỏi có kiến thức ngoài).
3. **Câu hỏi (`Question:`):** Câu hỏi tiếng Việt (hoặc tiếng Anh gốc khi chạy đối chứng ngôn ngữ).

Ở Điều kiện B (gói SFT tiếng Việt và đối chứng trước/sau SFT), tin nhắn người dùng bổ sung khối **Mô tả cột (`Column descriptions:`)** ngay sau phần `CREATE TABLE`, liệt kê toàn bộ mô tả cột có sẵn trong file CSV chính thức của cơ sở dữ liệu, và khi câu hỏi thiếu kiến thức ngoài sẽ ghi rõ `External knowledge: Không có thông tin.`.

**Tách SQL từ câu trả lời.** Do các mô hình chỉ dẫn đôi khi kèm câu giải thích ngắn hoặc viết lại câu truy vấn cuối cùng, hàm `extract_sql` tách truy vấn theo ba bước tất định:

1. Nếu câu trả lời có khối mã Markdown (` ```sqlite `, ` ```sql ` hoặc ` ``` ` không nhãn; khớp nhãn dài hơn `sqlite` trước để tránh cắt nhầm phần `ite`), lấy **khối cuối cùng**.
2. Nếu không có khối mã, lấy đoạn văn bản bắt đầu từ từ khóa `WITH` hoặc `SELECT` đầu tiên.
3. Giữ lại câu lệnh đầu tiên trước dấu `;` và chuẩn hóa khoảng trắng. Nếu không trích được chuỗi giống SQL, dự đoán là chuỗi rỗng và bị chấm sai.

## 3.4. Phản hồi thực thi lúc suy luận

Phương pháp phản hồi thực thi thuộc nhóm tự sửa lỗi dựa trên phản hồi từ môi trường thực thi (Chen et al., 2024), nhưng được thiết kế chuyên biệt cho đặc thù của cơ sở dữ liệu thực tế trên ViBIRD ở hai điểm: (1) kích hoạt sửa không chỉ khi SQLite báo lỗi cú pháp/tên mà cả khi truy vấn chạy được nhưng trả về **0 dòng** hoặc **toàn NULL**; và (2) đính kèm **gợi ý giá trị** và **gợi ý schema** truy xuất trực tiếp từ cơ sở dữ liệu để chỉ đích danh sai lệch thay vì chỉ lặp lại lỗi thô. Toàn bộ mô-đun tạo phản hồi (`feedback.py`) hoàn toàn tất định, không gọi mô hình phụ và không đọc SQL chuẩn.

### 3.4.1. Phân loại kết quả thực thi

Mỗi lần thử SQL được phân vào một trong năm trạng thái rời nhau (Bảng 3.1).

**Bảng 3.1.** Năm trạng thái phân loại kết quả thực thi SQL.

| Trạng thái | Điều kiện phân loại |
|---|---|
| `error` | SQLite báo lỗi thực thi (sai cú pháp, sai tên bảng/cột, sai hàm gộp, ...) hoặc câu trả lời không tách được SQL |
| `timeout` | Truy vấn vượt quá giới hạn thời gian cho phép |
| `empty` | Truy vấn chạy thành công nhưng trả về 0 dòng |
| `null` | Truy vấn chạy thành công, không bị cắt dòng và mọi ô kết quả đều là `NULL` |
| `ok` | Truy vấn chạy thành công và trả về ít nhất một giá trị khác `NULL` |

Trạng thái `ok` không bảo đảm câu SQL đúng về mặt ngữ nghĩa: mô hình vẫn có thể chọn sai cột, thiếu điều kiện lọc hoặc hiểu nhầm yêu cầu. Ngược lại, `empty` không chắc là sai vì một số câu hỏi thực sự có đáp án rỗng. Do đó, thông điệp phản hồi cho `empty`/`null` phải cho phép mô hình giữ nguyên câu SQL cũ nếu chắc chắn kết quả rỗng là đúng.

### 3.4.2. Các trục thiết kế và cấu tạo thông điệp

Hệ thống tham số hóa phản hồi thực thi qua năm trục độc lập (`FeedbackConfig`, Bảng 3.2), mỗi trục tương ứng một chiều của thí nghiệm loại bỏ thành phần trên `tune` ở mục 4.4.

**Bảng 3.2.** Năm trục thiết kế của phản hồi thực thi và cấu hình được chọn trên ViBIRD `tune`.

| Trục thiết kế | Tập giá trị khảo sát | Cấu hình chốt (mục 4.4) |
|---|---|---|
| Điều kiện kích hoạt | `error`, `empty`, `always` | `empty` |
| Gợi ý giá trị | bật / tắt | bật |
| Gợi ý schema | bật / tắt | bật |
| Số dòng kết quả hiển thị | 0, 1, 2, ..., 5 | 0 |
| Số vòng sửa tối đa ($R$) | 0, 1, 2, 3, 4 | 2 |

**Điều kiện kích hoạt** gồm ba mức lồng nhau (`error` $\subset$ `empty` $\subset$ `always`): mức `error` chỉ sửa khi `error` hoặc `timeout`; mức `empty` mở rộng thêm `empty` và `null`; mức `always` phản hồi cả khi `ok` bằng cách đưa vài dòng đầu của kết quả để mô hình tự kiểm tra lại.

**Gợi ý giá trị (value hints).** Khi câu SQL trả về `empty` hoặc `null`, nguyên nhân phổ biến trên cơ sở dữ liệu kiểu BIRD là hằng chuỗi lọc không khớp định dạng lưu trữ (ví dụ `'narrator'` thay vì `'Narrator'`, `'Reading'` thay vì `'S'`). Mô-đun tạo gợi ý giá trị hoạt động theo bốn bước:

1. Trích tối đa 5 hằng chuỗi từ các phép so sánh `cột = 'chuỗi'`, `!=`, `<>`, `LIKE` (bỏ qua mẫu có ký tự đại diện) và phần tử đầu của `IN (...)` bằng biểu thức chính quy.
2. Ánh xạ bí danh bảng sau `FROM`/`JOIN` về tên bảng thật trong SQLite; nếu cột không có tiền tố bảng, xét mọi bảng trong câu truy vấn có chứa cột đó.
3. Kiểm tra chuỗi đó có tồn tại trong cột ứng viên nào hay không. Nếu đã tồn tại, bỏ qua không gợi ý.
4. Nếu chưa tồn tại, tìm giá trị gần nhất và dừng ở mức đầu tiên có kết quả: (i) trùng khi bỏ qua hoa/thường và khoảng trắng hai đầu; (ii) giá trị lưu chứa hằng chuỗi đó; (iii) giá trị gần giống về mặt ký tự (`difflib`, ngưỡng tương đồng 0,6 trên tối đa 1.000 giá trị khác nhau của cột); (iv) tối đa 5 giá trị mẫu có trong cột để mô hình thấy quy ước mã hóa; (v) nếu bảng không có dòng nào, thông báo thẳng bảng rỗng. Mỗi truy vấn dò bị giới hạn tối đa 5 giây để không làm chậm vòng sửa.

**Gợi ý schema (schema hints).** Khi SQLite báo lỗi định danh (`no such column`, `no such table`, `ambiguous column name`), thông báo gốc của SQLite chỉ nêu tên bị thiếu. Mô-đun gợi ý schema bổ sung thông tin trực tiếp từ lược đồ SQLite (Bảng 3.3).

**Bảng 3.3.** Các trường hợp xử lý của mô-đun gợi ý schema.

| Thông báo lỗi của SQLite | Thông tin bổ sung trong thông điệp phản hồi |
|---|---|
| `no such column: T.x` (bảng ứng với `T` không có cột `x`) | Chỉ rõ bảng của `T` không có `x`; liệt kê các bảng thực sự có `x`; liệt kê tối đa 30 cột của bảng `T` |
| `no such column: x` (không tiền tố, nhưng bảng khác có `x`) | Liệt kê các bảng chứa `x` và nhắc nối bảng kèm tiền tố |
| `no such column: x` (không bảng nào có `x`) | Đề xuất tối đa 3 tên cột gần giống nhất trong toàn cơ sở dữ liệu kèm tên bảng |
| `no such table: t` | Đề xuất các tên bảng gần giống nhất trong cơ sở dữ liệu |
| `ambiguous column name: x` | Liệt kê các bảng trong truy vấn cùng có cột `x` và nhắc ghi rõ tiền tố |

**Cấu trúc thông điệp phản hồi** ghép lần lượt: (1) mô tả kết quả vừa chạy (lỗi SQLite nguyên văn, quá thời gian, hoặc 0 dòng / toàn `NULL`); (2) vài dòng kết quả mẫu nếu kích hoạt `always`; (3) khối gợi ý schema nếu có; (4) khối gợi ý giá trị nếu có; và (5) yêu cầu sửa câu SQL (kèm điều khoản cho phép trả lại nguyên câu cũ nếu trạng thái là `empty`/`null` và mô hình chắc chắn đáp án đúng là rỗng).

Hai ví dụ thực tế trên ViBIRD `tune` với Qwen2.5-Coder-7B minh họa cách gợi ý giá trị và gợi ý schema giúp sửa đúng ngay sau một vòng:

> **Ví dụ 1 — Gợi ý giá trị (`bird-train-01354`, cơ sở dữ liệu `law_episode`):** Câu hỏi: *Nơi sinh của diễn viên có số nm0007064 chưa được ghi nhận cho vai trò "Narrator" là ở đâu?*
> - SQL lần đầu: `... WHERE T1.person_id = 'nm0007064' AND T2.role = 'narrator' AND T2.credited = 'false'` → trạng thái `empty` (0 dòng).
> - Gợi ý gửi mô hình: `Credit.role has no value 'narrator'. Stored values include: 'Narrator'.`
> - SQL sau vòng 1: đổi `'narrator'` thành `'Narrator'` → khớp đúng SQL chuẩn.

> **Ví dụ 2 — Gợi ý schema (`bird-train-01289`, cơ sở dữ liệu `law_episode`):** Câu hỏi: *Ai là stunt coordinator trong tập số 3?*
> - SQL lần đầu: `SELECT T2.name FROM Credit AS T1 INNER JOIN Person AS T2 ON T1.person_id = T2.person_id WHERE T1.episode = 3 AND T1.role = 'stunt coordinator'` → lỗi `OperationalError: no such column: T1.episode`.
> - Gợi ý gửi mô hình: `Table Credit (alias T1) has no column episode. Tables that have it: Episode. Columns of Credit: episode_id, person_id, category, role, credited.`
> - SQL sau vòng 1: nối sang bảng `Episode` qua `episode_id` → khớp đúng SQL chuẩn.

### 3.4.3. Vòng lặp sửa và quy tắc chọn câu nộp

Thuật toán 3.1 và Hình 3.2(a) mô tả chi tiết vòng lặp sửa lỗi cho mỗi câu hỏi.

```text
Thuật toán 3.1. Vòng lặp phản hồi thực thi cho một câu hỏi
Đầu vào: câu hỏi q, cơ sở dữ liệu D, mô hình M, cấu hình (kích hoạt, gợi ý, số dòng, R vòng)
 1  H ← hội thoại prompt ban đầu của q
 2  s ← tách SQL từ M(H);   T ← []
 3  for r = 0, 1, ..., R:
 4      kq ← execute(D, s);   tt ← phân loại(kq);   thêm (s, tt, kq) vào T
 5      if không kích hoạt(tt):  dừng với lý do "accepted"
 6      if r = R:                dừng với lý do "max_rounds"
 7      p ← dựng thông điệp phản hồi(kq, gợi ý giá trị nếu tt ∈ {empty, null},
                                        gợi ý schema nếu tt = error)
 8      H ← H + [câu trả lời của M, p]
 9      s' ← tách SQL từ M(H)
10      if s' = s:  dừng với lý do "unchanged"   // mô hình xác nhận câu cũ
11      if s' ∈ T:  dừng với lý do "repeated"    // quay lại câu đã thử
12      s ← s'
13  nộp lần thử cuối trong T; nếu lần cuối bị lỗi/quá hạn mà T có lần chạy được,
    nộp lần thử chạy được gần nhất (quy tắc fallback chỉ dùng tín hiệu thực thi)
```

![Vòng lặp phản hồi thực thi và thang thông tin đối chứng L0–L4](../hinh/hinh-3-2-vong-lap-phan-hoi.png)

**Hình 3.2.** (a) Sơ đồ vòng lặp phản hồi thực thi theo Thuật toán 3.1; (b) Thang thông tin năm nấc L0–L4 dùng để cô lập tác dụng của từng mức thông tin thực thi.

Bốn điều kiện dừng (`accepted`, `max_rounds`, `unchanged`, `repeated`) tránh lặp vô ích khi mô hình giữ nguyên ý kiến hoặc dao động giữa hai câu đã thử. Quy tắc fallback ở dòng 13 bảo đảm một lần sửa hỏng không làm câu trả lời rơi từ trạng thái chạy được xuống trạng thái lỗi; quy tắc này chỉ dựa vào cờ thực thi, không dùng đáp án.

### 3.4.4. Quy trình phát triển trên tập `tune` và tính chất suy ra cấu hình

Toàn bộ việc thiết kế và chỉnh sửa phương pháp được thực hiện theo vòng lặp trên tập ViBIRD `tune` (551 câu); tập dev không được sử dụng cho tới khi cấu hình được chốt.

Do thông điệp cho các trạng thái thất bại (`error`, `timeout`, `empty`, `null`) không phụ thuộc vào mức kích hoạt hay số dòng kết quả, nên với giải mã tham lam, một cấu hình yếu hơn (mức kích hoạt hẹp hơn hoặc ít vòng hơn) sẽ đi trùng quỹ đạo với cấu hình mạnh nhất cho tới bước đầu tiên mà nó không kích hoạt rồi dừng. Nhờ tính chất này (được kiểm tra bằng unit test tự động), chỉ cần chạy một lần ở cấu hình rộng nhất (`always`, 5 dòng, 4 vòng) để suy ra chính xác kết quả của mọi tổ hợp mức kích hoạt × số vòng nhỏ hơn. Qua vòng lặp trên `tune`, phương pháp tiến hóa qua ba phiên bản: phiên bản 1 (khảo sát điều kiện kích hoạt, số vòng, gợi ý giá trị và phát hiện các câu SQL chuẩn rỗng sai lý do), phiên bản 1.1 (sửa lỗi regex nhận diện bảng trong cú pháp `FROM a JOIN b` không bí danh), và phiên bản 2 (bổ sung gợi ý schema, được chạy thật độc lập trong cùng phiên máy để chốt cấu hình báo cáo).

## 3.5. Các phương pháp đối chứng

### 3.5.1. Thang thông tin: tự xem lại và tín hiệu sai (L0–L4)

Phản hồi thực thi khác zero-shot ở hai yếu tố đồng thời: mô hình có thêm lượt suy luận để sửa và mô hình nhận được thông tin cụ thể từ cơ sở dữ liệu. Nhiều nghiên cứu chỉ ra rằng LLM khó tự sửa suy luận nếu không có tín hiệu kiểm chứng từ bên ngoài (Huang et al., 2024). Để phân tách hai yếu tố này, đề tài thiết lập **thang thông tin năm nấc** (Bảng 3.4 và Hình 3.2(b)) dùng chung vòng lặp Thuật toán 3.1, chung prompt đầu vào và chung giới hạn tối đa 2 vòng sửa.

**Bảng 3.4.** Thang thông tin năm nấc đối chứng trên ViBIRD.

| Nấc | Tên phương pháp | Điều kiện gọi lại | Nội dung thông điệp gửi mô hình |
|---|---|---|---|
| **L0** | Zero-shot | Không gọi lại | Không có |
| **L1** | Tự xem lại mọi câu | Mọi câu | Không có thông tin thực thi (yêu cầu rà soát lại SQL) |
| **L2** | Tự xem lại câu thất bại | `error`, `timeout`, `empty`, `null` | Cùng thông điệp với L1 (không thông tin thực thi) |
| **L3** | Chỉ tín hiệu sai | `error`, `timeout`, `empty`, `null` | Chỉ báo kết quả chạy cho thấy câu SQL chưa đúng |
| **L4** | Phản hồi thực thi đầy đủ | `error`, `timeout`, `empty`, `null` | Lỗi SQLite nguyên văn, trạng thái rỗng, gợi ý giá trị và gợi ý schema |

Thông điệp cố định của L1 và L2:

> Review your query against the question and the database schema: the tables and columns it uses, the joins, the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If it is not, return a corrected query. Return only the SQL query inside a \`\`\`sql code block.

Thông điệp cố định của L3:

> I executed your query on the database, and the outcome suggests that it does not answer the question. Check the query and fix it so that it answers the question. If you are sure it is correct, return the same query unchanged. Return only the SQL query inside a \`\`\`sql code block.

Ba quy tắc đảm bảo công bằng giữa các nấc: (1) ở L1, kết quả thực thi không được dùng ở bất kỳ khâu nào, kể cả quy tắc fallback chọn câu nộp (chỉ ghi nhật ký để phân tích); (2) thông điệp của L1/L2 và L3 hoàn toàn bất biến theo kết quả chạy, không rò rỉ bất kỳ lỗi hay giá trị nào; và (3) L2 được suy ra chính xác từ nhật ký của L1 tại bước dừng khi gặp trạng thái `ok`. So sánh từng bước `L0 → L1` đo hiệu ứng gọi thêm lượt thuần túy; `L0 → L2` đo giá trị của việc lọc đúng câu cần sửa bằng thực thi; `L2 → L3` đo giá trị của một bit tín hiệu báo sai; và `L3 → L4` cô lập đóng góp riêng của nội dung phản hồi chi tiết (lỗi SQLite + gợi ý giá trị + gợi ý schema).

### 3.5.2. Đối chứng few-shot

Đối chứng few-shot kiểm tra hai câu hỏi: (1) phản hồi thực thi có vượt trội hơn một phương pháp chỉ bổ sung ví dụ trong prompt hay không (tương tự hướng in-context learning của Gao et al., 2024); và (2) ghép prompt few-shot với vòng lặp phản hồi thực thi có tạo ra mức tăng cộng dồn không.

Các ví dụ được rút hoàn toàn từ tập `fit` của ViBIRD (62 cơ sở dữ liệu tách biệt hoàn toàn với `tune` và dev, đã loại SQL chuẩn lỗi). Mỗi ví dụ gồm câu hỏi tiếng Việt, kiến thức ngoài tiếng Việt (nếu có) và SQL chuẩn, **không kèm lược đồ** của cơ sở dữ liệu ví dụ vì lược đồ ViBIRD dài hàng nghìn token. Hai chiến lược chọn $k$ ví dụ được thử nghiệm trên `tune`: chọn ngẫu nhiên theo mã câu hỏi (`random`, $k = 3$) và chọn $k$ câu gần nhất theo độ tương đồng cosin trên vectơ TF-IDF unigram + bigram của câu hỏi (`similar`, $k \in \{3, 5\}$, đặt câu gần nhất sát câu hỏi mục tiêu).

Trong prompt, khối ví dụ được đặt **sau** lược đồ của cơ sở dữ liệu đang hỏi (`schema → ví dụ trên database khác → kiến thức ngoài & câu hỏi`) nhằm tận dụng bộ nhớ đệm tiền tố (prefix caching) của vLLM cho các câu hỏi cùng cơ sở dữ liệu (mục 4.4.6). Khi ghép với phản hồi thực thi, prompt few-shot chỉ dùng cho lần sinh đầu tiên; các vòng sửa tiếp theo giữ nguyên như L4.

## 3.6. Tinh chỉnh có giám sát bằng QLoRA (SFT)

Phản hồi thực thi lúc suy luận chỉ can thiệp khi câu SQL lỗi hoặc trả về rỗng, trong khi phần lớn câu còn sai sau L4 là các câu chạy ra dữ liệu nhưng sai ngữ nghĩa (mục 4.6.3). Để cải thiện trực tiếp năng lực liên kết lược đồ tiếng Việt – tiếng Anh và suy luận SQL của mô hình nền, đề tài thực hiện tinh chỉnh có giám sát (SFT) bằng QLoRA (Dettmers et al., 2023; Hu et al., 2022) trên mô hình chính `Qwen2.5-Coder-7B-Instruct`.

Hai hướng cải thiện được thiết kế độc lập: SFT huấn luyện trực tiếp từ `(lược đồ, mô tả cột, kiến thức ngoài, câu hỏi tiếng Việt) → SQL chuẩn`, không dùng quỹ đạo sửa lỗi và không dùng dữ liệu tự sinh. Cách tách bạch này cho phép đánh giá rành mạch từng đóng góp: SFT một mình cải thiện bao nhiêu, và khi áp dụng thêm vòng lặp L0–L4 lên mô hình SFT thì hiệu quả có cộng dồn hay không.

### 3.6.1. Đóng gói và sàng lọc dữ liệu SFT tiếng Việt

Dữ liệu huấn luyện xuất phát từ tập `fit` chính thức của ViBIRD (8.270 câu thuộc 62 cơ sở dữ liệu, đã loại 607 câu SQL chuẩn lỗi/quá hạn/rỗng sai lý do ở mục 4.1.3). Trước khi huấn luyện, mô-đun `vitext2sql.preparation` thực hiện thêm một lớp sàng lọc chất lượng dữ liệu nguồn và kiểm tra nhất quán tiếng Việt:

- Đối chiếu 545 câu thiếu kiến thức ngoài với `train.json` gốc của BIRD xác nhận 533 câu trống và 12 câu chỉ là dấu giữ chỗ (như `FALSE;`), không phải lỗi thất lạc khi dịch.
- Loại thêm **108 câu** trong tập `fit` (`fit_exclusions.jsonl`) gồm: 66 câu có nghi vấn giữa câu hỏi và SQL chuẩn, 18 câu chứa chuỗi lọc không có căn cứ trong câu hỏi hoặc evidence, 12 câu có evidence gốc không hợp lệ, 4 câu trùng hoàn toàn đầu vào và SQL, 4 câu trùng đầu vào tiếng Việt nhưng khác SQL, 2 câu trùng đầu vào tiếng Anh nhưng khác SQL và 2 câu không xác nhận lại được kết quả thực thi.
- Giữ riêng 106 câu qua kiểm tra chất lượng nhưng nằm ngoài ranh giới `fit` chính thức (`clean_outside_fit.jsonl`) để không làm thay đổi quy ước chia tập ban đầu.
- Kết quả chốt gói `data/processed/vibird_sft_vi/` gồm **8.162 mẫu huấn luyện** (62 cơ sở dữ liệu) và **551 mẫu `tune`** (7 cơ sở dữ liệu, giữ đủ toàn bộ ID `tune` không lọc). Tập dev (1.534 câu, 11 cơ sở dữ liệu) hoàn toàn không tham gia vào quy trình này.

Mỗi mẫu được định dạng thành hội thoại ba lượt `system`, `user`, `assistant`:

- **Ngữ cảnh `user`:** Lược đồ DDL SQLite nguyên bản + **toàn bộ mô tả cột có sẵn** của cơ sở dữ liệu lấy từ file CSV gốc của BIRD (`metadata.jsonl`, tối đa 420 dòng mô tả, không dùng SQL chuẩn để chọn cột) + `External knowledge:` (7.629 câu dùng bản Việt có sẵn, 4 câu dịch có đối chiếu từ evidence gốc và 529 câu ghi `Không có thông tin.` trong train; tương ứng 518 / 1 / 32 trong `tune`) + câu hỏi tiếng Việt.
- **Mục tiêu `assistant`:** Câu SQL chuẩn đặt trong khối mã ` ```sql ... ``` `.

Kiểm toán độ dài bằng đúng tokenizer `Qwen/Qwen2.5-Coder-7B-Instruct` (revision `c03e6d35…`, Transformers 4.57.6) cho thấy tập train có trung vị 1.344 token, phân vị 95 là 13.267 token, dài nhất 13.435 token (`bird-train-07078`, 13.440 token sau padding bội 8), với 901 mẫu vượt 4.096 token, 456 mẫu vượt 8.192 token và **0 mẫu vượt 16.384 token** (tổng 18.803.210 token cho một epoch; tập `tune` dài nhất 3.388 token). Vì vậy giới hạn ngữ cảnh được đặt là **16.384 token**, không cắt cụt lược đồ hay mô tả cột và không ghép nối mẫu (packing) để bảo toàn ranh giới từng cơ sở dữ liệu.

### 3.6.2. Cấu hình huấn luyện QLoRA và che nhãn mất mát

Bộ huấn luyện (`vitext2sql.training`) được cài đặt trực tiếp trên PyTorch 2.9.1 và PEFT 0.17.1 (không dùng lớp bọc TRL) nhằm kiểm soát chính xác việc chuẩn hóa hàm mất mát trên toàn cửa sổ tích lũy và tiết kiệm VRAM với ngữ cảnh dài 13k token bằng kỹ thuật chỉ tính logits tại các vị trí có nhãn mục tiêu. Bảng 3.5 tóm tắt toàn bộ cấu hình huấn luyện (khai báo tại `configs/sft_qwen25_coder_7b_vi.yaml`).

**Bảng 3.5.** Cấu hình huấn luyện QLoRA cho `Qwen2.5-Coder-7B-Instruct` trên gói SFT ViBIRD tiếng Việt.

| Thành phần | Cấu hình cố định |
|---|---|
| Mô hình gốc | `Qwen/Qwen2.5-Coder-7B-Instruct` (revision `c03e6d358207e414f1eca0bb1891e29f1db0e242`) |
| Dữ liệu | 8.162 mẫu train (62 DB); 551 mẫu `tune` (7 DB) để theo dõi loss và chọn checkpoint |
| Lượng tử hóa | NF4 4-bit, lượng tử hóa kép (double quantization), kiểu tính toán `bfloat16` |
| Adapter LoRA | $r = 16$, $\alpha = 32$, dropout $0{,}05$, đủ 7 lớp chiếu (`q/k/v/o_proj`, `gate/up/down_proj`), bias `none` → **40.370.176 tham số** (0,53% tổng tham số) |
| Bộ tối ưu & lịch LR | `adamw_torch` ($\beta_1=0{,}9, \beta_2=0{,}999, \varepsilon=10^{-8}$), LR đỉnh $10^{-4}$, cosine nửa chu kỳ về 0, warmup 3% (31 update), weight decay 0,01, clip chuẩn gradient L2 tại 1,0 |
| Kích thước lô & số bước | Microbatch 1 × tích lũy gradient 16 (lô hiệu dụng 16, không bỏ mẫu dư cuối epoch); 2 epoch = **1.022 optimizer update** (511 update/epoch) |
| Ngữ cảnh & tối ưu bộ nhớ | `max_length = 16.384`, dynamic right-padding bội 8, không packing, `gradient_checkpointing` non-reentrant, PyTorch SDPA |
| Hàm mất mát & che nhãn | NLL chỉ tính trên phần SQL, code fence và EOS `<|im_end|>` (mask `-100` toàn bộ prompt, tiêu đề assistant, padding và newline sau EOS); chuẩn hóa theo tổng token có nhãn trên toàn cửa sổ tích lũy (466.795 token/epoch) |
| Hạt giống & phục hồi | `seed = 42`, `data_seed = 42`; lưu checkpoint đầy đủ (adapter, optimizer, scheduler, RNG, con trỏ dữ liệu) mỗi 50 update và ghim cuối mỗi epoch trên GPU NVIDIA A100 80 GB (Modal) |

Trước khi chạy huấn luyện chính thức, hệ thống qua ba cổng kiểm định bắt buộc: kiểm toán tiền tố/EOS/mask trên CPU cho đủ 8.162 + 551 mẫu (0 lỗi), chạy thử nghiệm (smoke) 160 mẫu (20 update, chứa mẫu dài nhất 13.440 token) trên A100 80 GB kèm kiểm tra phục hồi checkpoint giữa các tiến trình độc lập, rồi mới khởi chạy huấn luyện chính thức từ adapter khởi tạo mới.

### 3.6.3. Chọn checkpoint và tách biệt điều kiện đánh giá (Điều kiện A và Điều kiện B)

Checkpoint được chọn hoàn toàn dựa trên **EX trên tập `tune` (551 câu)** sau mỗi epoch (step 511 và step 1022), không chọn theo eval loss thuần vì teacher-forcing loss không phản ánh trọn vẹn lỗi thực thi khi tự sinh, và tuyệt đối không dùng tập dev để chọn.

Để bảo đảm tính trung thực thực nghiệm khi trình bày ở Chương 4, báo cáo phân tách rạch ròi hai điều kiện đo trên ViBIRD dev (1.534 câu):

- **Điều kiện A (nhóm mô hình gốc):** `Qwen2.5-Coder-7B-Instruct` và `Gemma 4 E4B-it` chạy trên vLLM 0.34.0 `bf16` (1 × NVIDIA L4 24 GB), prompt không kèm mô tả cột, giới hạn chạy SQL 30 giây. Các so sánh giữa zero-shot, few-shot, thang L0–L4, ablation gợi ý và đối chứng Anh–Việt đều nằm trong Điều kiện A.
- **Điều kiện B (nhóm SFT và đối chứng trước/sau SFT):** `Qwen2.5-Coder-7B-Instruct` gốc (tắt adapter) và bản SFT checkpoint 1022 (bật adapter SHA-256 `66ca5fea…aab4`) chạy trên Transformers 4.57.6 + PEFT 0.17.1 NF4/fp16 (GPU NVIDIA T4 trên Kaggle), prompt có toàn bộ mô tả cột (`metadata.jsonl`), giải mã tham lam (`repetition_penalty = 1.0`, tối đa 1.024 token mới), không giới hạn thời gian chạy SQL (`--timeout none`). Mọi phép đánh giá tác dụng riêng của SFT (Base L0 so với SFT L0) và tác dụng cộng dồn của phản hồi thực thi trên mô hình SFT (SFT L0 so với SFT L1–L4) đều được đo trong cùng Điều kiện B (1.534/1.534 prompt và lần sinh đầu trùng khớp hoàn toàn). Không so chéo trực tiếp con số EX giữa Điều kiện A và Điều kiện B vì hai điều kiện khác đồng thời mô tả cột, lượng tử hóa và chính sách timeout.
