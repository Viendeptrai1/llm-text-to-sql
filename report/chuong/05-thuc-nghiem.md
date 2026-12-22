# CHƯƠNG 5: THỰC NGHIỆM VÀ ĐÁNH GIÁ

Nhóm khảo sát 12 mô hình rồi chọn hai mô hình để đo mức đóng góp của phản hồi thực thi (PHTT) và tinh chỉnh có giám sát (SFT) trên ViBIRD. Kết quả được phân tích theo cấu hình, loại lỗi và ngôn ngữ của câu hỏi.

## 5.1. THIẾT LẬP THỰC NGHIỆM

### 5.1.1. Mục tiêu và thiết kế thực nghiệm

Bốn cấu hình ở Bảng 4.11 được đánh giá trên cùng tập câu hỏi tiếng Việt. Bảng 5.1 nêu phép so sánh dùng để trả lời từng câu hỏi nghiên cứu.

**Bảng 5.1.** Thiết kế thực nghiệm theo câu hỏi nghiên cứu

| Câu hỏi | Mục tiêu | Phép so sánh |
|:---|:---|:---|
| RQ1 | Đánh giá mô hình gốc và mức chênh lệch giữa hai ngôn ngữ | So sánh kết quả zero-shot trên ViBIRD với kết quả trên các câu hỏi tiếng Anh tương ứng của BIRD |
| RQ2 | Xác định mức cải thiện và các loại lỗi PHTT có thể sửa | So sánh PHTT với zero-shot, tự xem lại truy vấn và các cấu hình bổ sung lần lượt từng thành phần phản hồi |
| RQ3 | Đánh giá ảnh hưởng của SFT đến độ chính xác và tỷ lệ lỗi im lặng | So sánh truy vấn đầu tiên của mô hình gốc và mô hình đã tinh chỉnh trên từng câu hỏi |
| RQ4 | Đánh giá độ chính xác và chi phí khi kết hợp hai phương pháp | So sánh SFT + PHTT với SFT và với PHTT trên mô hình gốc |

### 5.1.2. Dữ liệu thực nghiệm

Ba tập dữ liệu được chia theo cơ sở dữ liệu (mục 3.3). Từ 8.270 câu hỏi huấn luyện, nhóm giữ 8.162 mẫu để tinh chỉnh mô hình (mục 3.4). Nhóm tính lại thứ hạng của 12 mô hình trên 551 câu kiểm định ViBIRD sau khi làm sạch (mục 5.2). Tập kiểm định cũng được dùng để đánh giá các lựa chọn về PHTT, checkpoint và hệ số LoRA.

Tập kiểm tra có 1.534 câu hỏi thuộc 11 cơ sở dữ liệu. Để so sánh theo ngôn ngữ, nhóm ghép câu hỏi tiếng Việt với câu gốc tiếng Anh theo mã mẫu. Mỗi bản dùng kiến thức ngoài bằng ngôn ngữ tương ứng và cùng cơ sở dữ liệu, cùng truy vấn SQL chuẩn.

Hai quy tắc cảnh báo ở mục 4.4.1 xuất phát từ những lỗi quan sát được trên tập kiểm tra trong đợt khảo sát ban đầu. Vì vậy, dù nhóm dùng tập kiểm định để chọn quy tắc, tập kiểm tra đã tham gia vào quá trình hình thành hai quy tắc này.

### 5.1.3. Môi trường và cấu hình thực nghiệm

Mỗi mô hình được tinh chỉnh bằng LoRA trên cùng 8.162 mẫu với một GPU NVIDIA A100 80 GB. Mục 5.4 nêu cấu hình huấn luyện và cách chọn checkpoint.

Cả hai thiết lập suy luận ở Bảng 5.2 đều dùng vLLM 0.34.0 (Kwon et al., 2023) với trọng số BF16. Phiên bản trọng số của từng mô hình được cố định. Chế độ suy nghĩ được tắt ở các mô hình có hỗ trợ.

**Bảng 5.2.** Hai thiết lập suy luận trong thực nghiệm

| Thành phần | Khảo sát ban đầu (Điều kiện A) | Thực nghiệm chính (đầu vào D) |
|:---|:---|:---|
| Mục đích | Sàng lọc mô hình, khảo sát PHTT và few-shot | Chọn cấu hình PHTT, checkpoint và hệ số LoRA, đánh giá các phương pháp trên tập kiểm tra |
| GPU | NVIDIA L4 | NVIDIA L40S |
| Nội dung prompt ban đầu | Lược đồ, kiến thức ngoài (nếu có) và câu hỏi | Bổ sung toàn bộ mô tả cột có sẵn vào prompt |
| Phương pháp giải mã | Tham lam, nhiệt độ bằng 0 | Tham lam, nhiệt độ bằng 0 |
| Số token sinh tối đa mỗi lần gọi | 1.024 | 1.024 |

Ở thực nghiệm chính, prompt ban đầu của từng câu hỏi giống nhau giữa mô hình gốc và mô hình đã tinh chỉnh. Nhóm so sánh các phương pháp trong cùng một thiết lập để tránh gộp ảnh hưởng của phần cứng và thông tin đầu vào.

### 5.1.4. Các phương pháp đối chứng

Mốc zero-shot lấy truy vấn đầu tiên do mô hình gốc sinh ra (Bảng 4.11).

Với *PHTT cơ bản*, hệ thống gửi gợi ý giá trị và gợi ý lược đồ khi truy vấn báo lỗi, quá hạn, trả về kết quả rỗng hoặc toàn `NULL`. *PHTT đầy đủ* thêm cảnh báo kết quả bất thường (mục 4.4.1) và chẩn đoán nguyên nhân (mục 4.4.2). Hệ thống cho phép tối đa hai lượt sửa ở cả hai mức. “PHTT” dùng riêng chỉ cấu hình đầy đủ.

Ở cấu hình *tự xem lại truy vấn* (*self-review*), mô hình rà soát truy vấn ban đầu của mọi câu hỏi và có tối đa hai lượt sửa. Mỗi lượt cung cấp câu hỏi, lược đồ và câu trả lời trước đó. Cấu hình này cho biết mô hình sửa được đến đâu khi tự rà soát, không có kết quả chạy thử.

