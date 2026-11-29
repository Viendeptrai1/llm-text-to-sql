"""Kết luận và hướng phát triển, shortened; every number matches chapter 4."""

from doc import Chapter


def build(media):
    c = Chapter(0, ["_Toc67", "_Toc68", "_Toc69", "_Toc70"], media)
    H, P, B = c.H, c.P, c.B

    H(1, "KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN")
    H(2, "1. KẾT QUẢ ĐẠT ĐƯỢC")
    P("Đề tài xây dựng một quy trình thực nghiệm tái lập được cho Text-to-SQL tiếng Việt trên ViBIRD, trong đó "
      "mọi quyết định thiết kế được đưa ra trên tập tune và tập dev chỉ dùng để báo cáo. Trên quy trình đó, nhóm "
      "đánh giá hai hướng cải thiện độc lập cho mô hình mở cỡ nhỏ: phản hồi thực thi lúc suy luận và tinh chỉnh "
      "có giám sát bằng QLoRA. Bốn câu hỏi nghiên cứu được trả lời như sau.")
    B("**RQ1 (năng lực zero-shot và khoảng cách ngôn ngữ).** Trên tune, EX của 12 mô hình mở trải từ 22,87% đến "
      "58,80%; Qwen2.5-Coder-7B và Gemma 4 E4B dẫn đầu, còn mô hình mới hơn chưa chắc tốt hơn. Trên dev, câu hỏi "
      "tiếng Việt thấp hơn câu hỏi tiếng Anh gốc 5,21 điểm ở Qwen và 3,19 điểm ở Gemma 4 (p ≤ 0,001). Khoảng cách "
      "này vẫn còn sau phản hồi thực thi, vì bản tiếng Anh cũng được lợi tương đương.",
      "**RQ2 (hiệu quả và cơ chế của phản hồi thực thi).** Phản hồi đầy đủ L4 tăng EX trên dev từ 47,59% lên "
      "51,56% ở Qwen và từ 51,37% lên 56,58% ở Gemma 4 (p < 0,001), với 1,24–1,30 lần gọi mỗi câu, và không làm sai "
      "câu nào trong cùng lượt chạy. Thang L0–L4 cho thấy gọi lại mọi câu mà không có thông tin thực thi (L1) tốn "
      "gấp đôi và còn làm giảm EX ở Qwen; mức tăng chủ yếu đến từ nội dung thông điệp (L3 → L4). Trong thông điệp, "
      "riêng việc báo lỗi hoặc báo kết quả rỗng đã đóng góp nhiều nhất, gợi ý giá trị thêm khoảng 1 điểm, gợi ý "
      "schema thêm khoảng 0,5 điểm. Few-shot với ví dụ từ cơ sở dữ liệu khác làm giảm EX 2,80 điểm ở cả hai mô hình.",
      "**RQ3 (hiệu quả của SFT).** Tinh chỉnh QLoRA trên 8.162 mẫu đã sàng lọc tăng EX của Qwen2.5-Coder-7B trên "
      "dev từ 47,13% lên 52,61% so với chính mô hình gốc ở cùng Điều kiện B (p = 1,5 × 10^{−6}). Phần tăng đến chủ "
      "yếu từ việc giảm lỗi thực thi (163 xuống 77 câu), trong khi tỷ lệ câu chạy được nhưng sai nghĩa gần như không "
      "đổi, và nhóm câu khó giảm 8,97 điểm.",
      "**RQ4 (kết hợp SFT với phản hồi thực thi).** L4 vẫn tăng thêm 3,52 điểm trên mô hình SFT, đạt 56,13% (54 câu "
      "sửa đúng, không câu nào bị làm sai), tức cao hơn mô hình gốc cùng điều kiện 9,00 điểm, với chi phí tăng "
      "khoảng 24% token. Hai hướng bổ sung cho nhau: SFT giảm lỗi tên cột ngay từ lần sinh đầu, còn L4 xử lý phần "
      "lỗi và lệch giá trị còn lại.")
    P("Ngoài ra, nhóm xây dựng ứng dụng web cục bộ ViSQL dùng lại đúng prompt, vòng lặp L4 và hàm thực thi chỉ "
      "đọc của hệ thống thực nghiệm, để minh họa quá trình tự sửa SQL với câu hỏi tiếng Việt.")

    H(2, "2. HẠN CHẾ CỦA NGHIÊN CỨU")
    B("**Hai điều kiện đo chưa đồng nhất.** Mô hình gốc được đánh giá trên vLLM bf16, không có mô tả cột; mô hình "
      "SFT trên Transformers NF4, có mô tả cột và không giới hạn thời gian. Báo cáo chỉ so sánh trong cùng điều "
      "kiện, nên chưa có so sánh trực tiếp giữa Gemma 4 và mô hình SFT.",
      "**SFT mới làm trên một mô hình** (Qwen2.5-Coder-7B), bằng SFT trực tiếp, chưa thử trên Gemma 4 hay với dữ "
      "liệu sinh có lọc.",
      "**Phản hồi thực thi không thấy lỗi ngữ nghĩa.** Khoảng 60–72% câu còn sai sau L4 chạy ra dữ liệu ngay từ "
      "lần đầu nên không kích hoạt vòng sửa; truy vấn đếm trả về 0 cũng được xem là chạy thành công.",
      "**SFT có tác dụng phụ.** EX ở nhóm câu khó giảm, một số cơ sở dữ liệu giảm 3–4 điểm, và adapter chưa gộp "
      "làm thời gian sinh tăng khoảng 2,3 giây mỗi câu. Nguyên nhân giảm ở nhóm câu khó chưa được phân tích ở mức "
      "từng truy vấn.",
      "**Giới hạn của dữ liệu và hạ tầng.** ViBIRD không có tập test công khai nên mọi kết quả cuối đo trên dev; "
      "dev có 7 câu đáp án không hoàn toàn tất định và toàn bộ được dịch bằng mô hình mở. vLLM cũng không hoàn toàn "
      "tất định giữa các phiên (lệch tới 0,3–0,4 điểm), và đề tài chỉ xét mô hình mở ≤ 10B đã tắt chế độ suy nghĩ.")

    H(2, "3. HƯỚNG PHÁT TRIỂN")
    B("Gộp adapter vào trọng số gốc và phục vụ bằng vLLM, để so sánh mô hình gốc và mô hình SFT trên cùng một điều "
      "kiện và đo đúng tốc độ suy luận.",
      "Tinh chỉnh Gemma 4 E4B trên cùng gói dữ liệu, và thử lấy mẫu có lọc theo kết quả thực thi (rejection "
      "sampling) để tạo thêm dữ liệu huấn luyện.",
      "Mở rộng điều kiện kích hoạt cho một số lỗi ngữ nghĩa dễ nhận biết (như truy vấn đếm trả về 0), và kết hợp "
      "với sinh nhiều ứng viên rồi chọn theo kết quả thực thi.",
      "Thử học tăng cường với phần thưởng từ kết quả thực thi, theo hướng của SQL-R1 và Arctic-Text2SQL-R1, và so "
      "sánh chế độ suy nghĩ có giới hạn token với cách “viết nhanh rồi sửa bằng phản hồi”.",
      "Phát triển ViSQL: kết nối PostgreSQL và MySQL, hỗ trợ hội thoại nhiều lượt và dùng mô hình SFT đã gộp "
      "trọng số.")
    return c
