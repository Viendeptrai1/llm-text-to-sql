# CHƯƠNG 1: TỔNG QUAN LÝ THUYẾT

## 1.1. GIỚI THIỆU

### 1.1.1. Bài toán Text-to-SQL tiếng Việt

Cho một câu hỏi tiếng Việt, lược đồ của một cơ sở dữ liệu và có thể thêm một đoạn *kiến thức ngoài* giải thích quy ước lưu dữ liệu. Yêu cầu viết truy vấn SQL có kết quả trả lời câu hỏi. Chẳng hạn, với câu hỏi về các trường học trực tuyến ở Bảng 1.1, truy vấn đúng trả về 4.

**Bảng 1.1.** Một mẫu Text-to-SQL tiếng Việt trong ViBIRD (cơ sở dữ liệu california_schools)

| Thành phần | Nội dung |
|:---|:---|
| Câu hỏi | Có bao nhiêu trường có điểm trung bình môn Toán lớn hơn 400 trong kỳ SAT và chỉ là trường học trực tuyến? |
| Kiến thức ngoài | Chỉ là trường học trực tuyến ám chỉ `Virtual = 'F'` |
| Lược đồ rút gọn | `satscores(cds, AvgScrMath, ...), schools(CDSCode, School, Virtual, ...)` |
| Truy vấn chuẩn | `SELECT COUNT(DISTINCT T2.School) FROM satscores AS T1 INNER JOIN schools AS T2 ON T1.cds = T2.CDSCode WHERE T2.Virtual = 'F' AND T1.AvgScrMath > 400` |
| Kết quả | 4 |

Để viết được truy vấn này, mô hình cần tìm:

- Bảng và cột: “Điểm trung bình môn Toán” là cột `AvgScrMath` của bảng `satscores`, còn hình thức học là cột `Virtual` của bảng `schools`. Việc này gọi là *liên kết lược đồ* (schema linking).
- Giá trị: cột `Virtual` lưu các mã `'F'`, `'N'`, `'P'`. Kiến thức ngoài cho biết trường chỉ dạy trực tuyến có mã `'F'`. Việc này gọi là *khớp giá trị* (value grounding).
- Cách ghép các phần: điểm và hình thức học nằm ở hai bảng, nên phải nối hai bảng qua mã trường `cds = CDSCode`, lọc theo cả hai điều kiện, rồi đếm số tên trường khác nhau.

Sai một trong ba phần thì kết quả có thể sai. Nếu quên điều kiện `Virtual = 'F'`, truy vấn trả về 973 trường thay vì 4. Nếu viết `Virtual = 'Trực tuyến'`, truy vấn trả về 0.

### 1.1.2. Các cách tiếp cận và lựa chọn của đề tài

Xét hai truy vấn sai ở cuối mục 1.1.1: một truy vấn trả về 0, một truy vấn trả về 973. Có thể can thiệp ở ba thời điểm: trước khi mô hình viết SQL (thêm ví dụ vào prompt), sau khi viết (cho mô hình xem lại hoặc chạy thử rồi sửa), hoặc từ khâu huấn luyện (SFT, học tăng cường). Ưu điểm và hạn chế của từng cách được so sánh ở Bảng 1.2.

**Bảng 1.2.** Các cách cải thiện kết quả Text-to-SQL và vai trò trong đề tài

| Cách tiếp cận | Cách thực hiện | Ưu điểm | Hạn chế | Vai trò trong đề tài |
|:---|:---|:---|:---|:---|
| Few-shot | Thêm các cặp câu hỏi và SQL mẫu vào prompt | Không cần huấn luyện | Prompt dài hơn, kết quả phụ thuộc vào ví dụ được chọn | Đối chứng |
| Tự xem lại truy vấn | Mô hình đọc lại và sửa câu SQL vừa viết | Không cần huấn luyện | Mô hình không biết truy vấn chạy ra kết quả gì | Đối chứng |
| Phản hồi thực thi (PHTT) | Chạy thử truy vấn rồi gửi lỗi và gợi ý để mô hình sửa | Dùng thông tin từ chính cơ sở dữ liệu, không cần huấn luyện | Bỏ qua lỗi im lặng | Phương pháp trọng tâm |
| Tinh chỉnh có giám sát (SFT) | Huấn luyện tiếp trên các cặp câu hỏi và truy vấn chuẩn | Tác động ngay ở lần sinh đầu, không tăng số lần gọi | Cần dữ liệu có nhãn và GPU để huấn luyện | Phương pháp hỗ trợ, kết hợp với PHTT |
| Học tăng cường | Dùng kết quả chạy truy vấn làm phần thưởng khi huấn luyện | Mô hình mở đạt độ chính xác cao trên BIRD | Mô hình sinh lời giải dài trước khi viết SQL | Hướng phát triển |