Ở cấu hình *few-shot* (mục 2.2.2), prompt nhận thêm ví dụ từ tập huấn luyện. Mỗi ví dụ gồm câu hỏi, kiến thức ngoài nếu có và truy vấn SQL chuẩn. Trên tập kiểm định, nhóm thử ba ví dụ ngẫu nhiên, ba ví dụ gần nhất và năm ví dụ gần nhất. Độ gần được tính bằng độ tương đồng cosine giữa các vector TF-IDF (Phụ lục A.6). Trên tập kiểm tra, nhóm dùng ba ví dụ ngẫu nhiên, vừa thử few-shot riêng vừa thử kết hợp với PHTT cơ bản.

### 5.1.5. Thước đo và phương pháp đánh giá

EX là thước đo chính trong các thước đo đã nêu ở mục 2.5. Một câu được tính là lỗi im lặng khi truy vấn đầu tiên sai theo EX và không kích hoạt vòng sửa của PHTT đầy đủ. Tỷ lệ lỗi im lặng lấy số câu thuộc nhóm này chia cho 1.534 câu kiểm tra.

Mỗi truy vấn trong vòng sửa có giới hạn 30 giây (mục 4.3.3). Khi chấm trên tập kiểm định, giới hạn này áp dụng cho cả truy vấn dự đoán và truy vấn chuẩn. Riêng lượt so sánh hai giá trị $\alpha$ của Qwen không đặt giới hạn. Mọi truy vấn chạy mới trong lượt đó đều hoàn tất trong 30 giây (mục 5.4.3). Khi chấm trên tập kiểm tra, truy vấn dự đoán có giới hạn 300 giây và truy vấn chuẩn không bị giới hạn thời gian.

Nhóm chấm lại những câu có truy vấn dự đoán quá hạn hoặc truy vấn chuẩn gặp lỗi ở lần chấm đầu. Lịch sử phản hồi và truy vấn đã chọn được giữ nguyên. Nhờ thời hạn chấm dài hơn, một truy vấn từng quá hạn trong vòng sửa vẫn có thể được tính là thực thi thành công.

Nhóm ghép kết quả theo mã câu hỏi, kể cả khi đối chiếu truy vấn đầu tiên và cuối cùng của một lượt chạy. Chênh lệch EX được tính từ số câu đúng trước khi làm tròn và báo cáo bằng điểm phần trăm. Cách tính khoảng tin cậy Wilson 95% và kiểm định McNemar chính xác hai phía được trình bày ở mục 2.6.

## 5.2. KHẢO SÁT VÀ LỰA CHỌN MÔ HÌNH NGÔN NGỮ

### 5.2.1. Kết quả khảo sát các mô hình

Hình 5.1 ghi kết quả zero-shot của 12 mô hình trong Điều kiện A, tính trên 551 câu kiểm định ViBIRD. Nhóm đã loại 9 câu có giá trị lọc sai trong truy vấn chuẩn (mục 3.2). Thứ hạng của ba mô hình dẫn đầu vẫn giữ nguyên. Phụ lục B ghi cấu hình của từng mô hình.

![Hình 5.1. EX zero-shot của 12 mô hình trên tập kiểm định](../hinh/hinh-4-1-chon-mo-hinh-tune.png)

*Hình 5.1. EX zero-shot của 12 mô hình trên tập kiểm định*

Ba mô hình đạt EX trên 50%. Khoảng cách giữa Qwen3.5-9B ở vị trí thứ ba và Qwen3-8B ở vị trí thứ tư là 7,80 điểm phần trăm.

### 5.2.2. Lựa chọn mô hình cho các thực nghiệm tiếp theo

Nhóm chọn Qwen2.5-Coder-7B-Instruct (Qwen) và Gemma 4 E4B-it (Gemma) từ kết quả zero-shot trên hai tập kiểm định ViBIRD và ViSpider. ViSpider (hoadm/vispider) là bản dịch câu hỏi của Spider sang tiếng Việt, chỉ được dùng trong đợt khảo sát ban đầu để chọn mô hình và cách chọn ví dụ few-shot (Phụ lục A.6). Các kết quả khác trong báo cáo đều đo trên ViBIRD và bản tiếng Anh tương ứng. Hai mô hình này cũng dẫn đầu khi tính riêng trên 551 câu ViBIRD ở Hình 5.1.

Trên ViBIRD, EX của Qwen đạt 58,80%. Mô hình này trả lời đúng nhiều hơn Gemma 26 câu và nhiều hơn Qwen3.5-9B 33 câu. Hai chênh lệch đều có ý nghĩa thống kê theo kiểm định McNemar ($p=0{,}021$ và $p=0{,}003$). Gemma đạt EX 54,08%, hơn Qwen3.5-9B 7 câu ($p=0{,}534$), và dẫn đầu về tỷ lệ truy vấn thực thi thành công (96,19%). Gemma thuộc họ mô hình khác, giúp nhóm kiểm tra hiệu quả của SFT và PHTT trên cả hai họ.

## 5.3. THỰC NGHIỆM PHẢN HỒI THỰC THI

### 5.3.1. Lựa chọn cấu hình trên tập kiểm định

Để chọn cấu hình PHTT, nhóm ghi nhận EX, số lần gọi mô hình và số câu đúng bị sửa thành sai trên 551 câu kiểm định. Điều kiện kích hoạt, số lượt sửa và các loại gợi ý được khảo sát trong Điều kiện A. Hai bước cảnh báo và chẩn đoán được đánh giá với đầu vào D. Phụ lục A.5 lưu kết quả chi tiết.

Nửa trái Hình 5.2 đặt EX ở lần sinh đầu cạnh EX của những cấu hình mở rộng dần điều kiện gửi phản hồi. Cặp cột cuối bổ sung gợi ý lược đồ. Nửa phải cho thấy EX ứng với giới hạn từ 0 đến 4 lượt sửa.

![Hình 5.2. EX trên tập kiểm định theo cấu hình phản hồi (trái) và theo số vòng sửa tối đa (phải)](../hinh/hinh-4-2-thiet-ke-phan-hoi-tune.png)

*Hình 5.2. EX trên tập kiểm định theo cấu hình phản hồi (trái) và theo số vòng sửa tối đa (phải)*

Trong phép thử điều kiện kích hoạt, hai mô hình đạt EX cao nhất khi chỉ sửa truy vấn báo lỗi, quá hạn, trả về rỗng hoặc toàn `NULL` và có kèm gợi ý giá trị. Mở rộng vòng sửa sang mọi câu làm số lần gọi tăng từ khoảng 1,2 lên hơn 2 mỗi câu. So với điều kiện kích hoạt hẹp, EX giảm. Trong lượt sửa mọi câu, có 14 câu vốn đúng ở Qwen và 11 câu vốn đúng ở Gemma bị sửa thành sai.

