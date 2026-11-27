# Chương 5. Ứng dụng minh họa ViSQL

Để kiểm chứng khả năng tích hợp cơ chế phản hồi thực thi vào một quy trình tra cứu dữ liệu thực tế cho người dùng cuối, chúng tôi xây dựng ứng dụng web cục bộ **ViSQL** trong thư mục `demo/` của kho mã nguồn. Ứng dụng cho phép người dùng nhập câu hỏi tiếng Việt tự do trên cơ sở dữ liệu SQLite, quan sát song song truy vấn khởi tạo (không phản hồi) với truy vấn sau khi sửa bằng phản hồi thực thi, và theo dõi toàn bộ nhật ký từng vòng thực thi theo thời gian thực.

## 5.1. Kiến trúc hệ thống và cơ chế an toàn

ViSQL được thiết kế theo kiến trúc gọn nhẹ hai tầng chạy cục bộ, ưu tiên tái sử dụng trực tiếp toàn bộ thành phần lõi của hệ thống thực nghiệm thay vì viết lại logic tách rời:

- **Tầng máy chủ ứng dụng (`demo/__main__.py`, `demo/service.py`):** sử dụng máy chủ HTTP đa luồng tích hợp sẵn của Python (`ThreadingHTTPServer`) lắng nghe trên địa chỉ loopback `127.0.0.1:8765`. Các yêu cầu gửi tới mô hình được tuần tự hóa qua một khóa đồng bộ (`threading.Lock`) để phù hợp với suy luận cục bộ trên một máy cá nhân. Backend gọi trực tiếp `vitext2sql.prompts.SYSTEM`, `vitext2sql.feedback.FeedbackConfig`, hai hàm phương pháp `vitext2sql.methods.zero_shot` và `vitext2sql.methods.exec_feedback`, cùng bộ thực thi `vitext2sql.executor.execute`. Nhờ vậy, thông điệp phản hồi, gợi ý giá trị và gợi ý schema trong ứng dụng trùng khớp hoàn toàn với cấu hình L4 đã đánh giá ở Chương 4.
- **Tầng giao diện người dùng (`demo/static/index.html`, `app.js`, `style.css`):** xây dựng bằng HTML, CSS và JavaScript thuần không phụ thuộc thư viện bên thứ ba, giao tiếp với backend qua API JSON. Mọi giá trị ô kết quả đều được định dạng an toàn trước khi hiển thị (giới hạn chuỗi dài tối đa 800 ký tự, hiển thị kích thước cho dữ liệu nhị phân `BLOB`, định dạng số theo chuẩn tiếng Việt `vi-VN`).
- **Tầng phục vụ mô hình ngôn ngữ lớn:** ứng dụng hỗ trợ hai chế độ kết nối linh hoạt thông qua giao thức tương thích OpenAI API:
  1. *Chế độ cục bộ mặc định trên Apple Silicon:* tự khởi chạy tiến trình `mlx_lm.server` trên loopback và nạp bản trọng số `Qwen/Qwen2.5-Coder-3B-Instruct` (revision cố định `488639f1ff808d1d3d0ba301aef8c11461451ec5`, định dạng BF16) từ bộ nhớ đệm nội bộ. Khi dừng ứng dụng bằng `Ctrl+C`, máy chủ tự đóng tiến trình MLX đi kèm.
  2. *Chế độ kết nối endpoint bên ngoài:* khi đặt biến môi trường `VISQL_MODEL_URL` (cùng tùy chọn `VISQL_MODEL`, `VISQL_MODEL_API_KEY` và `VISQL_MODEL_LABEL`), backend chuyển hướng trực tiếp tới máy chủ vLLM hoặc endpoint bất kỳ đang phục vụ mô hình 7B–8B hay mô hình đã tinh chỉnh SFT.

Về an toàn thực thi, mọi câu SQL do mô hình sinh ra trong `QuerySession.run_sql` phải đi qua hai lớp bảo vệ trước khi trả kết quả lên giao diện: lớp thứ nhất kiểm tra biểu thức chính quy bắt buộc truy vấn phải mở đầu bằng `SELECT` hoặc `WITH` (nếu vi phạm sẽ trả lỗi từ chối thực thi ngay mà không gửi xuống SQLite); lớp thứ hai thực thi qua `vitext2sql.executor.execute` với cờ `select_only=True`, mở kết nối SQLite ở chế độ chỉ đọc (`mode=ro`), khóa thời gian tối đa 5 giây và cắt số dòng trả về tối đa 100 dòng.

