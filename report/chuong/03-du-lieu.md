# CHƯƠNG 3: DỮ LIỆU VÀ TIỀN XỬ LÝ DỮ LIỆU

## 3.1. BỘ DỮ LIỆU ViBIRD

ViBIRD dịch câu hỏi và kiến thức ngoài của BIRD (Li et al., 2023) sang tiếng Việt. Các cơ sở dữ liệu SQLite, tên bảng, tên cột, giá trị lưu và mô tả cột dùng bản gốc. Mô hình vì thế phải nối cách diễn đạt tiếng Việt với cách biểu diễn có sẵn trong cơ sở dữ liệu.

Phần train của ViBIRD có 9.428 câu trên 69 cơ sở dữ liệu. Phần dev có 1.534 câu trên 11 cơ sở dữ liệu. Do tập test của BIRD không được công bố, nhóm dùng toàn bộ dev làm tập kiểm tra và tách train thành tập huấn luyện và tập kiểm định (Bảng D.1). Khi lấy truy vấn chuẩn làm dự đoán trên tập kiểm tra và chạy không giới hạn thời gian, bộ đánh giá ghi nhận EX bằng 100%.

## 3.2. LÀM SẠCH DỮ LIỆU

Nhóm chạy lại toàn bộ SQL chuẩn của phần train (9.428 câu) trên cơ sở dữ liệu tương ứng và loại 607 câu (6,4%) có đáp án không dùng được để chấm. Các lý do được chia thành bốn nhóm (Hình 3.2A).

- **SQLite báo lỗi (350 câu).** Truy vấn tham chiếu bảng hoặc cột không tồn tại. Gần như toàn bộ nằm ở `retail_world` (330 câu), nơi SQL chuẩn gọi các bảng như `Order Details` hay `EmployeeTerritories` mà bản SQLite không có.
- **Quá hạn hoặc chạy thiếu ổn định (129 câu).** 125 truy vấn vượt giới hạn 30 giây. 4 truy vấn khác chạy xong ở lần đầu nhưng quá hạn khi chạy lại.
- **Giá trị lọc không khớp (103 câu).** SQL chuẩn lọc theo một giá trị mà cơ sở dữ liệu lưu ở dạng khác, nên trả về rỗng. Chẳng hạn, truy vấn lọc 'Little Mermaid' trong khi cột lưu 'The Little Mermaid', hoặc lọc 'tofu' trong khi dữ liệu ghi 'Tofu'. Lỗi này được phát hiện khi khảo sát phản hồi trên tập kiểm định (Phụ lục A.5).
- **Đọc bảng rỗng (25 câu).** Truy vấn đúng cú pháp nhưng bảng nguồn không có dòng nào, nên mọi dự đoán trả về rỗng đều được tính là đúng.

Sau bước này, phần train còn 8.821 câu. Khi chuẩn bị dữ liệu SFT, nhóm loại thêm 108 câu khỏi tập huấn luyện (Hình 3.2B, mục 3.4). Hình 3.1 theo dõi số câu qua từng bước và Bảng D.2 ghi chi tiết lý do loại.

![Hình 3.1. Các bước sàng lọc và phân chia dữ liệu từ phần train của ViBIRD](../hinh/hinh-3-3-sang-loc-du-lieu.png)

*Hình 3.1. Các bước sàng lọc và phân chia dữ liệu từ phần train của ViBIRD*

![Hình 3.2. Số câu bị loại theo lý do ở bước làm sạch phần train (A) và bước chuẩn bị dữ liệu SFT (B)](../hinh/ch3-lam-sach-vibird.png)

*Hình 3.2. Số câu bị loại theo lý do ở bước làm sạch phần train (A) và bước chuẩn bị dữ liệu SFT (B)*

## 3.3. PHÂN CHIA VÀ ĐẶC ĐIỂM CÁC TẬP DỮ LIỆU

Nhóm chia theo cơ sở dữ liệu để tập kiểm định có lược đồ chưa xuất hiện trong huấn luyện. Tập kiểm định dự kiến khoảng 500 câu, đủ để so sánh cấu hình trong giới hạn tài nguyên và còn phần lớn dữ liệu cho SFT. Các cơ sở dữ liệu đủ điều kiện đưa vào tập kiểm định có tối đa 120 câu.

Trong 200 cách chia ngẫu nhiên, nhóm chọn cách có phân bố loại SQL trên tập kiểm định gần nhất với toàn bộ phần train ban đầu, trước khi làm sạch. Gọi $P(c)$ và $Q(c)$ là tỷ lệ truy vấn loại $c$ ở hai tập. Nhóm đo độ chênh giữa hai phân bố bằng khoảng cách biến phân toàn phần.

$$
d_{\mathrm{TV}}(P,Q)=\frac{1}{2}\sum_c |P(c)-Q(c)|.
$$