Phần lớn mức tăng EX đến từ lượt sửa thứ nhất. Khi nâng giới hạn từ hai lên bốn lượt, Qwen chỉ trả lời đúng thêm một câu và EX của Gemma giữ nguyên. Nhóm chọn giới hạn hai lượt.

Cặp cột cuối Hình 5.2 lấy từ một lượt đối chứng riêng. Với gợi ý về tên bảng và tên cột, Qwen trả lời đúng thêm 9 câu, không làm sai câu nào ($p=0{,}004$). Số truy vấn cuối cùng báo lỗi không tìm thấy cột giảm từ 14 xuống 7. EX của Gemma gần như giữ nguyên. Nhóm gọi cấu hình có cả gợi ý giá trị và gợi ý lược đồ là PHTT cơ bản.

Ở lần sinh đầu trong Điều kiện A, 155/469 câu của Qwen và 187/475 câu của Gemma có truy vấn chạy được nhưng trả về đáp án sai. Quy tắc `zero_result` gắn cờ 22 câu sai và 3 câu đúng ở Qwen, 34 câu sai và 2 câu đúng ở Gemma. Quy tắc `vi_literal` gắn cờ 1 câu sai ở Qwen và 3 câu sai ở Gemma. Nhóm bỏ quy tắc kiểm tra phép chia số nguyên vì quy tắc này không gắn cờ câu nào. Với đầu vào D, thêm hai quy tắc cảnh báo vào PHTT cơ bản làm EX tăng 1,63 điểm phần trăm ở Qwen ($p=0{,}022$) và 2,72 điểm ở Gemma ($p=0{,}0015$).

Khi thêm chẩn đoán vào cấu hình đã có cảnh báo, Qwen đúng thêm 3 câu và Gemma đúng ít hơn 1 câu. Hai chênh lệch đều chưa có ý nghĩa thống kê. Nhóm giữ bước chẩn đoán để cung cấp cho mô hình nguyên nhân lỗi có thể xảy ra, với số lần gọi gần như giữ nguyên. Cấu hình đầy đủ ở Bảng 5.3 được dùng cho cả mô hình gốc và mô hình đã tinh chỉnh.

**Bảng 5.3.** Cấu hình PHTT được chọn cho thực nghiệm chính

| Thành phần | Cấu hình lựa chọn |
|:---|:---|
| Điều kiện gửi phản hồi | Lỗi, quá hạn, kết quả rỗng, toàn `NULL` hoặc có cảnh báo |
| Quy tắc cảnh báo | `zero_result` và `vi_literal` |
| Gợi ý | Giá trị và lược đồ |
| Chẩn đoán nguyên nhân | Có |
| Số lượt sửa tối đa | 2 |

### 5.3.2. Đóng góp của từng thành phần phản hồi

Nhóm kiểm tra mức đóng góp của từng thành phần trên cả 1.534 câu kiểm tra, với đầu vào D và giới hạn hai lượt sửa. Mỗi cấu hình PHTT trong Bảng 5.4 thêm một thành phần vào cấu hình ngay trước đó. Dòng few-shot dùng PHTT cơ bản với ba ví dụ ngẫu nhiên trong prompt ban đầu.

**Bảng 5.4.** EX và Soft F1 (%) theo thành phần phản hồi trên tập kiểm tra (mô hình gốc)

| Cấu hình | Qwen: EX | Qwen: Soft F1 | Gemma: EX | Gemma: Soft F1 | Lần gọi/câu |
|:---|:---:|:---:|:---:|:---:|:---:|
| Zero-shot | 46,28 | 49,38 | 54,24 | 56,88 | 1,00 |
| + Báo lỗi/rỗng | 48,70 (34/0) | 52,24 | 57,89 (56/0) | 61,00 | 1,23–1,29 |
| + Gợi ý giá trị | 49,87 (57/0) | 53,73 | 59,32 (79/0) | 62,67 | 1,21–1,30 |
| + Gợi ý lược đồ (PHTT cơ bản) | 50,59 (71/0) | 54,57 | 58,93 (73/0) | 62,32 | 1,21–1,30 |
| + Cảnh báo | 52,15 (89/0) | 56,09 | 61,34 (104/0) | 64,82 | 1,26–1,36 |
| **+ Chẩn đoán (PHTT đầy đủ)** | **52,28 (92/0)** | **56,20** | **61,54 (112/0)** | **65,08** | **1,27–1,36** |
| PHTT cơ bản + 3 ví dụ few-shot | 52,35 (113/86)\* | 56,14 | 56,98 (64/94)\* | 60,34 | 1,23–1,30 |

*Hai số trong ngoặc là số câu chuyển từ sai sang đúng và từ đúng sang sai so với lần sinh đầu của cùng lượt chạy. Mỗi cấu hình là một lượt chạy riêng, nên lần sinh đầu có thể lệch nhẹ so với dòng zero-shot. \*So với PHTT cơ bản, ghép theo từng câu. Cột cuối ghi khoảng dao động giữa hai mô hình.*

Thông báo lỗi hoặc kết quả rỗng đem lại mức tăng lớn nhất trong các bước, với 34 câu được sửa đúng ở Qwen và 56 câu ở Gemma. Gợi ý giá trị nâng EX thêm 1,17 và 1,43 điểm phần trăm. Sau khi thêm cảnh báo vào PHTT cơ bản, Qwen đúng thêm 24 câu và Gemma thêm 37 câu. Chênh lệch do gợi ý lược đồ và chẩn đoán chưa có ý nghĩa thống kê ($p>0{,}05$). Trong mỗi lượt chạy chỉ dùng PHTT, các câu đúng ban đầu vẫn đúng sau vòng sửa. Soft F1 biến động cùng chiều với EX qua các mức phản hồi.

Khi thêm few-shot vào PHTT cơ bản, EX của Qwen tăng từ 50,59% lên 52,35%. Mức tăng chưa có ý nghĩa thống kê ($p=0{,}065$). Ở Gemma, EX giảm từ 58,93% xuống 56,98% ($p=0{,}021$). So với PHTT cơ bản, việc thêm ví dụ làm đổi kết quả theo cả hai chiều ở mỗi mô hình.

### 5.3.3. Các trường hợp PHTT sửa được

Vòng sửa được kích hoạt ở 419 câu với Qwen và 309 câu với Gemma. Trong đó, Qwen sửa đúng 92/418 câu sai ban đầu (22,0%) và Gemma sửa đúng 112/307 câu sai ban đầu (36,5%).

