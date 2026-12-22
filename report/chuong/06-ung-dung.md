# CHƯƠNG 6: ỨNG DỤNG MINH HỌA VISQL

ViSQL là ứng dụng web cục bộ để thử hệ thống Text-to-SQL với câu hỏi tiếng Việt. Người dùng đặt câu hỏi trong khung chat. Chế độ nhà phát triển trên cùng máy chủ cho phép theo dõi từng bước sửa truy vấn bằng phản hồi thực thi.

## 6.1. KIẾN TRÚC VÀ CƠ CHẾ AN TOÀN

Máy chủ Python chạy tại địa chỉ nội bộ 127.0.0.1 và phục vụ hai trang viết bằng HTML, CSS và JavaScript thuần. ViSQL dùng lại prompt đầu vào D, các cấu hình zero-shot và PHTT, cùng hàm thực thi SQL của hệ thống thực nghiệm (mục 4.3.3). Nhờ dùng chung các thành phần này, nhóm có thể đối chiếu truy vấn của ViSQL với truy vấn trong Chương 5.

ViSQL có thể dùng mô hình nhỏ chạy qua MLX trên máy Mac hoặc gọi endpoint tương thích với API OpenAI. Chẳng hạn, một endpoint vLLM có thể phục vụ Qwen2.5-Coder-7B hoặc mô hình đã tinh chỉnh. Máy chủ giữ API key trong bộ nhớ và không trả khóa về trình duyệt. Hệ thống chỉ chấp nhận câu SQL bắt đầu bằng SELECT hoặc WITH, rồi thực thi ở chế độ chỉ đọc theo các giới hạn trong Bảng 6.1.

**Bảng 6.1.** Các tham số vận hành mặc định của ViSQL

| Thành phần | Giá trị |
|:---|:---|
| Mô hình | MLX trên máy (Qwen2.5-Coder-3B, Qwen3.5-0.8B) hoặc endpoint tương thích OpenAI |
| Giải mã | Tham lam (temperature = 0), tối đa 512 token |
| Phản hồi thực thi | Chế độ người dùng: PHTT đầy đủ kèm mô tả cột. Chế độ nhà phát triển: chọn một trong bảy cấu hình của thang phản hồi (mục 5.3.2 và 5.5.1) |
| Thực thi SQL | Chỉ SELECT/WITH, chỉ đọc, tối đa 5 giây và 100 dòng |
| Cơ sở dữ liệu | 80 cơ sở dữ liệu SQLite của ViBIRD (69 của phần train, 11 của tập kiểm tra) |
| Câu hỏi và kiến thức ngoài | Mỗi phần tối đa 1.500 ký tự, xử lý lần lượt từng câu |

## 6.2. CHẾ ĐỘ NGƯỜI DÙNG

![Hình 6.1. Chế độ người dùng: một cuộc trò chuyện nhiều lượt](../hinh/hinh-5-1-che-do-nguoi-dung.png)

*Hình 6.1. Chế độ người dùng: một cuộc trò chuyện nhiều lượt*

Người dùng chọn một cơ sở dữ liệu khi mở cuộc trò chuyện mới (Hình 6.1). Các cuộc trò chuyện đã lưu trên trình duyệt xuất hiện ở cột bên trái. Khi mở lại một cuộc trò chuyện, ViSQL dùng cơ sở dữ liệu gắn với cuộc trò chuyện đó.

Mỗi tin nhắn đi qua bộ định tuyến trước khi đến bước sinh SQL. Bộ định tuyến gọi mô hình một lần với lược đồ rút gọn và khoảng tám lượt hội thoại gần nhất để xác định cách xử lý.

- Nếu cần truy vấn dữ liệu, bộ định tuyến viết lại tin nhắn thành một câu hỏi có thể hiểu độc lập. Chẳng hạn, sau câu “Có bao nhiêu đoàn tàu chạy theo hướng đông?”, tin nhắn “Còn hướng tây thì sao?” trở thành “Có bao nhiêu đoàn tàu chạy theo hướng tây?”. Người dùng có thể kiểm tra câu viết lại ở dòng “Đã hiểu là…”. ViSQL sinh SQL bằng PHTT đầy đủ với toàn bộ mô tả cột có sẵn. Mô hình dùng các dòng kết quả để viết câu trả lời tiếng Việt. Giao diện hiện cả bảng kết quả, số lần sửa và câu SQL để người dùng đối chiếu.
- Với lời chào, câu hỏi về lược đồ hoặc yêu cầu giải thích truy vấn vừa chạy, mô hình dựa vào lược đồ và lịch sử hội thoại, gồm cả câu SQL và một số dòng kết quả đã trả về. Prompt yêu cầu mô hình chỉ nêu số liệu có trong các kết quả đó. Người dùng có thể chọn “Truy vấn dữ liệu cho câu này” nếu bộ định tuyến xử lý tin nhắn như một lượt trò chuyện.

