"""Chapter 1 (overview), shortened."""

from doc import Chapter


def build(media):
    c = Chapter(1, [f"_Toc{i}" for i in range(8, 14)], media)
    H, P, B, T = c.H, c.P, c.B, c.T

    H(1, "CHƯƠNG 1: TỔNG QUAN")
    H(2, "1.1. BÀI TOÁN TEXT-TO-SQL")
    P("Text-to-SQL là bài toán chuyển một câu hỏi ngôn ngữ tự nhiên *q*, cùng lược đồ *S* của cơ sở dữ liệu và "
      "có thể kèm một đoạn kiến thức ngoài *e* mô tả quy ước nghiệp vụ, thành một câu SQL *ŷ* sao cho khi chạy "
      "trên cơ sở dữ liệu *D*, *ŷ* trả về đúng câu trả lời cho *q*. Khó khăn của bài toán nằm ở ba bước:")
    B("**Liên kết lược đồ** (schema linking): tìm đúng bảng và cột ứng với các thực thể trong câu hỏi, nhất là "
      "khi tên cột viết tắt hoặc khác ngôn ngữ với câu hỏi.",
      "**Dựng cấu trúc truy vấn:** chọn phép nối theo khóa ngoại, điều kiện lọc, gộp nhóm, truy vấn lồng và biểu "
      "thức điều kiện.",
      "**Khớp giá trị lưu trữ** (value grounding): chuyển ràng buộc trong câu hỏi thành đúng chuỗi hoặc mã có trong "
      "cơ sở dữ liệu, chẳng hạn “trường học trực tuyến” ứng với `Virtual = 'F'`.")
    P("Bảng {T:example} là một mẫu thật trong ViBIRD có đủ cả ba bước trên.")
    T("example", "Một mẫu Text-to-SQL tiếng Việt trong ViBIRD (cơ sở dữ liệu california_schools)",
      ["Thành phần", "Nội dung"],
      [["Câu hỏi (q)", "*Có bao nhiêu trường có điểm trung bình môn Toán lớn hơn 400 trong kỳ SAT và chỉ là trường "
                       "học trực tuyến?*"],
       ["Kiến thức ngoài (e)", "*Chỉ là trường học trực tuyến ám chỉ* `Virtual = 'F'`"],
       ["Lược đồ rút gọn (S)", "`satscores(cds, AvgScrMath, ...), schools(CDSCode, School, Virtual, ...)`"],
       ["SQL chuẩn", "`SELECT COUNT(DISTINCT T2.School) FROM satscores AS T1 INNER JOIN schools AS T2 "
                     "ON T1.cds = T2.CDSCode WHERE T2.Virtual = 'F' AND T1.AvgScrMath > 400`"]],
      [2000, 7071], "ll")

    H(2, "1.2. CÁC BỘ DỮ LIỆU TEXT-TO-SQL")
    P("**Spider** (Yu et al., 2018) là bộ dữ liệu lớn đầu tiên chia tập theo cơ sở dữ liệu, gồm 10.181 câu hỏi "
      "trên 200 cơ sở dữ liệu, buộc mô hình làm việc với lược đồ chưa từng thấy. Tuy nhiên, phần lớn cơ sở dữ liệu "
      "của Spider nhỏ, tên cột rõ nghĩa và dữ liệu khá sạch.")
    P("**BIRD** (Li et al., 2023) gần với dữ liệu vận hành thực tế hơn: 12.751 cặp câu hỏi–SQL trên 95 cơ sở dữ "
      "liệu lớn thuộc 37 lĩnh vực, với giá trị không chuẩn hóa, tên cột có khoảng trắng hoặc viết tắt (kèm tệp "
      "mô tả cột) và nhiều câu hỏi cần kiến thức ngoài (evidence). Tập dev của BIRD gồm 1.534 câu trên 11 cơ sở dữ "
      "liệu, chia ba mức độ khó, còn tập test được giữ kín.")
    P("Với tiếng Việt, **ViText2SQL** (Nguyen et al., 2020) dịch thủ công Spider, kể cả tên bảng và tên cột, sang "
      "tiếng Việt. Cách này hợp với cơ sở dữ liệu thuần Việt nhưng không phản ánh tình huống phổ biến là người dùng "
      "hỏi bằng tiếng Việt trên cơ sở dữ liệu đặt tên bằng tiếng Anh. **ViBIRD** (hoadm/vibird) đi theo hướng ngược "
      "lại: giữ nguyên cơ sở dữ liệu, tên cột, giá trị và mô tả cột tiếng Anh của BIRD, chỉ dịch câu hỏi và kiến "
      "thức ngoài. Phần train được dịch bởi người, GPT và mô hình mở, còn phần dev được dịch hoàn toàn bằng mô hình mở. "
      "Bảng {T:datasets} so sánh các bộ dữ liệu này.")
    T("datasets", "So sánh các bộ dữ liệu Text-to-SQL liên quan",
      ["Bộ dữ liệu", "Câu hỏi", "Lược đồ và giá trị", "Train / Dev", "Số CSDL", "Kiến thức ngoài"],
      [["Spider (2018)", "Anh", "Anh", "8.659 / 1.034", "200", "Không"],
       ["ViText2SQL (2020)", "Việt", "Việt (đã dịch)", "6.831 / 954", "200", "Không"],
       ["BIRD (2023)", "Anh", "Anh", "9.428 / 1.534", "95", "Có"],
       ["ViBIRD (dùng trong đề tài)", "Việt", "Anh (giữ nguyên)", "9.428 / 1.534", "80 công bố", "Có"]],
      [2500, 900, 1700, 1600, 1100, 1271], "lllccc", bold_rows=(3,),
      notes="Ghi chú: 80 cơ sở dữ liệu công bố của BIRD và ViBIRD gồm 69 ở train và 11 ở dev. 15 cơ sở dữ liệu còn "
            "lại thuộc tập test ẩn.")

    H(2, "1.3. MÔ HÌNH NGÔN NGỮ LỚN CHO TEXT-TO-SQL")
    P("Các phương pháp dùng LLM chia thành hai hướng. Hướng thứ nhất dùng kỹ thuật prompt trên mô hình có sẵn. "
      "DIN-SQL (Pourreza & Rafiei, 2023) chia bài toán thành liên kết lược đồ, phân loại độ khó, sinh SQL và tự sửa, "
      "đạt 50,72% EX trên BIRD dev với GPT-4. DAIL-SQL (Gao et al., 2024) khảo sát cách biểu diễn câu hỏi và cách "
      "chọn ví dụ few-shot, đạt 54,76%. Các hệ thống này phụ thuộc vào mô hình thương mại cỡ lớn và tốn nhiều "
      "token.")
    P("Hướng thứ hai tinh chỉnh mô hình mở. CodeS (Li et al., 2024) tiền huấn luyện thêm trên dữ liệu SQL rồi tinh "
      "chỉnh có giám sát, đạt 57,00% trên BIRD dev với bản 7B. Các mô hình mở mới như Qwen2.5-Coder (Hui et al., "
      "2024) và Gemma 4 (Gemma Team, 2026) sinh SQL khá tốt ngay ở cỡ 4–8 tỉ tham số, và có thể tinh chỉnh trên "
      "một GPU bằng LoRA (Hu et al., 2022) hoặc QLoRA (Dettmers et al., 2023).")

    H(2, "1.4. PHẢN HỒI THỰC THI TRONG CÁC NGHIÊN CỨU TRƯỚC")
    P("Vì câu SQL chạy được trực tiếp trên cơ sở dữ liệu, nhiều công trình đã dùng kết quả thực thi, cả lúc suy "
      "luận lẫn lúc huấn luyện. Lúc suy luận có ba cơ chế tiêu biểu:")
    B("**Giải mã có hướng dẫn bằng thực thi** (Wang et al., 2018): chạy thử từng phần câu SQL trong tìm kiếm chùm và "
      "loại sớm các nhánh lỗi hoặc rỗng. Cách này phải can thiệp vào quá trình giải mã của mô hình.",
      "**Chọn theo đồng thuận kết quả thực thi** (MBR-Exec, Shi et al., 2022): sinh nhiều ứng viên, chạy tất cả rồi "
      "chọn câu có kết quả trùng với nhiều ứng viên nhất. Cách này hiệu quả nhưng nhân chi phí lên theo số ứng viên.",
      "**Tự sửa dựa trên phản hồi** (Self-Debugging, Chen et al., 2024): gửi lại cho mô hình thông báo lỗi hoặc kết "
      "quả chạy để mô hình sửa qua nhiều vòng.")
    P("Huang et al. (2024) lưu ý rằng LLM hiện nay chưa tự sửa suy luận ổn định khi không có tín hiệu kiểm chứng "
      "bên ngoài, và mức cải thiện chủ yếu đến khi có phản hồi đáng tin cậy từ trình biên dịch hoặc cơ sở dữ liệu. Lúc "
      "huấn luyện, tín hiệu thực thi được dùng để lọc lời giải tự sinh (STaR, Zelikman et al., 2022) hoặc làm phần "
      "thưởng cho học tăng cường. SQL-R1 (Ma et al., 2025) và Arctic-Text2SQL-R1 (Yao et al., 2025) đạt 67,10% và "
      "70,47% EX trên BIRD dev tiếng Anh với mô hình 14B–32B và chuỗi suy luận dài.")
    P("Trên BIRD, các hệ thống nhiều tác tử ghép các cơ chế này với việc đọc dữ liệu thật. MAC-SQL (Wang et al., "
      "2025) có tác tử Refiner chạy thử câu SQL và sửa khi gặp lỗi. CHESS (Talaei et al., 2024) và CodeS (Li et al., "
      "2024) truy xuất giá trị lưu trong cơ sở dữ liệu theo từ khóa của câu hỏi để đưa vào prompt trước khi sinh SQL. "
      "Các hệ thống này đo trên câu hỏi tiếng Anh và báo cáo kết quả của cả hệ thống, ít tách riêng phần đóng góp của "
      "nội dung phản hồi.")
    P("Phương pháp phản hồi của đề tài thuộc nhánh tự sửa và kế thừa hai ý tưởng trên: kích hoạt cả khi câu SQL "
      "chạy được nhưng trả về rỗng hoặc toàn NULL, và kèm gợi ý giá trị, gợi ý lược đồ lấy từ cơ sở dữ liệu. Đề tài bổ sung ba điểm về đánh giá. Thứ nhất, một dãy cấu hình thêm dần từng "
      "thành phần phản hồi, kèm cấu hình tự xem lại không có thông tin thực thi, để biết mức tăng đến từ nội dung "
      "phản hồi hay chỉ từ việc gọi mô hình thêm một lần; đây cũng là cách kiểm tra nhận định của Huang et al. "
      "(2024) trên Text-to-SQL tiếng Việt. Thứ hai, đo phản hồi khi kết hợp với tinh chỉnh LoRA. Thứ ba, phân tích "
      "mỗi hướng sửa được loại lỗi nào.")
    P("Bảng {T:related} tóm tắt các công trình trên.")
    T("related", "Tóm tắt các công trình liên quan và phần đề tài kế thừa",
      ["Công trình", "Ý tưởng chính", "Dữ liệu", "Ưu điểm", "Hạn chế", "Dùng trong đề tài"],
      [["DIN-SQL (2023)", "Chia bài toán thành nhiều bước, có bước tự sửa", "Spider, BIRD",
        "Không cần huấn luyện", "Dựa vào GPT-4, nhiều lần gọi mỗi câu",
        "Mốc so sánh, đề tài chỉ gọi thêm khi có dấu hiệu lỗi"],
       ["DAIL-SQL (2024)", "Chọn ví dụ few-shot và cách biểu diễn câu hỏi", "Spider, BIRD",
        "Prompt gọn, ít token", "Cần mô hình lớn và kho ví dụ", "Đối chứng few-shot (mục 3.6.2)"],
       ["CodeS (2024)", "Tiền huấn luyện thêm trên SQL rồi SFT, truy xuất giá trị", "Spider, BIRD",
        "Mô hình mở cỡ nhỏ đạt EX cao", "Tốn chi phí tiền huấn luyện, chỉ tiếng Anh",
        "Hướng SFT mô hình mở (mục 3.7), ý tưởng tra giá trị"],
       ["MBR-Exec (2022)", "Sinh nhiều ứng viên, chọn theo đồng thuận kết quả chạy", "MBPP, Spider, NL2Bash",
        "Không cần huấn luyện", "Chi phí nhân theo số ứng viên", "Hướng phát triển"],
       ["Self-Debugging (2024)", "Mô hình tự sửa dựa trên lỗi và kết quả chạy", "Spider, MBPP, TransCoder",
        "Ít lần gọi, không cần huấn luyện", "Phản hồi không có thông tin từ dữ liệu",
        "Khung vòng lặp tự sửa của PHTT (mục 3.5)"],
       ["Huang et al. (2024)", "LLM chưa tự sửa ổn định khi thiếu tín hiệu bên ngoài", "GSM8K, HotpotQA, CommonSenseQA",
        "Chỉ ra điều kiện để tự sửa có ích", "Không xét Text-to-SQL", "Đối chứng tự xem lại (mục 3.6.1)"],
       ["MAC-SQL (2025)", "Nhiều tác tử, tác tử Refiner chạy thử và sửa", "Spider, BIRD",
        "Sửa được lỗi thực thi", "Nhiều tác tử, nhiều lần gọi", "Chạy thử và sửa khi lỗi"],
       ["CHESS (2024)", "Truy xuất giá trị theo từ khóa, rút gọn lược đồ", "BIRD",
        "EX cao trên BIRD", "Quy trình phức tạp, tốn chi phí", "Gợi ý giá trị, chỉ tra khi cần (mục 3.5.2)"],
       ["SQL-R1 (2025)", "Học tăng cường với phần thưởng từ kết quả thực thi", "Spider, BIRD",
        "EX cao với mô hình mở", "Cần GPU lớn, chuỗi suy luận dài", "Hướng phát triển"],
       ["ViText2SQL (2020)", "Dịch Spider sang tiếng Việt, kể cả lược đồ", "ViText2SQL",
        "Bộ dữ liệu tiếng Việt đầu tiên", "Lược đồ đã dịch, mô hình trước thời LLM", "Bối cảnh nghiên cứu"],
       ["ViR² (2026)", "Chọn ví dụ few-shot hai giai đoạn cho tiếng Việt", "ViBIRD",
        "Công bố ViBIRD", "Chỉ cải thiện prompt", "Bộ dữ liệu ViBIRD"]],
      [1450, 1900, 1250, 1450, 1500, 1521], "llllll", sz=18)

    H(2, "1.5. TEXT-TO-SQL TIẾNG VIỆT VÀ KHOẢNG TRỐNG NGHIÊN CỨU")
    P("Nghiên cứu Text-to-SQL tiếng Việt dùng LLM còn ít. ViText2SQL (Nguyen et al., 2020) dùng kiến trúc "
      "encoder–decoder trước thời LLM, trên cơ sở dữ liệu đã dịch hoàn toàn sang tiếng Việt. Gần đây, Dinh & Tran "
      "(2026) đề xuất ViR², một cách chọn ví dụ few-shot hai giai đoạn kết hợp ngữ nghĩa và cú pháp cho prompt "
      "Text-to-SQL tiếng Việt. Từ đó, nhóm nhận thấy ba khoảng trống trên ViBIRD:")
    B("Chưa có bảng so sánh thống nhất nhiều mô hình mở cỡ nhỏ thế hệ mới trong bối cảnh câu hỏi tiếng Việt, lược "
      "đồ tiếng Anh, cùng phép đo khoảng cách Việt–Anh trên từng câu hỏi.",
      "Chưa rõ phản hồi thực thi giúp được bao nhiêu trên ViBIRD so với tự xem lại và few-shot, và từng thành phần "
      "của phản hồi đóng góp bao nhiêu.",
      "Chưa có thực nghiệm cho thấy sau khi tinh chỉnh LoRA trên dữ liệu tiếng Việt, phản hồi thực thi còn mang "
      "lại thêm lợi ích hay không, và hai hướng này sửa cùng hay khác loại lỗi.")
    return c