Mỗi cặp cột trong Hình 5.3 biểu thị tỷ lệ sửa đúng trong một nhóm trạng thái ở lần thử đầu tiên. Nhóm quá hạn có 1 câu ở Qwen và 7 câu ở Gemma nên chỉ được ghi trong Bảng C.3.

![Hình 5.3. Tỷ lệ câu sai được PHTT sửa đúng theo trạng thái lần thử đầu](../hinh/hinh-4-6-sua-theo-trang-thai.png)

*Hình 5.3. Tỷ lệ câu sai được PHTT sửa đúng theo trạng thái lần thử đầu*

Gemma có tỷ lệ sửa đúng cao hơn Qwen ở cả bốn nhóm trong hình. Cả hai mô hình đạt tỷ lệ cao nhất ở nhóm trả về toàn `NULL`, với 15/29 câu ở Gemma và 9/35 câu ở Qwen. Tỷ lệ thấp nhất của Qwen trong bốn nhóm là 24/128 câu ở nhóm kết quả rỗng. Cảnh báo giúp vòng sửa xử lý thêm một nhóm truy vấn đã chạy thành công, trong đó Qwen sửa đúng 16 câu và Gemma sửa đúng 26 câu. Không có câu quá hạn nào được sửa đúng.

## 5.4. THỰC NGHIỆM TINH CHỈNH CÓ GIÁM SÁT

### 5.4.1. Cấu hình huấn luyện

Hiệu quả của SFT được đo trên truy vấn sinh ở lần đầu, trước khi gửi bất kỳ phản hồi thực thi nào. Qwen và Gemma dùng chung cấu hình huấn luyện ở Bảng 5.5. Mục 4.2.2 giải thích cách gắn LoRA, che nhãn và tính hàm mất mát.

**Bảng 5.5.** Cấu hình huấn luyện LoRA dùng chung cho Qwen và Gemma

| Nhóm | Tham số | Giá trị |
|:---|:---|:---|
| Mô hình và LoRA | Trọng số mô hình gốc | BF16, không lượng tử hóa, giữ cố định khi huấn luyện |
|  | Lớp gắn LoRA | `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj` |
|  | Hạng $r$, hệ số $\alpha$, dropout | 16, 32, 0,05 |
|  | Số tham số được huấn luyện | 40,37 triệu (0,53%) ở Qwen, 34,88 triệu (0,44%) ở Gemma |
| Tối ưu | Bộ tối ưu | AdamW với $\beta_1=0{,}9$, $\beta_2=0{,}999$, $\epsilon=10^{-8}$ |
|  | Tốc độ học tối đa | $10^{-4}$ |
|  | Lịch tốc độ học | Tăng tuyến tính trong 31 bước đầu (3% số bước), sau đó giảm về 0 theo hàm cosine |
|  | Weight decay | 0,01 |
|  | Cắt gradient | Chuẩn $\ell_2$ tối đa bằng 1 |
| Dữ liệu và lô | Số mẫu huấn luyện | 8.162, xáo trộn lại ở mỗi epoch |
|  | Kích thước lô | 1 mẫu mỗi lô nhỏ, tích lũy gradient qua 16 lô nhỏ cho mỗi lần cập nhật |
|  | Độ dài chuỗi tối đa | 16.384 token, không cắt bớt và không ghép nhiều mẫu vào một chuỗi |
|  | Token tính hàm mất mát | Chỉ các token của câu trả lời SQL và token kết thúc lượt |
| Lịch huấn luyện | Số epoch | 2 |
|  | Số bước cập nhật | 511 bước mỗi epoch, tổng cộng 1.022 bước |
|  | Đánh giá hàm mất mát | Trên 551 câu của tập kiểm định, trước khi huấn luyện, sau mỗi 100 bước và ở cuối mỗi epoch (13 lần) |
|  | Lưu checkpoint | Sau mỗi 50 bước để chạy tiếp khi bị gián đoạn, chỉ giữ 2 bản gần nhất. Checkpoint cuối mỗi epoch (bước 511 và 1.022) được giữ lại để đánh giá |
| Môi trường | Độ chính xác số và bộ nhớ | BF16, gradient checkpointing |
|  | Phần cứng | Một GPU NVIDIA A100 80 GB |
|  | Thư viện | PyTorch 2.9.1. Qwen dùng Transformers 4.57.6 và PEFT 0.17.1, Gemma dùng Transformers 5.24.1 và PEFT 0.22.0 |
|  | Hạt giống ngẫu nhiên | 42 |

*Mỗi epoch có 8.162 = 510 × 16 + 2 mẫu, nên lần cập nhật cuối của mỗi epoch chỉ gồm 2 mẫu. Gemma cần Transformers 5 nên dùng phiên bản thư viện khác với Qwen.*

Sau khi huấn luyện, nhóm chọn checkpoint cuối epoch có EX cao hơn trên tập kiểm định rồi thử $\alpha=16$ và $\alpha=32$ khi suy luận (mục 4.5.1).

### 5.4.2. Quá trình huấn luyện

Qwen cần 4,92 giờ huấn luyện và dùng tối đa 24,35 GiB bộ nhớ GPU. Gemma cần 8,04 giờ và dùng tối đa 24,55 GiB. Trong mỗi epoch, Qwen xử lý khoảng 18,8 triệu token đầu vào, với 466.795 token được tính vào hàm mất mát. Gemma dùng bộ tách token khác nên hai con số tương ứng là khoảng 20,6 triệu và 521.121 token.

Hình 5.4 theo dõi NLL trung bình trên mỗi token đáp án qua các bước cập nhật. Nửa trái vẽ giá trị ở từng bước bằng đường mảnh và trung bình trượt của tối đa 25 bước gần nhất bằng đường đậm. Nửa phải chỉ ghi những lần đánh giá trên tập kiểm định. Đường nét đứt đánh dấu cuối epoch thứ nhất.

![Hình 5.4. Hàm mất mát trên tập huấn luyện và tập kiểm định theo bước cập nhật](../hinh/hinh-4-5-loss-sft.png)

*Hình 5.4. Hàm mất mát trên tập huấn luyện và tập kiểm định theo bước cập nhật*

Hàm mất mát trên tập huấn luyện giảm ở cả hai mô hình. Trên tập kiểm định, Gemma bắt đầu ở khoảng 0,7, so với khoảng 0,2 của Qwen, rồi giảm mạnh trong 100 bước đầu. Giá trị kiểm định thấp nhất nằm ở bước 100 với Qwen và bước 300 với Gemma. Sang epoch thứ hai, hàm mất mát trên tập kiểm định tăng nhẹ. Nhóm dùng EX để chọn checkpoint vì EX đo kết quả thực thi của cả truy vấn, còn hàm mất mát đo dự đoán từng token của câu trả lời chuẩn.