Khi chưa xác định được ý định, bộ định tuyến chọn truy vấn dữ liệu để giảm nguy cơ trả lời bằng số liệu thiếu căn cứ. Người dùng cũng có thể chọn trực tiếp bằng lệnh /sql hoặc /chat. ViSQL gọi thêm mô hình để định tuyến và viết câu trả lời. Số lượt gọi báo cáo ở Chương 5 chỉ tính phần sinh và sửa SQL. Nếu sau vòng sửa, truy vấn vẫn có dấu hiệu đáng ngờ như phép đếm trả về 0 hoặc điều kiện lọc chứa chuỗi tiếng Việt, ViSQL hiện cảnh báo theo các quy tắc ở mục 4.4.1.

![Hình 6.2. Ô chat: gõ “/” ở giữa câu để mở danh sách lệnh](../hinh/hinh-5-2-o-chat.png)

*Hình 6.2. Ô chat: gõ “/” ở giữa câu để mở danh sách lệnh*

Gõ “/” ở bất kỳ vị trí nào trong ô chat để mở danh sách lệnh (Hình 6.2). Lệnh /sql yêu cầu chạy truy vấn, /chat yêu cầu trả lời theo ngữ cảnh hội thoại, /evidence thêm kiến thức ngoài và /new mở cuộc trò chuyện mới.

Nút “+” mở các lựa chọn thêm kiến thức ngoài, xem lược đồ hoặc kết nối endpoint bằng URL, tên mô hình và API key. Nút chọn mô hình ở bên phải ô chat cho phép chuyển giữa mô hình chạy trên máy và endpoint đã kết nối.

![Hình 6.3. Sơ đồ lược đồ của cơ sở dữ liệu Cửa hàng bán lẻ](../hinh/hinh-5-3-luoc-do.png)

*Hình 6.3. Sơ đồ lược đồ của cơ sở dữ liệu Cửa hàng bán lẻ*

Nút “Lược đồ” mở sơ đồ ở Hình 6.3. Mỗi bảng hiển thị tên cột, kiểu dữ liệu, khóa chính và khóa ngoại. Đường nối chỉ rõ hai cột tham gia quan hệ khóa ngoại. Người dùng có thể kéo, sắp xếp lại hoặc phóng to sơ đồ. Khi di chuột lên một bảng, các đường nối của bảng đó được tô đậm.

## 6.3. CHẾ ĐỘ NHÀ PHÁT TRIỂN

Trong chế độ nhà phát triển, người dùng chọn một trong bảy cấu hình, từ zero-shot đến PHTT đầy đủ, gồm cả phương án tự xem lại. Mô tả cột có thể bật hoặc tắt riêng. Tab “So sánh SQL” đặt truy vấn đầu tiên cạnh truy vấn được chọn sau vòng sửa. Tab “Nhật ký thực thi” lưu từng truy vấn đã thử, phản hồi của SQLite, gợi ý về giá trị và lược đồ, chẩn đoán cùng thông điệp gửi cho mô hình. Các dòng dữ liệu trả về nằm trong tab “Kết quả”.

![Hình 6.4. Chế độ nhà phát triển: lần thử đầu và câu SQL sau vòng sửa](../hinh/hinh-5-4-che-do-nha-phat-trien.png)

*Hình 6.4. Chế độ nhà phát triển: lần thử đầu và câu SQL sau vòng sửa*

![Hình 6.5. Nhật ký thực thi: gợi ý giá trị và chẩn đoán đã gửi cho mô hình](../hinh/hinh-5-5-nhat-ky-thuc-thi.png)

*Hình 6.5. Nhật ký thực thi: gợi ý giá trị và chẩn đoán đã gửi cho mô hình*

Hai hình ghi lại lượt chạy DeepSeek V4 Flash qua API với câu hỏi “Liệt kê mã các đoàn tàu chạy theo hướng đông.” trên cơ sở dữ liệu Đoàn tàu. Ở lần thử đầu (Hình 6.4), điều kiện direction = 'đông' cho kết quả rỗng. Nhật ký ở Hình 6.5 cho thấy cột trains.direction chỉ lưu 'east' và 'west'. Bước chẩn đoán xác nhận điều kiện lọc đang dùng không khớp dòng nào. Ở lần thử thứ hai, mô hình đổi điều kiện thành direction = 'east' và truy vấn trả về 10 đoàn tàu. Đây là một trường hợp PHTT sửa được nhờ có dấu hiệu khi chạy truy vấn (mục 5.3.3).

## 6.4. ĐÁNH GIÁ ỨNG DỤNG

Nhóm kết nối ViSQL với Gemma 4 E4B dùng bộ điều hợp SFT tại checkpoint 1022, α = 16, cùng PHTT đầy đủ. Đây là cấu hình có EX cao nhất trong Chương 5. Mô hình chạy bằng vLLM ở bf16 trên một GPU L4. Chương trình đánh giá gọi trực tiếp các hàm mà chế độ người dùng sử dụng để định tuyến, sinh và sửa SQL với mô tả cột, rồi viết câu trả lời.

Nhóm lấy ngẫu nhiên 30 câu trên tập kiểm tra theo từng mức độ khó. Mẫu có 18 câu dễ, 9 câu trung bình và 3 câu khó, gần với tỷ lệ của toàn tập. Khi giữ nguyên câu hỏi đầu vào, cả 30 prompt sinh SQL của ViSQL đều trùng từng byte với prompt của lượt SFT + PHTT trong Chương 5.

