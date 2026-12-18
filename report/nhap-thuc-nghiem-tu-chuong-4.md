# Tư liệu thực nghiệm tách từ Chương 4

Bản nháp này giữ số mục, số bảng và tham chiếu của bản cũ để tiện đối chiếu. Chương 5 trong báo cáo hiện chưa thay đổi.

## Ghi chú khi biên tập tiếp

- Gộp cấu hình LoRA và cách chọn checkpoint với phần huấn luyện ở mục 5.2.4 hiện tại. Đối chiếu Hình 5.3 và Bảng 5.6.
- Gộp các điều kiện về prompt và thời gian thực thi với Bảng 5.1. Phân biệt giới hạn chạy thử với giới hạn khi chấm điểm.
- Đưa bốn cấu hình, các đối chứng, thiết kế phân tích thành phần và cách đánh giá vào phần thiết lập thực nghiệm. Giữ thông tin về khảo sát ban đầu trên tập kiểm tra khi thảo luận giới hạn nghiên cứu.
- Cập nhật các tham chiếu trong Chương 5 đến mục 4.2.2, 4.2.3, 4.3.3, 4.5 và 4.6.3 sau khi xác định số mục mới.
- Trong Chương 6, phần phát hiện kết quả bất thường nay thuộc mục 4.4.2. Trong kết luận, tham chiếu đến mục 4.7.1 cũ cần trỏ tới phần thiết kế so sánh sau khi sắp xếp lại.

## Mô hình và cấu hình huấn luyện

Một truy vấn có thể cho kết quả sai mà không kích hoạt vòng phản hồi. Để khảo sát khả năng giảm những lỗi này ngay từ lần sinh đầu tiên, nhóm tinh chỉnh hai mô hình Qwen2.5-Coder-7B-Instruct và Gemma 4 E4B-it trên dữ liệu đã chuẩn bị ở mục 3.4. Cả hai đều là phiên bản đã được tinh chỉnh theo chỉ dẫn. Nhóm gọi hai mô hình sau khi huấn luyện thêm cho tác vụ Text-to-SQL tiếng Việt là Qwen-SFT và Gemma-SFT.

### 4.2.2. Cấu hình LoRA và phương pháp huấn luyện

Nhóm sử dụng PyTorch và PEFT để huấn luyện hai mô hình với các siêu tham số chung trong Bảng 4.1. Đối với Gemma, phạm vi tinh chỉnh chỉ gồm bộ giải mã văn bản. Trong mỗi lần tích lũy gradient, nhóm chia tổng mất mát cho tổng số token có nhãn của tất cả các mẫu trong lần tích lũy đó (mục 2.4.2).

QLoRA (Dettmers et al., 2023) giảm bộ nhớ cần thiết bằng cách lượng tử hóa trọng số gốc xuống 4 bit. Trong thực nghiệm này, GPU A100 80 GB đủ bộ nhớ để tinh chỉnh bằng LoRA với trọng số gốc ở định dạng bf16. Nhóm giữ cùng định dạng trọng số khi huấn luyện và khi nạp bộ điều hợp vào vLLM để suy luận.

**Bảng 4.1.** Cấu hình huấn luyện LoRA cho hai mô hình

| Thành phần | Cấu hình |
|:---|:---|
| Trọng số gốc | bf16, không lượng tử hóa |
| Adapter LoRA | r = 16, α = 32, dropout 0,05, gắn vào 7 phép chiếu tuyến tính của khối attention và MLP |
| Phạm vi ở Gemma | Chỉ các lớp của bộ giải mã văn bản (258 module, 34,9 triệu tham số), không gắn vào phần xử lý ảnh và âm thanh |
| Phạm vi ở Qwen | Toàn bộ 28 lớp (40,4 triệu tham số) |
| Token kết thúc | Token kết thúc lượt của từng mẫu hội thoại (Qwen: <\|im_end\|>, Gemma: <turn\|>) |
| Bộ tối ưu | AdamW, tốc độ học đỉnh 10<sup>−4</sup>, khởi động 3%, giảm theo cosine, weight decay 0,01, cắt chuẩn gradient tại 1,0 |
| Lô và số bước | Lô hiệu dụng 16 (1 × tích lũy 16), 2 epoch = 1.022 bước cập nhật |
| Hàm mất mát | NLL trên SQL và token kết thúc, chia cho tổng token có nhãn trong cửa sổ tích lũy |
| Phần cứng | 1 × NVIDIA A100 80 GB, lưu checkpoint mỗi 50 bước và cuối mỗi epoch |