### 5.4.3. Lựa chọn checkpoint và hệ số LoRA

**a. Lựa chọn checkpoint**

Nhóm dùng chính truy vấn đầu tiên do mỗi checkpoint sinh ra với $\alpha=32$ để tính EX trên 551 câu kiểm định.

**Bảng 5.6.** EX (%) của hai checkpoint cuối epoch trên tập kiểm định

| Mô hình | Bước 511 | Bước 1.022 | Checkpoint được chọn |
|:---|---:|---:|---:|
| Qwen | **64,25** | 64,07 | 511 |
| Gemma | 56,62 | **58,98** | 1.022 |

Ở bước 511, Qwen trả lời đúng 354 câu, nhiều hơn bước 1.022 một câu. Gemma có thêm 13 câu đúng sau epoch thứ hai, từ 312 lên 325 (2,36 điểm phần trăm). Ở Gemma, checkpoint cuối epoch thứ hai có EX cao hơn và hàm mất mát kiểm định lớn hơn.

**b. Lựa chọn hệ số LoRA khi suy luận**

Với checkpoint đã chọn, nhóm giữ nguyên các ma trận LoRA trong lúc so sánh hai giá trị $\alpha$ (Bảng 5.7).

**Bảng 5.7.** EX (%) trên tập kiểm định theo hệ số LoRA khi suy luận

| Mô hình | Checkpoint | $\alpha=16$ | $\alpha=32$ | $\alpha$ được chọn |
|:---|---:|---:|---:|---:|
| Qwen | 511 | 64,07 | **64,43** | 32 |
| Gemma | 1.022 | **60,44** | 59,17 | 16 |

*Bảng 5.6 và Bảng 5.7 sử dụng hai lượt chạy độc lập. Với $\alpha=32$, số câu đúng của Qwen ở hai lượt lần lượt là 354 và 355, còn của Gemma là 325 và 326. Nhóm chỉ so sánh hai giá trị $\alpha$ trong cùng lượt chạy.*

Qwen đạt 355 câu đúng với $\alpha=32$, hơn 2 câu so với $\alpha=16$ ($p=0{,}860$). Gemma đạt 333 câu đúng với $\alpha=16$, hơn 7 câu so với $\alpha=32$ ($p=0{,}382$). Chưa có chênh lệch nào đạt ý nghĩa thống kê. Nhóm chọn hệ số có EX cao hơn quan sát được ở từng mô hình.

Qwen dùng checkpoint 511 với $\alpha=32$ và Gemma dùng checkpoint 1.022 với $\alpha=16$. Các lựa chọn này áp dụng cho cả SFT riêng và SFT + PHTT trong mục 5.5.

## 5.5. SO SÁNH CÁC CẤU HÌNH TRÊN TẬP KIỂM TRA

### 5.5.1. Kết quả chính

Các kết quả ở Bảng 5.8 dùng cùng 1.534 câu kiểm tra và đầu vào D. Nhóm đánh giá bốn cấu hình zero-shot, PHTT, SFT và SFT + PHTT, cùng hai đối chứng few-shot và tự xem lại (mục 5.1.4). Hai lượt có PHTT dùng chung cấu hình phản hồi ở Bảng 5.3.

**Bảng 5.8.** Kết quả của các cấu hình trên tập kiểm tra

| Mô hình | Cấu hình | EX (%) | KTC 95% của EX | Soft F1 (%) | Thực thi thành công (%) | Lần gọi/câu | Token/câu |
|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| Qwen | Zero-shot | 46,28 | 43,80–48,79 | 49,38 | 88,20 | 1,00 | 1.975 |
|  | Few-shot | 46,61 | 44,13–49,11 | 49,57 | 86,31 | 1,00 | 2.336 |
|  | Tự xem lại | 45,37 | 42,89–47,87 | 48,41 | 88,66 | 2,22 | 4.669 |
|  | PHTT | 52,28 | 49,78–54,77 | 56,20 | 98,31 | 1,36 | 2.756 |
|  | SFT | 53,46 | 50,95–55,94 | 56,12 | 94,33 | 1,00 | 1.972 |
|  | **SFT + PHTT** | **58,02** | 55,53–60,46 | **61,28** | **98,63** | 1,25 | 2.528 |
| Gemma | Zero-shot | 54,24 | 51,74–56,72 | 56,88 | 94,59 | 1,00 | 2.137 |
|  | Few-shot | 51,43 | 48,93–53,93 | 54,03 | 94,39 | 1,00 | 2.516 |
|  | Tự xem lại | 55,80 | 53,31–58,27 | 58,38 | 97,26 | 2,25 | 5.049 |
|  | PHTT | 61,54 | 59,08–63,94 | 65,08 | 99,35 | 1,27 | 2.807 |
|  | SFT | 57,56 | 55,07–60,01 | 59,85 | 96,41 | 1,00 | 2.122 |
|  | **SFT + PHTT** | **63,89** | 61,45–66,25 | **66,77** | **99,67** | 1,22 | 2.650 |

*KTC 95% là khoảng tin cậy Wilson. Few-shot dùng 3 ví dụ ngẫu nhiên. Số token gồm cả đầu vào và đầu ra của mọi lần gọi, tính theo tokenizer của từng mô hình. Lượt few-shot của Qwen chưa lưu Soft F1 nên nhóm chấm lại các truy vấn đã lưu theo cùng giới hạn thời gian. EX và tỷ lệ thực thi thành công không thay đổi.*

SFT + PHTT cho EX cao nhất ở cả hai mô hình, với 890 câu đúng ở Qwen và 980 câu đúng ở Gemma. Trong các lượt chỉ dùng một phương pháp, SFT cho EX cao hơn PHTT ở Qwen (53,46% so với 52,28%). Gemma đạt kết quả theo thứ tự ngược lại (57,56% so với 61,54%). So với zero-shot, EX khi kết hợp tăng 11,73 điểm phần trăm ở Qwen và 9,65 điểm ở Gemma. Cả hai mức tăng đều nhỏ hơn tổng của hai mức tăng riêng lẻ (13,17 và 10,62 điểm).

Thứ tự theo Soft F1 trùng với thứ tự theo EX, ngoại trừ hai cấu hình SFT và PHTT ở Qwen. SFT xếp trên về EX và xếp dưới về Soft F1 (56,12% so với 56,20%).