Với truy vấn trả về 0, PHTT gửi lại kết quả này cho mô hình, kèm một số giá trị có trong cột `Virtual`. Mô hình có căn cứ để đổi `'Trực tuyến'` thành `'F'`. Nếu chỉ tự xem lại, mô hình không biết truy vấn đã trả về 0.

Với truy vấn trả về 973, PHTT không thấy dấu hiệu nào nên giữ nguyên truy vấn. Muốn tránh lỗi này, mô hình phải viết đúng ngay từ lần đầu. Đó là lý do đề tài dùng thêm SFT.

Vì vậy đề tài chọn PHTT làm phương pháp trọng tâm và kết hợp với SFT. SFT có thật sự làm giảm lỗi im lặng hay không là nội dung của RQ3.

### 1.1.3. Điểm khác của đề tài

Trong các công trình nhóm khảo sát, ViR² (Dinh & Tran, 2026) làm Text-to-SQL tiếng Việt bằng cách chọn ví dụ few-shot, chưa dùng phản hồi thực thi. Các nghiên cứu cho mô hình tự sửa SQL thì chủ yếu đánh giá trên câu hỏi tiếng Anh. Đề tài áp dụng phản hồi thực thi cho câu hỏi tiếng Việt và khác các công trình trên ở những điểm sau.

PHTT của đề tài phát hiện được chuỗi tiếng Việt trong điều kiện lọc. Xét câu hỏi “Có bao nhiêu người không giữ chức vụ thành viên?” trên bảng `member` ở phần Mở đầu. Nếu mô hình viết `position <> 'Thành viên'`, truy vấn trả về cả 33 người, trong khi đáp án là 7. Truy vấn không báo lỗi và kết quả cũng không rỗng. PHTT kiểm tra thêm chuỗi `'Thành viên'`, thấy cột `position` không có giá trị này, nên vẫn yêu cầu mô hình sửa.

Từng phương pháp được đo riêng. PHTT, SFT và SFT + PHTT được chạy trên cùng 1.534 câu hỏi. Nhờ đó biết được mỗi phương pháp đóng góp bao nhiêu và tốn thêm bao nhiêu chi phí.

Đề tài cũng đếm cả câu bị làm sai. Giả sử một phương pháp sửa đúng 100 câu nhưng làm sai 90 câu vốn đúng. EX chỉ cho thấy phần chênh lệch 10 câu. Đề tài so từng câu trước và sau khi áp dụng phương pháp, nên đếm được cả hai con số, và biết lỗi im lặng tăng hay giảm.

Ngoài ra, đề tài so sánh EX giữa câu hỏi tiếng Việt và tiếng Anh, ghi lại các truy vấn chuẩn có lỗi trong ViBIRD, và xây dựng ứng dụng ViSQL để chạy thử phương pháp.

## 1.2. CÁC CÔNG VIỆC LIÊN QUAN

### 1.2.1. Công nghệ nền tảng

**Mô hình ngôn ngữ lớn**

Mô hình ngôn ngữ lớn (LLM) nhận một đoạn văn bản và dự đoán token tiếp theo. Token được chọn nối vào cuối đoạn văn bản, rồi mô hình dự đoán token kế tiếp, cho đến khi gặp token kết thúc. Truy vấn SQL cũng được sinh ra theo cách này. Nếu ở mỗi bước luôn chọn token có xác suất cao nhất thì gọi là *giải mã tham lam* (greedy decoding). Đề tài dùng cách này trong mọi thực nghiệm, để chênh lệch giữa hai cấu hình không đến từ việc chọn token ngẫu nhiên.

Phần lớn LLM hiện nay dựa trên kiến trúc Transformer (Vaswani et al., 2017). Mô hình được huấn luyện trước trên lượng lớn văn bản, sau đó huấn luyện tiếp trên các cặp yêu cầu và câu trả lời để làm theo chỉ dẫn (*instruction tuning*, Wei et al., 2022). Qwen và Gemma trong đề tài đều là bản đã qua bước này.

**Prompt trong Text-to-SQL**

Prompt là đoạn văn bản đưa vào mô hình. Với bài toán Text-to-SQL, prompt thường gồm:

- Chỉ dẫn và câu hỏi: yêu cầu viết một truy vấn SQL, kèm câu hỏi của người dùng.
- Lược đồ: tên bảng, tên cột, kiểu dữ liệu, khóa chính và khóa ngoại, thường viết bằng các câu lệnh `CREATE TABLE`.
- Mô tả cột: ý nghĩa của từng cột. Chẳng hạn cột `A2` trong cơ sở dữ liệu `financial` lưu tên quận, điều mà tên cột không cho biết.
- Kiến thức ngoài: quy ước riêng cho câu hỏi, như `Virtual = 'F'` ở Bảng 1.1.

Prompt chỉ có các phần trên gọi là *zero-shot*. Nếu thêm một số cặp câu hỏi và SQL mẫu thì gọi là *few-shot*.

**Tinh chỉnh có giám sát và LoRA**

SFT cho mô hình học từ các cặp đầu vào và đầu ra mẫu (Ouyang et al., 2022). Ở đây, đầu vào là prompt chứa câu hỏi tiếng Việt, đầu ra là truy vấn chuẩn. Nếu cập nhật toàn bộ tham số, bộ nhớ GPU phải chứa thêm gradient và trạng thái bộ tối ưu của từng tham số.

LoRA (Hu et al., 2022) giữ nguyên trọng số gốc và chỉ học thêm hai ma trận nhỏ cho mỗi lớp được chọn. Chẳng hạn, một lớp có ma trận trọng số cỡ 1.000 × 1.000 gồm 1.000.000 tham số. Với LoRA hạng 16, hai ma trận cần học có cỡ 1.000 × 16 và 16 × 1.000, tổng cộng 32.000 tham số, bằng 3,2%. Công thức và cách áp dụng nằm ở mục 2.1.2.

### 1.2.2. Các bộ dữ liệu Text-to-SQL

Để trả lời các câu hỏi nghiên cứu, bộ dữ liệu cần thỏa ba điều kiện: câu hỏi bằng tiếng Việt; tên bảng, tên cột và giá trị lưu bằng tiếng Anh; và mỗi câu có bản tiếng Anh tương ứng để so sánh.

Spider (Yu et al., 2018) gồm câu hỏi tiếng Anh trên 200 cơ sở dữ liệu. Các cơ sở dữ liệu dùng để đánh giá không xuất hiện khi huấn luyện, nên mô hình phải làm việc với lược đồ chưa từng thấy. BIRD (Li et al., 2023) giữ cách chia này và gần với dữ liệu thực tế hơn: tên cột có thể viết tắt, giá trị lưu chưa được chuẩn hóa, và một số câu cần thêm kiến thức ngoài. Cả hai đều chưa có câu hỏi tiếng Việt.

ViText2SQL (Nguyen et al., 2020) dịch Spider sang tiếng Việt, gồm cả câu hỏi, tên bảng và tên cột. Khi đó câu hỏi và lược đồ cùng một ngôn ngữ, nên không thỏa điều kiện thứ hai.

ViBIRD (hoadm, 2026) dịch câu hỏi và kiến thức ngoài của BIRD, còn cơ sở dữ liệu giữ nguyên. Chẳng hạn, câu hỏi ở Bảng 1.1 có bản gốc trong BIRD là “How many schools with an average score in Math greater than 400 in the SAT test are exclusively virtual?”. Hai câu dùng chung cơ sở dữ liệu và truy vấn chuẩn. Nếu mô hình trả lời đúng câu tiếng Anh nhưng sai câu tiếng Việt, khác biệt nằm ở ngôn ngữ của câu hỏi và kiến thức ngoài. Trong bốn bộ ở Bảng 1.3, chỉ ViBIRD thỏa cả ba điều kiện.

**Bảng 1.3.** So sánh các bộ dữ liệu Text-to-SQL liên quan

| Bộ dữ liệu | Ngôn ngữ câu hỏi | Ngôn ngữ lược đồ | Train / Dev | Số cơ sở dữ liệu | Kiến thức ngoài |
|:---|:---|:---|:---:|:---:|:---:|
| Spider | Anh | Anh | 8.659 / 1.034 | 200 | Không |
| ViText2SQL | Việt | Việt | 6.831 / 954 | 166 | Không |
| BIRD | Anh | Anh | 9.428 / 1.534 | 95 | Có |
| ViBIRD | Việt | Anh | 9.428 / 1.534 | 80 | Có |

*Trong 95 cơ sở dữ liệu của BIRD, 80 cơ sở dữ liệu được công bố thuộc phần train và dev. ViBIRD sử dụng 80 cơ sở dữ liệu này.*

### 1.2.3. Các công trình liên quan