Trước khi huấn luyện, nhóm kiểm tra nội dung prompt của từng mẫu với prompt dựng từ dữ liệu gốc và kiểm tra các vị trí có nhãn trên cả tập SFT lẫn tập kiểm định. Mẫu dài nhất có 13.435 token đối với Qwen và 14.590 token đối với Gemma. Độ dài ngữ cảnh 16.384 token cho phép giữ toàn bộ lược đồ và mô tả cột. Nhóm kiểm tra khả năng xử lý mẫu dài nhất trên GPU trước khi huấn luyện toàn bộ dữ liệu.

### 4.2.3. Lựa chọn checkpoint và hệ số LoRA

Nhóm theo dõi hàm mất mát trên tập kiểm định và dùng EX để chọn checkpoint. Khi tính mất mát, mô hình nhận các token chuẩn đứng trước vị trí cần dự đoán. Khi sinh truy vấn, mô hình dựa vào các token do chính nó sinh ra. Vì vậy, checkpoint có mất mát thấp nhất chưa chắc tạo ra nhiều truy vấn đúng nhất.

Quá trình lựa chọn gồm hai bước. Trước hết, nhóm so sánh EX của hai checkpoint cuối epoch thứ nhất và thứ hai với hệ số α = 32. Sau khi chọn checkpoint có EX cao hơn, nhóm giữ nguyên checkpoint đó và so sánh α = 32 với α = 16 trên cùng máy chủ. Với cùng hạng LoRA, việc giảm α từ 32 xuống 16 làm giảm một nửa hệ số nhân của nhánh LoRA. Nhóm cố định checkpoint và hệ số được chọn trước khi đánh giá mô hình SFT trên tập kiểm tra (mục 5.2.4).

## Các thiết lập đầu vào và thực thi SQL

Ở giai đoạn sàng lọc ban đầu (Điều kiện A), prompt chưa có mô tả cột. Với đầu vào D, nhóm bổ sung toàn bộ mô tả có sẵn trong các tệp CSV của BIRD, gồm tên đầy đủ, ý nghĩa, định dạng và cách mã hóa giá trị. Việc đưa mô tả vào prompt không phụ thuộc vào các cột xuất hiện trong truy vấn chuẩn. Đầu vào D được dùng cho SFT và làm cơ sở xây dựng prompt trong các so sánh chính. Phụ lục A.1 và A.2 trình bày hai mẫu prompt.

### 4.3.2. Sinh và trích xuất truy vấn SQL

Mô hình sinh câu trả lời bằng phương pháp giải mã tham lam (mục 2.1.3). Với zero-shot, hệ thống gọi mô hình một lần cho mỗi câu hỏi. Nếu câu trả lời có nhiều khối mã, hệ thống lấy khối cuối cùng. Nếu không có khối mã, hệ thống tìm đoạn bắt đầu bằng WITH hoặc SELECT. Trong cả hai trường hợp, hệ thống chỉ giữ câu lệnh đầu tiên. Nếu không trích xuất được SQL, hệ thống ghi nhận dự đoán rỗng. Câu hỏi đó vẫn được tính khi đánh giá.

### 4.3.3. Thực thi truy vấn SQL