**Bảng 5.1.** Các tham số vận hành mặc định của ứng dụng minh họa ViSQL.

| Thành phần | Giá trị mặc định | Ghi chú cài đặt |
|---|---|---|
| Địa chỉ máy chủ | `127.0.0.1:8765` | Chạy cục bộ trên loopback (`ThreadingHTTPServer`) |
| Mô hình cục bộ mặc định | `Qwen/Qwen2.5-Coder-3B-Instruct` (BF16) | Revision `488639f1…`, tự khởi chạy qua `mlx_lm.server` |
| Endpoint tùy chọn | `VISQL_MODEL_URL` + `VISQL_MODEL` | Giao thức tương thích OpenAI (`/v1`), timeout gọi API 90 s |
| Giải mã sinh SQL | `temperature = 0`, `max_tokens = 512` | Giải mã tham lam, không chèn dòng mẫu (`sample_rows = 0`) |
| Phản hồi thực thi | `FeedbackConfig()` (L4, tối đa 2 vòng sửa) | Kích hoạt trên lỗi, quá giờ, rỗng, toàn `NULL`; bật đủ hai gợi ý |
| Giới hạn thực thi SQL | `select_only=True`, timeout 5,0 s, tối đa 100 dòng | Giới hạn độ dài câu hỏi đầu vào 1.500 ký tự |

## 5.2. Giao diện và luồng sử dụng minh họa

Giao diện của ViSQL (`ViSQL — Tra cứu dữ liệu`) được tổ chức theo bố cục hai cột nhằm giúp người dùng vừa quan sát trực tiếp cấu trúc dữ liệu, vừa đối chiếu quá trình tự sửa của mô hình:

- **Thanh bên (cột phải):** cung cấp bộ chọn **Cơ sở dữ liệu**, khu vực mở rộng **Metadata schema** (liệt kê từng bảng cùng tên cột, kiểu dữ liệu, ràng buộc `NOT NULL`, khóa chính và khóa ngoại đọc động từ `PRAGMA table_info` và `PRAGMA foreign_key_list`) và danh sách **Câu hỏi mẫu** cho phép bấm điền nhanh. Ứng dụng cấu hình sẵn hai cơ sở dữ liệu lấy từ tập ViBIRD train:
  1. **Đoàn tàu (`trains`):** lưu thông tin các đoàn tàu, hướng chạy và các toa tàu, kèm ba câu hỏi mẫu: *"Có bao nhiêu đoàn tàu?"*, *"Có bao nhiêu đoàn tàu chạy theo hướng đông?"*, và *"Có bao nhiêu toa trên đoàn tàu số 1?"*.
  2. **Cửa hàng bán lẻ (`retail_world`):** lưu sản phẩm, nhà cung cấp, khách hàng và đơn hàng, kèm hai câu hỏi mẫu: *"Có bao nhiêu sản phẩm?"* và *"Liệt kê tên các sản phẩm có nhà cung cấp ở Nhật Bản."*.
- **Vùng làm việc chính (cột trái):** gồm ô nhập câu hỏi tiếng Việt, công tắc bật/tắt **Tự sửa SQL** (`repair`), nút **Chạy truy vấn**, và vùng kết quả chia thành ba tab:
  1. **Kết quả:** hiển thị câu SQL cuối cùng được chọn nộp, nhãn trạng thái thực thi (`Đã thực thi`, `0 dòng`, `Kết quả chỉ có NULL`, `SQL gặp lỗi`, hoặc `Hết thời gian`), thời gian chạy và bảng dữ liệu trả về từ SQLite.
  2. **So sánh SQL:** đặt câu SQL ở lần sinh đầu tiên (tương ứng nhánh đối chứng zero-shot L0) cạnh câu SQL cuối cùng sau các vòng phản hồi thực thi, kèm bảng kết quả của từng nhánh để người dùng thấy ngay sự khác biệt do vòng sửa mang lại.
  3. **Nhật ký thực thi:** ghi lại trọn vẹn tiến trình từng lần thử (`attempts`) và từng lời gọi mô hình (`calls`), bao gồm câu SQL sinh ra, thông báo phản hồi SQLite, nội dung gợi ý giá trị hoặc gợi ý schema đã gửi ngược cho mô hình, cũng như lý do dừng vòng lặp (`Hoàn tất thực thi`, `Mô hình trả lại cùng SQL`, `Mô hình quay lại SQL đã thử`, hoặc `Đã dùng số vòng sửa cho phép`).

