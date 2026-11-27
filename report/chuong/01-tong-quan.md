# Chương 1. Tổng quan

## 1.1. Bài toán Text-to-SQL

Text-to-SQL là bài toán chuyển đổi một câu hỏi bằng ngôn ngữ tự nhiên $q$, đặt trong ngữ cảnh lược đồ cơ sở dữ liệu (schema) $S$ (và tùy chọn một đoạn kiến thức ngoài $e$ mô tả quy ước nghiệp vụ), thành một câu truy vấn SQL $\hat{y}$ sao cho khi thực thi trên cơ sở dữ liệu $D$, câu $\hat{y}$ trả về đúng câu trả lời cho $q$.

Khó khăn cốt lõi của bài toán nằm ở ba tầng ánh xạ:

1. **Liên kết lược đồ (schema linking):** xác định đúng bảng và cột tương ứng với các thực thể và thuộc tính được nhắc tới trong câu hỏi, đặc biệt khi tên cột là từ viết tắt chuyên ngành hoặc khác ngôn ngữ với câu hỏi.
2. **Suy luận cấu trúc truy vấn:** quyết định đường nối bảng (JOIN) theo khóa ngoại, điều kiện lọc (`WHERE`), phép gộp nhóm (`GROUP BY`, `HAVING`), truy vấn lồng (subquery) và biểu thức điều kiện (`CASE`).
3. **Khớp giá trị lưu trữ (value grounding):** chuyển đúng các ràng buộc trong câu hỏi sang định dạng chuỗi hoặc mã số thực sự tồn tại trong cơ sở dữ liệu (ví dụ "trường học trực tuyến" tương ứng `Virtual = 'F'` hoặc "nữ" tương ứng `'F'`).

Bảng 1.1 minh họa một mẫu thực tế từ tập ViBIRD dev cho thấy sự kết hợp của cả ba tầng ánh xạ trên cùng một câu hỏi tiếng Việt.

**Bảng 1.1.** Ví dụ một mẫu bài toán Text-to-SQL tiếng Việt trong tập ViBIRD dev (`bird-dev-00006`, cơ sở dữ liệu `california_schools`).

| Thành phần | Nội dung |
|---|---|
| Câu hỏi tiếng Việt ($q$) | *Có bao nhiêu trường có điểm trung bình môn Toán lớn hơn 400 trong kỳ SAT và chỉ là trường học trực tuyến?* |
| Kiến thức ngoài ($e$) | *Chỉ là trường học trực tuyến ám chỉ `Virtual = 'F'`* |
| Lược đồ rút gọn ($S$) | `satscores(cds, AvgScrMath, ...)`, `schools(CDSCode, School, Virtual, ...)` |
| SQL chuẩn ($y$) | `SELECT COUNT(DISTINCT T2.School) FROM satscores AS T1 INNER JOIN schools AS T2 ON T1.cds = T2.CDSCode WHERE T2.Virtual = 'F' AND T1.AvgScrMath > 400` |

## 1.2. Các bộ dữ liệu Text-to-SQL

Lịch sử phát triển của bài toán Text-to-SQL gắn chặt với quá trình chuyển dịch từ cơ sở dữ liệu đơn bảng, dữ liệu sạch sang cơ sở dữ liệu lớn, nhiều bảng và có dữ liệu thực tế phức tạp.

**Spider** (Yu et al., 2018) là chuẩn đánh giá đa lĩnh vực, chia tách theo cơ sở dữ liệu (cross-domain, cross-database) đầu tiên có quy mô lớn, gồm 10.181 câu hỏi trên 200 cơ sở dữ liệu thuộc 138 lĩnh vực. Điểm mạnh của Spider là buộc mô hình tổng quát hóa sang lược đồ chưa từng thấy khi kiểm thử. Tuy nhiên, phần lớn cơ sở dữ liệu của Spider có quy mô nhỏ, tên cột rõ nghĩa và nội dung dữ liệu tương đối sạch, chưa phản ánh đầy đủ độ nhiễu của cơ sở dữ liệu vận hành thực tế.