Hệ thống mở cơ sở dữ liệu SQLite ở chế độ chỉ đọc. Vòng phản hồi và bước đánh giá dùng chung hàm thực thi. Giới hạn thời gian phụ thuộc vào mục đích chạy truy vấn. Trong vòng phản hồi, mỗi lần chạy thử có giới hạn 30 giây.

Khi đánh giá trên tập kiểm định, giới hạn thực thi là 30 giây cho cả truy vấn dự đoán và truy vấn chuẩn. Khi chấm lại trên tập kiểm tra, hệ thống đọc toàn bộ kết quả, cho phép truy vấn dự đoán chạy tối đa 300 giây và để truy vấn chuẩn chạy đến khi hoàn tất. Cách xử lý này tránh việc một truy vấn chuẩn chạy lâu làm mất kết quả tham chiếu cho mọi mô hình. Mục 5.1 trình bày ảnh hưởng của việc thay đổi giới hạn thời gian đến kết quả đánh giá.

## Các cấu hình so sánh và phương pháp đánh giá

**Bảng 4.4.** Bốn cấu hình chính trên mỗi mô hình

| Cấu hình | Tinh chỉnh trên dữ liệu tiếng Việt | Phản hồi thực thi |
|:---|:---:|:---:|
| Zero-shot | Không | Không |
| PHTT | Không | Có |
| SFT | Có | Không |
| SFT + PHTT | Có | Có |

Với mỗi mô hình, nhóm thực hiện một lượt đánh giá có phản hồi trên mô hình gốc và một lượt trên mô hình đã tinh chỉnh. Ở mỗi lượt, hệ thống lưu cả truy vấn đầu tiên lẫn truy vấn cuối cùng. Lần sinh đầu tiên của PHTT cung cấp kết quả zero-shot, còn lần sinh đầu tiên của SFT + PHTT cung cấp kết quả SFT. Nhờ đó, mỗi so sánh trước và sau phản hồi đều xuất phát từ cùng một truy vấn ban đầu.

## 4.6. CÁC PHƯƠNG PHÁP ĐỐI CHỨNG

### 4.6.1. Self-review

Khi áp dụng PHTT, mô hình có thêm cơ hội sửa truy vấn và nhận thông tin từ cơ sở dữ liệu. Để khảo sát khả năng tự sửa khi thiếu thông tin thực thi (Huang et al., 2024), nhóm yêu cầu mô hình tự xem lại truy vấn (*self-review*) với lời nhắc sau.