Hình 3.3 xếp 200 cách chia theo khoảng cách này. Trung vị là 6,92% và cách chia xấu nhất lệch tới 16,88%, tức một lần rút ngẫu nhiên khoảng 7 cơ sở dữ liệu có thể làm tập kiểm định lệch hẳn về một vài loại truy vấn. Cách chia seed 123 có khoảng cách nhỏ nhất, 2,19%, nên được chọn. Tập kiểm định gồm 7 cơ sở dữ liệu: `disney`, `law_episode`, `menu`, `food_inspection`, `college_completion`, `human_resources` và `craftbeer`.

![Hình 3.3. Khoảng cách biến phân toàn phần giữa tập kiểm định và toàn bộ phần train của 200 cách chia theo cơ sở dữ liệu](../hinh/ch3-so-sanh-cach-chia.png)

*Hình 3.3. Khoảng cách biến phân toàn phần giữa tập kiểm định và toàn bộ phần train của 200 cách chia theo cơ sở dữ liệu*

Nhóm chọn cách chia trên phần train gốc, rồi mới loại các câu lỗi ở mục 3.2 khỏi từng tập. Tập kiểm định mất 10 câu (9 câu lệch giá trị lọc, 1 câu quá hạn) và còn 551 câu. Hình 3.4 kiểm tra lại phân bố sau khi làm sạch. JOIN chiếm hơn một nửa ở cả hai tập, và không loại truy vấn nào chênh quá 1 điểm phần trăm. Tập kiểm định không có câu SET_OP và SIMPLE, nhưng hai loại này cũng chỉ chiếm dưới 0,4% tập huấn luyện.

![Hình 3.4. Phân bố loại truy vấn SQL của tập huấn luyện và tập kiểm định sau khi làm sạch](../hinh/ch3-phan-bo-loai-sql.png)

*Hình 3.4. Phân bố loại truy vấn SQL của tập huấn luyện và tập kiểm định sau khi làm sạch*

**Bảng 3.1.** Quy mô và vai trò của các tập dữ liệu

| Tập | Số câu hỏi | Số cơ sở dữ liệu | Vai trò |
|:---|---:|---:|:---|
| Huấn luyện | 8.270 | 62 | Chuẩn bị dữ liệu SFT và chọn ví dụ few-shot |
| Kiểm định | 551 | 7 | Lựa chọn mô hình, cấu hình phản hồi, cách chọn ví dụ few-shot, checkpoint và hệ số LoRA |
| Kiểm tra | 1.534 | 11 | Đánh giá và phân tích lỗi trên toàn bộ phần dev |

Phân bố loại truy vấn tương đối gần nhau giữa ba tập. Nguồn dịch khác nhau rõ hơn. Mô hình mở dịch toàn bộ câu hỏi của tập kiểm tra, còn 23% câu hỏi của tập kiểm định do người dịch (Hình 3.5).

![Hình 3.5. Nguồn dịch, kiến thức ngoài và loại truy vấn SQL của ba tập dữ liệu](../hinh/hinh-3-2-dac-diem-du-lieu.png)

*Hình 3.5. Nguồn dịch, kiến thức ngoài và loại truy vấn SQL của ba tập dữ liệu*

Trong tập huấn luyện, 582 câu thiếu kiến thức ngoài ngay từ bản tiếng Anh. Có mô tả cho 3.052 trong số 3.272 cột ở các cơ sở dữ liệu huấn luyện và 652 trong số 798 cột ở tập kiểm tra. Trên tập kiểm tra, 300 câu (19,6%) liên quan đến ít nhất một cột có tên khó hiểu mà kiến thức ngoài không giải thích. Chẳng hạn, tên A2 tự nó không cho biết cột lưu tên quận.

Tập kiểm tra là tập duy nhất có nhãn độ khó, gồm 925 câu dễ, 464 câu trung bình và 145 câu khó. Kiểm tra bản dịch phát hiện 20 câu có dấu hiệu bất thường, chẳng hạn lẫn chữ Hán hoặc thiếu giá trị lọc. Có thêm 7 truy vấn chuẩn cho kết quả khác nhau khi thay đổi thứ tự quét bảng. Nhóm giữ các câu này trong tập kiểm tra.

## 3.4. XÂY DỰNG DỮ LIỆU HUẤN LUYỆN SFT

Từ 8.270 câu huấn luyện, nhóm giữ 8.162 mẫu cho SFT. Trong 108 mẫu loại thêm, 66 mẫu có dấu hiệu lệch giữa câu hỏi và SQL chuẩn, 18 mẫu có giá trị lọc thiếu căn cứ, 12 mẫu có kiến thức ngoài không hợp lệ, 10 mẫu có đầu vào trùng hoặc xung đột và 2 mẫu không xác nhận được kết quả khi chạy lại (Bảng D.2). Nhóm theo dõi hàm mất mát trên 551 mẫu kiểm định trong quá trình huấn luyện.

Mỗi mẫu là một hội thoại ba tin nhắn. Tin nhắn hệ thống nêu nhiệm vụ. Tin nhắn người dùng chứa thông tin cơ sở dữ liệu và câu hỏi. Tin nhắn của trợ lý chứa SQL chuẩn. Hai mô hình nhận cùng nội dung theo mẫu prompt ở mục 4.3.1 và dùng *chat template* riêng.
