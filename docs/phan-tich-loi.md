# Phân tích lỗi thủ công (20/11/2026)

Phản hồi thực thi chỉ chạm tới câu SQL báo lỗi hoặc trả về rỗng. Nhóm còn lại, câu chạy ra dữ liệu nhưng sai, chiếm phần lớn số câu sai sau phản hồi và chưa được phân tích. Mục này đọc tay 100 câu thuộc nhóm đó.

## Mẫu

- **Nhóm được lấy mẫu:** câu nộp cuối (phản hồi v2) chạy được, trạng thái `ok` (có dữ liệu, không rỗng), nhưng EX sai.
- **Tập:** ViSpider test và ViBIRD dev. Bỏ ViSpider dev vì đã biết có nhiều SQL chuẩn lỗi (mục 4.6.1 của báo cáo); ViSpider test lớn hơn và sạch hơn.
- **Cỡ mẫu:** 25 câu cho mỗi tổ hợp mô hình × tập, tổng 100. Rút ngẫu nhiên với hạt giống cố định từ 423–599 câu mỗi tổ hợp.
- **Code:** `scripts/error_sample.py` (rút mẫu, chạy lại SQL chuẩn và SQL dự đoán để xem 5 dòng đầu), `scripts/report_error_analysis.py` (tổng hợp). Nhãn: `outputs/error_analysis/labels.jsonl`.

Nhãn lần đầu do Claude gán, cần tác giả rà lại từng câu trước khi đưa vào báo cáo. Việc rà làm trên tab **Rà nhãn → Lỗi của mô hình** của web demo (`uv run --frozen python -m demo --review-only`, xem [demo/README.md](../demo/README.md)). 30 câu được gán mù để đo độ đồng thuận giữa tác giả và Claude. Người gán nhãn đọc câu hỏi tiếng Việt và tiếng Anh, kiến thức ngoài, SQL chuẩn, SQL dự đoán và vài dòng kết quả của cả hai. Mỗi câu nhận đúng một nhãn chính (nguyên nhân chính khiến kết quả khác) và ba cờ.

## Nhãn

| Nhãn | Ý nghĩa |
|---|---|
| `schema` | chọn sai cột hoặc bảng (cột đúng tồn tại nhưng mô hình dùng cột khác) |
| `filter` | thiếu, thừa hoặc sai điều kiện lọc, kể cả giá trị viết khác dạng lưu |
| `join` | nối sai bảng, sai khóa nối hoặc thiếu điều kiện nối |
| `aggregation` | sai hàm gộp, thiếu `GROUP BY`, thiếu `DISTINCT` |
| `structure` | sai cấu trúc logic: "cả A và B" (giao), phủ định, lượng từ, tự nối |
| `order_limit` | sai sắp xếp hoặc cực trị |
| `output` | cột trả về thừa, thiếu, khác thứ tự hoặc khác định dạng |
| `evidence` | không theo hoặc hiểu sai kiến thức ngoài (ViBIRD) |
| `question` | câu hỏi tiếng Việt dịch sai, mất ý hoặc không phải câu hỏi |
| `gold` | SQL chuẩn sai, quá khắt khe hoặc câu hỏi mơ hồ; câu dự đoán là một cách hiểu hợp lý |

Cờ:

- **acceptable:** người đọc sẽ chấp nhận câu trả lời của mô hình (SQL chuẩn sai hoặc quá khắt khe, hay chỉ khác thứ tự cột/định dạng).
- **vietnamese:** lỗi dính tới tiếng Việt: bản dịch làm mất một ràng buộc, một từ mơ hồ (`họ`, `mã`), hoặc mô hình trả lời bằng giá trị tiếng Việt (`'Có'`/`'Không'`).
- **count_zero:** câu dự đoán là một phép đếm trả về 0. Kết quả có một dòng nên phản hồi không được kích hoạt, dù nguyên nhân thường là giá trị viết sai dạng.

## Kết quả