**Trước khi viết SQL.** DAIL-SQL (Gao et al., 2024) so sánh nhiều cách trình bày lược đồ và chọn ví dụ few-shot. ViR² (Dinh & Tran, 2026) chọn ví dụ qua hai giai đoạn cho câu hỏi tiếng Việt. CodeS (Li et al., 2024) và CHESS (Talaei et al., 2024) tra các giá trị liên quan đến câu hỏi trong cơ sở dữ liệu rồi đưa vào prompt. Đề tài cũng tra giá trị, nhưng chỉ tra sau khi truy vấn chạy thử có dấu hiệu lỗi. Few-shot được dùng làm đối chứng.

**Sau khi viết SQL.** DIN-SQL (Pourreza & Rafiei, 2023) chia việc sinh SQL thành nhiều bước, bước cuối yêu cầu mô hình tự rà lại truy vấn. Tuy nhiên, Huang et al. (2024) cho thấy khi không có thông tin từ bên ngoài, việc tự sửa có thể làm kết quả kém đi. Kết quả chạy truy vấn là một nguồn thông tin như vậy. Wang et al. (2018) dùng nó để loại sớm các phương án bị lỗi. MBR-Exec (Shi et al., 2022) sinh nhiều truy vấn, chạy tất cả, rồi chọn truy vấn có kết quả giống các truy vấn khác nhất. Self-Debugging (Chen et al., 2024) và MAC-SQL (Wang et al., 2025) gửi lại kết quả chạy để mô hình sửa truy vấn. Vòng sửa PHTT của đề tài đi theo hướng này. Cấu hình tự xem lại truy vấn được dùng làm đối chứng, để kiểm tra nhận xét của Huang et al. trên Text-to-SQL tiếng Việt.

**Từ khâu huấn luyện.** CodeS huấn luyện tiếp mô hình trên dữ liệu SQL rồi mới áp dụng SFT. SQL-R1 (Ma et al., 2025) và Arctic-Text2SQL-R1 (Yao et al., 2025) dùng học tăng cường, với phần thưởng dựa trên kết quả chạy truy vấn. Đề tài chỉ dùng SFT, trên các cặp câu hỏi tiếng Việt và truy vấn chuẩn.

Phần đề tài vận dụng từ từng công trình được tóm tắt ở Bảng 1.4.

**Bảng 1.4.** Các công trình liên quan và phần đề tài kế thừa

| Công trình | Dữ liệu | Ý tưởng chính | Ưu điểm | Hạn chế | Vận dụng trong đề tài |
|:---|:---|:---|:---|:---|:---|
| DIN-SQL (2023) | Spider, BIRD | Sinh SQL theo bước, tự sửa | Không cần huấn luyện | Nhiều lượt gọi | Bước tự sửa |
| DAIL-SQL (2024) | Spider, BIRD | Chọn ví dụ few-shot | Tiết kiệm token | Cần kho ví dụ | Đối chứng few-shot |
| CodeS (2024) | Spider, BIRD | Huấn luyện trên SQL, tra giá trị | Mô hình nhỏ đạt EX cao | Tốn chi phí tiền huấn luyện | SFT, tra giá trị |
| MBR-Exec (2022) | MBPP, Spider, NL2Bash | Chọn kết quả phổ biến nhất | Không cần huấn luyện | Phải chạy nhiều truy vấn | Hướng phát triển |
| Self-Debugging (2024) | Spider, MBPP, TransCoder | Tự sửa theo kết quả chạy | Không cần huấn luyện | Thiếu gợi ý về giá trị | Vòng sửa PHTT |
| Huang et al. (2024) | GSM8K, HotpotQA, CommonSenseQA | Khảo sát khả năng tự sửa | Làm rõ vai trò của phản hồi | Chưa xét Text-to-SQL | Đối chứng tự xem lại |
| MAC-SQL (2025) | Spider, BIRD | Phân công nhiều tác tử | Sửa lỗi thực thi | Nhiều lượt gọi | Sửa lỗi thực thi |
| CHESS (2024) | BIRD | Tra giá trị, rút gọn lược đồ | EX cao trên BIRD | Quy trình phức tạp | Gợi ý giá trị |
| SQL-R1 (2025) | Spider, BIRD | Học tăng cường theo kết quả chạy | Mô hình mở đạt EX cao | Mô hình sinh lời giải dài trước khi viết SQL | Hướng phát triển |
| ViR² (2026) | ViText2SQL, BIRD dev | Chọn ví dụ qua hai giai đoạn | Không cần huấn luyện | Chưa dùng phản hồi thực thi | So sánh với few-shot |
