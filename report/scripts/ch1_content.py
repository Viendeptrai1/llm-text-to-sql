"""Chapter 1 (overview): introduction and related work, following the faculty outline."""

from doc import Chapter


def build(media):
    c = Chapter(1, [f"_Toc{i}" for i in range(8, 14)], media)
    H, P, B, T = c.H, c.P, c.B, c.T

    H(1, "CHƯƠNG 1: TỔNG QUAN LÝ THUYẾT")
    H(2, "1.1. GIỚI THIỆU")
    P("Trong bài toán Text-to-SQL, hệ thống nhận câu hỏi của người dùng cùng với lược đồ cơ sở dữ liệu, "
          "tức thông tin về các bảng, các cột và quan hệ giữa chúng. Một số câu hỏi còn đi kèm kiến thức ngoài "
          "để giải thích quy ước lưu trữ dữ liệu. Hệ thống cần sinh một truy vấn SQL sao cho kết quả thực thi "
          "trả lời đúng câu hỏi.")
    P("Trong ví dụ ở Bảng {T:example}, thông tin về điểm thi và hình thức học của trường nằm ở hai bảng khác nhau.")
    T("example", "Một mẫu Text-to-SQL tiếng Việt trong ViBIRD (cơ sở dữ liệu california_schools)",
          ["Thành phần", "Nội dung"],
          [["Câu hỏi", "*Có bao nhiêu trường có điểm trung bình môn Toán lớn hơn 400 trong kỳ SAT và chỉ là trường học trực "
            "tuyến?*"],
           ["Kiến thức ngoài", "*Chỉ là trường học trực tuyến ám chỉ* `Virtual = 'F'`"],
           ["Lược đồ rút gọn", "`satscores(cds, AvgScrMath, ...), schools(CDSCode, School, Virtual, ...)`"],
           ["SQL chuẩn", "`SELECT COUNT(DISTINCT T2.School) FROM satscores AS T1 INNER JOIN schools AS T2 ON T1.cds = "
            "T2.CDSCode WHERE T2.Virtual = 'F' AND T1.AvgScrMath > 400`"]],
          [2000, 7071], "ll")
    P("Để đếm số trường thỏa mãn yêu cầu, hệ thống cần giải quyết ba vấn đề.")
    B("**Liên kết lược đồ (schema linking).** Hệ thống cần xác định “điểm trung bình môn Toán” tương ứng "
          "với cột `AvgScrMath` trong bảng `satscores`, còn hình thức học được lưu ở cột `Virtual` trong bảng "
          "`schools`.",
      "**Khớp giá trị (value grounding).** Theo quy ước trong phần kiến thức ngoài, điều kiện trường chỉ "
          "dạy trực tuyến được biểu diễn bằng `Virtual = 'F'`.",
      "**Xây dựng cấu trúc truy vấn.** Truy vấn nối hai bảng theo mã trường, lọc các trường chỉ dạy trực "
          "tuyến có điểm Toán trung bình trên 400 rồi đếm số tên trường khác nhau.")
    P("Để cải thiện khả năng sinh SQL của mô hình ngôn ngữ lớn, có thể bổ sung ví dụ vào lời nhắc, sử dụng "
          "kết quả chạy thử để sửa truy vấn hoặc tinh chỉnh mô hình trên các cặp câu hỏi và SQL chuẩn.")
    P("Nhóm lựa chọn phản hồi thực thi vì hệ thống có thể chạy thử truy vấn ngay trên cơ sở dữ liệu và chỉ "
          "yêu cầu mô hình sửa khi phát hiện dấu hiệu lỗi. Với lỗi im lặng, kết quả chạy thử không cung cấp "
          "tín hiệu để kích hoạt vòng sửa. Vì vậy, nhóm khảo sát thêm khả năng giảm loại lỗi này bằng cách "
          "tinh chỉnh mô hình trên dữ liệu tiếng Việt. Kỹ thuật LoRA giúp giảm số tham số cần cập nhật, phù "
          "hợp với điều kiện huấn luyện trên một GPU.")
    P("Điểm khác biệt của đề tài trong phạm vi các công trình đã khảo sát nằm ở cách đánh giá hai phương "
          "pháp trên ViBIRD. Trên cùng một tập câu hỏi tiếng Việt, nhóm đo đóng góp của từng thành phần phản "
          "hồi và đối chiếu các truy vấn mà mô hình sửa được trước và sau khi tinh chỉnh. Qua đó, nhóm xác "
          "định hai phương pháp có thể bổ sung cho nhau ở những loại lỗi nào.")
    H(2, "1.2. CÁC NGHIÊN CỨU LIÊN QUAN")
    H(3, "1.2.1. Các bộ dữ liệu Text-to-SQL")
    P("**Spider** (Yu et al., 2018) chia dữ liệu theo cơ sở dữ liệu để đánh giá khả năng sinh SQL trên "
          "những lược đồ chưa xuất hiện trong tập huấn luyện. **BIRD** (Li et al., 2023) đặt ra thêm khó khăn "
          "khi tên cột viết tắt hoặc giá trị lưu trữ chưa được chuẩn hóa. Nhiều câu hỏi trong BIRD đi kèm kiến "
          "thức ngoài để giải thích các quy ước này.")
    P("Hai bộ dữ liệu tiếng Việt trong Bảng {T:datasets} khác nhau ở cách xử lý lược đồ. Với **ViText2SQL** (Nguyen "
          "et al., 2020), nhóm tác giả dịch thủ công cả câu hỏi và tên bảng, tên cột của Spider sang tiếng "
          "Việt. Với **ViBIRD** (hoadm/vibird), nhóm tác giả dịch câu hỏi và kiến thức ngoài của BIRD sang "
          "tiếng Việt, đồng thời giữ nguyên lược đồ, giá trị và mô tả cột.")
    T("datasets", "So sánh các bộ dữ liệu Text-to-SQL liên quan",
          ["Bộ dữ liệu", "Ngôn ngữ câu hỏi", "Ngôn ngữ lược đồ", "Train / Dev", "Số cơ sở dữ liệu", "Kiến thức ngoài"],
          [["Spider", "Anh", "Anh", "8.659 / 1.034", "200", "Không"],
           ["ViText2SQL", "Việt", "Việt", "6.831 / 954", "200", "Không"],
           ["BIRD", "Anh", "Anh", "9.428 / 1.534", "95", "Có"],
           ["ViBIRD", "Việt", "Anh", "9.428 / 1.534", "80", "Có"]],
          [1500, 1400, 1400, 1700, 1500, 1571], "lllccc",
          notes="Trong 95 cơ sở dữ liệu của BIRD, 80 cơ sở dữ liệu được công bố thuộc phần train và dev. ViBIRD sử "
                "dụng 80 cơ sở dữ liệu này.")
    P("Đề tài chọn ViBIRD để khảo sát khả năng liên kết câu hỏi tiếng Việt với lược đồ tiếng Anh. Việc "
          "dùng chung cơ sở dữ liệu với BIRD còn cho phép nhóm so sánh kết quả trên từng cặp đầu vào tiếng "
          "Việt và tiếng Anh tương ứng.")
    H(3, "1.2.2. Các phương pháp Text-to-SQL")
    P("DIN-SQL (Pourreza & Rafiei, 2023) chia quá trình sinh SQL thành nhiều bước, trong đó có bước tự "
          "sửa. DAIL-SQL (Gao et al., 2024) khảo sát cách biểu diễn câu hỏi và lựa chọn ví dụ đưa vào lời nhắc "
          "(few-shot). Với tiếng Việt, Dinh và Tran (2026) đề xuất ViR², phương pháp chọn ví dụ qua hai giai "
          "đoạn trên ViBIRD. Nhóm sử dụng ViBIRD làm dữ liệu thực nghiệm và xây dựng cấu hình few-shot để so "
          "sánh hiệu quả của việc cung cấp ví dụ trước khi sinh SQL với việc cung cấp phản hồi sau khi chạy "
          "thử.")
    P("CodeS (Li et al., 2024) tiếp tục tiền huấn luyện mô hình mở trên dữ liệu SQL rồi tinh chỉnh có giám "
          "sát. Đề tài vận dụng bước tinh chỉnh có giám sát để mô hình học từ các cặp câu hỏi tiếng Việt và "
          "truy vấn SQL chuẩn. CodeS và CHESS (Talaei et al., 2024) còn tra cứu giá trị trong cơ sở dữ liệu để "
          "bổ sung vào lời nhắc trước khi sinh SQL. Nhóm điều chỉnh thời điểm tra cứu, chỉ tìm giá trị gợi ý "
          "khi truy vấn trả về kết quả rỗng, toàn NULL hoặc có dấu hiệu bất thường.")
    P("Các phương pháp khai thác kết quả thực thi khác nhau ở thời điểm và cách sử dụng thông tin. Wang et "
          "al. (2018) chạy thử từng phần của truy vấn trong quá trình sinh SQL để loại sớm các phương án có "
          "dấu hiệu lỗi. MBR-Exec (Shi et al., 2022) thực thi nhiều truy vấn rồi chọn theo mức độ đồng thuận "
          "giữa các kết quả. Trong huấn luyện, SQL-R1 (Ma et al., 2025) và Arctic-Text2SQL-R1 (Yao et al., "
          "2025) dùng kết quả thực thi để tính phần thưởng cho học tăng cường.")
    P("Self-Debugging (Chen et al., 2024) sử dụng thông báo lỗi hoặc kết quả chạy để mô hình tự sửa câu "
          "SQL. Trong MAC-SQL (Wang et al., 2025), tác tử Refiner chạy thử truy vấn và yêu cầu sửa khi gặp "
          "lỗi. Từ hai công trình này, nhóm xây dựng vòng lặp phản hồi thực thi. Khi phát hiện dấu hiệu lỗi, "
          "hệ thống gửi cho mô hình thông tin từ lần chạy thử kèm gợi ý về lược đồ hoặc giá trị dữ liệu nếu "
          "có, sau đó chạy lại truy vấn đã sửa.")
    P("Huang et al. (2024) khảo sát khả năng tự sửa của mô hình khi thiếu tín hiệu kiểm chứng từ bên "
          "ngoài. Dựa trên nghiên cứu này, nhóm xây dựng cấu hình đối chứng cho phép mô hình tự xem lại truy "
          "vấn mà không nhận kết quả chạy thử. Nhóm so sánh độ chính xác của hai cấu hình để đánh giá mức đóng "
          "góp của thông tin thực thi khi mô hình có thêm lượt sửa truy vấn.")
    T("related", "Các công trình liên quan và phần đề tài kế thừa",
          ["Công trình", "Dữ liệu", "Ý tưởng chính", "Ưu điểm", "Hạn chế", "Vận dụng trong đề tài"],
          [["DIN-SQL (2023)", "Spider, BIRD", "Sinh SQL theo bước, tự sửa", "Không cần huấn luyện", "Nhiều lượt gọi", "Tham khảo cách thiết kế bước tự sửa"],
           ["DAIL-SQL (2024)", "Spider, BIRD", "Chọn ví dụ few-shot", "Tiết kiệm token", "Cần kho ví dụ", "Xây dựng đối chứng few-shot"],
           ["CodeS (2024)", "Spider, BIRD", "Huấn luyện trên SQL, tra giá trị", "Mô hình nhỏ đạt EX cao", "Tốn chi phí tiền huấn luyện", "Tinh chỉnh mô hình mở, tra cứu giá trị"],
           ["MBR-Exec (2022)", "MBPP, Spider, NL2Bash", "Chọn kết quả phổ biến nhất", "Không cần huấn luyện", "Phải chạy nhiều truy vấn", "Tham khảo cách chọn truy vấn"],
           ["Self-Debugging (2024)", "Spider, MBPP, TransCoder", "Tự sửa theo kết quả chạy", "Không cần huấn luyện", "Thiếu gợi ý về giá trị", "Xây dựng vòng lặp phản hồi thực thi"],
           ["Huang et al. (2024)", "GSM8K, HotpotQA, CommonSenseQA", "Khảo sát khả năng tự sửa", "Làm rõ vai trò của phản hồi", "Chưa xét Text-to-SQL", "Đánh giá vai trò của thông tin thực thi"],
           ["MAC-SQL (2025)", "Spider, BIRD", "Phân công nhiều tác tử", "Sửa lỗi thực thi", "Nhiều lượt gọi", "Phát hiện và sửa lỗi thực thi"],
           ["CHESS (2024)", "BIRD", "Tra giá trị, rút gọn lược đồ", "EX cao trên BIRD", "Quy trình phức tạp", "Gợi ý giá trị khi sửa SQL"],
           ["SQL-R1 (2025)", "Spider, BIRD", "Học tăng cường theo kết quả chạy", "Mô hình mở đạt EX cao", "Suy luận dài", "Tham khảo hướng học tăng cường"],
           ["ViText2SQL (2020)", "ViText2SQL", "Dịch câu hỏi và lược đồ Spider", "Hỗ trợ tiếng Việt", "Lược đồ đã dịch", "So sánh đặc điểm dữ liệu tiếng Việt"],
           ["ViR² (2026)", "ViBIRD", "Chọn ví dụ qua hai giai đoạn", "Cung cấp ViBIRD", "Tập trung vào prompt", "Chọn ViBIRD làm dữ liệu thực nghiệm"]],
          [1450, 1350, 1500, 1500, 1500, 1771], "llllll", sz=18)
    H(3, "1.2.3. Khoảng trống nghiên cứu")
    P("Trong các công trình đã khảo sát, ViR² tập trung vào cách chọn ví dụ cho câu hỏi tiếng Việt trên "
          "ViBIRD, còn các nghiên cứu về tự sửa truy vấn chủ yếu sử dụng dữ liệu tiếng Anh. Với câu hỏi tiếng "
          "Việt và lược đồ tiếng Anh, vẫn chưa rõ từng loại thông tin phản hồi giúp mô hình mở cỡ nhỏ sửa được "
          "những lỗi nào và hiệu quả ra sao so với khi mô hình tự xem lại truy vấn.")
    P("Một vấn đề khác là liệu phản hồi thực thi còn giúp ích sau khi mô hình đã được tinh chỉnh trên dữ "
          "liệu tiếng Việt hay không. Hai cấu hình có thể đạt độ chính xác tương đương nhưng trả lời sai những "
          "câu hỏi khác nhau. Vì vậy, cần xem xét cả những lỗi được khắc phục và những lỗi mới phát sinh, đặc "
          "biệt là các lỗi im lặng.")

    return c