| Nhãn | Tổng | ViSpider test | ViBIRD dev | Qwen2.5-Coder | Gemma 4 |
|---|---:|---:|---:|---:|---:|
| `output` | 21 | 13 | 8 | 10 | 11 |
| `gold` | 19 | 11 | 8 | 7 | 12 |
| `schema` | 15 | 7 | 8 | 8 | 7 |
| `aggregation` | 11 | 3 | 8 | 5 | 6 |
| `structure` | 11 | 10 | 1 | 7 | 4 |
| `filter` | 9 | 2 | 7 | 3 | 6 |
| `evidence` | 5 | 0 | 5 | 4 | 1 |
| `question` | 4 | 1 | 3 | 2 | 2 |
| `join` | 3 | 2 | 1 | 2 | 1 |
| `order_limit` | 2 | 1 | 1 | 2 | 0 |
| **acceptable** | 38 | 23 | 15 | 16 | 22 |
| **vietnamese** | 12 | 6 | 6 | 5 | 7 |
| **count_zero** | 7 | 2 | 5 | 2 | 5 |

Nhận xét:

1. **38/100 câu "sai" là câu trả lời chấp nhận được.** 19 câu do SQL chuẩn sai hoặc quá khắt khe: ví dụ so với chuỗi `'null'` thay vì `IS NULL`, nối sai khóa, chọn nhầm cột, hoặc mâu thuẫn với chính kiến thức ngoài của câu hỏi. 18 câu chỉ khác thứ tự cột hay định dạng (phần trăm thay cho tỉ lệ, ngày đầy đủ thay cho năm). EX so tập dòng và giữ thứ tự cột, nên những câu này bị tính sai. Ngoại suy thô, khoảng một phần ba nhóm "có dữ liệu nhưng sai" không phải lỗi thật của mô hình.
2. **Lỗi thật phổ biến nhất là chọn sai cột/bảng (15) và sai gộp nhóm (11)**, tiếp theo là cấu trúc logic (11) và điều kiện lọc (9). Trên ViSpider, lỗi cấu trúc gần như luôn là "cả A và B" viết thành `IN (A, B)` thay vì phép giao. Trên ViBIRD, lỗi nằm nhiều ở gộp nhóm (thiếu `DISTINCT` khi bảng có nhiều dòng cho một thực thể), điều kiện lọc, và kiến thức ngoài.
3. **12 câu dính tới tiếng Việt**, trong đó 4 câu là lỗi dịch hẳn:
   - mất ràng buộc: "at most" bị bỏ, "rented the most times" thành "thuê nhiều nhất";
   - đổi nghĩa: "what currency" thành "Ví dụ nào được sử dụng?", "highest monthly consumption" thành "tỷ lệ tiêu thụ";
   - một câu hỏi ViBIRD là một đoạn SQL, không phải câu hỏi.
   Các câu còn lại là từ mơ hồ ("họ" vừa là họ vừa là "they", "mã khách hàng" thành `customer_number`) hoặc mô hình trả lời bằng `'Có'`/`'Không'`.
4. **7 câu là phép đếm trả về 0 vì giá trị viết sai dạng** (`'Canada'` so với `'CANADA'`, `'Czech Republic'` so với `'CZE'`, `is_buyer = 'Y'` so với `1`). Đây đúng là loại lỗi mà gợi ý giá trị sửa được, nhưng phản hồi không được kích hoạt vì `COUNT` luôn trả về một dòng. Mở rộng điều kiện kích hoạt cho trường hợp này là hướng cải tiến rõ ràng. Muốn làm thì phải thiết kế và đánh giá trên `tune`, không dựa vào mẫu dev/test này.

## Giới hạn

- Một người gán nhãn, mỗi câu một nhãn chính; nhiều câu có hơn một lỗi (ghi trong trường `note`).
- Mẫu chỉ gồm nhóm có dữ liệu; câu báo lỗi hoặc rỗng còn sót sau phản hồi không nằm trong mẫu.
- Ranh giới giữa `gold` và lỗi của mô hình đôi khi là phán đoán, nhất là với câu hỏi mơ hồ. Trường `note` ghi lý do cho từng câu để có thể kiểm tra lại.
