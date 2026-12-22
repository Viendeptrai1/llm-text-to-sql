# LỜI CẢM ƠN

Nhóm chúng em xin cảm ơn TS. Phan Thị Huyền Trang đã hướng dẫn đề tài “Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi”. Những góp ý của cô về thiết kế thực nghiệm, kiểm định thống kê và cách trình bày đã giúp nhóm hoàn thành báo cáo.

Nhóm cảm ơn các thầy cô Bộ môn Trí tuệ Nhân tạo, Khoa Công nghệ Thông tin, Trường Đại học Công nghệ Kỹ thuật TP. Hồ Chí Minh đã trang bị kiến thức về khoa học máy tính, học sâu và xử lý ngôn ngữ tự nhiên. Nhóm cũng cảm ơn các tác giả của BIRD, ViBIRD và những người đã công bố các mô hình trọng số mở cùng các công cụ mà đề tài sử dụng.

Nhóm xin cảm ơn gia đình và bạn bè đã động viên, hỗ trợ trong quá trình thực hiện tiểu luận.

*TP. Hồ Chí Minh, tháng 12 năm 2026*

**Nhóm sinh viên thực hiện**

Phan Quốc Viễn – Nghiêm Quang Huy

# TÓM TẮT

Đề tài nghiên cứu cách giúp mô hình ngôn ngữ viết đúng truy vấn SQL từ câu hỏi tiếng Việt, khi tên bảng và tên cột trong cơ sở dữ liệu là tiếng Anh. Nhóm thử hai phương pháp. Phản hồi thực thi chạy thử truy vấn và yêu cầu mô hình sửa nếu có dấu hiệu sai. Tinh chỉnh có giám sát huấn luyện thêm mô hình trên các cặp câu hỏi tiếng Việt và truy vấn đúng.

Hai phương pháp được đánh giá trên 1.534 câu hỏi của bộ dữ liệu ViBIRD. Khi dùng cả hai, tỷ lệ trả lời đúng tăng từ 46,28% lên 58,02% ở Qwen2.5-Coder-7B và từ 54,24% lên 63,89% ở Gemma 4 E4B. Phản hồi thực thi không làm sai câu nào vốn đúng. Tinh chỉnh cũng tăng số câu đúng, nhưng làm sai một số câu mà mô hình gốc trả lời được.

Khoảng một phần tư số câu hỏi vẫn gặp lỗi im lặng: truy vấn chạy bình thường nhưng cho kết quả sai. Cả hai phương pháp chưa làm giảm đáng kể loại lỗi này. Nhóm cũng xây dựng ứng dụng ViSQL để minh họa cách hỏi cơ sở dữ liệu bằng tiếng Việt.

# DANH MỤC KÝ HIỆU VÀ CHỮ VIẾT TẮT

| **Chữ viết tắt / Ký hiệu** | **Tiếng Anh / Diễn giải gốc** | **Ý nghĩa tiếng Việt** |
|:---|:---|:---|
| API | Application Programming Interface | Giao diện lập trình ứng dụng |
| BF16 | Brain Floating Point 16-bit | Định dạng dấu phẩy động 16-bit |
| BIRD | Big Bench for Large-Scale Database Grounded Text-to-SQL | Bộ chuẩn đánh giá Text-to-SQL quy mô lớn |
| CSDL | Database (viết tắt trong các hình) | Cơ sở dữ liệu |
| EX | Execution Accuracy | Độ chính xác thực thi (so tập hợp dòng theo chuẩn BIRD) |
| GPU | Graphics Processing Unit | Bộ xử lý đồ họa |
| KTC | Confidence Interval | Khoảng tin cậy (khoảng tin cậy Wilson 95%) |
| KV cache | Key–Value Cache | Bộ nhớ đệm khóa–giá trị trong suy luận Transformer |
| LLM | Large Language Model | Mô hình ngôn ngữ lớn |
| LoRA | Low-Rank Adaptation | Thích ứng hạng thấp cho tinh chỉnh hiệu quả tham số |
| MBR-Exec | Minimum Bayes Risk Execution | Chọn ứng viên theo sự đồng thuận kết quả thực thi |
| PEFT | Parameter-Efficient Fine-Tuning | Tinh chỉnh hiệu quả tham số |
| PHTT | Execution Feedback | Phản hồi thực thi (phương pháp chính của đề tài) |
| RQ1–RQ4 | Research Questions 1 to 4 | Bốn câu hỏi nghiên cứu của đề tài |
| SFT | Supervised Fine-Tuning | Tinh chỉnh có giám sát |
| SQL | Structured Query Language | Ngôn ngữ truy vấn có cấu trúc |
| TF-IDF | Term Frequency – Inverse Document Frequency | Trọng số tần suất từ – nghịch đảo tần suất văn bản |
| ViBIRD | Vietnamese BIRD | Phiên bản tiếng Việt của bộ dữ liệu BIRD (hoadm/vibird) |
| vLLM | (tên riêng, không viết tắt) | Thư viện phục vụ suy luận LLM hiệu năng cao (PagedAttention) |
| d<sub>TV</sub> | Total Variation Distance | Khoảng cách biến phân toàn phần giữa hai phân bố |
| p | p-value | Giá trị p của kiểm định thống kê McNemar hai phía |

---

# MỞ ĐẦU

## 1. LÝ DO CHỌN ĐỀ TÀI

Một câu lạc bộ sinh viên lưu danh sách 33 người trong bảng `member`. Cột `position` ghi chức vụ của từng người bằng tiếng Anh: `'Member'`, `'President'`, `'Secretary'`, … Một người không biết SQL muốn hỏi: “Câu lạc bộ có bao nhiêu người giữ chức vụ thành viên?”

Bài toán Text-to-SQL yêu cầu mô hình ngôn ngữ viết truy vấn SQL trả lời câu hỏi này. Đáp án đúng là 26. Giả sử mô hình viết một trong ba truy vấn sau:

- (a) `SELECT COUNT(*) FROM member WHERE role = 'Member'`
- (b) `SELECT COUNT(*) FROM member WHERE position = 'Thành viên'`
- (c) `SELECT COUNT(*) FROM member`

Truy vấn (a) báo lỗi vì bảng không có cột `role`. Truy vấn (b) trả về 0 vì cột `position` không lưu chuỗi `'Thành viên'`. Truy vấn (c) trả về 33. Cả ba đều sai, nhưng chỉ (a) và (b) có dấu hiệu để nghi ngờ. Con số 33 trông bình thường, nên người hỏi không biết là sai. Đề tài gọi trường hợp (c) là *lỗi im lặng*.

Từ đó có hai câu hỏi. Nếu cho mô hình xem kết quả chạy của (a) và (b), mô hình có sửa được không? Với (c), nếu huấn luyện thêm mô hình trên các cặp câu hỏi tiếng Việt và truy vấn đúng, lỗi có giảm không? Đề tài trả lời hai câu hỏi này trên các mô hình mở có tối đa khoảng 10 tỉ tham số, chạy được trên một GPU.

## 2. MỤC TIÊU VÀ CÂU HỎI NGHIÊN CỨU

Trở lại câu hỏi ở mục 1. Truy vấn đúng là `SELECT COUNT(*) FROM member WHERE position = 'Member'`. Câu hỏi không nhắc đến cột `position`, cũng không cho biết “thành viên” được lưu là `'Member'`. Mô hình phải tự suy ra hai điều này từ câu hỏi và cơ sở dữ liệu. Đề tài gọi khả năng đó là *khả năng suy luận*.

Đề tài đo khả năng suy luận qua kết quả chạy truy vấn. Cho một câu hỏi và truy vấn chuẩn của nó, chạy truy vấn của mô hình và truy vấn chuẩn trên cùng cơ sở dữ liệu. Nếu hai truy vấn trả về cùng tập dòng thì câu đó được tính là đúng. Tỷ lệ câu đúng gọi là *độ chính xác thực thi* (EX).

Dữ liệu là ViBIRD, bản tiếng Việt của bộ BIRD (Li et al., 2023). Câu hỏi được dịch sang tiếng Việt, còn tên bảng, tên cột và giá trị lưu giữ nguyên tiếng Anh. Đề tài thử hai cách nâng EX:

- Phản hồi thực thi (PHTT): chạy thử truy vấn. Nếu truy vấn báo lỗi hoặc có kết quả đáng ngờ như (a) và (b), gửi thông tin đó cho mô hình viết lại.
- Tinh chỉnh có giám sát (SFT): huấn luyện thêm mô hình trên các cặp câu hỏi tiếng Việt và truy vấn chuẩn. Đề tài dùng LoRA, chỉ cập nhật một phần nhỏ tham số, để huấn luyện được trên một GPU.

Cần trả lời bốn câu hỏi:

- **RQ1.** Khi chưa áp dụng cách nào, mô hình đạt EX bao nhiêu trên ViBIRD? Cùng những câu đó nhưng hỏi bằng tiếng Anh thì EX chênh lệch bao nhiêu?
- **RQ2.** PHTT làm EX thay đổi bao nhiêu, và sửa được những loại lỗi nào?
- **RQ3.** SFT làm EX và tỷ lệ lỗi im lặng thay đổi bao nhiêu?
- **RQ4.** Dùng cả hai cách thì EX và chi phí tính toán thay đổi thế nào so với dùng từng cách?

## 3. ĐỐI TƯỢNG VÀ PHẠM VI NGHIÊN CỨU

Đối tượng nghiên cứu là hai phương pháp PHTT và SFT, áp dụng cho mô hình ngôn ngữ mở có tối đa khoảng 10 tỉ tham số. Nhóm chạy thử 12 mô hình phát hành từ năm 2024 đến năm 2026 trên cùng 551 câu hỏi, rồi chọn hai mô hình có EX cao nhất: Qwen2.5-Coder-7B-Instruct (Hui et al., 2024) và Gemma 4 E4B-it (Gemma Team, 2026). Từ đây gọi tắt là Qwen và Gemma.

Mỗi mô hình được đánh giá trên 1.534 câu hỏi của ViBIRD, thuộc 11 cơ sở dữ liệu SQLite không có trong dữ liệu huấn luyện. Mỗi câu hỏi độc lập với các câu còn lại: mô hình nhận một câu hỏi và trả về một truy vấn.

Đề tài không xét mô hình thương mại đóng, học tăng cường, và hội thoại mà câu sau phụ thuộc câu trước. Riêng ứng dụng minh họa ở Chương 4 có hỗ trợ hỏi nối tiếp, nhưng phần này không nằm trong thực nghiệm chính.

---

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

---

# CHƯƠNG 2: PHƯƠNG PHÁP ĐỀ XUẤT

Cho cơ sở dữ liệu SQLite $D$, mô tả cột $C$, câu hỏi tiếng Việt $q$ và kiến thức ngoài $K$ (nếu có). Yêu cầu tìm truy vấn $s$ sao cho khi chạy trên $D$, kết quả của $s$ trả lời đúng $q$. Truy vấn chuẩn không được cho trước, nên hệ thống chỉ có thể dựa vào kết quả chạy $s$ để đoán $s$ có sai hay không.

Gọi $M$ là mô hình ngôn ngữ gốc. Phương pháp gồm ba bước (Hình 2.1):

- (1) Tinh chỉnh mô hình: huấn luyện $M$ trên các cặp câu hỏi tiếng Việt và truy vấn chuẩn, thu được mô hình $M'$. Bước này chỉ làm một lần.
- (2) Sinh truy vấn SQL: với mỗi câu hỏi $q$, mô hình $M'$ viết truy vấn $s$. Hệ thống chạy thử $s$ trên $D$.
- (3) Phản hồi thực thi: nếu kết quả chạy có dấu hiệu sai, hệ thống tìm nguyên nhân, gửi thông tin cho $M'$ và yêu cầu viết lại. Việc này lặp lại tối đa $R$ lượt.

![Hình 2.1. Kiến trúc tổng thể của hệ thống Text-to-SQL kết hợp SFT và PHTT](hinh/hinh-2-1-kien-truc-tong-the.png)

*Hình 2.1. Kiến trúc tổng thể của hệ thống Text-to-SQL kết hợp SFT và PHTT*

Chẳng hạn, với câu hỏi về số người giữ chức vụ thành viên ở phần Mở đầu, giả sử ở bước 2 mô hình viết `position = 'Thành viên'` và truy vấn trả về 0. Ở bước 3, hệ thống báo cho mô hình rằng cột `position` không có giá trị `'Thành viên'`, và các giá trị đang có gồm `'Member'`, `'President'`, … Mô hình sửa điều kiện lọc thành `position = 'Member'` và truy vấn trả về 26.

## 2.1. BƯỚC 1: TINH CHỈNH MÔ HÌNH (SFT)

### 2.1.1. Mục tiêu, đầu vào và đầu ra

Ở mục 1.1.2, truy vấn trả về 973 không có dấu hiệu nào nên bước 3 không yêu cầu sửa. Với những câu như vậy, đáp án chỉ đúng khi mô hình viết đúng ngay từ lần đầu. Mục tiêu của bước 1 là tăng số câu đúng ở lần viết này.

- Đầu vào: mô hình gốc $M$, tập huấn luyện $S$ và tập kiểm định $V$. Mỗi mẫu trong $S$ và $V$ gồm câu hỏi $q$, cơ sở dữ liệu $D$, mô tả cột $C$, kiến thức ngoài $K$ (nếu có) và truy vấn chuẩn.
- Đầu ra: mô hình $M'$, gồm $M$ giữ nguyên trọng số và phần tham số học thêm $\theta$, gọi là *bộ điều hợp LoRA*.

Tập $S$ dùng để học $\theta$. Tập $V$ không dùng để học, mà để chọn phiên bản $\theta$ cho EX cao nhất trong các phiên bản được lưu khi huấn luyện. Trong Hình 2.2, truy vấn chuẩn (ô “SQL chuẩn”) không nằm trong prompt mà là phần mô hình phải học cách viết ra.

![Hình 2.2. Tinh chỉnh có giám sát bằng LoRA](hinh/hinh-4-2-sft-lora-slide-2.png)

*Hình 2.2. Tinh chỉnh có giám sát bằng LoRA*

### 2.1.2. Cách tiếp cận và lý do chọn

ViBIRD có sẵn các cặp câu hỏi tiếng Việt và truy vấn chuẩn, nên có thể dạy mô hình trực tiếp từ các cặp này. Mỗi mẫu huấn luyện chỉ có một câu trả lời là truy vấn chuẩn, không có các lượt sửa của PHTT. Nhờ vậy, SFT và PHTT độc lập với nhau và đo riêng được.

Vấn đề còn lại là bộ nhớ, vì đề tài chỉ dùng một GPU. LoRA giảm số tham số phải học như sau. Xét một lớp tuyến tính có ma trận trọng số $W_0$ cỡ $d \times k$. Giữ cố định $W_0$, chỉ học hai ma trận $B$ cỡ $d \times r$ và $A$ cỡ $r \times k$. Trọng số của lớp khi đó là

$$
W = W_0 + \frac{\alpha}{r}BA.
$$

Số tham số cần học giảm từ $dk$ xuống $r(d+k)$. Với $d = k = 1.000$ và $r = 16$, con số này giảm từ 1.000.000 xuống 32.000. Trên thực tế, phần cần học chiếm 0,53% số tham số ở Qwen và 0,44% ở Gemma (Bảng 3.4).

Tỉ số $\alpha/r$ quyết định phần học thêm $BA$ ảnh hưởng mạnh hay yếu đến mô hình. Với $r = 16$, chọn $\alpha = 32$ thì $BA$ được nhân 2, còn chọn $\alpha = 16$ thì được nhân 1. Ban đầu $B = 0$ nên $W = W_0$, tức là việc huấn luyện bắt đầu từ đúng mô hình gốc. Hình 2.3 vẽ trường hợp $k = d$.

<p align="center">
  <img src="hinh/hinh-2-1-lora.png" width="360" alt="Hình 2.3. Hai nhánh tính toán của một lớp tuyến tính sử dụng LoRA">
</p>

*Hình 2.3. Hai nhánh tính toán của một lớp tuyến tính sử dụng LoRA*