Một kịch bản minh họa điển hình cho tác dụng của phản hồi thực thi trên tiếng Việt là chọn cơ sở dữ liệu **Đoàn tàu (`trains`)**, bật **Tự sửa SQL**, và chạy câu hỏi mẫu *"Có bao nhiêu đoàn tàu chạy theo hướng đông?"*. Trong cơ sở dữ liệu gốc tiếng Anh, cột `direction` lưu các chuỗi `'east'` và `'west'`. Nếu ở lần sinh đầu mô hình viết điều kiện lọc bằng tiếng Việt (chẳng hạn `direction = 'đông'`) hoặc sai định dạng chữ hoa/thường, câu truy vấn vẫn hợp lệ về mặt cú pháp nhưng không khớp bản ghi nào (hoặc trả về kết quả rỗng khi lọc danh sách). Với các câu lọc trả về 0 dòng, bộ gợi ý giá trị tự động dò cột `direction` trên SQLite, gửi lại các giá trị lưu trữ thực tế (`'east'`, `'west'`) cho mô hình ở vòng tiếp theo để sửa truy vấn, và toàn bộ bước đối chiếu này hiển thị rõ trên hai tab **So sánh SQL** và **Nhật ký thực thi**.

Một điểm thiết kế quan trọng của giao diện là phân tách rạch ròi giữa *khả năng thực thi* và *độ đúng ngữ nghĩa*. Như đã lưu ý trong tài liệu vận hành `demo/README.md`, thẻ trạng thái **Đã thực thi** (`ok`) chỉ xác nhận câu SQL không gặp lỗi cú pháp và trả về dữ liệu hợp lệ trên SQLite. Do hệ thống không có SQL chuẩn tại thời điểm sử dụng thực tế, người dùng vẫn cần đối chiếu bảng kết quả và truy vấn hiển thị để xác nhận câu trả lời đúng với ý định hỏi.

## 5.3. Giới hạn của ứng dụng minh họa

Với vai trò là bản nguyên mẫu kiểm chứng luồng phản hồi thực thi, ViSQL còn bốn giới hạn kỹ thuật cần lưu ý:

1. **Chênh lệch năng lực mô hình cục bộ:** chế độ chạy mặc định trên máy cá nhân dùng `Qwen2.5-Coder-3B-Instruct` (3B tham số) để đảm bảo khởi động nhanh và vừa bộ nhớ laptop, nhỏ hơn đáng kể so với hai mô hình 7B–8B (`Qwen2.5-Coder-7B-Instruct`, `Gemma 4 E4B-it`) và bản SFT đã đánh giá trong Chương 4. Để đạt chất lượng tương đương thực nghiệm, cần trỏ `VISQL_MODEL_URL` sang máy chủ phục vụ mô hình 7B hoặc mô hình đã tinh chỉnh QLoRA.
2. **Phạm vi hệ quản trị cơ sở dữ liệu và dữ liệu mẫu:** ứng dụng hiện chỉ làm việc với tệp SQLite cục bộ và gắn cố định danh sách hai cơ sở dữ liệu minh họa trong mã nguồn (`trains`, `retail_world`), chưa có giao diện tải lên cơ sở dữ liệu tùy ý hoặc kết nối tới các hệ quản trị máy chủ như PostgreSQL hay MySQL.
3. **Tương tác một lượt và không có tri thức ngoài tự động:** mỗi câu hỏi được xử lý độc lập không lưu lịch sử hội thoại nhiều lượt để người dùng hỏi nối tiếp hoặc đính chính; trường kiến thức ngoài (`evidence`) mặc định để trống trong phiên hỏi đáp tự do.
4. **Giới hạn vốn có của phản hồi không có đáp án:** tương tự phát hiện ở Chương 4, với các câu hỏi dạng đếm trả về `0` (như `SELECT COUNT(*) ...` cho một dòng hợp lệ mang giá trị `0`) hoặc các câu SQL chạy ra dữ liệu hợp lệ nhưng sai phép ghép bảng hay sai cột tính toán, vòng lặp hiện tại không kích hoạt sửa tự động và cần người dùng kiểm tra lại qua tab **Kết quả** và **So sánh SQL**.
