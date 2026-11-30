"""Kết luận và hướng phát triển, shortened; every number matches chapter 4."""

from doc import Chapter


def build(media):
    c = Chapter(0, ["_Toc67", "_Toc68", "_Toc69", "_Toc70"], media)
    H, P, B = c.H, c.P, c.B

    H(1, "KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN")
    H(2, "1. KẾT QUẢ ĐẠT ĐƯỢC")
    P("Đề tài xây dựng một quy trình thực nghiệm tái lập được cho Text-to-SQL tiếng Việt trên ViBIRD, trong đó "
      "mọi quyết định thiết kế được đưa ra trên tập kiểm định và tập kiểm tra chỉ dùng để báo cáo. Trên quy trình đó, nhóm "
      "đánh giá hai hướng cải thiện độc lập cho mô hình mở cỡ nhỏ: phản hồi thực thi lúc suy luận và tinh chỉnh "
      "có giám sát bằng QLoRA. Bốn câu hỏi nghiên cứu được trả lời như sau.")
    B("**RQ1 (năng lực zero-shot và khoảng cách ngôn ngữ).** Trên tập kiểm định, EX của 12 mô hình mở trải từ 22,87% đến "
      "58,80%; Qwen2.5-Coder-7B và Gemma 4 E4B dẫn đầu, còn mô hình mới hơn chưa chắc tốt hơn. Thứ hạng giữa hai "
      "mô hình đầu đảo chiều trên tập kiểm tra, vì tập kiểm định chỉ có 7 cơ sở dữ liệu. Trên tập kiểm tra, câu hỏi tiếng Việt thấp hơn câu "
      "hỏi tiếng Anh gốc 6,52 điểm ở Qwen và 2,61 điểm ở Gemma ở zero-shot với đầu vào D (p ≤ 0,005), và phản hồi "
      "thực thi không thu hẹp khoảng cách này. Ở Điều kiện A, phần chênh lệch chủ yếu là câu lỗi và câu rỗng (85% "
      "ở Qwen, 68% ở Gemma), tức khó khăn khi nối câu hỏi tiếng Việt với tên cột và giá trị tiếng Anh; chuỗi tiếng "
      "Việt lọt vào SQL chỉ chiếm 0,3–0,5 điểm.",
      "**RQ2 (phản hồi thực thi sửa được gì).** PHTT tăng EX trên tập kiểm tra từ 46,22% lên 52,22% ở Qwen và từ "
      "54,17% lên 61,47% ở Gemma (p < 10^{−27}), không làm sai câu nào, với 1,27–1,36 lần gọi mỗi câu. Thang ablation "
      "cho thấy báo lỗi hoặc báo kết quả rỗng đóng góp nhiều nhất (+2,41 và +3,65 điểm), kiểm tra kết quả đáng ngờ "
      "đứng thứ hai (+1,57 và +2,41 điểm), gợi ý giá trị thêm khoảng 1,2–1,4 điểm, còn gợi ý lược đồ và chẩn đoán "
      "nguyên nhân không thay đổi EX có ý nghĩa. PHTT sửa đúng 22,0% (Qwen) và 36,5% (Gemma) số câu được kích hoạt; "
      "khoảng 26% câu của tập kiểm tra chạy ra dữ liệu nhưng sai mà không có dấu hiệu nào thì nằm ngoài tầm. Tự xem "
      "lại không có thông tin thực thi tốn gấp đôi lượt gọi, làm giảm EX ở Qwen và chỉ tăng ít ở Gemma; few-shot với "
      "ví dụ từ cơ sở dữ liệu khác không giúp Qwen và làm Gemma giảm 2,87 điểm.",
      "**RQ3 (SFT thay đổi gì).** Tinh chỉnh QLoRA trên 8.162 mẫu đã sàng lọc tăng EX của Qwen2.5-Coder-7B trên tập kiểm tra "
      "từ 47,13% lên 52,61% so với chính mô hình gốc ở cùng Điều kiện B (p = 1,5 × 10^{−6}). Mức tăng đến từ việc "
      "giảm lỗi thực thi (163 xuống 77 câu), còn tỷ lệ câu chạy được nhưng sai nghĩa gần như không đổi. SFT không "
      "phải cải thiện thuần: mô hình sửa đúng 193 câu nhưng làm sai 109 câu vốn đúng, và nhóm câu khó giảm 8,97 điểm.",
      "**RQ4 (kết hợp hai hướng).** PHTT cơ bản vẫn tăng thêm 3,52 điểm trên Qwen-SFT, đạt 56,13% (54 câu sửa đúng), tức "
      "cao hơn mô hình gốc cùng điều kiện 9,00 điểm, với chi phí tăng khoảng 24% token. Hai hướng sửa cùng một loại "
      "lỗi nhưng ở hai thời điểm: SFT giảm lỗi tên cột ngay từ lần thử đầu, còn phản hồi xử lý phần lỗi và lệch giá trị "
      "còn lại khi có tín hiệu thực thi.")
    P("Gộp lại, cả hai hướng cải thiện đều tác động chủ yếu lên những câu sai vì neo vào cơ sở dữ liệu chưa đúng. "
      "Còn hai khoảng trống: trong nhóm được kích hoạt, PHTT còn cách trần 13–21 điểm vì mô hình chưa dùng hết "
      "thông tin phản hồi; ngoài nhóm đó, khoảng 26% câu của tập kiểm tra hiểu sai ý câu hỏi mà phản hồi thực thi "
      "không chạm tới, vì chưa có cách phát hiện câu SQL chạy được nhưng sai nghĩa khi không có đáp án.")
    P("Ngoài ra, nhóm xây dựng ứng dụng web cục bộ ViSQL dùng lại đúng prompt, vòng lặp phản hồi và hàm thực thi chỉ "
      "đọc của hệ thống thực nghiệm, để minh họa quá trình tự sửa SQL với câu hỏi tiếng Việt.")

    H(2, "2. HẠN CHẾ CỦA NGHIÊN CỨU")
    B("**Qwen-SFT chưa đo cùng thiết lập với mô hình gốc.** Hai mô hình gốc được đánh giá trên vLLM bf16 với đầu "
      "vào D; Qwen-SFT trên Transformers NF4 và không giới hạn thời gian, vì adapter QLoRA học trên trọng số NF4 "
      "không chuyển nguyên vẹn sang trọng số bf16. Báo cáo chỉ so sánh trong cùng điều kiện, nên chưa có so sánh "
      "trực tiếp giữa Gemma và Qwen-SFT.",
      "**SFT mới làm trên một mô hình** (Qwen2.5-Coder-7B), bằng SFT trực tiếp, chưa thử trên Gemma hay với dữ "
      "liệu sinh có lọc.",
      "**Phản hồi thực thi không thấy lỗi ngữ nghĩa.** Khoảng 56–67% câu còn sai sau PHTT chạy ra dữ liệu ngay từ "
      "lần đầu mà không có dấu hiệu đáng ngờ nào, nên không kích hoạt vòng sửa.",
      "**SFT có tác dụng phụ.** SFT làm sai 109 câu vốn đúng, EX ở nhóm câu khó giảm, một số cơ sở dữ liệu giảm "
      "3–4 điểm, và adapter chưa gộp làm thời gian sinh tăng khoảng 2,3 giây mỗi câu. Nguyên nhân chưa được phân "
      "tích ở mức từng truy vấn.",
      "**Tập kiểm định chỉ có 7 cơ sở dữ liệu.** Các quyết định so trên cùng một mô hình (cấu hình phản hồi, checkpoint) "
      "chuyển sang tập kiểm tra tốt, nhưng xếp hạng giữa các mô hình thì không: Qwen2.5-Coder-7B dẫn trên tập kiểm định nhưng thua "
      "Gemma ở 9/11 cơ sở dữ liệu của tập kiểm tra ở zero-shot và ở cả 11/11 sau PHTT.",
      "**EX chấm sai một số câu trả lời chấp nhận được.** Ví dụ, nhãn 'Có'/'Không' thay cho 'YES'/'NO' bị tính là "
      "sai. Báo cáo chưa có phân tích lỗi thủ công để đo tỷ lệ những trường hợp như vậy.",
      "**Giới hạn của dữ liệu và hạ tầng.** BIRD không công bố tập test nên mọi kết quả cuối đo trên tập kiểm tra (tập dev của ViBIRD); "
      "tập này có 7 câu đáp án không hoàn toàn tất định và toàn bộ được dịch bằng mô hình mở. vLLM cũng không hoàn toàn "
      "tất định giữa các phiên (lệch tới 0,3–0,4 điểm), và đề tài chỉ xét mô hình mở ≤ 10B đã tắt chế độ suy nghĩ.")

    H(2, "3. HƯỚNG PHÁT TRIỂN")
    B("Huấn luyện lại adapter bằng LoRA trên mô hình gốc bf16 (mã nguồn đã sẵn sàng) và phục vụ bằng vLLM, để so "
      "sánh mô hình gốc và Qwen-SFT trên cùng thiết lập, chạy đủ thang PHTT và đo đúng tốc độ suy luận.",
      "Tinh chỉnh Gemma 4 E4B trên cùng gói dữ liệu, và thử lấy mẫu có lọc theo kết quả thực thi (rejection "
      "sampling) để tạo thêm dữ liệu huấn luyện.",
      "Kết hợp phản hồi với sinh nhiều ứng viên rồi chọn theo kết quả thực thi, để chạm tới nhóm câu chạy ra dữ "
      "liệu nhưng sai mà không có dấu hiệu đáng ngờ nào.",
      "Nâng tỷ lệ sửa đúng trong nhóm được kích hoạt, hiện mới 22–37%: thông điệp chi tiết hơn (chẩn đoán nguyên "
      "nhân) không giúp, nên hướng hợp lý hơn là dùng mô hình tự sửa tốt hơn (như Gemma) làm bộ sửa cho câu do mô "
      "hình khác sinh ra.",
      "Chọn mô hình trên tập kiểm định có nhiều cơ sở dữ liệu hơn, và phân tích thủ công một mẫu câu sai để đo phần EX "
      "chấm sai câu trả lời chấp nhận được.",
      "Thử học tăng cường với phần thưởng từ kết quả thực thi, theo hướng của SQL-R1 và Arctic-Text2SQL-R1, và so "
      "sánh chế độ suy nghĩ có giới hạn token với cách “viết nhanh rồi sửa bằng phản hồi”.",
      "Phát triển ViSQL: kết nối PostgreSQL và MySQL, hỗ trợ hội thoại nhiều lượt và dùng Qwen-SFT đã gộp "
      "trọng số.")
    return c