**Bảng 6.2.** Kết quả của ViSQL trên 30 câu của tập kiểm tra

| Chỉ số | Kết quả |
|:---|:---|
| EX ở lần sinh đầu | 19/30 (63,3%) |
| EX sau PHTT, câu hỏi giữ nguyên | 20/30 (66,7%), lượt thực nghiệm trên cùng 30 câu cũng 20/30 |
| EX của toàn luồng (câu hỏi đã qua bộ định tuyến) | 21/30 (70,0%) |
| Câu kích hoạt vòng sửa | 5/30, sửa đúng 1 câu, không làm sai câu nào |
| Số lần gọi mô hình để sinh SQL | Trung bình 1,30, tối đa 3 |
| Thời gian từ lúc hỏi tới lúc có câu trả lời | Trung vị 5,8 giây, tối đa 26,5 giây |
| Thời gian theo trường hợp | Không kích hoạt: trung vị 5,6 giây. Có kích hoạt: trung vị 11,5 giây |

*Thời gian bao gồm định tuyến (trung vị 1,5 giây), sinh và sửa SQL, cùng bước viết câu trả lời. Mẫu 30 câu dùng để kiểm tra ViSQL sau khi tích hợp.*

Với câu hỏi giữ nguyên, ViSQL đạt 20/30 câu đúng như lượt thực nghiệm. Có 27/30 truy vấn cuối trùng hoàn toàn. Trong số các truy vấn thay đổi, một câu chuyển từ sai sang đúng và một câu chuyển theo chiều ngược lại. Hai lượt chạy khác phiên vLLM và loại GPU (L4 ở ViSQL, L40S ở lượt thực nghiệm). Kết quả này chưa cho biết từng yếu tố ảnh hưởng ra sao.

Bộ định tuyến đưa đúng cả 30 câu vào luồng truy vấn dữ liệu. Nó viết lại 21 câu dù các câu gốc đã đủ ý. Phần lớn thay đổi chỉ ở cách diễn đạt. Sau bước viết lại, hai câu từ sai thành đúng và một câu từ đúng thành sai. Ở câu bị sai, bộ định tuyến đổi “khách hàng thanh toán bằng euro” thành “khách hàng có Segment là 'Euro'”, trong khi tiền tệ nằm ở cột Currency. Dòng “Đã hiểu là…” giúp người dùng phát hiện thay đổi này.

Để kiểm tra hội thoại nhiều lượt, nhóm soạn 4 cuộc trò chuyện trên 4 cơ sở dữ liệu thuộc tập kiểm tra. Trong 20 tin nhắn có nhãn, 9 tin thuộc nhóm trò chuyện và 11 tin cần truy vấn dữ liệu. Nhóm trò chuyện gồm cả lời chào, câu cảm ơn và yêu cầu giải thích lược đồ, truy vấn hoặc kết quả. Trong 11 câu hỏi dữ liệu có 4 câu hỏi tiếp, chẳng hạn “Còn quận Fresno thì sao?” và “Trong số đó có bao nhiêu người là nữ?”. Bộ định tuyến phân loại đúng 20/20 tin nhắn và viết lại đúng ý cả 4 câu hỏi tiếp. Ví dụ, ViSQL diễn giải câu hỏi tiếp thành “Trong số 234 siêu anh hùng có mắt màu xanh dương, có bao nhiêu người là nữ?”. Thời gian phản hồi trung vị của các tin nhắn là 3,5 giây.

Ở bước viết câu trả lời, ViSQL bỏ sót mã quận dù truy vấn của câu “Quận nào có nhiều tài khoản nhất?” đã trả về mã này. Với một trong 30 câu hỏi dữ liệu, bước viết không trả về nội dung và giao diện chỉ hiện bảng kết quả. Câu SQL và dữ liệu truy vấn vẫn có sẵn để người dùng kiểm tra.

## 6.5. GIỚI HẠN CỦA ỨNG DỤNG

- Các mô hình chạy trên máy có từ 0,8 đến 3 tỉ tham số. Kết quả ở mục 6.4 được đo với mô hình SFT phục vụ qua endpoint trên GPU.
- ViSQL truy vấn các tệp SQLite có sẵn. Ứng dụng chưa hỗ trợ tải cơ sở dữ liệu mới hoặc kết nối PostgreSQL và MySQL.
- Bộ định tuyến có thể làm đổi nghĩa khi viết lại một câu hỏi đã đủ ý. Dòng “Đã hiểu là…”, nút yêu cầu truy vấn lại và các lệnh /sql, /chat cho phép người dùng kiểm tra và chọn luồng xử lý. Đánh giá hiện gồm 30 câu hỏi dữ liệu và 20 tin nhắn hội thoại do nhóm soạn.
- Khi triển khai, ViSQL không có truy vấn chuẩn để đối chiếu. Một truy vấn chạy thành công vẫn có thể trả về dữ liệu sai với yêu cầu (mục 5.6.1). Người dùng có thể kiểm tra câu SQL cùng bảng kết quả.