**BIRD** (*Big Bench for Large-Scale Database Grounded Text-to-SQL*, Li et al., 2023) được công bố tại NeurIPS 2023 nhằm khắc phục khoảng cách giữa chuẩn học thuật và ứng dụng thực tế. BIRD gồm 12.751 cặp câu hỏi–SQL trên 95 cơ sở dữ liệu lớn (tổng dung lượng khoảng 33,4 GB) trải rộng 37 lĩnh vực như y tế, tài chính, thể thao và giáo dục. Khác với Spider, cơ sở dữ liệu của BIRD chứa nhiều giá trị không chuẩn hóa, tên cột có khoảng trắng hoặc ký tự đặc biệt, mã viết tắt khó hiểu (kèm file CSV mô tả cột), và nhiều bảng có hàng trăm nghìn dòng. Nhiều câu hỏi đòi hỏi **kiến thức ngoài** (*evidence*) về công thức tính hoặc quy ước mã hóa nghiệp vụ. BIRD chia tập phát triển (dev, 1.534 câu trên 11 cơ sở dữ liệu) theo ba mức độ khó: dễ (`simple`), trung bình (`moderate`) và khó (`challenging`), trong khi tập kiểm thử (test) được giữ kín để chấm bảng xếp hạng.

**Các bộ dữ liệu tiếng Việt.** Công trình tiên phong cho Text-to-SQL tiếng Việt là **ViText2SQL** (Nguyen et al., 2020), dịch thủ công toàn bộ câu hỏi và tên bảng/cột của Spider sang tiếng Việt ở mức độ từ và âm tiết (gồm 9.691 cặp câu hỏi–SQL). Do dịch cả tên bảng và tên cột sang tiếng Việt, ViText2SQL phù hợp với kịch bản cơ sở dữ liệu thuần Việt nhưng không đánh giá được bài toán phổ biến trong doanh nghiệp Việt Nam hiện nay, nơi hệ thống lưu trữ dùng tên bảng, tên cột và mã giá trị tiếng Anh còn người dùng hỏi bằng tiếng Việt.

Gần đây, **ViBIRD** (`hoadm/vibird`) được công bố trên Hugging Face như bản chuyển ngữ tiếng Việt của bộ BIRD (gắn với hướng nghiên cứu Text-to-SQL tiếng Việt của Dinh & Tran, 2026). ViBIRD giữ nguyên toàn bộ cơ sở dữ liệu SQLite, tên bảng, tên cột, giá trị và file mô tả cột gốc của BIRD bằng tiếng Anh, trong khi dịch câu hỏi và kiến thức ngoài sang tiếng Việt (tập train kết hợp ba nguồn dịch gồm người dịch, GPT và mô hình mở; toàn bộ tập dev được dịch bằng mô hình mở). Bảng 1.2 so sánh các bộ dữ liệu tiêu biểu này.

**Bảng 1.2.** So sánh các bộ dữ liệu Text-to-SQL liên quan.

| Bộ dữ liệu | Ngôn ngữ câu hỏi | Ngôn ngữ schema & giá trị | Quy mô (Train / Dev) | Số DB | Kiến thức ngoài | Nhãn độ khó |
|---|---|---|---|---:|---|---|
| Spider (Yu et al., 2018) | Tiếng Anh | Tiếng Anh | 8.659 / 1.034 (+ 2.147 test) | 200 | Không | Có (4 mức) |
| ViText2SQL (Nguyen et al., 2020) | Tiếng Việt | Tiếng Việt (đã dịch) | 6.831 / 954 (+ 1.906 test) | 200 | Không | Có (từ Spider) |
| BIRD (Li et al., 2023) | Tiếng Anh | Tiếng Anh | 9.428 / 1.534 (test ẩn) | 95 | Có | Có (3 mức ở dev) |
| **ViBIRD** (`hoadm/vibird`, dùng trong đề tài) | **Tiếng Việt** | **Tiếng Anh (gốc BIRD)** | **9.428 / 1.534** | **80** *(công bố)* | **Có** | **Có (3 mức ở dev)** |

*Ghi chú: 80 cơ sở dữ liệu công bố của BIRD/ViBIRD gồm 69 cơ sở dữ liệu ở tập train và 11 ở tập dev (15 cơ sở dữ liệu còn lại thuộc tập test ẩn).*

## 1.3. Mô hình ngôn ngữ lớn cho Text-to-SQL

Các phương pháp dựa trên LLM cho Text-to-SQL chia thành hai hướng lớn: **kỹ thuật prompt trên mô hình đóng hoặc mở có sẵn** và **tinh chỉnh mô hình nguồn mở**.