*Nguồn: [Hu et al. (2022), Hình 1](https://arxiv.org/pdf/2106.09685#page=1).*

### 2.1.3. Cách thực hiện

#### a. Xác định đầu vào và nhãn huấn luyện

Xét mẫu `bird-train-05001` trên cơ sở dữ liệu `olympics`. Câu hỏi là “Nêu tên môn thể thao có id 19.”, kiến thức ngoài là “tên môn thể thao tương ứng với sport_name”. Mẫu này được viết thành một hội thoại gồm ba tin nhắn (mẫu đầy đủ ở Phụ lục A.1):

- (1) `system`: yêu cầu viết đúng một truy vấn SQLite, giữ nguyên tên bảng, tên cột và giá trị trong $D$.
- (2) `user`: lược đồ của cả 11 bảng, mô tả cột, kiến thức ngoài và câu hỏi.
- (3) `assistant`: truy vấn chuẩn `SELECT sport_name FROM sport WHERE id = 19`, đặt trong khối mã SQL.

Truy vấn chuẩn chỉ dùng bảng `sport`, nhưng tin nhắn (2) vẫn chứa cả 11 bảng. Lý do là khi trả lời câu hỏi mới, hệ thống không biết trước cần bảng nào, nên lúc huấn luyện mô hình cũng phải tự tìm ra bảng `sport`.

Hội thoại được đổi thành dãy token. Tin nhắn (1) và (2) là phần cho trước, mô hình không cần học cách viết lại. Vì vậy chỉ các token của câu trả lời được tính sai số. Trong Hình 2.4, đó là 17 token từ vị trí 1066 đến 1082, gồm khối mã SQL và token kết thúc lượt.

![Hình 2.4. Mã hóa đầu vào và tạo nhãn huấn luyện cho mẫu bird-train-05001](hinh/hinh-4-3-input-ids-loss-mask.png)

*Hình 2.4. Mã hóa đầu vào và tạo nhãn huấn luyện cho mẫu `bird-train-05001`*

Ba dãy số trong hình ghi lại thông tin này:

- `input_ids`: mã của từng token trong hội thoại.
- `attention_mask`: bằng 1 ở token thật, bằng 0 ở token đệm thêm vào cuối cho đủ độ dài. Mẫu này có năm token đệm, hình chỉ vẽ token đầu tiên ở vị trí 1084.
- `labels`: bằng mã token ở 17 vị trí trên, bằng `-100` ở các vị trí còn lại. Vị trí có nhãn `-100` không được tính sai số.

#### b. Huấn luyện bộ điều hợp LoRA

Mỗi lớp được gắn LoRA có đầu ra là

$$
h = W_0x + \frac{\alpha}{r}BA\,\operatorname{Dropout}(x),
$$

trong đó $x$ là đầu vào của lớp. Dropout tắt ngẫu nhiên 5% giá trị của $x$ trên nhánh LoRA để giảm học vẹt, và chỉ dùng khi huấn luyện. Đề tài gắn LoRA vào bảy lớp tuyến tính trong mỗi khối của mô hình, đặt $r = 16$ và $\alpha = 32$ (Bảng 3.4). Bộ điều hợp $\theta$ gồm mọi ma trận $A$, $B$ của các lớp này.

Trở lại mẫu ở phần a. Tại mỗi vị trí, mô hình chỉ được xem các token từ đầu đến vị trí đó rồi đoán token kế tiếp. Ở vị trí 1068, mô hình thấy phần mở khối mã và phải đoán token ở vị trí 1069, tức `SELECT` (Hình 2.5). Nếu đoán sai, ở vị trí sau mô hình vẫn được xem token đúng `SELECT`, không phải token mình đã đoán. Cách huấn luyện này gọi là *teacher forcing*.

Gọi $p$ là xác suất mô hình gán cho token đúng. Sai số tại vị trí đó là $-\ln p$. Nếu $p = 0{,}9$ thì sai số khoảng $0{,}11$, còn nếu $p = 0{,}1$ thì sai số khoảng $2{,}30$. Mẫu trên có 17 token được chấm, nên có 17 sai số như vậy.

![Hình 2.5. Cơ chế Causal Mask khi dự đoán token tiếp theo](hinh/hinh-4-4-causal-mask.png)

*Hình 2.5. Cơ chế Causal Mask khi dự đoán token tiếp theo*

Tham số được cập nhật sau mỗi nhóm $J = 16$ mẫu. Với mẫu thứ $i$ trong nhóm, gọi $I_i$ là tập vị trí có nhãn khác `-100` và $p_{i,t}$ là xác suất mô hình gán cho token đúng ở vị trí $t$. Hàm mất mát là trung bình sai số trên mọi token được chấm của cả nhóm:

$$
\mathcal{L} = -\frac{1}{N}\sum_{i=1}^{J}\sum_{t\in I_i}\ln p_{i,t}, \qquad N = \sum_{i=1}^{J}|I_i|.
$$

Do chia cho tổng số token $N$, mỗi token có trọng số bằng nhau, dù nằm trong truy vấn ngắn hay dài.

Để vừa bộ nhớ GPU, hệ thống tính gradient lần lượt cho từng mẫu rồi cộng lại. Đủ 16 mẫu, gradient được giới hạn độ lớn (chuẩn $\ell_2$ tối đa bằng 1) và bộ tối ưu AdamW cập nhật $A$, $B$. Trọng số gốc $W_0$ không đổi (Hình 2.6).

![Hình 2.6. Tính hàm mất mát và cập nhật LoRA](hinh/hinh-4-5-loss-lora.png)

*Hình 2.6. Tính hàm mất mát và cập nhật LoRA*

#### c. Lựa chọn checkpoint và hệ số LoRA

Mô hình được huấn luyện qua hai epoch, tức là học hết tập $S$ hai lần. Cuối mỗi epoch, hệ thống lưu lại $\theta$, gọi là một *checkpoint*. Như vậy có hai checkpoint để chọn.

Hàm mất mát không đủ để chọn, vì nó so từng token với truy vấn chuẩn. Chẳng hạn, hai truy vấn sau cho cùng kết quả 26:

- (a) `SELECT COUNT(*) FROM member WHERE position = 'Member'`
- (b) `SELECT COUNT(*) FROM member AS T1 WHERE T1.position = 'Member'`

Nếu truy vấn chuẩn là (a), hàm mất mát vẫn tính sai số cho mô hình có xu hướng viết (b), dù (b) trả lời đúng. Vì vậy đề tài chọn theo EX trên tập kiểm định $V$, tính ở lần viết đầu tiên, chưa có PHTT. Việc chọn gồm hai bước:

- (1) Giữ $\alpha = 32$ như lúc huấn luyện, chọn checkpoint có EX cao hơn. Ký hiệu checkpoint này là $c^*$.
- (2) Với checkpoint $c^*$, thử $\alpha = 16$ và $\alpha = 32$, chọn giá trị có EX cao hơn. Ký hiệu giá trị này là $\alpha^*$. Bước này không cần huấn luyện lại, vì $\alpha$ chỉ thay đổi mức ảnh hưởng của $BA$ (mục 2.1.2).

Nạp $c^*$ với hệ số $\alpha^*$ vào $M$ thì được $M'$. Từ đó $M'$ được giữ cố định khi đánh giá trên tập kiểm tra. Giá trị chọn được cho từng mô hình nằm ở mục 3.2.2a.

## 2.2. BƯỚC 2: SINH TRUY VẤN SQL

### 2.2.1. Mục tiêu, đầu vào và đầu ra

Bước 1 chỉ làm một lần. Từ bước 2, mọi việc được lặp lại cho từng câu hỏi mới. Mục tiêu của bước 2 là có được truy vấn đầu tiên $s$ và biết $s$ chạy ra kết quả gì.

- Đầu vào: câu hỏi $q$, cơ sở dữ liệu $D$, mô tả cột $C$, kiến thức ngoài $K$ (nếu có) và mô hình $M'$.
- Đầu ra: truy vấn $s$, kết quả chạy $s$ trên $D$ (các dòng dữ liệu hoặc thông báo lỗi), và hội thoại $H$ gồm prompt cùng câu trả lời của mô hình.

Bước 3 dùng kết quả chạy để tìm dấu hiệu sai, và viết tiếp vào $H$ khi cần mô hình sửa (Hình 2.7).

![Hình 2.7. Quy trình sinh và chạy thử truy vấn SQL](hinh/hinh-4-3-sinh-truy-van-sql-slide-3.png)

*Hình 2.7. Quy trình sinh và chạy thử truy vấn SQL*

### 2.2.2. Cách tiếp cận và lý do chọn

Prompt chứa toàn bộ lược đồ. Nếu lọc trước các bảng liên quan thì prompt ngắn hơn. Tuy nhiên, khi lọc nhầm thì mô hình không còn cách nào viết đúng. Chẳng hạn, câu hỏi ở Bảng 1.1 cần hai bảng `satscores` và `schools`. Nếu bước lọc bỏ mất `schools`, mô hình không thấy cột `Virtual` nên không thể lọc trường trực tuyến. Vì vậy đề tài giữ lại mọi bảng.

Prompt cũng kèm mô tả cột. Tên cột như `A2` không cho biết cột lưu gì, nên mô hình cần mô tả để chọn đúng cột.

Đề tài không thêm ví dụ few-shot. Trên tập $V$, với prompt chưa có mô tả cột, thêm ví dụ làm EX của Qwen giảm ở cả ba cách chọn ví dụ. Với Gemma, cách tốt nhất chỉ đúng thêm một câu (Phụ lục A.6).

Mô hình gốc $M$ và mô hình đã tinh chỉnh $M'$ nhận cùng một prompt. Do đó, khi so sánh hai mô hình ở Chương 3, chênh lệch không đến từ prompt.

### 2.2.3. Cách thực hiện

#### a. Xây dựng prompt

Prompt $P$ gồm hai tin nhắn `system` và `user`, giống hai tin nhắn đầu của mẫu huấn luyện ở mục 2.1.3a. Khác biệt duy nhất là không có tin nhắn `assistant`, vì truy vấn là thứ mô hình phải viết. Nếu câu hỏi không có kiến thức ngoài, chỗ đó ghi “Không có thông tin.”. Mẫu đầy đủ nằm ở Phụ lục A.1.

#### b. Sinh và trích xuất truy vấn SQL

Mô hình trả về văn bản $y = M'(P)$. Văn bản này có thể chứa lời giải thích, hoặc nhiều truy vấn nếu mô hình tự sửa giữa chừng. Hệ thống tách ra một truy vấn $s$ như sau:

- (1) Lấy khối mã SQL cuối cùng trong $y$, vì bản sửa thường nằm ở cuối. Nếu không có khối mã nào, lấy từ chữ `SELECT` hoặc `WITH` đầu tiên trở đi.
- (2) Nếu có dấu chấm phẩy, chỉ giữ phần đứng trước dấu chấm phẩy đầu tiên, vì mỗi lần SQLite chỉ chạy một câu lệnh.

Toàn bộ $y$ được lưu vào hội thoại $H = P + [(\text{assistant}, y)]$. Nhờ vậy, nếu phải sửa ở bước 3, mô hình vẫn thấy câu trả lời cũ của mình.

#### c. Chạy thử truy vấn trên SQLite

Truy vấn $s$ do mô hình viết nên có thể sai theo cách gây hại. Hệ thống đặt hai giới hạn khi chạy:

- Chỉ đọc: $s$ không thể sửa hoặc xóa dữ liệu trong $D$.
- Tối đa 30 giây: truy vấn chạy quá thời gian này bị dừng. Ví dụ, bảng `satscores` có 2.269 dòng, bảng `schools` có 17.686 dòng. Nếu mô hình quên điều kiện `cds = CDSCode`, SQLite phải ghép mỗi dòng của bảng này với mọi dòng của bảng kia, tức hơn 40 triệu cặp.

Nếu không tách được truy vấn nào từ $y$, hệ thống ghi nhận là lỗi và chuyển sang bước 3, không chạy SQLite.

## 2.3. BƯỚC 3: PHẢN HỒI THỰC THI (PHTT)

### 2.3.1. Mục tiêu, đầu vào và đầu ra

Sau bước 2, hệ thống có truy vấn $s$ và kết quả chạy của nó. Mục tiêu của bước 3 là phát hiện những truy vấn có dấu hiệu sai và giúp mô hình sửa lại.

- Đầu vào: mô hình $M'$, hội thoại $H$, truy vấn $s$ cùng kết quả chạy, cơ sở dữ liệu $D$ và số lượt sửa tối đa $R$.
- Đầu ra: truy vấn SQL cuối cùng.

Qua các lượt sửa, hệ thống ghi lại mọi truy vấn đã thử và kết quả của chúng vào lịch sử $T$. Truy vấn cuối cùng được chọn dựa trên $T$ (Hình 2.8).

<p align="center">
  <img src="hinh/hinh-2-8-phan-hoi-thuc-thi.png" width="530" alt="Hình 2.8. Quy trình phản hồi thực thi và lựa chọn truy vấn cuối cùng">
</p>

*Hình 2.8. Quy trình phản hồi thực thi và lựa chọn truy vấn cuối cùng*

### 2.3.2. Cách tiếp cận và lý do chọn

PHTT chỉ yêu cầu sửa khi có dấu hiệu sai. Một cách khác là yêu cầu mô hình xem lại mọi truy vấn. Nhóm đã thử cách này trên tập kiểm định: số lần gọi tăng từ khoảng 1,2 lên hơn 2 lần mỗi câu, trong khi 14 câu vốn đúng của Qwen và 11 câu của Gemma bị sửa thành sai (mục 3.2.2c). Vì vậy, nếu kết quả chạy không có dấu hiệu sai, hệ thống giữ nguyên truy vấn.

Phản hồi có kèm gợi ý lấy từ cơ sở dữ liệu. Self-Debugging (Chen et al., 2024) cũng cho mô hình xem kết quả chạy để tự sửa. Tuy nhiên, chỉ biết `position = 'Thành viên'` trả về 0 thì mô hình vẫn chưa biết phải thay bằng giá trị nào. Hệ thống tra thêm các giá trị có trong cột `position` rồi gửi kèm.

Việc phát hiện lỗi, tìm nguyên nhân, tra gợi ý và soạn phản hồi do chương trình thực hiện theo quy tắc, không gọi mô hình ngôn ngữ. Nhờ vậy, mỗi lượt sửa chỉ tốn một lần gọi mô hình.

### 2.3.3. Cách thực hiện

#### a. Phân tích kết quả thực thi

Kết quả chạy truy vấn được xếp vào một trong năm trạng thái ở Bảng 2.1. Trừ dòng `timeout`, các ví dụ đều lấy trên cơ sở dữ liệu câu lạc bộ sinh viên ở phần Mở đầu.

**Bảng 2.1.** Phân loại kết quả thực thi và điều kiện kích hoạt phản hồi

| Trạng thái | Kết quả chạy | Ví dụ | Yêu cầu sửa |
|:---|:---|:---|:---|
| `error` | SQLite báo lỗi, hoặc không tách được truy vấn | Gọi cột `role` không tồn tại | Có |
| `timeout` | Quá 30 giây | Nối hai bảng lớn mà thiếu điều kiện nối | Có |
| `empty` | 0 dòng | Lấy tên những người có `position = 'Thành viên'` | Có |
| `null` | Có dòng nhưng mọi ô đều là `NULL` | Tính tổng thu với `source = 'Tài trợ'` | Có |
| `ok` | Có ít nhất một giá trị khác `NULL` | Đếm số người trong bảng `member` | Chỉ khi có cảnh báo |

Bốn trạng thái đầu là dấu hiệu sai rõ ràng. Trạng thái `ok` cần xét thêm, vì truy vấn sai vẫn có thể trả về một con số. Hệ thống kiểm tra lần lượt hai quy tắc:

- (1) `zero_result`: kết quả chỉ có một ô và ô đó bằng 0. Đây là trường hợp đếm số người có `position = 'Thành viên'`.
- (2) `vi_literal`: truy vấn so sánh một cột với chuỗi tiếng Việt có dấu, mà cột đó không lưu chuỗi này. Đây là trường hợp `position <> 'Thành viên'` ở mục 1.1.3, trả về 33 thay vì 7. Quy tắc này chỉ được xét khi quy tắc (1) không áp dụng.

Nếu một trong hai quy tắc đúng, truy vấn bị gắn cảnh báo và mô hình được yêu cầu xem lại. Cảnh báo có thể nhầm, chẳng hạn khi đáp án đúng thật sự là 0. Khi đó mô hình được phép giữ nguyên truy vấn.

Hai quy tắc này được rút ra từ việc phân tích lỗi trên tập kiểm tra với prompt không có mô tả cột (Phụ lục C.1), sau đó mới được chọn trên tập kiểm định (mục 3.2.2c).

#### b. Chẩn đoán nguyên nhân và tra cứu thông tin

Muốn sửa được, mô hình cần biết chỗ nào sai và nên thay bằng gì. Hệ thống phân tích cú pháp của $s$ bằng thư viện `sqlglot`, đối chiếu với $D$, rồi tạo ra ba loại thông tin.

Gợi ý lược đồ được dùng khi SQLite báo sai tên bảng hoặc tên cột. Chẳng hạn, mô hình lọc `major_name = 'Physics'` nhưng truy vấn chỉ dùng bảng `member`, nên SQLite báo không có cột `major_name`. Hệ thống tìm thấy cột này ở bảng `major` và nhắc mô hình nối thêm bảng đó. Nếu không bảng nào có cột cần tìm, hệ thống đưa ra các tên gần giống, nếu có. Ở mẫu `bird-dev-00012`, mô hình viết `Enrollment_K_12` và được gợi ý tên đúng là `Enrollment (K-12)` (Phụ lục A.3).

Gợi ý giá trị được dùng khi kết quả rỗng, toàn `NULL`, hoặc có cảnh báo. Hệ thống lấy từng chuỗi trong điều kiện lọc và tìm trong cột tương ứng theo thứ tự sau, dừng ở mức đầu tiên có kết quả:

- (1) Giá trị chỉ khác chữ hoa, chữ thường hoặc khoảng trắng ở hai đầu. Ví dụ, `'member'` được gợi ý thành `'Member'`.
- (2) Giá trị có chứa chuỗi cần tìm.
- (3) Giá trị có nhiều ký tự giống chuỗi cần tìm.
- (4) Nếu vẫn không có, lấy tối đa năm giá trị trong cột làm mẫu. Ví dụ, với `'Thành viên'`, hệ thống gửi `'Member'`, `'Inactive'`, `'President'`, `'Vice President'`, `'Treasurer'`.

Chẩn đoán cho biết phần nào của truy vấn gây ra vấn đề. Giả sử truy vấn tìm người có `position = 'Thành viên'` và `t_shirt_size = 'Large'`, kết quả là 0 dòng. Hệ thống chạy riêng từng điều kiện và thấy chỉ điều kiện `position = 'Thành viên'` là không khớp dòng nào. Với truy vấn quá 30 giây, hệ thống kiểm tra xem có phép nối nào thiếu điều kiện không. Danh sách đầy đủ nằm ở Phụ lục A.4.

#### c. Xây dựng phản hồi và sửa truy vấn

Gọi $n$ là số lượt sửa đã dùng. Nếu $n < R$, hệ thống ghép các thông tin ở phần b thành một tin nhắn và gửi cho mô hình. Với truy vấn đếm số người có `position = 'Thành viên'`, tin nhắn là:

````text
I executed your query on the database. It ran, but the result looks wrong.

What the database shows:
- The result is a single 0. If the question expects a non-zero count or total, a filter or join probably does not match the stored data.
- The condition position = 'Thành viên' alone matches no row.
- member.position has no value 'Thành viên'. Stored values include: 'Member', 'Inactive', 'President', 'Vice President', 'Treasurer'.

Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block.
````

Tin nhắn nào cũng gồm ba phần theo thứ tự này:

- (1) Truy vấn chạy ra sao: câu mở đầu thay đổi theo trạng thái, như ở Bảng 2.2.
- (2) Cơ sở dữ liệu cho thấy gì: đây là các gợi ý và chẩn đoán ở phần b. Nếu không có thông tin nào thì bỏ qua phần này.
- (3) Cần làm gì: với `error` và `timeout`, truy vấn chắc chắn phải sửa. Với các trạng thái khác, mô hình được phép giữ nguyên truy vấn nếu tin rằng kết quả đã đúng.

Tin nhắn không chứa truy vấn chuẩn hay kết quả của truy vấn chuẩn. Mọi thông tin đều lấy từ truy vấn của mô hình và từ $D$.

**Bảng 2.2.** Thông báo gửi cho mô hình theo trạng thái thực thi

| Trạng thái | Nội dung mở đầu |
|:---|:---|
| `error` | I executed your query on the database and it failed:<br>`<error>` |
| `timeout` | I executed your query on the database and it did not finish within 30 seconds. Write a more efficient query. |
| `empty` | I executed your query on the database. It ran but returned 0 rows. |
| `null` | I executed your query on the database. It ran but returned only NULL. |
| `ok` có cảnh báo | I executed your query on the database. It ran, but the result looks wrong. |

Tin nhắn được nối vào cuối hội thoại $H$, nên mô hình thấy cả câu hỏi, truy vấn cũ và phản hồi. Mô hình viết câu trả lời mới, từ đó hệ thống tách ra truy vấn mới $s'$ như ở mục 2.2.3b.

#### d. Điều kiện dừng và lựa chọn truy vấn cuối cùng

Đề tài đặt $R = 2$ (mục 3.2.2c). Như vậy mỗi câu hỏi gọi mô hình tối đa ba lần: một lần viết và hai lượt sửa. Vòng sửa có thể dừng sớm hơn. Các trường hợp dừng được liệt kê ở Bảng 2.3, trong đó $s$ là truy vấn vừa chạy, $s'$ là truy vấn mô hình viết lại, $T$ là lịch sử các truy vấn đã chạy.

**Bảng 2.3.** Các điều kiện dừng vòng sửa

| Mã | Khi nào dừng | Vì sao dừng |
|:---|:---|:---|
| `accepted` | $s$ có trạng thái `ok` và không có cảnh báo | Không còn dấu hiệu sai |
| `unchanged` | $s'$ giống hệt $s$ | Mô hình giữ ý kiến của mình |
| `repeated` | $s'$ khác $s$ nhưng đã có trong $T$ | Mô hình quay lại truy vấn cũ, sửa tiếp sẽ lặp vòng |
| `max_rounds` | $s$ vẫn có dấu hiệu sai nhưng $n = R$ | Hết lượt sửa |

Khi dừng, hệ thống nộp truy vấn sau cùng của mô hình. Có một ngoại lệ: nếu truy vấn này báo lỗi hoặc quá thời gian, mà trong $T$ có truy vấn chạy được, thì nộp truy vấn chạy được gần nhất.

Mẫu `bird-dev-01127` rơi vào ngoại lệ này. Truy vấn đầu tiên của Qwen trả về 0 dòng. Hai lượt sửa sau đều gọi cột không tồn tại (`T1.nationality`, rồi `T1.agility`) nên báo lỗi. Hết lượt sửa, hệ thống nộp lại truy vấn đầu tiên.

#### e. Minh họa trọn vòng trên mẫu `bird-dev-01429`

Mẫu này thuộc cơ sở dữ liệu câu lạc bộ sinh viên. Câu hỏi là “Liệt kê thành phố và bang của các thành viên đã đăng ký thuộc khoa Khoa Điện tử và Công nghệ Phần mềm.” Kiến thức ngoài cho biết tên khoa nằm ở cột `department`, còn thành viên đã đăng ký có `position = 'Member'`. Trong dữ liệu, khoa này có tên `'Electrical and Computer Engineering Department'`.

Ở lần viết đầu ($n = 0$), Qwen-SFT nối đúng ba bảng nhưng ghi thiếu chữ `Department`:

```sql
SELECT T1.city, T1.state
FROM zip_code AS T1
INNER JOIN member AS T2 ON T1.zip_code = T2.zip
INNER JOIN major AS T3 ON T2.link_to_major = T3.major_id
WHERE T3.department = 'Electrical and Computer Engineering'
AND T2.position = 'Member'
```

Truy vấn trả về 0 dòng, trạng thái `empty`, nên hệ thống yêu cầu sửa.

Để tìm nguyên nhân, hệ thống giữ nguyên các phép nối và thử từng điều kiện lọc. Kết quả ở Bảng 2.4 cho thấy điều kiện về tên khoa làm mất hết dữ liệu.

**Bảng 2.4.** Số dòng trả về khi kiểm tra từng điều kiện lọc của mẫu `bird-dev-01429`

| Điều kiện áp dụng sau khi nối ba bảng | Số dòng |
|:---|---:|
| Không áp dụng điều kiện lọc | 32 |
| Chỉ lọc theo `T2.position = 'Member'` | 26 |
| Chỉ lọc theo `T3.department = 'Electrical and Computer Engineering'` | 0 |

Tiếp theo, hệ thống tra giá trị. Trong cột `department` có một giá trị chứa chuỗi mô hình đã viết. Tin nhắn gửi cho mô hình có dòng:

```text
- major.department has no value 'Electrical and Computer Engineering'. Stored values include: 'Electrical and Computer Engineering Department'.
```

Ở lượt sửa thứ nhất ($n = 1$), mô hình thay đúng tên khoa và giữ nguyên phần còn lại. Truy vấn mới trả về hai dòng, trùng với kết quả của truy vấn chuẩn: Georgetown, South Carolina và Fargo, North Dakota. Trạng thái là `ok`, không có cảnh báo, nên vòng sửa dừng với mã `accepted`.

Với cùng câu hỏi này, Qwen gốc lọc theo nguyên chuỗi `'Khoa Điện tử và Công nghệ Phần mềm'`. Không có giá trị nào gần giống chuỗi này, nên hệ thống chỉ gửi được năm tên khoa làm mẫu, và khoa cần tìm không nằm trong đó. Mô hình chọn nhầm một khoa khác, truy vấn trả về năm dòng và vòng sửa dừng với kết quả sai. Ở mẫu này, nhờ SFT mà truy vấn đầu tiên đủ gần để PHTT tìm ra giá trị đúng.

### 2.3.4. Điểm cải tiến

Vòng sửa cơ bản chạy thử truy vấn, gửi lỗi hoặc kết quả cho mô hình rồi yêu cầu viết lại. So với cách này, đề tài thêm ba điểm:

- Tra giá trị sau khi chạy thử: hệ thống chỉ tra những cột và chuỗi mà mô hình vừa dùng sai, nên phản hồi ngắn và đúng chỗ.
- Kiểm tra cả truy vấn chạy được: hai quy tắc `zero_result` và `vi_literal` phát hiện thêm một số truy vấn sai mà SQLite không báo lỗi.
- Chỉ ra điều kiện gây lỗi: hệ thống thử riêng từng điều kiện lọc và phép nối, thay vì để mô hình tự đoán.

Bảng 3.10 đo riêng phần đóng góp của từng điểm. Hai điểm đầu làm EX tăng ở cả hai mô hình. Điểm thứ ba chỉ tăng rất ít, chưa đủ để kết luận là có tác dụng.

## 2.4. MÃ GIẢ TOÀN BỘ QUY TRÌNH

Thuật toán 2.1 gồm hai phần. Dòng 1–7 là bước 1, chỉ chạy một lần. Dòng 8–10 là bước 2 và bước 3, chạy lại cho mỗi câu hỏi.

**Thuật toán 2.1.** Quy trình kết hợp tinh chỉnh có giám sát và phản hồi thực thi

```text
Đầu vào: mô hình gốc M, tập huấn luyện S, tập kiểm định V, số epoch E,
         câu hỏi tiếng Việt q, cơ sở dữ liệu D, mô tả cột C,
         kiến thức ngoài K (nếu có), số lượt sửa tối đa R
Đầu ra:  truy vấn SQL cuối cùng

    // 1. Tinh chỉnh có giám sát và chọn bộ điều hợp (chạy một lần)
 1  giữ cố định M;  khởi tạo bộ điều hợp LoRA θ
 2  for epoch = 1, 2, …, E:
 3      for mỗi nhóm J mẫu trong S:
 4          tính mất mát cross-entropy trên phần SQL và cập nhật θ
 5      lưu checkpoint của θ
 6  (c*, α*) ← checkpoint và hệ số α có EX cao nhất trên V
 7  M' ← nạp bộ điều hợp c* với hệ số α* vào M

    // 2. Sinh SQL ban đầu và chạy phản hồi thực thi
 8  P ← dựng prompt(q, D, C, K)
 9  y ← M'(P);  H ← P + [(assistant, y)];  s ← tách SQL từ y
10  return vòng lặp phản hồi(M', H, s, D, R)
```

Dòng 10 gọi vòng lặp phản hồi ở Thuật toán 2.2, với `kq` là kết quả chạy, `tt` là trạng thái (Bảng 2.1), `cb` là cảnh báo, `g` là gợi ý và `p` là tin nhắn phản hồi.

**Thuật toán 2.2.** Vòng lặp phản hồi thực thi cho một câu hỏi

```text
Đầu vào: mô hình M, hội thoại ban đầu H, truy vấn ban đầu s,
         cơ sở dữ liệu D, số lượt sửa tối đa R
Đầu ra:  truy vấn SQL cuối cùng

 1  T ← []
 2  for n = 0, 1, …, R:
 3      kq ← chạy chỉ đọc(D, s);  tt ← phân loại(kq)
 4      cb ← cảnh báo(D, s, kq) nếu tt = ok, ngược lại ∅
 5      thêm (s, kq, tt) vào T
 6      if tt = ok và cb = ∅:  dừng (accepted)
 7      if n = R:              dừng (max_rounds)
 8      g ← chẩn đoán và tra gợi ý(D, s, kq, cb)
 9      p ← soạn phản hồi(tt, kq, cb, g)
10      H ← H + [(user, p)];  y ← M(H);  H ← H + [(assistant, y)]
11      s' ← tách SQL từ y
12      if s' = s:  dừng (unchanged)
13      if s' ∈ T:  s ← s';  dừng (repeated)
14      s ← s'
15  if trạng thái của s trong T là error hoặc timeout:
16      if T có truy vấn chạy thành công:
17          return truy vấn chạy thành công gần nhất trong T
18  return s
```

Ở dòng 3, nếu không tách được truy vấn nào thì `tt` là `error`. Ở dòng 13, khi mô hình quay lại một truy vấn cũ, `s` được gán bằng truy vấn đó để dòng 15 kiểm tra đúng trạng thái của nó.

---

# CHƯƠNG 3: THỰC NGHIỆM PHƯƠNG PHÁP ĐỀ XUẤT

Cho hai mô hình Qwen2.5-Coder-7B và Gemma 4 E4B. Mỗi mô hình được đánh giá với bốn cấu hình: zero-shot, PHTT, SFT và SFT + PHTT. Mọi cấu hình đều được chấm bằng EX trên cùng 1.534 câu hỏi của ViBIRD. Mục 3.1 và 3.2 trình bày dữ liệu và thiết lập. Mục 3.3 dùng kết quả để trả lời bốn câu hỏi nghiên cứu.

## 3.1. CHUẨN BỊ TẬP DỮ LIỆU

### 3.1.1. Bộ dữ liệu ViBIRD và làm sạch dữ liệu

ViBIRD được tác giả chia sẵn thành hai phần. Phần train gồm 9.428 câu trên 69 cơ sở dữ liệu, dùng để huấn luyện. Phần dev gồm 1.534 câu trên 11 cơ sở dữ liệu khác, dùng để đánh giá. Mỗi câu hỏi đều có nhãn là một truy vấn chuẩn. Đề tài lấy toàn bộ phần dev làm **tập kiểm tra**, và chia phần train thành **tập huấn luyện** và **tập kiểm định** (mục 3.1.2).

EX so kết quả của mô hình với kết quả của truy vấn chuẩn, nên truy vấn chuẩn phải chạy ra kết quả đúng. Phần train có những câu không thỏa điều kiện này. Xét câu `bird-train-06431` trên cơ sở dữ liệu `retail_world`: “Mô tả của danh mục mà tofu thuộc về là gì?”. Truy vấn chuẩn là:

```sql
SELECT T1.Description
FROM Categories AS T1
INNER JOIN Products AS T2 ON T1.CategoryID = T2.CategoryID
WHERE T2.ProductName = 'tofu'
```

Cột `ProductName` lưu `'Tofu'`, viết hoa chữ T, nên truy vấn này trả về 0 dòng. Nếu mô hình viết đúng `'Tofu'`, kết quả là một dòng `Dried fruit and bean curd` và bị chấm sai.

Nhóm chạy lại 9.428 truy vấn chuẩn của phần train trên SQLite, mỗi truy vấn tối đa 30 giây, và loại 607 câu (6,4%) thuộc bốn trường hợp:

- (1) Báo lỗi (350 câu): truy vấn gọi bảng hoặc cột không tồn tại. Riêng `retail_world` có 330 câu, chẳng hạn 72 câu gọi bảng `Order Details` không có trong tệp dữ liệu.
- (2) Quá thời gian (129 câu): 125 câu vượt 30 giây ở lần chạy đầu, 4 câu vượt 30 giây khi chạy lại.
- (3) Sai giá trị lọc (103 câu): giá trị trong truy vấn khác giá trị được lưu, như `'tofu'` ở trên.
- (4) Đọc bảng rỗng (25 câu): chẳng hạn bảng `Customer` của `works_cycles` có 0 dòng. Truy vấn sai của mô hình cũng dễ trả về rỗng và được chấm đúng.

Phần train còn 8.821 câu (Hình 3.1). Tập kiểm tra giữ đủ 1.534 câu để so sánh được với các nghiên cứu khác. Cả 1.534 truy vấn chuẩn của tập này đều chạy được khi không giới hạn thời gian.

![Hình 3.1. Các bước sàng lọc và phân chia dữ liệu từ phần train của ViBIRD](hinh/hinh-3-3-sang-loc-du-lieu.png)

*Hình 3.1. Các bước sàng lọc và phân chia dữ liệu từ phần train của ViBIRD*

### 3.1.2. Chia tập huấn luyện, kiểm định và kiểm tra

Tập kiểm tra đã có sẵn 1.534 câu. Phần train được chia thành hai tập: tập huấn luyện để dạy mô hình và tập kiểm định để chọn cấu hình (Bảng 3.1).

Phần train có nhiều câu hỏi trên cùng một cơ sở dữ liệu, chẳng hạn `disney` có 115 câu. Giả sử 100 câu được dùng để huấn luyện và 15 câu để kiểm định. Khi làm 15 câu này, mô hình đã quen các bảng và cột của `disney`. Trong thực tế, người dùng có thể hỏi trên một cơ sở dữ liệu mà mô hình chưa gặp bao giờ. Do đó, nhóm xếp cả 115 câu của `disney` vào tập kiểm định, và làm tương tự với các cơ sở dữ liệu khác: mỗi cơ sở dữ liệu chỉ thuộc một tập.

Nhóm chọn 7 cơ sở dữ liệu cho tập kiểm định. Tập này chỉ lấy khoảng 500 câu để dành phần lớn dữ liệu cho huấn luyện. Tỷ lệ các loại truy vấn trong tập này cần gần với phần train, để tập kiểm định không quá dễ hoặc quá khó. Nhóm thử 200 cách chọn ngẫu nhiên và lấy cách có tỷ lệ gần nhất (Phụ lục D). Sau khi loại các câu lỗi ở mục 3.1.1, tập kiểm định còn 551 câu (6,2%) và tập huấn luyện còn 8.270 câu (Bảng 3.2).

**Bảng 3.1.** Quy mô và vai trò của các tập dữ liệu

| Tập | Số câu hỏi | Số cơ sở dữ liệu | Vai trò |
|:---|---:|---:|:---|
| Huấn luyện | 8.270 | 62 | Chuẩn bị dữ liệu SFT và chọn ví dụ few-shot |
| Kiểm định | 551 | 7 | Chọn mô hình, cấu hình phản hồi, ví dụ few-shot, checkpoint và hệ số LoRA |
| Kiểm tra | 1.534 | 11 | Đánh giá và phân tích lỗi trên toàn bộ phần dev |

**Bảng 3.2.** Số câu theo loại truy vấn SQL ở ba tập dữ liệu

| Loại truy vấn | Ý nghĩa | Huấn luyện | Kiểm định | Kiểm tra |
|:---|:---|---:|---:|---:|
| `JOIN` | Nối bảng, không sắp xếp, gom nhóm hay lồng truy vấn | 4.602 | 311 | 843 |
| `AGG_ONLY` | Chỉ tính gộp (`COUNT`, `SUM`, `AVG`…) trên một bảng | 790 | 48 | 150 |
| `JOIN_ORDER` | Nối bảng kèm sắp xếp hoặc giới hạn số dòng | 730 | 51 | 160 |
| `GROUP_BY` | Gom nhóm bằng `GROUP BY` | 608 | 45 | 76 |
| `NESTED` | Có truy vấn con lồng nhau | 605 | 35 | 123 |
| `SELECT_WHERE` | Lọc trên một bảng bằng `WHERE` | 595 | 40 | 119 |
| `ORDER_LIMIT` | Sắp xếp hoặc giới hạn số dòng trên một bảng | 229 | 16 | 49 |
| `GROUP_HAVING` | Gom nhóm kèm điều kiện `HAVING` | 79 | 5 | 11 |
| `SET_OP` | Chủ yếu dùng phép hợp, giao hoặc trừ | 27 | 0 | 3 |
| `SIMPLE` | Chọn cột, không có điều kiện | 5 | 0 | 0 |
| **Tổng** |  | **8.270** | **551** | **1.534** |

*Loại truy vấn là nhãn có sẵn trong ViBIRD. Cột ý nghĩa do nhóm tóm tắt từ các truy vấn của từng loại.*

Tập kiểm tra còn có nhãn độ khó: 925 câu dễ, 464 câu trung bình và 145 câu khó.

### 3.1.3. Dữ liệu huấn luyện SFT

Một truy vấn chuẩn chạy được vẫn có thể trả lời sai câu hỏi. Xét câu `bird-train-00244`: “Vui lòng liệt kê họ tên đầy đủ của tất cả khách hàng nam sinh sau năm 1990.”. Truy vấn chuẩn là:

```sql
SELECT first, middle, last FROM client WHERE year > 1990
```

Truy vấn này thiếu điều kiện `sex = 'Male'`, nên trả về 1.080 khách hàng, trong đó có 550 khách hàng nữ. Kết quả đúng chỉ gồm 530 khách hàng nam. Nếu học từ câu này, mô hình sẽ học cách bỏ qua chữ “nam” trong câu hỏi.

Vì vậy, nhóm rà lại 8.270 câu của tập huấn luyện và loại 108 câu (Bảng D.1):

- (1) 66 câu có truy vấn chuẩn không khớp với câu hỏi, như ví dụ trên.
- (2) 18 câu có giá trị lọc không xuất hiện trong câu hỏi hay kiến thức ngoài, nên mô hình không có cách nào biết để viết ra.
- (3) 12 câu có kiến thức ngoài vô nghĩa, chẳng hạn chỉ ghi `FALSE;`, và câu hỏi không đủ thông tin để bù lại.
- (4) 10 câu trùng nhau hoặc mâu thuẫn nhau: cùng đầu vào nhưng khác truy vấn chuẩn.
- (5) 2 câu không xác nhận lại được kết quả khi chạy lại.

Còn lại 8.162 câu. Mỗi câu được viết thành một hội thoại có cùng dạng với prompt lúc sử dụng (mục 2.1.3a). Hội thoại dài nhất có 14.590 token, dưới giới hạn 16.384, nên không câu nào bị cắt bớt.

## 3.2. THIẾT LẬP THỰC NGHIỆM

### 3.2.1. Lựa chọn mô hình và môi trường chạy

#### a. Lựa chọn mô hình

Nhóm cho 12 mô hình trả lời 551 câu của tập kiểm định, chưa dùng PHTT hay SFT. Các mô hình có từ 3,8 đến 9,7 tỉ tham số (Phụ lục B). Mục đích của vòng này là lọc ra những mô hình viết SQL tốt nhất. Do phải chạy nhiều mô hình trên một GPU 24 GB, prompt chỉ gồm lược đồ, kiến thức ngoài và câu hỏi, chưa có mô tả cột.

Qwen2.5-Coder-7B đứng đầu với EX 58,80%, nên được chọn làm mô hình thứ nhất (Hình 3.2). Hai mô hình kế tiếp gần như ngang nhau: Gemma 4 E4B đạt 54,08% và Qwen3.5-9B đạt 52,81%, chênh 7 câu ($p=0{,}534$, kiểm định McNemar). Nhóm chọn Gemma 4 E4B, vì Qwen3.5-9B cùng họ với mô hình thứ nhất.

![Hình 3.2. EX zero-shot của 12 mô hình trên tập kiểm định](hinh/hinh-4-1-chon-mo-hinh-tune.png)

*Hình 3.2. EX zero-shot của 12 mô hình trên tập kiểm định*

#### b. Môi trường chạy

Từ bước tinh chỉnh trở đi, prompt có thêm mô tả cột (Bảng 3.3). Ở tập kiểm tra, 300 câu hỏi (19,6%) liên quan đến cột có tên như `A2`, mà cả lược đồ lẫn kiến thức ngoài đều không cho biết cột đó lưu gì. Prompt lúc này dài hơn, có câu tới hơn 14.000 token, nên nhóm chuyển sang GPU 48 GB.

**Bảng 3.3.** Hai loại prompt trong thực nghiệm

| Nội dung | Không có mô tả cột | Có mô tả cột |
|:---|:---|:---|
| Dùng để | Lọc mô hình, thử few-shot và các thành phần đầu tiên của PHTT | Tinh chỉnh, chọn cấu hình cuối cùng, đánh giá trên tập kiểm tra |
| GPU sinh truy vấn | NVIDIA L4 24 GB | NVIDIA L40S 48 GB |

Các mô hình đều chạy bằng vLLM 0.34.0 (Kwon et al., 2023), trọng số BF16, tối đa 1.024 token cho mỗi câu trả lời. Mô hình luôn chọn token có xác suất cao nhất. GPU dùng để tinh chỉnh ghi ở Bảng 3.4.

### 3.2.2. Lựa chọn siêu tham số của từng bước

Mọi lựa chọn trong mục này đều dựa trên EX của tập kiểm định.

#### a. Bước 1: Tinh chỉnh mô hình

Qwen và Gemma được huấn luyện với cùng một cấu hình (Bảng 3.4). Quá trình này mất 4,92 giờ với Qwen và 8,04 giờ với Gemma.

Sau huấn luyện còn hai lựa chọn: checkpoint nào và hệ số $\alpha$ nào khi sử dụng. Hàm mất mát trên tập kiểm định thấp nhất ở bước 100 với Qwen và bước 300 với Gemma, sau đó tăng nhẹ (Hình 3.3). Tuy nhiên, hàm mất mát chỉ đo sai số của từng token, còn đề tài cần truy vấn cho kết quả đúng. Vì vậy, nhóm so EX của hai checkpoint cuối epoch, chọn một, rồi thử hai giá trị $\alpha$ trên checkpoint đó (Bảng 3.5).

**Bảng 3.4.** Cấu hình huấn luyện LoRA dùng chung cho Qwen và Gemma

| Tham số | Giá trị |
|:---|:---|
| Hạng $r$, hệ số $\alpha$, dropout | 16, 32, 0,05 |
| Số tham số được huấn luyện | 40,37 triệu (0,53%) ở Qwen, 34,88 triệu (0,44%) ở Gemma |
| Bộ tối ưu, tốc độ học tối đa | AdamW, $10^{-4}$ |
| Số mẫu mỗi lần cập nhật | 16 |
| Độ dài tối đa | 16.384 token |
| Số epoch | 2, mỗi epoch 511 bước cập nhật |
| GPU | Một NVIDIA A100 80 GB |

*Cấu hình đầy đủ ở Bảng B.2.*

![Hình 3.3. Hàm mất mát trên tập huấn luyện và tập kiểm định theo bước cập nhật](hinh/hinh-4-5-loss-sft.png)

*Hình 3.3. Hàm mất mát trên tập huấn luyện và tập kiểm định theo bước cập nhật*

**Bảng 3.5.** EX (%) trên tập kiểm định theo checkpoint và hệ số $\alpha$

| Mô hình | Bước 511 | Bước 1.022 | $\alpha=16$ | $\alpha=32$ | Cấu hình được chọn |
|:---|---:|---:|---:|---:|:---|
| Qwen | **64,25** | 64,07 | 64,07 | **64,43** | bước 511, $\alpha=32$ |
| Gemma | 56,62 | **58,98** | **60,44** | 59,17 | bước 1.022, $\alpha=16$ |

*Checkpoint và $\alpha$ được so trong hai lượt chạy riêng. Vì vậy, cùng một cấu hình có thể lệch nhau 1 câu giữa hai lượt.*

Với Gemma, checkpoint bước 1.022 đúng nhiều hơn bước 511 là 13 câu, dù hàm mất mát cao hơn. Các chênh lệch còn lại đều nhỏ: ở Qwen, hai checkpoint chỉ hơn kém 1 câu và hai giá trị $\alpha$ hơn kém 2 câu; ở Gemma, hai giá trị $\alpha$ hơn kém 7 câu ($p=0{,}382$). Trong các trường hợp này, nhóm lấy cấu hình có EX cao hơn.

#### b. Bước 2: Sinh truy vấn SQL

Bước này không có tham số nào cần chọn thêm. Prompt có mô tả cột, không kèm ví dụ few-shot (mục 2.2.2), và cách sinh như ở mục 3.2.1b.

#### c. Bước 3: Phản hồi thực thi

Cách đơn giản nhất là chỉ yêu cầu sửa khi truy vấn báo lỗi hoặc quá thời gian. Khi đó EX đạt 60,44% ở Qwen và 55,54% ở Gemma. Nếu sửa thêm các truy vấn trả về rỗng hoặc toàn `NULL`, kèm gợi ý giá trị, EX tăng lên 60,98% và 57,89% (Hình 3.4).

Nếu yêu cầu xem lại mọi truy vấn, EX giảm còn 59,17% và 57,53%. Mô hình sửa hỏng 14 câu vốn đúng ở Qwen và 11 câu ở Gemma, trong khi số lần gọi tăng gấp đôi. Vì vậy, hệ thống chỉ yêu cầu sửa khi có dấu hiệu sai.

![Hình 3.4. EX trên tập kiểm định theo cấu hình phản hồi (trái) và theo số lượt sửa tối đa (phải)](hinh/hinh-3-4-cau-hinh-phan-hoi.png)

*Hình 3.4. EX trên tập kiểm định theo cấu hình phản hồi (trái) và theo số lượt sửa tối đa (phải)*

Mỗi câu được sửa tối đa 2 lượt. Khi cho phép 4 lượt, Qwen chỉ đúng thêm 1 câu, còn Gemma không thêm câu nào.

Tiếp theo, nhóm thêm gợi ý lược đồ. Qwen đúng thêm 9 câu và không câu nào bị sửa hỏng ($p=0{,}004$), còn EX của Gemma gần như không đổi. Cấu hình này được gọi là **PHTT cơ bản**.

Các lượt thử trên dùng prompt không có mô tả cột. Nhóm chuyển sang prompt có mô tả cột, chạy lại PHTT cơ bản, rồi thêm hai cảnh báo `zero_result`, `vi_literal`. So với PHTT cơ bản trên cùng prompt này, EX tăng 1,63 điểm phần trăm ở Qwen ($p=0{,}022$) và 2,72 điểm ở Gemma ($p=0{,}0015$). Khi thêm tiếp chẩn đoán, Qwen đúng thêm 3 câu và Gemma bớt 1 câu, chưa đủ để kết luận là có tác dụng. Nhóm vẫn giữ chẩn đoán vì số lần gọi mô hình hầu như không tăng. Các lựa chọn đã thử được liệt kê ở Phụ lục A.5.

Cấu hình cuối cùng ở Bảng 3.6 được gọi là **PHTT đầy đủ**, viết tắt là PHTT trong các mục sau.

**Bảng 3.6.** Cấu hình PHTT được chọn cho thực nghiệm chính

| Thành phần | Cấu hình lựa chọn |
|:---|:---|
| Điều kiện gửi phản hồi | Lỗi, quá thời gian, kết quả rỗng, toàn `NULL` hoặc có cảnh báo |
| Quy tắc cảnh báo | `zero_result` và `vi_literal` |
| Gợi ý | Giá trị và lược đồ |
| Chẩn đoán nguyên nhân | Có |
| Số lượt sửa tối đa | 2 |

### 3.2.3. Phương pháp so sánh

#### a. Bốn cấu hình của đề tài

Mỗi mô hình được chạy hai lượt trên 1.534 câu của tập kiểm tra: một lượt dùng mô hình gốc, một lượt dùng mô hình đã tinh chỉnh. Cả hai lượt đều bật PHTT. Trong mỗi lượt, truy vấn đầu tiên là kết quả khi không có PHTT, còn truy vấn cuối cùng là kết quả khi có PHTT. Nhờ vậy, hai lượt chạy cho bốn cấu hình:

- Zero-shot và PHTT: truy vấn đầu và truy vấn cuối của mô hình gốc.
- SFT và SFT + PHTT: truy vấn đầu và truy vấn cuối của mô hình đã tinh chỉnh.

PHTT và zero-shot có chung truy vấn đầu tiên, nên chênh lệch EX giữa hai cấu hình chỉ do các lượt sửa tạo ra. SFT và SFT + PHTT cũng vậy.

#### b. Các cách làm khác để đối chứng

Với cách tự xem lại, mô hình đọc lại truy vấn của mình tối đa 2 lượt nhưng không được biết kết quả chạy. So với cách này, PHTT cho thấy kết quả chạy có giúp mô hình sửa đúng hơn không.

Với few-shot, prompt có thêm 3 ví dụ lấy ngẫu nhiên từ tập huấn luyện, mỗi ví dụ gồm câu hỏi, kiến thức ngoài (nếu có) và truy vấn chuẩn. Đây là cách phổ biến để cải thiện mô hình mà không cần huấn luyện. Các cách chọn ví dụ khác được thử ở Phụ lục A.6.

#### c. Phép so sánh cho từng câu hỏi nghiên cứu

Mỗi câu hỏi nghiên cứu ứng với một nhóm phép so sánh trên cùng 1.534 câu (Bảng 3.7). Chẳng hạn, tác dụng của SFT được đo bằng chênh lệch giữa SFT và zero-shot.

**Bảng 3.7.** Phép so sánh dùng để trả lời từng câu hỏi nghiên cứu

| Câu hỏi | Nội dung | Phép so sánh | Kết quả |
|:---|:---|:---|:---|
| RQ1 | EX của mô hình gốc, tiếng Việt so với tiếng Anh | Zero-shot trên câu hỏi tiếng Việt và trên câu gốc tiếng Anh | Mục 3.3.1, 3.3.4 |
| RQ2 | Tác dụng của PHTT | PHTT với zero-shot, tự xem lại, few-shot; thêm lần lượt từng thành phần của PHTT | Mục 3.3.1, 3.3.2, 3.3.3 |
| RQ3 | Tác dụng của SFT | SFT với zero-shot, cả về EX và tỷ lệ lỗi im lặng | Mục 3.3.3, 3.3.4 |
| RQ4 | Tác dụng khi kết hợp | SFT + PHTT với PHTT và với SFT, cả về EX và chi phí | Mục 3.3.1 |

### 3.2.4. Thước đo đánh giá

Gọi $N$ là số câu hỏi của tập kiểm tra, $N = 1.534$.

#### a. Độ chính xác thực thi (EX)

Một câu được tính là đúng nếu truy vấn của mô hình và truy vấn chuẩn trả về cùng tập dòng (Li et al., 2023). Thứ tự dòng và các dòng trùng nhau được bỏ qua, còn thứ tự cột phải giống nhau. Câu báo lỗi hoặc quá thời gian được tính là sai. Với $N_{\text{đúng}}$ là số câu đúng:

$$
\mathrm{EX}=\frac{N_{\text{đúng}}}{N}\times 100\%.
$$

#### b. Soft F1

Soft F1 cho điểm cả khi kết quả chỉ đúng một phần. Với mỗi câu, các dòng của hai kết quả được ghép theo thứ tự rồi so từng giá trị. Gọi $TP$ là phần giá trị khớp, $FP$ là phần mô hình trả về thừa, $FN$ là phần còn thiếu so với đáp án. Mỗi dòng có tổng trọng số bằng 1, chia đều cho các cột. Khi đó:

$$
\mathrm{Soft\ F1}=\frac{2\,TP}{2\,TP+FP+FN}.
$$

Chẳng hạn, đáp án là một dòng gồm tên trường và số học sinh, còn mô hình chỉ đúng tên trường. Khi đó $TP=FP=FN=0{,}5$, nên Soft F1 bằng $0{,}5$, trong khi EX tính câu này là sai. Câu báo lỗi được 0 điểm. Nếu cả hai kết quả đều rỗng thì được 1 điểm. Soft F1 của cả tập là trung bình của $N$ câu.

#### c. Tỷ lệ thực thi thành công và tỷ lệ lỗi im lặng

Gọi $N_{\text{chạy}}$ là số câu có truy vấn cuối cùng chạy xong và không báo lỗi. Gọi $N_{\text{im lặng}}$ là số câu có truy vấn đầu tiên sai nhưng không có dấu hiệu để PHTT yêu cầu sửa. Khi đó:

$$
\text{Tỷ lệ thực thi thành công}=\frac{N_{\text{chạy}}}{N}\times 100\%,
$$

$$
\text{Tỷ lệ lỗi im lặng}=\frac{N_{\text{im lặng}}}{N}\times 100\%.
$$

#### d. Cách chấm

Khi chấm trên tập kiểm tra, truy vấn của mô hình được chạy tối đa 300 giây, còn truy vấn chuẩn không bị giới hạn.

Để biết chênh lệch EX giữa hai cấu hình có phải do ngẫu nhiên hay không, nhóm dùng kiểm định McNemar trên cùng 1.534 câu (Phụ lục E). Nếu $p<0{,}05$, chênh lệch được xem là có ý nghĩa thống kê.

## 3.3. KẾT QUẢ THỰC NGHIỆM

### 3.3.1. Kết quả của phương pháp đề xuất

SFT + PHTT cho EX cao nhất ở cả hai mô hình. So với zero-shot, EX tăng từ 46,28% lên 58,02% ở Qwen và từ 54,24% lên 63,89% ở Gemma (Bảng 3.8). EX tăng ở cả ba mức độ khó, nhiều nhất ở mức trung bình (Hình 3.5).

**Bảng 3.8.** Kết quả của các cấu hình trên tập kiểm tra

| Mô hình | Cấu hình | EX (%) | KTC 95% | Soft F1 (%) | Thực thi thành công (%) | Lần gọi/câu | Token/câu |
|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|
| Qwen | Zero-shot | 46,28 | 43,80–48,79 | 49,38 | 88,20 | 1,00 | 1.975 |
|  | Few-shot | 46,61 | 44,13–49,11 | 49,57 | 86,31 | 1,00 | 2.336 |
|  | Tự xem lại | 45,37 | 42,89–47,87 | 48,41 | 88,66 | 2,22 | 4.669 |
|  | PHTT | 52,28 | 49,78–54,77 | 56,20 | 98,31 | 1,36 | 2.756 |
|  | SFT | 53,46 | 50,95–55,94 | 56,12 | 94,33 | 1,00 | 1.972 |
|  | **SFT + PHTT** | **58,02** | 55,53–60,46 | **61,28** | **98,63** | 1,25 | 2.528 |
| Gemma | Zero-shot | 54,24 | 51,74–56,72 | 56,88 | 94,59 | 1,00 | 2.137 |
|  | Few-shot | 51,43 | 48,93–53,93 | 54,03 | 94,39 | 1,00 | 2.516 |
|  | Tự xem lại | 55,80 | 53,31–58,27 | 58,38 | 97,26 | 2,25 | 5.049 |
|  | PHTT | 61,54 | 59,08–63,94 | 65,08 | 99,35 | 1,27 | 2.807 |
|  | SFT | 57,56 | 55,07–60,01 | 59,85 | 96,41 | 1,00 | 2.122 |
|  | **SFT + PHTT** | **63,89** | 61,45–66,25 | **66,77** | **99,67** | 1,22 | 2.650 |

*KTC 95% là khoảng tin cậy Wilson của EX. Few-shot dùng 3 ví dụ ngẫu nhiên. Số token tính cả đầu vào và đầu ra, theo tokenizer của từng mô hình.*

![Hình 3.5. EX theo độ khó của câu hỏi ở bốn cấu hình](hinh/ch5-do-kho.png)

*Hình 3.5. EX theo độ khó của câu hỏi ở bốn cấu hình*

Khi chỉ dùng một cách, PHTT tốt hơn SFT ở Gemma ($p=0{,}0001$). Ở Qwen, hai cách chênh nhau 18 câu, chưa đủ để kết luận cách nào tốt hơn ($p=0{,}355$).

SFT + PHTT cũng tốn ít token hơn PHTT, vì mô hình đã tinh chỉnh viết đúng nhiều hơn ở lần đầu nên ít câu phải sửa. So với chỉ dùng SFT, các lượt sửa làm số token mỗi câu tăng khoảng 28% ở Qwen và 25% ở Gemma. Ngoài ra, SFT cần huấn luyện trước 4,92 giờ với Qwen và 8,04 giờ với Gemma.

### 3.3.2. So sánh với các phương pháp khác

Tự xem lại và few-shot đều cho EX thấp hơn PHTT (Bảng 3.8). Khi tự xem lại, Qwen sửa đúng 16 câu nhưng làm sai 29 câu ($p=0{,}072$), còn Gemma sửa đúng 45 câu và làm sai 21 câu ($p=0{,}004$). Như vậy, nhận xét của Huang et al. (2024) rằng tự sửa có thể làm kết quả kém đi không đúng với Gemma, còn ở Qwen thì chưa đủ để kết luận. Few-shot gần như không đổi EX của Qwen và làm EX của Gemma giảm 2,81 điểm phần trăm ($p=0{,}002$).

Bảng 3.9 đặt kết quả của đề tài cạnh các công trình đã công bố trên BIRD, bộ dữ liệu có cùng cơ sở dữ liệu và truy vấn chuẩn với ViBIRD.

**Bảng 3.9.** So sánh với một số công trình trên BIRD dev

| Công trình | Mô hình | Câu hỏi | EX (%) |
|:---|:---|:---:|:---:|
| BIRD (Li et al., 2023) | GPT-4 | Anh | 46,35 |
| DIN-SQL (Pourreza & Rafiei, 2023) | GPT-4 | Anh | 50,72 |
| DAIL-SQL (Gao et al., 2024) | GPT-4 | Anh | 54,76 |
| CodeS (Li et al., 2024) | CodeS-7B | Anh | 57,17 |
| SQL-R1 (Ma et al., 2025) | Qwen2.5-Coder-14B | Anh | 67,10 |
| Arctic-Text2SQL-R1 (Yao et al., 2025) | Mô hình mở 32B | Anh | 70,47 |
| **Đề tài** (SFT + PHTT) | Qwen2.5-Coder-7B | Việt | 58,02 |
| **Đề tài** (SFT + PHTT) | Gemma 4 E4B | Việt | **63,89** |

*Số liệu của các công trình khác lấy từ bài báo gốc. ViR² (Dinh & Tran, 2026) dùng bản dịch tiếng Việt riêng và báo cáo Exact Match nên không có trong bảng.*

Dù nhận câu hỏi tiếng Việt, SFT + PHTT trên Gemma vẫn đạt EX cao hơn các phương pháp dùng GPT-4 với câu hỏi tiếng Anh. Kết quả này thấp hơn SQL-R1 và Arctic-Text2SQL-R1, hai mô hình có 14 và 32 tỉ tham số. Các công trình khác nhau về mô hình, prompt và số lần gọi, nên bảng chỉ để tham khảo.

### 3.3.3. Kết quả ablation

PHTT không làm hỏng câu đúng nào, còn SFT thì có. Ở Qwen, SFT đưa 219 câu từ sai thành đúng và 109 câu từ đúng thành sai (Hình 3.6). Nguyên nhân là SFT thay đổi chính mô hình, nên mọi câu đều được viết lại. PHTT chỉ động tới câu có dấu hiệu sai.

![Hình 3.6. Số câu sửa đúng và làm sai qua từng bước chuyển trên tập kiểm tra](hinh/ch5-chuyen-doi.png)

*Hình 3.6. Số câu sửa đúng và làm sai qua từng bước chuyển trên tập kiểm tra*

Trong các thành phần của PHTT, báo lỗi và kết quả rỗng làm EX tăng nhiều nhất, tiếp theo là cảnh báo và gợi ý giá trị (Bảng 3.10). Gợi ý lược đồ và chẩn đoán chưa cho thấy tác dụng rõ ($p>0{,}05$).

**Bảng 3.10.** EX và Soft F1 (%) theo thành phần phản hồi trên tập kiểm tra (mô hình gốc)

| Cấu hình | Qwen: EX | Qwen: Soft F1 | Gemma: EX | Gemma: Soft F1 | Lần gọi/câu |
|:---|:---:|:---:|:---:|:---:|:---:|
| Zero-shot | 46,28 | 49,38 | 54,24 | 56,88 | 1,00 |
| + Báo lỗi/rỗng | 48,70 (34/0) | 52,24 | 57,89 (56/0) | 61,00 | 1,23–1,29 |
| + Gợi ý giá trị | 49,87 (57/0) | 53,73 | 59,32 (79/0) | 62,67 | 1,21–1,30 |
| + Gợi ý lược đồ (PHTT cơ bản) | 50,59 (71/0) | 54,57 | 58,93 (73/0) | 62,32 | 1,21–1,30 |
| + Cảnh báo | 52,15 (89/0) | 56,09 | 61,34 (104/0) | 64,82 | 1,26–1,36 |
| **+ Chẩn đoán (PHTT đầy đủ)** | **52,28 (92/0)** | **56,20** | **61,54 (112/0)** | **65,08** | **1,27–1,36** |
| PHTT cơ bản + 3 ví dụ few-shot | 52,35 (113/86)\* | 56,14 | 56,98 (64/94)\* | 60,34 | 1,23–1,30 |

*Hai số trong ngoặc là số câu chuyển từ sai sang đúng và từ đúng sang sai so với lần sinh đầu của cùng lượt chạy. Mỗi cấu hình là một lượt chạy riêng nên lần sinh đầu có thể lệch nhẹ so với dòng zero-shot. \*So với PHTT cơ bản, ghép theo từng câu. Cột cuối ghi khoảng dao động giữa hai mô hình.*

### 3.3.4. Phân tích lỗi và hạn chế

Với các câu có dấu hiệu sai, PHTT chỉ sửa đúng 22,0% ở Qwen và 36,5% ở Gemma (Bảng C.2). Chẳng hạn, Qwen có 180 câu sai do SQLite báo lỗi, PHTT sửa đúng 43 câu. Phần lớn các câu còn lại hết báo lỗi nhưng vẫn cho kết quả sai.

Khoảng một phần tư số câu là lỗi im lặng, sai mà không có dấu hiệu nào, nên PHTT không xử lý được. SFT cũng hầu như không làm nhóm này giảm: chỉ từ 406 xuống 404 câu ở Qwen và từ 395 xuống 384 câu ở Gemma (Hình 3.7). Ở Qwen, SFT xóa được 156 lỗi im lặng cũ nhưng sinh ra 154 lỗi mới.

![Hình 3.7. Phân bố kết quả trước và sau vòng sửa ở mô hình gốc và mô hình SFT](hinh/hinh-4-10-nhom-loi.png)

*Hình 3.7. Phân bố kết quả trước và sau vòng sửa ở mô hình gốc và mô hình SFT*

Với cùng 1.534 câu và chưa dùng PHTT hay SFT, hỏi bằng tiếng Việt cho EX thấp hơn hỏi bằng tiếng Anh 6,13 điểm phần trăm ở Qwen ($p<0{,}001$) và 2,54 điểm ở Gemma ($p=0{,}007$) (Hình 3.8). Một lỗi thường gặp là đưa nguyên chữ tiếng Việt vào truy vấn, chẳng hạn lọc `A3 = 'Đông Bohemia'` trong khi dữ liệu lưu `'east Bohemia'`.

![Hình 3.8. EX zero-shot với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra](hinh/hinh-4-8-viet-anh.png)

*Hình 3.8. EX zero-shot với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra*

Thực nghiệm còn các hạn chế sau:

- Tập kiểm định nhỏ: Qwen tốt hơn Gemma trên tập này nhưng kém hơn trên tập kiểm tra, và một số lựa chọn cấu hình chỉ dựa trên chênh lệch vài câu.
- Câu hỏi của tập kiểm tra do mô hình dịch, nên chưa biết khoảng cách Việt – Anh đến từ ngôn ngữ hay từ chất lượng bản dịch.
- Hai quy tắc cảnh báo được rút ra từ lỗi trên tập kiểm tra, nên cần thử lại trên cơ sở dữ liệu khác.
- Chỉ dẫn trong prompt viết bằng tiếng Anh. Nhóm chưa thử chỉ dẫn tiếng Việt.
- EX chỉ so kết quả trên dữ liệu hiện có, nên truy vấn sai vẫn có thể tình cờ cho kết quả đúng.

---

# CHƯƠNG 4: XÂY DỰNG ỨNG DỤNG VISQL TỪ MÔ HÌNH ĐÃ HUẤN LUYỆN

Nhóm xây dựng ViSQL, một ứng dụng web cho phép hỏi cơ sở dữ liệu bằng tiếng Việt. Ứng dụng dùng cấu hình SFT + PHTT của Gemma, cấu hình có EX cao nhất ở Chương 3.

## 4.1. THIẾT KẾ ỨNG DỤNG

### 4.1.1. Mục đích và chức năng

Người dùng của ViSQL cần tra cứu dữ liệu nhưng không biết viết SQL. Họ chọn một cơ sở dữ liệu, gõ câu hỏi và nhận câu trả lời bằng tiếng Việt. Vì mô hình vẫn có thể trả lời sai mà không báo lỗi, mỗi câu trả lời đều kèm truy vấn SQL và bảng kết quả để kiểm tra lại.

Ứng dụng có hai chế độ:

- Chế độ người dùng: hỏi dữ liệu, hỏi tiếp dựa trên câu trước, nhập thêm kiến thức ngoài và xem sơ đồ các bảng.
- Chế độ nhà phát triển: xem từng truy vấn mô hình đã viết, kết quả chạy và phản hồi đã gửi cho mô hình.

### 4.1.2. Kiến trúc tổng thể

ViSQL gồm ba phần (Hình 4.1):

- Trình duyệt hiển thị giao diện và lưu các cuộc trò chuyện.
- Máy chủ ViSQL tạo prompt, chạy truy vấn trên SQLite và thực hiện các lượt sửa.
- Máy chủ suy luận chứa mô hình, nhận prompt và trả về văn bản.

Chỉ máy chủ suy luận cần GPU. Máy chủ này không truy cập trực tiếp cơ sở dữ liệu, chỉ nhận những gì có trong prompt. Hai máy chủ trao đổi qua API theo chuẩn của OpenAI, nên có thể đổi sang mô hình khác mà không phải sửa ứng dụng.

![Hình 4.1. Kiến trúc tổng thể của ViSQL](hinh/hinh-4-visql-kien-truc.png)

*Hình 4.1. Kiến trúc tổng thể của ViSQL*

### 4.1.3. Luồng xử lý từ câu hỏi đến câu trả lời

Xét một cuộc trò chuyện trên cơ sở dữ liệu `superhero`. Người dùng hỏi “Có bao nhiêu siêu anh hùng có mắt màu xanh dương?”, rồi hỏi tiếp “Trong số đó có bao nhiêu người là nữ?”. Câu thứ hai không nói rõ “trong số đó” là ai, nên không thể đưa thẳng cho mô hình viết SQL.

Vì vậy, mỗi tin nhắn đi qua *bộ định tuyến* trước (Hình 4.2). Bộ định tuyến gọi mô hình một lần để chọn một trong hai nhánh:

- Nhánh dữ liệu: viết lại tin nhắn thành một câu hỏi đầy đủ, ở đây là câu hỏi về số siêu anh hùng nữ có mắt màu xanh dương. Sau đó hệ thống sinh truy vấn, chạy thử và sửa bằng PHTT như ở Chương 2. Cuối cùng, mô hình viết câu trả lời tiếng Việt từ bảng kết quả.
- Nhánh trò chuyện: trả lời lời chào, câu hỏi về lược đồ hoặc về truy vấn vừa chạy, không chạy thêm SQL.

![Hình 4.2. Luồng xử lý một tin nhắn trong ViSQL](hinh/hinh-4-visql-luong-xu-ly.png)

*Hình 4.2. Luồng xử lý một tin nhắn trong ViSQL*

Khi chưa rõ ý người dùng, bộ định tuyến chọn nhánh dữ liệu để số liệu trong câu trả lời lấy từ cơ sở dữ liệu.

## 4.2. TÍCH HỢP MÔ HÌNH ĐÃ HUẤN LUYỆN

### 4.2.1. Đưa mô hình và PHTT vào ứng dụng

Máy chủ suy luận nạp trọng số gốc của Gemma 4 E4B, rồi gắn bộ điều hợp LoRA đã chọn ở mục 3.2.2a. ViSQL gửi prompt tới máy chủ này và nhận lại truy vấn.

Để ứng dụng trả lời giống như trong thực nghiệm, ViSQL dùng lại chính mã nguồn của Chương 3 để tạo prompt, chạy truy vấn và sửa bằng PHTT. Nếu câu hỏi giống nhau thì prompt gửi cho mô hình cũng giống nhau. Mục 4.4.2 kiểm tra điều này trên 30 câu.

Phần làm mới là bộ định tuyến (mục 4.1.3) và bước viết câu trả lời. Ở bước cuối này, mô hình nhận câu hỏi cùng tối đa 30 dòng kết quả, rồi viết lại thành một câu tiếng Việt.

### 4.2.2. Quy trình dự đoán trên một câu hỏi

Xét câu `bird-dev-00542` trên cơ sở dữ liệu `codebase_community`: “Tên hiển thị của người dùng là chủ sở hữu của bài đăng có giá trị cao nhất là gì?”. Theo kiến thức ngoài, bài đăng có giá trị cao nhất là bài có `FavoriteCount` lớn nhất.

**Bảng 4.1.** Các lần sinh SQL cho câu bird-dev-00542

| Lần sinh | Truy vấn SQL | Kết quả khi chạy |
|:---:|:---|:---|
| 1 | `SELECT OwnerDisplayName FROM posts WHERE FavoriteCount = (SELECT MAX(FavoriteCount) FROM posts)` | Một dòng NULL, yêu cầu sửa |
| 2 | `SELECT T1.OwnerDisplayName FROM posts AS T1 INNER JOIN users AS T2 ON T1.OwnerUserId = T2.Id ORDER BY T1.FavoriteCount DESC LIMIT 1` | Một dòng NULL, yêu cầu sửa |
| 3 | `SELECT T2.DisplayName FROM posts AS T1 INNER JOIN users AS T2 ON T1.OwnerUserId = T2.Id ORDER BY T1.FavoriteCount DESC LIMIT 1` | “Fabian Fagerholm”, được chọn làm truy vấn cuối |

Truy vấn đầu tiên lấy tên từ cột `posts.OwnerDisplayName` và nhận về `NULL` (Bảng 4.1). ViSQL báo cho mô hình biết cột này chỉ có giá trị ở 2.509 trên 91.966 dòng. Mô hình nối thêm bảng `users`, nhưng vẫn lấy tên từ cột cũ nên kết quả vẫn là `NULL`. Ở lượt sửa thứ hai, mô hình chuyển sang cột `users.DisplayName` và nhận được `Fabian Fagerholm`.

Từ kết quả đó, ViSQL trả lời: “Tên hiển thị của người dùng sở hữu bài đăng có giá trị cao nhất là Fabian Fagerholm.” Người dùng chờ 9,1 giây từ lúc gửi câu hỏi.

## 4.3. TRIỂN KHAI VÀ THỬ NGHIỆM ỨNG DỤNG

### 4.3.1. Môi trường và công nghệ triển khai

Máy chủ ViSQL viết bằng Python, giao diện viết bằng HTML, CSS và JavaScript. Mô hình chạy bằng vLLM trên một GPU 24 GB. Mỗi truy vấn chỉ được chạy tối đa 5 giây, ngắn hơn mức 30 giây trong thực nghiệm, để người dùng không phải chờ lâu (Bảng 4.2).

**Bảng 4.2.** Các tham số vận hành của ViSQL

| Thành phần | Giá trị |
|:---|:---|
| Mô hình | Gemma 4 E4B, trọng số BF16, kèm bộ điều hợp LoRA |
| Độ dài tối đa của một truy vấn | 512 token |
| Số lượt sửa tối đa | 2 |
| Chạy truy vấn | Chỉ đọc, tối đa 5 giây, hiển thị tối đa 100 dòng |
| Cơ sở dữ liệu | 80 cơ sở dữ liệu của ViBIRD |
| Độ dài câu hỏi và kiến thức ngoài | Mỗi phần tối đa 1.500 ký tự |

### 4.3.2. Giao diện người dùng

Hình 4.3 là cuộc trò chuyện đã nêu ở mục 4.1.3. Với câu hỏi đầu, mô hình lọc màu mắt bằng `'blue'` và nhận về 0. PHTT cho biết dữ liệu lưu `'Blue'`, mô hình sửa lại và trả lời có 234 siêu anh hùng. Với câu hỏi thứ hai, ViSQL hiểu “trong số đó” là 234 người này và trả lời có 77 người là nữ.

![Hình 4.3. Chế độ người dùng: một cuộc trò chuyện nhiều lượt](hinh/hinh-4-visql-chat.png)

*Hình 4.3. Chế độ người dùng: một cuộc trò chuyện nhiều lượt*

Dòng chữ nghiêng “Đã hiểu là…” cho thấy câu hỏi sau khi được viết lại, để người dùng phát hiện nếu ViSQL hiểu sai. Dưới mỗi câu trả lời là số lượt sửa, thời gian xử lý và nút xem câu SQL. Câu hỏi thứ ba hỏi về chính truy vấn vừa chạy, nên ViSQL trả lời từ lịch sử trò chuyện mà không chạy thêm truy vấn.

Người dùng chưa quen với dữ liệu có thể mở sơ đồ các bảng để biết có thể hỏi những gì (Hình 4.4). Nếu biết trước ý nghĩa của một cột hay một giá trị, họ gõ `/evidence` để nhập thêm kiến thức ngoài.

![Hình 4.4. Sơ đồ lược đồ của cơ sở dữ liệu Cửa hàng bán lẻ](hinh/hinh-5-3-luoc-do.png)

*Hình 4.4. Sơ đồ lược đồ của cơ sở dữ liệu Cửa hàng bán lẻ*

### 4.3.3. Chế độ nhà phát triển

Chế độ này ghi lại mọi truy vấn mô hình đã viết và phản hồi nhận được sau mỗi lần chạy. Hình 4.5 là nhật ký của câu `bird-dev-00542` ở Bảng 4.1.

Người dùng chế độ này cũng có thể tắt mô tả cột hoặc đổi cấu hình PHTT để xem kết quả thay đổi ra sao.

Các ảnh giao diện được chụp khi ViSQL chạy trên GPU RTX PRO 4000. Số liệu ở mục 4.4 đo trên GPU L4, nên thời gian có thể khác.

![Hình 4.5. Nhật ký thực thi: ba lần sinh SQL và chẩn đoán đã gửi cho mô hình](hinh/hinh-4-visql-nhat-ky.png)

*Hình 4.5. Nhật ký thực thi: ba lần sinh SQL và chẩn đoán đã gửi cho mô hình*

## 4.4. ĐÁNH GIÁ KẾT QUẢ

### 4.4.1. Khả năng hoạt động của ứng dụng

Nhóm hỏi ViSQL 30 câu lấy ngẫu nhiên từ tập kiểm tra, theo đúng tỷ lệ độ khó (18 dễ, 9 trung bình, 3 khó). Một nửa số câu có kết quả trong vòng 5,8 giây, câu lâu nhất mất 26,5 giây. Nếu phải sửa truy vấn, thời gian chờ tăng từ khoảng 5,6 lên 11,5 giây.

Để thử bộ định tuyến, nhóm gửi thêm 20 tin nhắn trong 4 cuộc trò chuyện, trong đó 11 tin hỏi dữ liệu và 9 tin trò chuyện. Bộ định tuyến chọn đúng nhánh cho cả 20 tin, và viết lại đúng ý cả 4 câu hỏi nối tiếp.

### 4.4.2. Kết quả dự đoán trên dữ liệu thử nghiệm

Khi giữ nguyên câu hỏi, 30 prompt của ViSQL giống hệt prompt trong thực nghiệm, và cả hai cùng đúng 20 trên 30 câu (Bảng 4.3). Như vậy, đưa mô hình vào ứng dụng không làm giảm độ chính xác trên mẫu này.

**Bảng 4.3.** Kết quả của ViSQL trên 30 câu của tập kiểm tra

| Cách chạy | Số câu đúng |
|:---|:---:|
| Truy vấn đầu tiên, chưa sửa | 19/30 |
| Sau PHTT, giữ nguyên câu hỏi | 20/30 |
| Sau PHTT, câu hỏi đã qua bộ định tuyến | 21/30 |

Khi câu hỏi đi qua bộ định tuyến, hai câu từ sai thành đúng và một câu từ đúng thành sai. Câu bị sai là “Trong số các khách hàng thanh toán bằng euro, có bao nhiêu người có mức tiêu dùng hàng tháng vượt quá 1000?”. Bộ định tuyến viết lại thành “Có bao nhiêu khách hàng có Segment là 'Euro'…”, trong khi loại tiền nằm ở cột `Currency`. Truy vấn cuối cùng lọc `Segment = 'KAM'`, một nhóm khách hàng không liên quan đến đồng euro. ViSQL trả lời 20.833, còn đáp án là 2.730. Người dùng chỉ phát hiện được khi đọc dòng “Đã hiểu là…” hoặc xem câu SQL.

Bốn câu khác trong mẫu thử được trích ở Bảng 4.4.

**Bảng 4.4.** Một số dự đoán của ViSQL với Gemma-SFT

| Câu hỏi | Câu trả lời của ViSQL | Đối chiếu với truy vấn chuẩn |
|:---|:---|:---|
| Kết quả Q1 của Bruno Senna trong chặng đua số 354 là gì? | Trong chặng đua số 354, kết quả Q1 của Bruno Senna là 1:23.796. | Đúng. Truy vấn nối bảng qualifying với drivers |
| Có bao nhiêu ngành học trong "College of Humanities and Social Sciences"? | Có 24 ngành học trong 'College of Humanities and Social Sciences'. | Đúng |
| Hãy cung cấp màu mắt của siêu anh hùng có tên đầy đủ là Karen Beecher-Duncan. | Màu mắt của siêu anh hùng Karen Beecher-Duncan là màu nâu. | Đúng. Dữ liệu lưu bằng tiếng Anh, câu trả lời chuyển sang tiếng Việt |
| Liệt kê uuid của các thẻ thuộc legacy và ngôn ngữ nước ngoài của những thẻ đó. | Có hơn 100 UUID của các thẻ thuộc format legacy và có ngôn ngữ nước ngoài, kèm ba mã tiêu biểu. | Sai. Truy vấn thiếu cột ngôn ngữ |

*Câu trả lời ở dòng thứ tư được rút gọn phần liệt kê mã.*

### 4.4.3. Nhận xét và khả năng ứng dụng

ViSQL phù hợp để tra cứu nhanh khi người dùng có thể kiểm tra lại kết quả. Với báo cáo cần số liệu chính xác, câu SQL phải được người biết SQL xem lại, vì khoảng một phần ba số câu trong mẫu thử vẫn sai và nhiều câu sai không có dấu hiệu (mục 3.3.4).

Truy vấn chỉ được đọc dữ liệu nên không thể sửa hay xóa gì. Máy chủ suy luận có thể đặt trong mạng nội bộ, khi đó dữ liệu không phải gửi ra ngoài.

Ứng dụng còn các hạn chế sau:

- Bộ định tuyến đôi khi viết lại cả câu hỏi đã rõ và làm lệch nghĩa, như ví dụ trên.
- ViSQL chỉ mở được các tệp SQLite có sẵn, chưa kết nối PostgreSQL hay MySQL.
- Mô hình cần máy chủ có GPU.
- Phép thử mới có 30 câu của tập kiểm tra và 20 tin nhắn do nhóm soạn, chưa có người dùng thật.

---

# CHƯƠNG 5: KẾT LUẬN

## 5.1. KẾT QUẢ ĐẠT ĐƯỢC

Đề tài thử hai cách giúp mô hình viết đúng truy vấn SQL từ câu hỏi tiếng Việt: phản hồi thực thi (PHTT) và tinh chỉnh có giám sát (SFT). Từ kết quả trên 1.534 câu của tập kiểm tra, bốn câu hỏi nghiên cứu được trả lời như sau.

**RQ1.** Khi chưa áp dụng cách nào, Qwen đạt EX 46,28% và Gemma đạt 54,24%. Hỏi bằng tiếng Anh, EX cao hơn 6,13 điểm phần trăm ở Qwen và 2,54 điểm ở Gemma.

**RQ2.** PHTT nâng EX lên 52,28% ở Qwen và 61,54% ở Gemma, không làm sai câu nào vốn đúng. Cách này sửa được những câu có dấu hiệu sai khi chạy, như báo lỗi, trả về rỗng hoặc toàn `NULL`. Tuy nhiên, nhiều câu có dấu hiệu sai vẫn chưa được sửa đúng.

**RQ3.** SFT nâng EX lên 53,46% ở Qwen và 57,56% ở Gemma, nhưng làm sai 109 và 75 câu vốn đúng. Tỷ lệ lỗi im lặng gần như không đổi, khoảng 25–26,5% số câu.

**RQ4.** Dùng cả hai cách cho EX cao nhất, 58,02% ở Qwen và 63,89% ở Gemma. So với chỉ dùng PHTT, số token mỗi câu còn giảm, vì mô hình đã tinh chỉnh ít phải sửa hơn. So với chỉ dùng SFT, số token tăng khoảng 28% ở Qwen và 25% ở Gemma. Ngoài ra còn một lần huấn luyện, dưới 5 giờ với Qwen và khoảng 8 giờ với Gemma.

Nhóm cũng xây dựng ViSQL, ứng dụng web cho phép hỏi cơ sở dữ liệu bằng tiếng Việt. Trên 30 câu thử nghiệm, ứng dụng đúng 20 câu khi giữ nguyên câu hỏi, bằng với kết quả của thực nghiệm trên cùng các câu đó, và đúng 21 câu khi câu hỏi đi qua bộ định tuyến.

## 5.2. ƯU ĐIỂM VÀ NHƯỢC ĐIỂM

**Ưu điểm**

- PHTT dùng được ngay cho mô hình có sẵn, không cần huấn luyện và không làm hỏng câu đúng.
- Hai mô hình đều là mô hình mở, chạy được trên một GPU, nên dữ liệu không phải gửi ra ngoài.
- Mọi cấu hình được so trên cùng một tập câu hỏi, có kiểm định thống kê.

**Nhược điểm**

- Khoảng một phần tư số câu vẫn sai mà không có dấu hiệu nào. PHTT không nhận ra những câu này, nên dù sửa đúng mọi câu có dấu hiệu, EX cũng chỉ đạt tối đa khoảng 73,5–75%.
- SFT mới được thử với một cấu hình huấn luyện, nên chưa biết có thể giảm số câu bị làm hỏng hay không.
- Kết quả mới có trên một bộ dữ liệu, với câu hỏi do mô hình dịch.

## 5.3. HƯỚNG PHÁT TRIỂN

- Giảm lỗi im lặng: cho mô hình viết nhiều truy vấn cho cùng một câu hỏi rồi so kết quả. Nếu các kết quả khác nhau, đó là dấu hiệu để xem lại câu trả lời.
- Giảm số câu bị SFT làm hỏng: phân tích 109 và 75 câu này, thử cấu hình huấn luyện khác và bổ sung dữ liệu.
- Học tăng cường: dùng kết quả chạy truy vấn làm phần thưởng khi huấn luyện, như SQL-R1 và Arctic-Text2SQL-R1.
- Đánh giá rộng hơn: thử trên câu hỏi do người Việt viết và trên cơ sở dữ liệu khác.
- Mở rộng ViSQL: kết nối PostgreSQL, MySQL và cho người dùng thật dùng thử.

---

# DANH MỤC TÀI LIỆU THAM KHẢO

[1] Chen, X., Lin, M., Schärli, N., & Zhou, D. (2024). Teaching large language models to self-debug. *Proceedings of the Twelfth International Conference on Learning Representations (ICLR 2024)*, 8746–8825. arXiv:2304.05128.

[2] Dinh, M. H., & Tran, T. K. (2026). ViR²: Beam-guided semantic and syntactic example selection for prompting Vietnamese Text-to-SQL. *Vietnam Journal of Science, Technology and Engineering* (Online First). DOI: 10.31276/VJSTE.2025.0089.

[3] Gao, D., Wang, H., Li, Y., Sun, X., Qian, Y., Ding, B., & Zhou, J. (2024). Text-to-SQL empowered by large language models: A benchmark evaluation. *Proceedings of the VLDB Endowment (PVLDB)*, 17(5), 1132–1145. DOI: 10.14778/3641204.3641221.

[4] Gemma Team. (2026). Gemma 4 Technical Report. *Google DeepMind*, arXiv:2607.02770.

[5] hoadm. (2026). *ViBIRD: Vietnamese BIRD Benchmark* [Bộ dữ liệu]. Hugging Face. https://huggingface.co/datasets/hoadm/vibird.

[6] Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., & Chen, W. (2022). LoRA: Low-rank adaptation of large language models. *Proceedings of the Tenth International Conference on Learning Representations (ICLR 2022)*. arXiv:2106.09685.

[7] Huang, J., Chen, X., Mishra, S., Zheng, H. S., Yu, A. W., Song, X., & Zhou, D. (2024). Large language models cannot self-correct reasoning yet. *Proceedings of the Twelfth International Conference on Learning Representations (ICLR 2024)*, 32808–32824. arXiv:2310.01798.

[8] Hui, B., Yang, J., Cui, Z., Yang, J., Liu, D., Zhang, L., Liu, T., Zhang, J., Yu, B., Lu, K., Dang, K., Fan, Y., Zhang, Y., Yang, A., Men, R., Huang, F., Zheng, B., Miao, Y., Quan, S., Feng, Y., Ren, X., Ren, X., Zhou, J., & Lin, J. (2024). Qwen2.5-Coder Technical Report. *Qwen Team, Alibaba*, arXiv:2409.12186.

[9] Kwon, W., Li, Z., Zhuang, S., Sheng, Y., Zheng, L., Yu, C. H., Gonzalez, J., Zhang, H., & Stoica, I. (2023). Efficient memory management for large language model serving with PagedAttention. *Proceedings of the 29th Symposium on Operating Systems Principles (SOSP '23)*, 611–626. DOI: 10.1145/3600006.3613165.

[10] Li, H., Zhang, J., Liu, H., Fan, J., Zhang, X., Zhu, J., Wei, R., Pan, H., Li, C., & Chen, H. (2024). CodeS: Towards building open-source language models for Text-to-SQL. *Proceedings of the ACM on Management of Data (SIGMOD 2024)*, 2(3), 1–28. DOI: 10.1145/3654930.

[11] Li, J., Hui, B., Qu, G., Yang, J., Li, B., Li, B., Wang, B., Qin, B., Geng, R., Huo, N., Zhou, X., Ma, C., Li, G., Chang, K. C. C., Huang, F., Cheng, R., & Li, Y. (2023). Can LLM already serve as a database interface? A big bench for large-scale database grounded Text-to-SQLs. *Advances in Neural Information Processing Systems (NeurIPS 2023)*, 36, 42330–42357. arXiv:2305.03111.

[12] Ma, P., Zhuang, X., Xu, C., Jiang, X., Chen, R., & Guo, J. (2025). SQL-R1: Training natural language to SQL reasoning model by reinforcement learning. *Advances in Neural Information Processing Systems (NeurIPS 2025)*. arXiv:2504.08600.

[13] McNemar, Q. (1947). Note on the sampling error of the difference between correlated proportions or percentages. *Psychometrika*, 12(2), 153–157. DOI: 10.1007/BF02295996.

[14] Nguyen, A. T., Dao, M. H., & Nguyen, D. Q. (2020). A pilot study of Text-to-SQL semantic parsing for Vietnamese. *Findings of the Association for Computational Linguistics: EMNLP 2020*, 4079–4085. DOI: 10.18653/v1/2020.findings-emnlp.364.

[15] Ouyang, L., Wu, J., Jiang, X., Almeida, D., Wainwright, C. L., Mishkin, P., Zhang, C., Agarwal, S., Slama, K., Ray, A., Schulman, J., Hilton, J., Kelton, F., Miller, L., Simens, M., Askell, A., Welinder, P., Christiano, P., Leike, J., & Lowe, R. (2022). Training language models to follow instructions with human feedback. *Advances in Neural Information Processing Systems (NeurIPS 2022)*, 35, 27730–27744. arXiv:2203.02155.

[16] Pourreza, M., & Rafiei, D. (2023). DIN-SQL: Decomposed in-context learning of Text-to-SQL with self-correction. *Advances in Neural Information Processing Systems (NeurIPS 2023)*, 36, 36339–36348. arXiv:2304.11015.

[17] Shi, F., Fried, D., Ghazvininejad, M., Zettlemoyer, L., & Wang, S. I. (2022). Natural language to code translation with execution. *Proceedings of the 2022 Conference on Empirical Methods in Natural Language Processing (EMNLP 2022)*, 3533–3546. DOI: 10.18653/v1/2022.emnlp-main.231.

[18] Talaei, S., Pourreza, M., Chang, Y.-C., Mirhoseini, A., & Saberi, A. (2024). CHESS: Contextual harnessing for efficient SQL synthesis. arXiv:2405.16755.

[19] Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., & Polosukhin, I. (2017). Attention is all you need. *Advances in Neural Information Processing Systems (NIPS 2017)*, 30, 5998–6008. arXiv:1706.03762.

[20] Wang, B., Ren, C., Yang, J., Liang, X., Bai, J., Chai, L., Yan, Z., Zhang, Q.-W., Yin, D., Sun, X., & Li, Z. (2025). MAC-SQL: A multi-agent collaborative framework for Text-to-SQL. *Proceedings of the 31st International Conference on Computational Linguistics (COLING 2025)*, 540–557. arXiv:2312.11242.

[21] Wang, C., Tatwawadi, K., Brockschmidt, M., Huang, P.-S., Mao, Y., Polozov, O., & Singh, R. (2018). Robust Text-to-SQL generation with execution-guided decoding. arXiv:1807.03100.

[22] Wei, J., Bosma, M., Zhao, V. Y., Guu, K., Yu, A. W., Lester, B., Du, N., Dai, A. M., & Le, Q. V. (2022). Finetuned language models are zero-shot learners. *International Conference on Learning Representations (ICLR 2022)*. arXiv:2109.01652.

[23] Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association*, 22(158), 209–212. DOI: 10.1080/01621459.1927.10502953.

[24] Yao, Z., Sun, G., Borchmann, Ł., Nuti, G., Shen, Z., Deng, M., Zhai, B., Zhang, H., Li, A., & He, Y. (2025). Arctic-Text2SQL-R1: Simple rewards, strong reasoning in Text-to-SQL. *Snowflake AI Research*, arXiv:2505.20315.

[25] Yu, T., Zhang, R., Yang, K., Yasunaga, M., Wang, D., Li, Z., Ma, J., Li, I., Yao, Q., Roman, S., Zhang, Z., & Radev, D. (2018). Spider: A large-scale human-labeled dataset for complex and cross-domain semantic parsing and Text-to-SQL task. *Proceedings of the 2018 Conference on Empirical Methods in Natural Language Processing (EMNLP 2018)*, 3911–3921. DOI: 10.18653/v1/D18-1425.

---

# PHỤ LỤC

## PHỤ LỤC A. PROMPT VÀ VÍ DỤ VẾT PHẢN HỒI

### A.1. Prompt sinh truy vấn

Prompt có mô tả cột được dùng cho cả huấn luyện SFT và thực nghiệm chính (mục 2.1.3a). Tin nhắn hệ thống (`system`) là:

````text
You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers the question. Table names, column names and stored values are in their original language, so use them exactly as they appear in the schema. Return only the SQL query inside a ```sql code block.
````

Khi không kèm ví dụ (zero-shot), tin nhắn người dùng (`user`) có dạng:

```text
Database schema:
<câu lệnh CREATE TABLE của các bảng, kèm khóa ngoại>

Column descriptions:
<mô tả tiếng Anh của từng cột>

External knowledge: <kiến thức ngoài, hoặc "Không có thông tin." / "Not provided." nếu trống>

Question: <câu hỏi tiếng Việt>
```

Với few-shot, ba ví dụ được đặt giữa lược đồ và câu hỏi. Mỗi ví dụ gồm câu hỏi, kiến thức ngoài (nếu có) và truy vấn chuẩn, không kèm lược đồ của ví dụ đó.

```text
Database schema:
<lược đồ của cơ sở dữ liệu hiện tại, kèm mô tả cột nếu có>

Examples of questions and their SQL queries, on other databases:

Question: <câu hỏi mẫu 1>
External knowledge: <kiến thức ngoài mẫu 1, nếu có>
SQL: <truy vấn chuẩn mẫu 1>

[… tổng cộng 3 ví dụ …]

Now write the query for the database above.

External knowledge: <kiến thức ngoài của câu hỏi hiện tại>

Question: <câu hỏi hiện tại>
```

Prompt không có mô tả cột dùng cùng tin nhắn hệ thống và tin nhắn người dùng, với các điều chỉnh sau.

- Tin nhắn hệ thống thêm cụm “The question may be in Vietnamese;” trước phần nói về tên bảng, tên cột và giá trị lưu trong cơ sở dữ liệu.
- Tin nhắn người dùng bỏ khối `Column descriptions`.
- Nếu mẫu thiếu kiến thức ngoài, hệ thống bỏ cả dòng `External knowledge`.

Prompt đầy đủ của mẫu `bird-train-05001` ở mục 2.1.3a gồm cả 11 bảng của cơ sở dữ liệu `olympics` như sau.

````text
Database schema:
CREATE TABLE city
(
    id        INTEGER not null
            primary key,
    city_name TEXT default NULL
);

CREATE TABLE games
(
    id         INTEGER not null
            primary key,
    games_year INTEGER          default NULL,
    games_name TEXT default NULL,
    season     TEXT default NULL
);

CREATE TABLE games_city
(
    games_id INTEGER default NULL,
    city_id  INTEGER default NULL,
    foreign key (city_id) references city(id),
    foreign key (games_id) references games(id)
);

CREATE TABLE medal
(
    id         INTEGER not null
            primary key,
    medal_name TEXT default NULL
);

CREATE TABLE noc_region
(
    id          INTEGER not null
            primary key,
    noc         TEXT   default NULL,
    region_name TEXT default NULL
);

CREATE TABLE person
(
    id        INTEGER not null
        primary key,
    full_name TEXT default NULL,
    gender    TEXT  default NULL,
    height    INTEGER          default NULL,
    weight    INTEGER          default NULL
);

CREATE TABLE games_competitor
(
    id        INTEGER not null
            primary key,
    games_id  INTEGER default NULL,
    person_id INTEGER default NULL,
    age       INTEGER default NULL,
    foreign key (games_id) references games(id),
    foreign key (person_id) references person(id)
);

CREATE TABLE person_region
(
    person_id INTEGER default NULL,
    region_id INTEGER default NULL,
    foreign key (person_id) references person(id),
    foreign key (region_id) references noc_region(id)
);

CREATE TABLE sport
(
    id         INTEGER not null
            primary key,
    sport_name TEXT default NULL
);

CREATE TABLE event
(
    id         INTEGER not null
            primary key,
    sport_id   INTEGER          default NULL,
    event_name TEXT default NULL,
    foreign key (sport_id) references sport(id)
);

CREATE TABLE competitor_event
(
    event_id      INTEGER default NULL,
    competitor_id INTEGER default NULL,
    medal_id      INTEGER default NULL,
    foreign key (competitor_id) references games_competitor(id),
    foreign key (event_id) references event(id),
    foreign key (medal_id) references medal(id)
);

Column descriptions:
- "city"."city_name": the name of the city
- "city"."id": the unique identifier of the city
- "competitor_event"."competitor_id": the id of the competitor Maps to games_competitor(id)
- "competitor_event"."event_id": the id of the event Maps to event(id)
- "competitor_event"."medal_id": the id of the medal Maps to medal(id)
- "event"."event_name": the name of the event
- "event"."id": the unique identifier of the event
- "event"."sport_id": the id of the sport Maps to sport(id)
- "games"."games_name": the name of the game
- "games"."games_year": the year of the game
- "games"."id": the unique identifier of the game
- "games"."season": the season of the game
- "games_city"."city_id": the id of the city that held the game Maps to city(id)
- "games_city"."games_id": the id of the game Maps to games(id)
- "games_competitor"."age": the age of the person when he/she participated in the game
- "games_competitor"."games_id": the id of the game Maps to games(id)
- "games_competitor"."id": the unique identifier of the record
- "games_competitor"."person_id": the id of the person Maps to person(id)
- "medal"."id": the unique identifier of the metal
- "medal"."medal_name": the name of the medal
- "noc_region"."id": the unique identifier of the noc region
- "noc_region"."noc": the NOC code of the region
- "noc_region"."region_name": the name of the region
- "person"."full_name": the full name of the person
- "person"."gender": the gender of the person
- "person"."height": the height of the person
- "person"."id": the unique identifier of the person
- "person"."weight": the weight of the person
- "person_region"."person_id": the id of the person Maps to person(id)
- "person_region"."region_id": the id of the noc region Maps to noc_region(id)
- "sport"."id": the unique identifier of the sport
- "sport"."sport_name": the name of the sport

External knowledge: tên môn thể thao tương ứng với sport_name

Question: Nêu tên môn thể thao có id 19.
````

### A.2. Lời nhắc của cấu hình tự xem lại

Ở cấu hình tự xem lại, mô hình nhận cùng một lời nhắc cho mọi câu. Lời nhắc này không chứa kết quả chạy thử.

````text
Review your query against the question and the database schema: the tables and columns it uses, the joins, the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If it is not, return a corrected query. Return only the SQL query inside a ```sql code block.
````

### A.3. Hai vết phản hồi trên tập kiểm tra

Hai ví dụ lấy từ lượt chạy Qwen2.5-Coder-7B với PHTT cơ bản trên tập kiểm tra với prompt không có mô tả cột. Mỗi ví dụ ghi lại truy vấn đầu tiên, phản hồi hệ thống gửi và truy vấn sau sửa.

**Ví dụ 1. Gợi ý giá trị** (`bird-dev-00011`, cơ sở dữ liệu `california_schools`)

Mô hình nhận câu hỏi “Đối với trường có điểm trung bình cao nhất trong bài kiểm tra SAT ở môn Reading, số lượng FRPM cho học sinh từ 5 đến 17 tuổi là bao nhiêu?”

Truy vấn đầu tiên trả về 0 dòng vì cột `rtype` không lưu chuỗi `'Reading'`.

```text
SELECT T1.`FRPM Count (Ages 5-17)` FROM frpm AS T1
INNER JOIN satscores AS T2 ON T1.CDSCode = T2.cds
WHERE T2.rtype = 'Reading' ORDER BY T2.AvgScrRead DESC LIMIT 1
```

Phản hồi nêu rằng chuỗi lọc không có trong cột và liệt kê các giá trị được lưu.

````text
I executed your query on the database. It ran but returned 0 rows.

Literals in your query that do not match the stored values:
- satscores.rtype has no value 'Reading'. Stored values include: 'D', 'S'.

Check the filter values and the joins, and fix the query so that it answers the question. If you are sure this result is the correct answer, return the same query unchanged. Return only the SQL query inside a ```sql code block.
````

Ở lượt sửa thứ nhất, mô hình dùng giá trị `'S'`. Truy vấn trả về 1 dòng và khớp với truy vấn chuẩn.

```text
SELECT T1.`FRPM Count (Ages 5-17)` FROM frpm AS T1
INNER JOIN satscores AS T2 ON T1.CDSCode = T2.cds
WHERE T2.rtype = 'S' ORDER BY T2.AvgScrRead DESC LIMIT 1
```

**Ví dụ 2. Gợi ý lược đồ** (`bird-dev-00012`, cơ sở dữ liệu `california_schools`)

Mô hình nhận câu hỏi “Vui lòng liệt kê các mã trường có tổng số học sinh vượt quá 500.” Phần kiến thức ngoài định nghĩa tổng số học sinh là `Enrollment (K-12)` + `Enrollment (Ages 5-17)`.

Truy vấn đầu tiên báo lỗi vì mô hình thay khoảng trắng và dấu ngoặc trong tên cột bằng dấu gạch dưới.

```text
SELECT CDSCode FROM frpm
WHERE Enrollment_K_12 + Enrollment_Ages_5_17 > 500
```

Phản hồi chỉ ra tên cột không tồn tại và đưa ra các tên gần giống trong lược đồ.

````text
I executed your query on the database and it failed:
OperationalError: no such column: Enrollment_K_12

About the names in the error, from the database schema:
- No table has a column named Enrollment_K_12. Similar names: Enrollment (K-12) (frpm); enroll12 (satscores).

Fix the query so that it answers the question. Return only the SQL query inside a ```sql code block.
````

Ở lượt sửa thứ nhất, mô hình dùng tên cột trong lược đồ. Truy vấn chạy được và cho cùng kết quả với truy vấn chuẩn.

```text
SELECT CDSCode FROM frpm
WHERE `Enrollment (K-12)` + `Enrollment (Ages 5-17)` > 500
```

### A.4. Quy tắc tra cứu và chẩn đoán lỗi

Để gợi ý giá trị, hệ thống xét tối đa 5 hằng chuỗi trong các phép so sánh với cột (`=`, `!=`, `LIKE` không có ký tự đại diện và phần tử đầu của `IN`). Quy tắc cũng áp dụng khi truy vấn tham chiếu cột qua bí danh bảng. Mỗi truy vấn thăm dò chạy tối đa 5 giây. Nếu chưa tìm được giá trị đủ gần theo thứ tự ở mục 2.3.3b, hệ thống gửi tối đa 5 giá trị mẫu của cột. Bảng A.1 liệt kê thông tin gợi ý lược đồ, còn Bảng A.2 liệt kê các mã chẩn đoán.

**Bảng A.1.** Thông tin gợi ý lược đồ theo từng loại lỗi SQLite

| Lỗi SQLite | Thông tin bổ sung |
|:---|:---|
| no such column: T.x (bảng của T không có x) | Các bảng thực sự có x và các cột của bảng T |
| no such column: x (bảng khác có x) | Các bảng chứa x, nhắc nối bảng và ghi rõ tiền tố |
| no such column: x (không bảng nào có x) | Tối đa 3 tên cột gần giống nhất kèm tên bảng |
| no such table: t | Các tên bảng gần giống nhất |
| ambiguous column name: x | Các bảng trong truy vấn cùng có x, nhắc ghi rõ tiền tố |

Với lỗi tên bảng hoặc tên cột, hệ thống đã có gợi ý lược đồ và chỉ lưu thêm mã chẩn đoán. Phản hồi nêu trạng thái thực thi trước, tiếp đến là gợi ý lược đồ, bằng chứng chẩn đoán, gợi ý giá trị và yêu cầu sửa. Nếu một phần thiếu thông tin, hệ thống bỏ qua phần đó.

**Bảng A.2.** Các mã chẩn đoán và bằng chứng gửi cho mô hình

| Trạng thái | Mã | Bằng chứng gửi cho mô hình |
|:---|:---|:---|
| error | unknown_function | Hàm không có trong SQLite (YEAR, CONCAT, DATEDIFF, ...) và dạng tương đương |
|  | unquoted_name | Tên cột có khoảng trắng hoặc ký hiệu chưa đặt trong dấu nháy ngược |
|  | dialect_syntax | Cú pháp của hệ quản trị khác (TOP, ILIKE, ::, INTERVAL, EXTRACT) |
|  | aggregate_misuse | Hàm gộp đặt trong WHERE, gợi ý HAVING hoặc truy vấn con |
| timeout | cross_join | Bảng được nối mà không có điều kiện nối |
|  | correlated_subquery | Truy vấn con chạy lại cho từng dòng (đọc từ EXPLAIN QUERY PLAN) |
| empty | filter_empty | Điều kiện lọc tự nó không khớp dòng nào, kèm khoảng giá trị hoặc định dạng của cột |
|  | filters_conflict | Từng điều kiện đều khớp, nhưng không dòng nào thỏa tất cả |
|  | join_empty | Phép nối làm mất hết dòng, kèm khóa ngoại đúng giữa hai bảng |
|  | having_empty, empty_table | HAVING loại hết nhóm, hoặc bảng không có dữ liệu |
| null | aggregate_empty | Hàm gộp chạy trên 0 dòng, kèm điều kiện gây rỗng |
|  | divide_by_zero | Mẫu số bằng 0 (SQLite trả NULL thay vì báo lỗi) |
|  | null_column | Cột được chọn để trống ở các dòng khớp |

### A.5. Khảo sát cấu hình phản hồi trên tập kiểm định

Nhóm thử các cấu hình PHTT trên 551 câu của tập kiểm định. Mục 3.2.2c giải thích lý do chọn từng thành phần, còn Bảng A.3 liệt kê các lựa chọn đã thử.

Trước khi chọn quy tắc cảnh báo, nhóm đếm số câu mà mỗi quy tắc bắt được. `zero_result` bắt được 22 câu sai và nhầm 3 câu đúng ở Qwen, 34 câu sai và nhầm 2 câu đúng ở Gemma. `vi_literal` bắt được 1 câu sai ở Qwen và 3 câu sai ở Gemma. Quy tắc về phép chia số nguyên không bắt được câu nào nên bị loại.

**Bảng A.3.** Các lựa chọn đã thử khi thiết kế PHTT

| Thành phần | Các lựa chọn đã thử | Lựa chọn cuối cùng |
|:---|:---|:---|
| Khi nào gửi phản hồi | Chỉ khi truy vấn lỗi hoặc quá thời gian, thêm cả khi kết quả rỗng hoặc toàn NULL, hoặc với mọi truy vấn | Khi truy vấn lỗi, quá thời gian, rỗng hoặc toàn NULL |
| Gợi ý giá trị | Có hoặc không | Có |
| Gợi ý lược đồ | Có hoặc không | Có |
| Cảnh báo kết quả bất thường | Không dùng, kết quả chỉ là số 0, chuỗi tiếng Việt không có trong cột, phép chia số nguyên | Kết quả chỉ là số 0 và chuỗi tiếng Việt không có trong cột |
| Chẩn đoán nguyên nhân | Có hoặc không | Có |
| Số dòng kết quả gửi kèm phản hồi | Từ 0 đến 5 dòng | 0 dòng |
| Số lượt sửa tối đa | Từ 0 đến 4 lượt | 2 lượt |

Bảng A.4 không cần chạy riêng từng dòng. Nhóm chạy một lượt yêu cầu xem lại mọi truy vấn và lưu lại từng lượt sửa. Chẳng hạn, một câu có truy vấn đầu tiên trả về rỗng. Nếu chỉ sửa khi có lỗi, câu này dừng ở truy vấn đầu tiên. Nếu sửa cả khi rỗng, câu này được tính theo truy vấn sau khi sửa. Riêng dòng không có gợi ý giá trị phải chạy lại, vì nội dung gửi cho mô hình đã khác.

**Bảng A.4.** EX theo thời điểm gửi phản hồi và gợi ý giá trị (tập kiểm định, prompt không có mô tả cột)

| Khi nào gửi phản hồi | Gợi ý giá trị | Qwen EX (%) | Gemma EX (%) | Lần gọi mỗi câu |
|:---|:---:|:---:|:---:|:---:|
| Không sửa (lần sinh đầu) | — | 58,44 | 53,90 | 1,00 |
| Khi lỗi hoặc quá thời gian | — | 60,44 | 55,54 | 1,04–1,10 |
| Thêm khi rỗng hoặc toàn NULL | Không | 60,62 | 56,99 | 1,19–1,21 |
| Thêm khi rỗng hoặc toàn NULL | Có | **60,98** | **57,89** | 1,19–1,20 |
| Mọi truy vấn | Có | 59,17 | 57,53 | 2,22–2,42 |

*Cột cuối ghi khoảng giữa hai mô hình. Dòng không dùng gợi ý giá trị thuộc một lượt chạy riêng, có lần sinh đầu đạt 58,62% ở Qwen và 54,08% ở Gemma.*

Nhóm đánh giá gợi ý lược đồ trong một lượt chạy đối chứng riêng, ứng với cột “+ gợi ý lược đồ” ở Hình 3.4. Khi thêm gợi ý, EX của Qwen tăng từ 60,80% lên 62,43% ($p=0{,}004$). Với Gemma, EX lần lượt là 57,89% và 57,71% ($p=1{,}000$).

Cuối cùng, nhóm chuyển sang prompt có mô tả cột và thêm cảnh báo, chẩn đoán vào PHTT cơ bản (Bảng A.5).

**Bảng A.5.** EX theo cảnh báo và chẩn đoán (tập kiểm định, prompt có mô tả cột)

| Cấu hình | Qwen EX (%) | Gemma EX (%) | Lần gọi mỗi câu |
|:---|:---:|:---:|:---:|
| PHTT cơ bản | 61,89 | 57,53 | 1,19–1,20 |
| Thêm chẩn đoán | 61,71 | 57,35 | 1,19 |
| Thêm cảnh báo | 63,52 | **60,25** | 1,24–1,28 |
| Thêm cả hai (PHTT đầy đủ) | **64,07** | 60,07 | 1,25–1,29 |

*Mỗi cấu hình là một lượt chạy riêng. Lần sinh đầu của các lượt đạt 57,53–58,26% ở Qwen và 52,99–53,36% ở Gemma.*

### A.6. Khảo sát few-shot trên tập kiểm định

**Bảng A.6.** EX theo cách chọn ví dụ few-shot (tập kiểm định, prompt không có mô tả cột)

| Cách chọn ví dụ | Qwen EX (%) | Gemma EX (%) |
|:---|:---:|:---:|
| Không dùng ví dụ (zero-shot) | **58,80** | 54,08 |
| 3 ví dụ ngẫu nhiên | 57,71 | 51,91 |
| 3 ví dụ gần nhất theo TF-IDF | 54,08 | 53,18 |
| 5 ví dụ gần nhất theo TF-IDF | 54,45 | **54,26** |

*Dòng zero-shot lấy từ một lượt chạy riêng, nên lệch vài câu so với lần sinh đầu ở Bảng A.4.*

Ở Qwen, EX giảm ở cả ba cách chọn ví dụ trong Bảng A.6. Ở Gemma, cách chọn năm ví dụ gần nhất theo TF-IDF chỉ thêm một câu đúng so với zero-shot ($p=1{,}000$).

Cách chọn ví dụ được quyết định theo EX trung bình của hai mô hình trên ViBIRD và ViSpider, bản dịch tiếng Việt của Spider, chỉ dùng ở bước này. Ba ví dụ ngẫu nhiên đạt 66,12%, cao hơn ba ví dụ gần nhất (65,62%) và năm ví dụ gần nhất (65,48%), nên được dùng cho tập kiểm tra.

## PHỤ LỤC B. CẤU HÌNH MÔ HÌNH VÀ HUẤN LUYỆN

Nhóm cố định phiên bản trọng số của 12 mô hình và chạy bằng vLLM 0.34.0 (BF16) trên một GPU NVIDIA L4 24 GB. Các lượt chạy dùng giải mã tham lam, tối đa 1.024 token. Nhóm tắt chế độ suy nghĩ ở những mô hình có hỗ trợ. Bảng B.1 ghi phiên bản trọng số và cấu hình cần thiết để chạy từng mô hình trên L4.

**Bảng B.1.** Phiên bản và cấu hình phục vụ của 12 mô hình ứng viên

| Mô hình | Hugging Face ID | Tham số (tỉ) | Revision | Ngữ cảnh (token) | Điều chỉnh khi phục vụ |
|:---|:---|:---:|:---|:---:|:---|
| Qwen2.5-Coder-7B-Instruct | Qwen/Qwen2.5-Coder-7B-Instruct | 7,6 | c03e6d3582 | 16.384 | Không |
| Gemma 4 E4B-it | google/gemma-4-E4B-it | 8,0 | 4ecc2ba63b | 8.192 | Chỉ nạp phần ngôn ngữ, cố định 3 GiB bộ nhớ KV cache |
| Qwen3.5-9B | Qwen/Qwen3.5-9B | 9,7 | c202236235 | 16.384 | Chỉ nạp phần ngôn ngữ, tối đa 64 chuỗi đồng thời |
| Qwen3-8B | Qwen/Qwen3-8B | 8,2 | b968826d9c | 16.384 | Không |
| Seed-Coder-8B-Instruct | ByteDance-Seed/Seed-Coder-8B-Instruct | 8,2 | 1c5af72afa | 16.384 | Không |
| Gemma 2 9B-it | google/gemma-2-9b-it | 9,2 | 11c9b309ab | 3.072 | Ghép tin nhắn hệ thống vào tin nhắn người dùng, dùng 97% bộ nhớ GPU |
| Ministral 3 8B Instruct | mistralai/Ministral-3-8B-Instruct-2512-BF16 | 8,9 | f6fae97957 | 16.384 | Chỉ nạp phần ngôn ngữ |
| Granite 4.2 8B | ibm-granite/granite-4.2-8b | 8,8 | a704214412 | 16.384 | Dùng 95% bộ nhớ GPU |
| Nemotron Nano 9B v2 | nvidia/NVIDIA-Nemotron-Nano-9B-v2 | 8,9 | 6533e8de2c | 16.384 | Tắt suy nghĩ bằng thẻ `/no_think` ở cuối tin nhắn hệ thống, cho phép mã kiến trúc tùy biến |
| EXAONE 3.5 7.8B | LGAI-EXAONE/EXAONE-3.5-7.8B-Instruct | 7,8 | 553ea250b9 | 16.384 | Cho phép mã kiến trúc tùy biến |
| Olmo 3 7B Instruct | allenai/Olmo-3-7B-Instruct | 7,3 | 6e5971d9eb | 16.384 | Không |
| Phi-4-mini-instruct | microsoft/Phi-4-mini-instruct | 3,8 | cfbefacb99 | 16.384 | Không |

*Revision là 10 ký tự đầu của mã phiên bản trên Hugging Face. Olmo 3 7B được dùng thay Llama 3.1 8B vì kho trọng số của Llama bị giới hạn truy cập.*

**Bảng B.2.** Cấu hình huấn luyện LoRA đầy đủ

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

Bộ nhớ GPU dùng nhiều nhất là 24,35 GiB với Qwen và 24,55 GiB với Gemma. Mỗi epoch, Qwen đọc khoảng 18,8 triệu token, trong đó 466.795 token được tính hàm mất mát. Với Gemma, hai con số này là 20,6 triệu và 521.121.

## PHỤ LỤC C. KẾT QUẢ CHI TIẾT TRÊN TẬP KIỂM TRA

Mục C.1 dùng prompt không có mô tả cột, mục C.2 dùng prompt có mô tả cột. Cả hai được chấm theo giới hạn thời gian ở mục 3.2.4.

### C.1. Kết quả với prompt không có mô tả cột

Các số liệu ở mục này lấy từ những lượt chạy đầu, khi prompt chưa có mô tả cột, nên không so trực tiếp với Chương 3.

Trên tập kiểm tra, Qwen có 29 truy vấn và Gemma có 26 truy vấn lọc theo nguyên chuỗi tiếng Việt. PHTT cơ bản chỉ yêu cầu sửa 8 và 10 truy vấn trong số đó. Vì vậy, nhóm thêm quy tắc `vi_literal` (mục 2.3.3a).

Để biết mô hình cần thông tin gì khi sửa, Bảng C.1 so năm cách, từ không sửa đến PHTT cơ bản. Cùng sửa những câu lỗi, rỗng hoặc toàn `NULL`, PHTT cơ bản cho EX cao hơn lời nhắc tự xem lại 3,13 điểm phần trăm ở Qwen và 3,32 điểm ở Gemma. Nếu nhắc tự xem lại mọi câu, mô hình làm sai 34 câu vốn đúng ở Qwen và 24 câu ở Gemma. Các cách còn lại không làm sai câu nào.

**Bảng C.1.** EX (%) theo thông tin gửi cho mô hình (tập kiểm tra, prompt không có mô tả cột)

| Thông tin gửi cho mô hình | Qwen | Gemma |
|:---|:---:|:---:|
| Không sửa (zero-shot) | 47,59 | 51,43 |
| Lời nhắc tự xem lại cho mọi câu | 46,61 | 53,52 |
| Lời nhắc tự xem lại cho câu lỗi, rỗng hoặc toàn `NULL` | 48,50 | 53,32 |
| Chỉ báo câu có vấn đề, không nêu chi tiết | 49,15 | 54,69 |
| PHTT cơ bản | **51,63** | **56,65** |

### C.2. Chi tiết của phản hồi thực thi và lỗi im lặng

Bảng C.2 cho biết PHTT sửa đúng bao nhiêu câu sai ở từng trạng thái. Chẳng hạn, Qwen có 128 câu sai trả về kết quả rỗng, PHTT sửa đúng 24 câu.

**Bảng C.2.** Số câu sửa đúng trên số câu sai có dấu hiệu, theo trạng thái ban đầu (tập kiểm tra, prompt có mô tả cột)

| Trạng thái ban đầu | Qwen | Gemma |
|:---|:---:|:---:|
| SQLite báo lỗi | 43/180 | 29/82 |
| Quá thời gian | 0/1 | 0/7 |
| Kết quả rỗng | 24/128 | 42/126 |
| Kết quả toàn `NULL` | 9/35 | 15/29 |
| Có dữ liệu nhưng bị cảnh báo | 16/74 | 26/63 |
| **Tổng** | **92/418 (22,0%)** | **112/307 (36,5%)** |

*Trạng thái được ghi nhận trong vòng sửa với giới hạn 30 giây. Khi chấm điểm với giới hạn 300 giây, 6 trong 7 truy vấn ban đầu quá thời gian của Gemma chạy xong.*

Hình C.1 theo dõi từng câu hỏi khi cả mô hình gốc lẫn mô hình sau SFT đều dùng PHTT. Hàng ghi nhóm kết quả ở mô hình gốc, cột ghi nhóm sau SFT. Ô nằm trên đường chéo là những câu không đổi nhóm. Màu đậm hơn tương ứng với nhiều câu hơn.

![Hình C.1. Số câu chuyển giữa các nhóm kết quả sau SFT trên tập kiểm tra](hinh/phu-luc-c-chuyen-nhom-sft.png)

*Hình C.1. Số câu chuyển giữa các nhóm kết quả sau SFT trên tập kiểm tra*

Trong các nhóm đổi trạng thái, nhóm đông nhất là lỗi im lặng ở mô hình gốc chuyển sang đúng ngay sau SFT, với 112 câu của Qwen và 68 câu của Gemma. Ở chiều ngược lại, 71 câu Qwen và 44 câu Gemma vốn đúng ngay trở thành lỗi im lặng. Các thay đổi theo hai chiều khiến tỷ lệ lỗi im lặng gần như giữ nguyên (mục 3.3.4).

Bảng C.3 phân loại các câu còn sai sau khi dùng PHTT trên mô hình gốc. Trong các lượt chạy này, mọi truy vấn sai mà không có dấu hiệu đều chạy được và trả về dữ liệu. Vì vậy, hai dòng đầu của cột “lỗi im lặng” có giá trị 0.

**Bảng C.3.** Câu còn sai sau PHTT theo kết quả thực thi (tập kiểm tra, mô hình gốc)

| Kết quả so với đáp án | Qwen: lỗi im lặng | Qwen: có dấu hiệu, sửa chưa đúng | Gemma: lỗi im lặng | Gemma: có dấu hiệu, sửa chưa đúng |
|:---|:---:|:---:|:---:|:---:|
| Không chạy được | 0 | 26 | 0 | 10 |
| Rỗng | 0 | 75 | 0 | 39 |
| Sai số cột | 87 | 26 | 73 | 22 |
| Đúng số cột, sai số dòng | 120 | 47 | 126 | 38 |
| Cùng kích thước, sai giá trị | 199 | 152 | 196 | 86 |
| **Tổng** | **406** | **326** | **395** | **195** |

## PHỤ LỤC D. CHI TIẾT VỀ DỮ LIỆU

Bảng D.1 ghi số câu bị loại khỏi phần train theo từng lý do. Bước đầu loại 607 câu khỏi tập huấn luyện và tập kiểm định. Bước sau loại thêm 108 câu khỏi tập huấn luyện, còn 8.162 mẫu cho SFT.

**Bảng D.1.** Các câu bị loại khỏi phần train của ViBIRD

| Bước | Lý do | Số câu |
|:---|:---|:---:|
| Làm sạch dữ liệu (mục 3.1.1) | Truy vấn chuẩn báo lỗi khi chạy | 350 |
|  | Truy vấn chuẩn chạy quá 30 giây ở lần chạy đầu hoặc khi chạy lại | 129 |
|  | Giá trị lọc không khớp với dữ liệu | 103 |
|  | Truy vấn chuẩn đọc bảng rỗng | 25 |
|  | **Tổng** | **607** |
| Chuẩn bị dữ liệu SFT (mục 3.1.3) | Câu hỏi và truy vấn chuẩn không khớp | 66 |
|  | Giá trị lọc thiếu căn cứ trong câu hỏi hoặc kiến thức ngoài | 18 |
|  | Kiến thức ngoài không hợp lệ | 12 |
|  | Trùng hoặc xung đột đầu vào | 10 |
|  | Không xác nhận lại được kết quả khi chạy lại | 2 |
|  | **Tổng** | **108** |

**Cách chọn 7 cơ sở dữ liệu cho tập kiểm định.** Nhóm xếp 69 cơ sở dữ liệu của phần train theo thứ tự ngẫu nhiên rồi lấy lần lượt cho đến khi đủ 500 câu, bỏ qua cơ sở dữ liệu có hơn 120 câu. Gọi $a_c$ và $b_c$ là tỷ lệ truy vấn loại $c$ trong tập được lấy và trong toàn bộ phần train. Độ lệch giữa hai bên được đo bằng khoảng cách biến phân toàn phần:

$$
d_{\mathrm{TV}}=\frac{1}{2}\sum_c |a_c-b_c|.
$$

Trong 200 cách chọn, $d_{\mathrm{TV}}$ có trung vị 6,92% và lớn nhất 16,88% (Hình D.1). Cách được dùng có $d_{\mathrm{TV}}$ nhỏ nhất, bằng 2,19%, ứng với hạt giống ngẫu nhiên 123. Cách này lấy 561 câu của `disney`, `law_episode`, `menu`, `food_inspection`, `college_completion`, `human_resources` và `craftbeer`. Sau khi loại 10 câu lỗi (9 câu sai giá trị lọc và 1 câu quá thời gian), tập kiểm định còn 551 câu.

![Hình D.1. Khoảng cách biến phân toàn phần của 200 cách chọn tập kiểm định](hinh/ch3-so-sanh-cach-chia.png)

*Hình D.1. Khoảng cách biến phân toàn phần của 200 cách chọn tập kiểm định*

**Khác biệt giữa ba tập.** Câu hỏi của tập kiểm tra đều do mô hình mở dịch, còn 23% câu hỏi của tập kiểm định do người dịch (Hình D.2). Tập huấn luyện có mô tả cho 3.052 trên 3.272 cột, tập kiểm tra có mô tả cho 652 trên 798 cột. Ở tập kiểm tra, 300 câu (19,6%) liên quan đến ít nhất một cột có tên khó hiểu như `A2` mà kiến thức ngoài không giải thích. Tập huấn luyện có 582 câu thiếu kiến thức ngoài ngay từ bản tiếng Anh.

Tập kiểm tra có 20 câu có dấu hiệu bất thường trong bản dịch và 7 truy vấn chuẩn cho kết quả phụ thuộc thứ tự quét bảng. Nhóm giữ nguyên các câu này khi đánh giá.

![Hình D.2. Nguồn dịch, kiến thức ngoài và loại truy vấn SQL của ba tập dữ liệu](hinh/hinh-3-2-dac-diem-du-lieu.png)

*Hình D.2. Nguồn dịch, kiến thức ngoài và loại truy vấn SQL của ba tập dữ liệu*

## PHỤ LỤC E. CÔNG THỨC THỐNG KÊ

### E.1. Khoảng tin cậy Wilson

Khoảng tin cậy Wilson (Wilson, 1927) biểu thị độ bất định khi ước lượng một tỷ lệ. Nếu có $k$ truy vấn đúng trong $n$ câu, tỷ lệ quan sát là $\hat{p}=k/n$. Gọi $z$ là giá trị tới hạn của phân phối chuẩn tắc ở mức tin cậy đã chọn. Hai cận Wilson được tính theo công thức sau.

$$
\frac{\hat{p}+\frac{z^2}{2n}
\ \pm\ z\sqrt{\frac{\hat{p}(1-\hat{p})}{n}+\frac{z^2}{4n^2}}}
{1+\frac{z^2}{n}}.
$$

Dùng dấu trừ cho cận dưới và dấu cộng cho cận trên. Cả hai cận đều nằm trong khoảng từ 0 đến 1. Với cùng tỷ lệ quan sát và mức tin cậy, mẫu nhỏ hơn cho khoảng rộng hơn.

### E.2. Kiểm định McNemar

Khi A và B trả lời cùng một tập câu hỏi, mỗi câu cho một cặp kết quả đúng hoặc sai. Kiểm định McNemar (McNemar, 1947) xét các câu mà hai cấu hình cho kết quả khác nhau. Bảng E.1 đặt tên cho bốn nhóm câu.

**Bảng E.1.** Kết quả theo cặp của hai cấu hình A và B

| Kết quả | B đúng | B sai |
|:---|:---:|:---:|
| A đúng | a | c |
| A sai | b | d |

Từ A sang B, $b$ đếm số câu từ sai thành đúng và $c$ đếm số câu từ đúng thành sai. Các câu thuộc $a$ và $d$ giữ nguyên kết quả. Với $N=a+b+c+d$, chênh lệch $\mathrm{EX}_B-\mathrm{EX}_A$ bằng $(b-c)/N$.

Giả thuyết $H_0$ cho rằng hai chiều thay đổi có cùng xác suất. Với $m=b+c$ cặp bất đồng cố định, số câu từ sai thành đúng có phân phối nhị thức với $m$ phép thử và xác suất $1/2$. Kiểm định chính xác hai phía cộng xác suất từ 0 đến số đếm nhỏ hơn trong hai chiều, nhân đôi rồi giới hạn kết quả ở 1.

$$
p=\min\left(1,\ 2\sum_{j=0}^{\min(b,c)}
\binom{m}{j}\left(\frac{1}{2}\right)^m\right).
$$

Giá trị $p$ nhỏ cho biết mức mất cân bằng giữa $b$ và $c$ khó xảy ra theo $H_0$. Hiệu $(b-c)/N$ cho biết EX thay đổi bao nhiêu và theo chiều nào. Khi $b=c$, hai cấu hình có cùng EX dù có thể sai ở những câu khác nhau.