PHTT đưa tỷ lệ thực thi thành công lên trên 98% ở cả hai mô hình. SFT cũng giảm số truy vấn không thực thi thành công, từ 181 xuống 87 ở Qwen và từ 83 xuống 55 ở Gemma. Số truy vấn chạy được nhưng trả về đáp án sai giảm ít hơn, từ 643 xuống 627 ở Qwen và từ 619 xuống 596 ở Gemma.

EX của cả hai đối chứng đều thấp hơn PHTT. Tự xem lại cần khoảng 2,2 lần gọi mỗi câu. Trong lượt này Qwen đổi 16 câu từ sai sang đúng và 29 câu từ đúng sang sai, nên EX thấp hơn zero-shot. Ở Gemma, hai số tương ứng là 45 và 21. Tự xem lại khác PHTT ở cả điều kiện kích hoạt lẫn thông tin gửi cho mô hình. Phụ lục C.1 ghi một phép đối chứng ở Điều kiện A, trong đó nhóm giữ nguyên điều kiện kích hoạt và chỉ thay nội dung phản hồi.

Few-shot cho EX gần zero-shot trên Qwen (46,61% so với 46,28%). Trên Gemma, EX giảm từ 54,24% xuống 51,43% ($p=0{,}002$).

### 5.5.2. Sửa đúng và làm sai

Mỗi hàng của Hình 5.5 ghép kết quả của hai cấu hình trên cùng 1.534 câu. Thanh bên phải đếm câu chuyển từ sai sang đúng, thanh đỏ bên trái đếm chiều ngược lại. Lấy hiệu hai số đếm, chia cho 1.534 rồi nhân 100 cho ra chênh lệch EX tính bằng điểm phần trăm.

![Hình 5.5. Số câu sửa đúng và làm sai qua từng bước chuyển trên tập kiểm tra](../hinh/ch5-chuyen-doi.png)

*Hình 5.5. Số câu sửa đúng và làm sai qua từng bước chuyển trên tập kiểm tra*

Sau PHTT, không có câu nào vốn đúng chuyển thành sai trong các lượt chạy được xét. Ở mô hình gốc, vòng sửa giữ đúng kết quả của cả 1 câu vốn đúng được kích hoạt ở Qwen và 2 câu tương ứng ở Gemma. PHTT sửa đúng 92 câu với Qwen gốc và 112 câu với Gemma gốc. Trên mô hình đã tinh chỉnh, PHTT sửa đúng 70/310 câu sai được kích hoạt ở Qwen (22,6%) và 97/267 câu ở Gemma (36,3%). Hai tỷ lệ gần với mức quan sát được ở mô hình gốc (mục 5.3.3).

Khi chỉ thêm SFT vào zero-shot, Qwen có 219 câu đổi sang đúng và 109 câu đổi sang sai. Gemma có 126 câu đổi sang đúng và 75 câu đổi sang sai. Trong số câu mà SFT sửa đúng, truy vấn của mô hình gốc đã trả về dữ liệu ở 128 câu với Qwen và 74 câu với Gemma. SFT thay đổi kết quả cả ở nhóm truy vấn chạy được nhưng đáp án sai, đồng thời có thể tạo ra lỗi mới thuộc nhóm này (mục 5.6.1). Khi thêm SFT vào cấu hình PHTT, 118 câu vốn đúng của Qwen và 70 câu vốn đúng của Gemma chuyển sang sai.

So với SFT riêng, cấu hình kết hợp giảm số câu vốn đúng ở zero-shot bị làm sai từ 109 xuống 98 ở Qwen và từ 75 xuống 52 ở Gemma. Như vậy, PHTT khôi phục được 11 câu đúng ban đầu ở Qwen và 23 câu ở Gemma mà SFT đã làm sai. Các bước chuyển trong hình đều có ý nghĩa thống kê theo kiểm định McNemar ($p\le 0{,}0082$).

### 5.5.3. Kết quả theo độ khó

Hình 5.6 dùng ba mức độ khó của BIRD. Trong mỗi nhóm, các thanh lần lượt là zero-shot, PHTT, SFT và SFT + PHTT. Màu xám chỉ zero-shot, xanh dương chỉ Qwen và xanh lá chỉ Gemma. Thanh gạch chéo chỉ SFT, còn màu đậm chỉ cấu hình kết hợp.

![Hình 5.6. EX theo độ khó của câu hỏi ở bốn cấu hình](../hinh/ch5-do-kho.png)

*Hình 5.6. EX theo độ khó của câu hỏi ở bốn cấu hình*

SFT + PHTT dẫn đầu ở cả ba nhóm độ khó của Gemma và ở hai nhóm dễ, trung bình của Qwen. Ở nhóm khó của Qwen, cấu hình kết hợp đạt 40,69%, thấp hơn PHTT riêng 2 câu (42,07%). So với zero-shot, SFT giúp Qwen đúng thêm 61 câu dễ, 45 câu trung bình và 4 câu khó. Riêng ở nhóm khó, PHTT giúp Qwen đúng thêm 12 câu. Với Gemma, PHTT có EX cao hơn SFT ở cả ba nhóm.

So với zero-shot, cấu hình kết hợp tăng EX nhiều nhất ở nhóm trung bình, thêm 15,52 điểm phần trăm ở Qwen và 11,42 điểm ở Gemma. Nhóm khó có 145 câu, nên chỉ một câu đúng thêm cũng đổi EX khoảng 0,69 điểm phần trăm.

Mức tăng sau SFT cũng thay đổi theo cơ sở dữ liệu. Với `thrombosis_prediction`, EX tăng 22,09 điểm phần trăm ở Qwen và 6,75 điểm ở Gemma. Qwen giảm 0,63 điểm trên `student_club`. Gemma giảm 4,72 điểm trên `financial`.

### 5.5.4. Chi phí suy luận

Hình 5.7 đặt sáu cấu hình trên hai trục. Trục dọc biểu thị EX, trục ngang biểu thị số token trung bình mỗi câu. Few-shot và tự xem lại được đánh dấu bằng các điểm rỗng.

![Hình 5.7. EX và số token trung bình mỗi câu của các cấu hình](../hinh/ch5-chi-phi.png)

*Hình 5.7. EX và số token trung bình mỗi câu của các cấu hình*