> Review your query against the question and the database schema: the tables and columns it uses, the joins, the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If it is not, return a corrected query. Return only the SQL query inside a ```sql code block.

Hệ thống yêu cầu mô hình xem lại mọi câu hỏi, tối đa hai lượt sửa. Trạng thái thực thi được lưu để phân tích nhưng không ảnh hưởng đến lời nhắc hoặc việc chọn truy vấn cuối cùng. Trong khi đó, PHTT chỉ yêu cầu sửa khi phát hiện dấu hiệu bất thường và có thể chọn lại một truy vấn đã thực thi thành công. Vì vậy, chênh lệch giữa hai phương pháp phản ánh cả nội dung phản hồi, điều kiện gọi lại và quy tắc chọn truy vấn. Phụ lục C trình bày thêm các đối chứng có cùng điều kiện kích hoạt ở Điều kiện A.

### 4.6.2. Few-shot prompting

Nhóm khảo sát việc cung cấp ví dụ trước khi sinh truy vấn theo hướng tiếp cận của Gao và cộng sự (2024). Các ví dụ thuộc tập huấn luyện và đến từ các cơ sở dữ liệu khác với câu hỏi đang đánh giá. Mỗi ví dụ gồm câu hỏi, kiến thức ngoài và truy vấn SQL chuẩn. Nhóm lược bỏ lược đồ của các ví dụ để giới hạn độ dài prompt.

Trên tập kiểm định, nhóm so sánh cách chọn ngẫu nhiên ba ví dụ với cách chọn ba hoặc năm câu hỏi gần nhất theo độ tương đồng TF-IDF. Cấu hình ba ví dụ ngẫu nhiên được dùng để đánh giá trên tập kiểm tra (mục 5.2.2). Khối ví dụ đặt sau lược đồ của câu hỏi đang xét để tận dụng bộ nhớ đệm tiền tố của vLLM. Khi kết hợp few-shot với PHTT, nhóm chỉ thêm ví dụ vào prompt ban đầu.

### 4.6.3. Phân tích đóng góp của từng thành phần

Nhóm lần lượt bổ sung từng thành phần của PHTT vào cấu hình trước đó. Với cách phân tích này (*ablation study*), chênh lệch EX giữa hai cấu hình liên tiếp cho biết mức thay đổi khi thêm một thành phần vào các thành phần đã có. Kết quả phụ thuộc vào thứ tự bổ sung và có thể thay đổi khi các thành phần được kết hợp theo cách khác.

**Bảng 4.5.** Các cấu hình phản hồi và đối chứng tự xem lại

| Cấu hình | Điều kiện gọi lại | Thông tin cung cấp ở lượt sửa |
|:---|:---|:---|
| Zero-shot | Không gọi lại | Không có |
| + Báo lỗi/rỗng | Lỗi, quá hạn, rỗng hoặc toàn NULL | Thông báo về trạng thái thực thi |
| + Gợi ý giá trị | Như trên | Thêm giá trị trong cột khi kết quả rỗng hoặc toàn NULL |
| + Gợi ý lược đồ | Như trên | Thêm thông tin về tên bảng và cột khi có lỗi liên quan |
| + Kết quả đáng ngờ | Bổ sung hai dấu hiệu ở mục 4.4.1 | Thêm bằng chứng về dấu hiệu đã phát hiện |
| PHTT đầy đủ | Như trên | Thêm chẩn đoán nguyên nhân nếu có |
| Tự xem lại | Mọi câu hỏi | Chỉ yêu cầu rà soát truy vấn |

Các cấu hình có bước sửa trong Bảng 4.5 đều cho phép tối đa hai lượt sửa. Trong giai đoạn khảo sát trên tập kiểm định, nhóm còn thay đổi số lượt sửa và điều kiện kích hoạt. Phụ lục A.6 mô tả cách sử dụng nhật ký để đánh giá các giới hạn khác nhau.

## 4.7. PHƯƠNG PHÁP ĐÁNH GIÁ

### 4.7.1. Thiết kế so sánh

Nhóm đánh giá 12 mô hình mở ở chế độ zero-shot trên tập kiểm định, sau đó chọn hai mô hình để khảo sát PHTT và SFT. Với từng mô hình, các cấu hình trong một phép so sánh được đánh giá trên cùng tập câu hỏi và trong cùng điều kiện suy luận. Bảng 5.1 trình bày các thiết lập tương ứng với Điều kiện A và đầu vào D.

**Bảng 4.6.** Phép so sánh và tiêu chí đánh giá theo câu hỏi nghiên cứu

| Câu hỏi | Phép so sánh | Tiêu chí phân tích |
|:---:|:---|:---|
| RQ1 | Các mô hình gốc và các cặp câu hỏi tiếng Việt, tiếng Anh | EX, tỷ lệ thực thi thành công và chênh lệch EX theo ngôn ngữ |
| RQ2 | PHTT với zero-shot, các cấu hình thành phần và đối chứng | EX, Soft F1, số câu sửa đúng và số câu bị sửa sai |
| RQ3 | SFT với mô hình gốc ở lần sinh đầu tiên | EX, Soft F1 và sự thay đổi của từng nhóm lỗi |
| RQ4 | SFT + PHTT với từng phương pháp riêng lẻ | EX, thời gian huấn luyện, số lượt gọi và số token |

Để so sánh theo ngôn ngữ, nhóm ghép mỗi câu hỏi tiếng Việt với câu hỏi gốc trong BIRD. Cả câu hỏi và kiến thức ngoài cùng thay đổi ngôn ngữ, còn cơ sở dữ liệu và truy vấn chuẩn được giữ nguyên. Với hai mô hình gốc, nhóm so sánh lần sinh đầu tiên và kết quả sau PHTT cơ bản. Cấu hình cơ bản gồm phản hồi lỗi, quá hạn, rỗng hoặc toàn NULL cùng gợi ý giá trị và lược đồ.

Trong giai đoạn khảo sát, nhóm đã đánh giá Điều kiện A trên tập kiểm tra trước khi sử dụng đầu vào D (Phụ lục C). Phân tích lỗi ở giai đoạn này gợi ý hai dấu hiệu cần kiểm tra thêm ở mục 4.4.1 (xem mục 5.4.4). Nhóm đánh giá các dấu hiệu và chọn cấu hình phản hồi trên tập kiểm định. Do một số ý tưởng thiết kế xuất phát từ việc phân tích tập kiểm tra, cần tính đến giới hạn này khi diễn giải khả năng khái quát của PHTT.

### 4.7.2. Đánh giá và phân tích lỗi

Với từng câu hỏi, nhóm lưu truy vấn ban đầu, các lần sửa, trạng thái thực thi và truy vấn cuối cùng. Các thước đo ở mục 2.5 được tính trên toàn bộ tập câu hỏi, kể cả những câu không trích xuất được SQL. Nhóm sử dụng khoảng tin cậy Wilson 95% cho EX và kiểm định McNemar chính xác hai phía để so sánh các kết quả đúng, sai theo cặp ở mức ý nghĩa 0,05 (mục 2.6).

Khi phân tích lần sinh đầu tiên, nhóm đối chiếu kết quả chấm EX với quyết định kích hoạt của PHTT đầy đủ. Mỗi câu hỏi thuộc một trong ba nhóm.

- **Đúng ngay lần đầu.** Kết quả truy vấn khớp với kết quả chuẩn, kể cả khi hệ thống yêu cầu kiểm tra lại.
- **Sai có dấu hiệu.** Truy vấn không đạt EX và thỏa mãn ít nhất một điều kiện kích hoạt phản hồi.
- **Lỗi im lặng.** Truy vấn không đạt EX nhưng không có dấu hiệu kích hoạt phản hồi.

Tỷ lệ lỗi im lặng bằng số câu thuộc nhóm thứ ba chia cho tổng số câu hỏi. Với điều kiện kích hoạt cố định, nếu mọi câu sai có dấu hiệu đều được sửa đúng và các câu đúng vẫn được giữ đúng, EX tối đa bằng 1 trừ tỷ lệ lỗi im lặng. Tỷ lệ sửa đúng trong nhóm sai có dấu hiệu được tính bằng số câu sửa đúng chia cho số câu sai đã kích hoạt phản hồi. Để đánh giá PHTT, nhóm so sánh dự đoán ban đầu và dự đoán cuối cùng của cùng một lượt chạy. Câu chuyển từ sai sang đúng được tính là sửa đúng, còn câu chuyển từ đúng sang sai được tính là sửa sai. Để đánh giá SFT, nhóm đối chiếu lần sinh đầu tiên của mô hình gốc với lần sinh đầu tiên của mô hình đã tinh chỉnh trên từng câu hỏi. Cách đối chiếu này phân biệt những lỗi đã được khắc phục với những lỗi mới phát sinh.

### 4.7.3. Đánh giá chi phí tính toán

Nhóm ghi nhận thời gian huấn luyện và bộ nhớ GPU sử dụng ở mức cao nhất cho từng mô hình. Khi suy luận, hệ thống lưu số token đầu vào và đầu ra của từng lần gọi mô hình. Các lượt sửa vẫn được tính vào chi phí kể cả khi mô hình trả lại truy vấn đã thử. Nhóm tính số lượt gọi và tổng số token trung bình trên mỗi câu hỏi theo mục 2.5.4, sau đó so sánh các cấu hình của cùng một mô hình.