Ở hướng kỹ thuật prompt, các hệ thống đầu tiên khai thác khả năng học theo ngữ cảnh (in-context learning) và phân rã bài toán của GPT-4. **DIN-SQL** (Pourreza & Rafiei, 2023) chia bài toán thành bốn bước tuần tự: liên kết lược đồ, phân loại độ khó và phân rã câu hỏi, sinh SQL, và tự kiểm tra sửa lỗi dựa trên luật nhắc, đạt 50,72% EX trên BIRD dev với GPT-4. **DAIL-SQL** (Gao et al., 2024) khảo sát có hệ thống cách biểu diễn câu hỏi, cách chọn ví dụ few-shot theo độ tương đồng câu hỏi kết hợp khung xương SQL và cách sắp xếp ví dụ trong prompt, đạt 54,76% EX trên BIRD dev với GPT-4. Điểm chung của các hệ thống prompt đa bước này là phụ thuộc mạnh vào mô hình thương mại cỡ lớn và tiêu tốn nhiều token ngữ cảnh.

Ở hướng tinh chỉnh mô hình mã nguồn mở, **CodeS** (Li et al., 2024) xây dựng họ mô hình chuyên biệt từ 1B đến 15B tham số thông qua tiền huấn luyện tăng cường trên kho dữ liệu SQL và tinh chỉnh có giám sát kết hợp lọc lược đồ và tăng cường dữ liệu, đạt 57,00% EX trên BIRD dev với bản 7B SFT (câu hỏi tiếng Anh). Các họ mô hình mã nguồn mở đa dụng về lập trình gần đây như **Qwen2.5-Coder** (Hui et al., 2024) và mô hình đa năng thế hệ mới như **Gemma 4** (Gemma Team, 2026) cho phép đạt năng lực sinh SQL tốt ngay từ cấu hình nhỏ gọn 4,5B–8B tham số hiệu dụng mà không cần tiền huấn luyện lại từ đầu, đồng thời hỗ trợ tinh chỉnh hiệu quả tham số bằng LoRA (Hu et al., 2022) hoặc QLoRA (Dettmers et al., 2023) trên một GPU đơn lẻ.

## 1.4. Phản hồi thực thi trong các nghiên cứu trước

Vì câu SQL có ngữ nghĩa hình thức và chạy được trực tiếp trên hệ quản trị cơ sở dữ liệu, nhiều công trình đã khai thác kết quả thực thi ở cả hai giai đoạn: **lúc suy luận** và **lúc huấn luyện**.

**Khai thác lúc suy luận** gồm ba cơ chế tiêu biểu:

1. **Giải mã có hướng dẫn bằng thực thi (Execution-Guided Decoding):** Wang et al. (2018) chạy thử từng phần câu SQL trong quá trình tìm kiếm theo chùm (beam search) và loại bỏ sớm các nhánh gây lỗi thực thi hoặc trả về kết quả rỗng. Cơ chế này đòi hỏi can thiệp sâu vào vòng giải mã token của mô hình.
2. **Chọn lọc theo sự đồng thuận kết quả thực thi (MBR-Exec):** Shi et al. (2022) sinh nhiều ứng viên SQL bằng lấy mẫu có nhiệt độ, thực thi tất cả trên cơ sở dữ liệu rồi chọn câu có tập kết quả trùng khớp với nhiều ứng viên khác nhất (rủi ro Bayes tối thiểu). Cách này hiệu quả nhưng nhân chi phí suy luận lên theo số mẫu sinh (thường 8–32 lần gọi).
3. **Tự sửa lỗi dựa trên phản hồi thực thi (Self-Debugging):** Chen et al. (2024) cho mô hình sinh một câu lệnh, thực thi và gửi lại thông báo lỗi hoặc kết quả chạy kèm lời giải thích vào cùng cuộc hội thoại để mô hình tự sửa qua nhiều vòng. Tuy nhiên, một câu hỏi phương pháp luận quan trọng được Huang et al. (2024) chỉ ra là các LLM hiện nay chưa thể tự sửa suy luận một cách ổn định nếu **không** có tín hiệu kiểm chứng từ bên ngoài (*intrinsic self-correction*); phần cải thiện thường chỉ bền vững khi có nguồn phản hồi đáng tin cậy từ trình biên dịch hoặc cơ sở dữ liệu.