SFT + PHTT có EX cao hơn PHTT riêng và dùng ít hơn 228 token mỗi câu ở Qwen, 157 token ở Gemma. Sau SFT, số câu kích hoạt vòng sửa giảm từ 419 xuống 311 ở Qwen và từ 309 xuống 268 ở Gemma. Khi dùng SFT riêng, cả hai mô hình vẫn chỉ cần một lần gọi mỗi câu như zero-shot. Số token lần lượt giảm từ 1.975 xuống 1.972 ở Qwen và từ 2.137 xuống 2.122 ở Gemma.

So với zero-shot, PHTT tăng số token khoảng 40% ở Qwen và 31% ở Gemma, với khoảng 27% và 20% câu hỏi kích hoạt vòng sửa. Tự xem lại dùng nhiều token nhất, ở mức 4.669 và 5.049 token mỗi câu. Thêm ví dụ vào prompt của few-shot tốn thêm khoảng 360–380 token mỗi câu, với thay đổi EX khác nhau giữa hai mô hình.

Xét số token khi suy luận, SFT riêng cần ít nhất. Cấu hình kết hợp đạt EX cao nhất. Để so sánh chi phí đầy đủ, cần tính cả lượt huấn luyện ban đầu cho hai cấu hình có SFT (mục 5.4.2).

## 5.6. PHÂN TÍCH VÀ THẢO LUẬN

### 5.6.1. Lỗi im lặng và các truy vấn còn sai

Mỗi thanh trong Hình 5.8 phân 1.534 câu thành bốn nhóm theo kết quả của vòng sửa. Hai nhóm câu đúng là đúng ngay ở lần sinh đầu và đúng sau khi sửa. Hai nhóm câu sai là câu đã sửa nhưng vẫn sai và câu sai không kích hoạt vòng sửa (lỗi im lặng). Qwen-SFT và Gemma-SFT chỉ các mô hình sau tinh chỉnh.

![Hình 5.8. Phân bố kết quả trước và sau vòng sửa ở mô hình gốc và mô hình SFT](../hinh/hinh-4-10-nhom-loi.png)

*Hình 5.8. Phân bố kết quả trước và sau vòng sửa ở mô hình gốc và mô hình SFT*

Sau SFT, tỷ lệ câu đúng ngay ở lần đầu tăng. Tỷ lệ câu đã sửa nhưng vẫn sai giảm từ 21,2% xuống 15,7% ở Qwen và từ 12,7% xuống 11,1% ở Gemma. Tỷ lệ lỗi im lặng vẫn quanh 25–26% ở cả bốn cấu hình trong hình.

Số lỗi im lặng giảm từ 406 xuống 404 ở Qwen và từ 395 xuống 384 ở Gemma. Theo kiểm định McNemar, hai thay đổi đều chưa có ý nghĩa thống kê ($p=0{,}955$ và $p=0{,}455$). Hình C.1 cho thấy số lỗi mới gần bù hết số lỗi được loại bỏ. Ở Qwen, 156 câu rời nhóm lỗi im lặng và 154 câu gia nhập nhóm này, trong đó có 71 câu vốn đúng ở lần đầu. Ở Gemma, 95 câu rời nhóm và 84 câu gia nhập, trong đó có 44 câu vốn đúng ở lần đầu.

Ngay cả khi sửa đúng mọi câu mà hệ thống yêu cầu sửa, PHTT vẫn để lại các lỗi im lặng. Với điều kiện kích hoạt hiện tại, EX vì thế có mức trần bằng 100% trừ tỷ lệ lỗi im lặng. Mức trần của Qwen là 73,53% với mô hình gốc và 73,66% sau SFT. Hai mức tương ứng của Gemma là 74,25% và 74,97%. Để vượt mức trần này, hệ thống cần phát hiện thêm câu sai trong nhóm truy vấn chạy được và trả về kết quả trông hợp lý.

Sau PHTT trên mô hình gốc, Qwen còn sai 732 câu và Gemma còn sai 590 câu (Bảng C.4). Gần một nửa trong số đó có số dòng và số cột khớp với đáp án, cụ thể là 351 câu ở Qwen và 282 câu ở Gemma. Chỉ dựa vào kích thước kết quả sẽ khó phát hiện các câu chọn nhầm cột, thực thể hoặc điều kiện lọc.

Trong nhóm câu sai, Soft F1 trung bình là 8,6% ở Qwen và 10,2% ở Gemma. Khoảng ba phần tư số câu sai có Soft F1 bằng 0. Trong 123 câu có truy vấn chuẩn chứa truy vấn con lồng nhau, Qwen còn sai 78 câu (63,4%) và Gemma còn sai 68 câu (55,3%).

### 5.6.2. So sánh câu hỏi tiếng Việt và tiếng Anh

Nhóm ghép 1.534 câu hỏi tiếng Việt với các câu gốc tiếng Anh. Mỗi bản dùng câu hỏi và kiến thức ngoài bằng ngôn ngữ tương ứng, trên cùng cơ sở dữ liệu, lược đồ và truy vấn chuẩn. Phép so sánh ở Hình 5.9 dùng PHTT cơ bản cho cả hai bản vì đây là cấu hình đã chạy trên câu hỏi tiếng Anh. Mỗi cặp cột ứng với một cấu hình và một ngôn ngữ.

![Hình 5.9. EX với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra (PHTT cơ bản)](../hinh/hinh-4-8-viet-anh.png)

*Hình 5.9. EX với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra (PHTT cơ bản)*

EX trên bản tiếng Anh cao hơn ở cả hai mô hình. Ở lần sinh đầu, chênh lệch là 6,45 điểm phần trăm với Qwen và 2,61 điểm với Gemma. Sau PHTT cơ bản, EX tăng ở cả hai bản. Khoảng cách nới lên 7,17 điểm ở Qwen và thu lại còn 2,28 điểm ở Gemma. Cả bốn chênh lệch giữa hai ngôn ngữ đều có ý nghĩa thống kê ($p<0{,}014$). EX của bản tiếng Việt ở đây lấy từ lượt chạy PHTT cơ bản, nên có sai khác nhỏ so với lượt chạy ở Bảng 5.8.

Ở các lượt chạy trong Điều kiện A, prompt chưa chứa mô tả cột. Trên lần sinh đầu, bản tiếng Việt có ít hơn bản tiếng Anh 78 câu đúng ở Qwen và 49 câu ở Gemma. Phần lớn chênh lệch nằm ở nhóm truy vấn có dấu hiệu lỗi. Số câu sai vì truy vấn báo lỗi, quá hạn, trả về rỗng hoặc toàn `NULL` tăng tương ứng 66 câu và 34 câu ở bản tiếng Việt.

