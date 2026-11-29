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
      "hỏi tiếng Anh gốc 5,21 điểm ở Qwen và 3,19 điểm ở Gemma (p ≤ 0,001). Phần chênh lệch chủ yếu là câu lỗi và "
      "câu rỗng (85% ở Qwen, 68% ở Gemma), tức khó khăn khi nối câu hỏi tiếng Việt với tên cột và giá trị tiếng "
      "Anh; chuỗi tiếng Việt lọt vào SQL chỉ chiếm 0,3–0,5 điểm.",
      "**RQ2 (phản hồi thực thi sửa được gì).** Phản hồi đầy đủ L4 tăng EX trên tập kiểm tra từ 47,59% lên 51,56% ở Qwen và "
      "từ 51,37% lên 56,58% ở Gemma (p < 0,001), với 1,24–1,30 lần gọi mỗi câu. L4 sửa câu lỗi và câu rỗng, nhưng "
      "chỉ sửa đúng 16,8% (Qwen) và 31,0% (Gemma) số câu được kích hoạt; khoảng 30% câu của tập kiểm tra chạy ra dữ liệu nhưng "
      "sai nghĩa thì nằm ngoài tầm. Thang L0–L4 cho thấy phần quyết định là nội dung thông điệp (L3 → L4): riêng "
      "việc báo lỗi hoặc báo kết quả rỗng đóng góp nhiều nhất, gợi ý giá trị thêm khoảng 1 điểm, gợi ý lược đồ thêm "
      "khoảng 0,5 điểm. Tự xem lại không có thông tin thực thi (L1) tốn gấp đôi, làm giảm EX ở Qwen nhưng tăng ở "
      "Gemma; few-shot với ví dụ từ cơ sở dữ liệu khác làm giảm EX 2,80 điểm ở cả hai mô hình.",
      "**RQ3 (SFT thay đổi gì).** Tinh chỉnh QLoRA trên 8.162 mẫu đã sàng lọc tăng EX của Qwen2.5-Coder-7B trên tập kiểm tra "
      "từ 47,13% lên 52,61% so với chính mô hình gốc ở cùng Điều kiện B (p = 1,5 × 10^{−6}). Mức tăng đến từ việc "
      "giảm lỗi thực thi (163 xuống 77 câu), còn tỷ lệ câu chạy được nhưng sai nghĩa gần như không đổi. SFT không "
      "phải cải thiện thuần: mô hình sửa đúng 193 câu nhưng làm sai 109 câu vốn đúng, và nhóm câu khó giảm 8,97 điểm.",
      "**RQ4 (kết hợp hai hướng).** L4 vẫn tăng thêm 3,52 điểm trên Qwen-SFT, đạt 56,13% (54 câu sửa đúng), tức "
      "cao hơn mô hình gốc cùng điều kiện 9,00 điểm, với chi phí tăng khoảng 24% token. Hai hướng sửa cùng một loại "
      "lỗi nhưng ở hai thời điểm: SFT giảm lỗi tên cột ngay từ lần thử đầu, còn L4 xử lý phần lỗi và lệch giá trị "
      "còn lại khi có tín hiệu thực thi.")
    P("Gộp lại, cả hai hướng cải thiện đều tác động lên cùng một nhóm câu: những câu sai vì neo vào cơ sở dữ liệu "
      "chưa đúng. Còn hai khoảng trống: trong nhóm được kích hoạt, L4 còn cách trần 12–19 điểm vì mô hình chưa dùng "
      "hết thông tin phản hồi; ngoài nhóm đó, khoảng 30% câu của tập kiểm tra hiểu sai ý câu hỏi mà chưa hướng nào chạm tới, vì "
      "chưa có cách phát hiện câu SQL chạy được nhưng sai nghĩa khi không có đáp án.")
    P("Ngoài ra, nhóm xây dựng ứng dụng web cục bộ ViSQL dùng lại đúng prompt, vòng lặp L4 và hàm thực thi chỉ "
      "đọc của hệ thống thực nghiệm, để minh họa quá trình tự sửa SQL với câu hỏi tiếng Việt.")

    H(2, "2. HẠN CHẾ CỦA NGHIÊN CỨU")
    B("**Hai điều kiện đo chưa đồng nhất.** Mô hình gốc được đánh giá trên vLLM bf16, không có mô tả cột; Qwen-SFT trên Transformers NF4, có mô tả cột và không giới hạn thời gian. Báo cáo chỉ so sánh trong cùng điều "
      "kiện, nên chưa có so sánh trực tiếp giữa Gemma và Qwen-SFT.",
      "**SFT mới làm trên một mô hình** (Qwen2.5-Coder-7B), bằng SFT trực tiếp, chưa thử trên Gemma hay với dữ "
      "liệu sinh có lọc.",
      "**Phản hồi thực thi không thấy lỗi ngữ nghĩa.** Khoảng 60–72% câu còn sai sau L4 chạy ra dữ liệu ngay từ "
      "lần đầu nên không kích hoạt vòng sửa; truy vấn đếm trả về 0 cũng được xem là chạy thành công.",
      "**SFT có tác dụng phụ.** SFT làm sai 109 câu vốn đúng, EX ở nhóm câu khó giảm, một số cơ sở dữ liệu giảm "
      "3–4 điểm, và adapter chưa gộp làm thời gian sinh tăng khoảng 2,3 giây mỗi câu. Nguyên nhân chưa được phân "
      "tích ở mức từng truy vấn.",
      "**Tập kiểm định chỉ có 7 cơ sở dữ liệu.** Các quyết định so trên cùng một mô hình (cấu hình phản hồi, checkpoint) "
      "chuyển sang tập kiểm tra tốt, nhưng xếp hạng giữa các mô hình thì không: Qwen2.5-Coder-7B dẫn trên tập kiểm định nhưng thua "
      "Gemma ở 8/11 cơ sở dữ liệu của tập kiểm tra.",
      "**EX chấm sai một số câu trả lời chấp nhận được.** Ví dụ, nhãn 'Có'/'Không' thay cho 'YES'/'NO' bị tính là "
      "sai. Báo cáo chưa có phân tích lỗi thủ công để đo tỷ lệ những trường hợp như vậy.",
      "**Giới hạn của dữ liệu và hạ tầng.** BIRD không công bố tập test nên mọi kết quả cuối đo trên tập kiểm tra (tập dev của ViBIRD); "
      "tập này có 7 câu đáp án không hoàn toàn tất định và toàn bộ được dịch bằng mô hình mở. vLLM cũng không hoàn toàn "
      "tất định giữa các phiên (lệch tới 0,3–0,4 điểm), và đề tài chỉ xét mô hình mở ≤ 10B đã tắt chế độ suy nghĩ.")

    H(2, "3. HƯỚNG PHÁT TRIỂN")
    B("Gộp adapter vào trọng số gốc và phục vụ bằng vLLM, để so sánh mô hình gốc và Qwen-SFT trên cùng một điều "
      "kiện và đo đúng tốc độ suy luận.",
      "Tinh chỉnh Gemma 4 E4B trên cùng gói dữ liệu, và thử lấy mẫu có lọc theo kết quả thực thi (rejection "
      "sampling) để tạo thêm dữ liệu huấn luyện.",
      "Mở rộng điều kiện kích hoạt cho một số lỗi dễ nhận biết (truy vấn đếm trả về 0, câu SQL chứa chuỗi tiếng "
      "Việt), và kết hợp với sinh nhiều ứng viên rồi chọn theo kết quả thực thi, để chạm tới nhóm câu chạy ra dữ liệu "
      "nhưng sai.",
      "Nâng tỷ lệ sửa đúng trong nhóm được kích hoạt, hiện mới 17–31%: thử thông điệp rõ hơn, hoặc dùng mô hình tự "
      "sửa tốt hơn (như Gemma) làm bộ sửa cho câu do mô hình khác sinh ra.",
      "Chọn mô hình trên tập kiểm định có nhiều cơ sở dữ liệu hơn, và phân tích thủ công một mẫu câu sai để đo phần EX "
      "chấm sai câu trả lời chấp nhận được.",
      "Thử học tăng cường với phần thưởng từ kết quả thực thi, theo hướng của SQL-R1 và Arctic-Text2SQL-R1, và so "
      "sánh chế độ suy nghĩ có giới hạn token với cách “viết nhanh rồi sửa bằng phản hồi”.",
      "Phát triển ViSQL: kết nối PostgreSQL và MySQL, hỗ trợ hội thoại nhiều lượt và dùng Qwen-SFT đã gộp "
      "trọng số.")
    return c