**Khai thác lúc huấn luyện** cũng phát triển mạnh theo hai hướng:

- **Lấy mẫu có lọc và tự khởi động (Rejection sampling / STaR):** Zelikman et al. (2022) cho thấy mô hình có thể tự sinh lời giải, lọc giữ lại các mẫu cho kết quả đúng để tinh chỉnh lại chính nó.
- **Học tăng cường với phần thưởng thực thi:** Trong năm 2025, các công trình như **SQL-R1** (Ma et al., 2025) và **Arctic-Text2SQL-R1** (Yao et al., 2025) sử dụng học tăng cường (GRPO) với phần thưởng trực tiếp dựa trên khả năng thực thi và độ khớp kết quả SQL, đạt 67,1% đến 70,47% EX trên BIRD dev tiếng Anh (với mô hình 7B–32B và chế độ suy luận dài).

**Vị trí của đề tài trong bức tranh nghiên cứu.** Phương pháp phản hồi thực thi lúc suy luận trong báo cáo này thuộc nhánh Self-Debugging nhưng giải quyết hai điểm yếu thực tế trên cơ sở dữ liệu lớn kiểu BIRD: (1) không chỉ phản hồi khi SQLite báo lỗi cú pháp/tên, mà còn kích hoạt khi câu SQL chạy được nhưng trả về rỗng hoặc toàn `NULL`, đi kèm **gợi ý giá trị** truy vấn trực tiếp từ cột bị lọc; và (2) bổ sung **gợi ý schema** chỉ đích danh bảng chứa cột thiếu và danh sách cột hợp lệ của bảng đang tham chiếu. Hơn nữa, đề tài thiết kế thang đối chứng L0–L4 chặt chẽ để kiểm chứng nhận định của Huang et al. (2024) trực tiếp trên Text-to-SQL tiếng Việt, đồng thời đánh giá khả năng cộng dồn giữa phản hồi thực thi và tinh chỉnh QLoRA SFT.

## 1.5. Text-to-SQL tiếng Việt và khoảng trống nghiên cứu

So với tiếng Anh, nghiên cứu Text-to-SQL tiếng Việt sử dụng LLM hiện đại còn khá thưa thớt. Các nghiên cứu sớm như ViText2SQL (Nguyen et al., 2020) tập trung vào kiến trúc encoder–decoder trước kỷ nguyên LLM trên cơ sở dữ liệu đã dịch toàn bộ sang tiếng Việt. Gần đây, Dinh & Tran (2026) giới thiệu phương pháp chọn ví dụ few-shot hai giai đoạn **ViR²** kết hợp ngữ nghĩa (PhoBERT) và cú pháp cho prompting Text-to-SQL tiếng Việt, đặt trọng tâm vào việc cải thiện lựa chọn ví dụ đầu vào.

Từ khảo sát trên, có thể nhận diện ba khoảng trống mà đề tài hướng tới giải quyết trên bộ dữ liệu ViBIRD:

1. **Thiếu đánh giá có hệ thống trên mô hình mở cỡ nhỏ (≤10B) ở bối cảnh ngôn ngữ chéo (câu hỏi tiếng Việt – schema tiếng Anh):** Chưa có bảng đối chiếu thống nhất nhiều họ mô hình mở mới (2024–2026) trên cùng giao thức, cùng lượng hóa khoảng cách Việt–Anh trên từng câu hỏi bằng kiểm định ghép cặp.
2. **Thiếu đánh giá định lượng và phân tách nhân quả cho phản hồi thực thi trên ViBIRD:** Chưa rõ trên cơ sở dữ liệu phức tạp của ViBIRD, phản hồi thực thi giúp được bao nhiêu so với tự xem lại (L1/L2), tín hiệu sai đơn thuần (L3) và few-shot, cũng như từng thành phần (thông báo lỗi, gợi ý giá trị, gợi ý schema) đóng góp bao nhiêu.
3. **Thiếu thực nghiệm đối chứng kết hợp SFT QLoRA tiếng Việt với phản hồi thực thi:** Chưa có bằng chứng thực nghiệm trên ViBIRD cho câu hỏi liệu sau khi tinh chỉnh QLoRA để mô hình làm quen với câu hỏi tiếng Việt và mô tả cột, vòng lặp phản hồi thực thi lúc suy luận có tiếp tục mang lại mức tăng cộng dồn hay đã bão hòa.