Một lỗi quan sát được là mô hình đưa chuỗi tiếng Việt vào truy vấn SQL. Chẳng hạn, mô hình trả về nhãn `'Có'` và `'Không'`, còn truy vấn chuẩn trả về `'YES'` và `'NO'`. Ở một câu khác, mô hình dùng điều kiện `A3 = 'Đông Bohemia'` cho giá trị được lưu là `'east Bohemia'`.

Các truy vấn như vậy thường vẫn chạy được. Trong Điều kiện A, Qwen sinh 29 truy vấn chứa chuỗi tiếng Việt và Gemma sinh 26 truy vấn. PHTT cơ bản chỉ kích hoạt ở 8 và 10 trường hợp tương ứng. Một truy vấn đếm còn có thể trả về một dòng chứa giá trị 0 khi điều kiện lọc không khớp. Các quan sát này dẫn đến quy tắc cảnh báo `zero_result` và `vi_literal` (mục 4.4.1).

### 5.6.3. So sánh với các công trình liên quan

Bản ViBIRD dùng để kiểm tra chia sẻ cơ sở dữ liệu và truy vấn chuẩn với BIRD dev. Bảng 5.9 đặt kết quả của đề tài cạnh số liệu đã công bố trên BIRD dev để tham khảo. Dinh và Tran (2026) nghiên cứu ViBIRD với trọng tâm là cách chọn ví dụ few-shot.

**Bảng 5.9.** So sánh với một số công trình trên BIRD dev

| Công trình | Mô hình | Câu hỏi | EX (%) |
|:---|:---|:---:|:---:|
| BIRD (Li et al., 2023) | GPT-4 | Anh | 46,35 |
| DIN-SQL (Pourreza & Rafiei, 2023) | GPT-4 | Anh | 50,72 |
| DAIL-SQL (Gao et al., 2024) | GPT-4 | Anh | 54,76 |
| CodeS (Li et al., 2024) | CodeS-7B | Anh | 57,17 |
| SQL-R1 (Ma et al., 2025) | Qwen2.5-Coder-14B | Anh | 67,10 |
| Arctic-Text2SQL-R1 (Yao et al., 2025) | Mô hình mở 32B | Anh | 70,47 |
| **Ours** (PHTT cơ bản) | Qwen2.5-Coder-7B | Anh | 57,76 |
| **Ours** (PHTT cơ bản) | Gemma 4 E4B | Anh | 61,21 |
| **Ours** (SFT + PHTT) | Qwen2.5-Coder-7B | Việt | 58,02 |
| **Ours** (SFT + PHTT) | Gemma 4 E4B | Việt | **63,89** |

*Kết quả của các công trình khác là số liệu đã công bố, dùng câu hỏi tiếng Anh. Với câu hỏi tiếng Anh, đề tài chỉ chạy PHTT cơ bản (mục 5.6.2).*

Trên bản tiếng Anh, PHTT cơ bản đạt EX 57,76% ở Qwen và 61,21% ở Gemma. Hai mức này cao hơn số liệu của các phương pháp dùng GPT-4 và CodeS trong bảng, đồng thời thấp hơn số liệu của hai mô hình 14B và 32B huấn luyện bằng học tăng cường. Trên bản tiếng Việt, SFT + PHTT đạt 58,02% ở Qwen và 63,89% ở Gemma.

Các số liệu giữa các công trình dùng để tham khảo vì mô hình nền, cách đưa lược đồ vào prompt và số lần gọi mô hình khác nhau. Nhóm dựa vào các phép so sánh cùng điều kiện ở mục 5.5 để đánh giá mức đóng góp của SFT và PHTT.

### 5.6.4. Hạn chế của thực nghiệm

Kết quả đầy đủ chỉ có cho Qwen và Gemma trong số 12 mô hình khảo sát. Trên tập kiểm định, Qwen dẫn trước ở chế độ zero-shot trong Điều kiện A (58,80% so với 54,08%). Với đầu vào D, EX của lần sinh đầu ở Qwen vẫn cao hơn Gemma (57,53–58,26% so với 52,99–53,36%, Bảng A.5). Sang tập kiểm tra, Gemma trả lời đúng nhiều hơn Qwen 122 câu (54,24% so với 46,28%). Gemma dẫn ở 9/11 cơ sở dữ liệu với zero-shot và cả 11 cơ sở dữ liệu với PHTT.

Thứ hạng đổi chiều giữa hai tập ngay cả khi cùng dùng đầu vào D và cùng phần cứng. Tập kiểm định có 7 cơ sở dữ liệu, tập kiểm tra có 11, và hai tập không dùng chung cơ sở dữ liệu nào. Kết quả xếp hạng trên 551 câu kiểm định ViBIRD vì vậy cần được kiểm chứng trên các cơ sở dữ liệu mới.

Toàn bộ câu hỏi kiểm tra do mô hình mở dịch. Trong tập kiểm định, 23% câu hỏi do người dịch (mục 3.3). Sai sót trong bản dịch câu hỏi hoặc kiến thức ngoài có thể làm giảm EX của bản tiếng Việt. Phép so sánh ở mục 5.6.2 chưa tách được ảnh hưởng của chất lượng bản dịch khỏi chênh lệch quan sát giữa hai bản.

Phân tích lỗi trên tập kiểm tra ở Điều kiện A đã gợi ý hai quy tắc cảnh báo (mục 5.6.2). Nhóm chọn cấu hình trên tập kiểm định. Cần đo lại hiệu quả của các quy tắc này trên các cơ sở dữ liệu mới.

EX đánh giá kết quả thực thi trên dữ liệu hiện có (mục 2.5.1). Hai truy vấn khác nghĩa có thể tình cờ trả về cùng một kết quả, nên EX có thể cao hơn tỷ lệ truy vấn đúng về nghĩa.

Hai lượt chạy độc lập có thể sinh truy vấn đầu tiên khác nhau. Một số lựa chọn checkpoint và hệ số LoRA chỉ hơn nhau vài câu đúng trên tập kiểm định. Các giá trị $p$ được báo cáo cho từng phép so sánh và chưa hiệu chỉnh cho nhiều phép kiểm định.

Số lần gọi và số token ước lượng lượng xử lý của mô hình. Độ trễ phản hồi và chi phí triển khai còn phụ thuộc vào thời gian chạy SQL và các yếu tố khác. Do mỗi mô hình có bộ tách token riêng, số token thích hợp nhất để so sánh các cấu hình của cùng một mô hình.
