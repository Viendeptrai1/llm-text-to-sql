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
      "có giám sát bằng LoRA, trên cùng hai mô hình và cùng một thiết lập đo. Bốn câu hỏi nghiên cứu được trả lời như sau.")
    B("**RQ1 (năng lực zero-shot, khoảng cách ngôn ngữ và hai loại lỗi).** Trên tập kiểm định, EX của 12 mô hình mở trải "
      "từ 22,87% đến 58,80%. Qwen2.5-Coder-7B và Gemma 4 E4B dẫn đầu, còn mô hình mới hơn chưa chắc tốt hơn. Trên tập "
      "kiểm tra, zero-shot đạt 46,28% (Qwen) và 54,24% (Gemma), và thứ hạng giữa hai mô hình đảo chiều so với tập kiểm "
      "định, vì tập kiểm định chỉ có 7 cơ sở dữ liệu. Câu hỏi tiếng Việt thấp hơn câu hỏi tiếng Anh gốc 6,45 điểm ở "
      "Qwen và 2,61 điểm ở Gemma (p ≤ 0,013), chủ yếu do khó nối câu hỏi tiếng Việt với tên cột và giá trị tiếng Anh. "
      "Khoảng 26% câu của tập kiểm tra là lỗi im lặng, tức câu SQL chạy ra dữ liệu sai mà không có dấu hiệu nào.",
      "**RQ2 (phản hồi thực thi sửa được gì).** PHTT tăng EX từ 46,28% lên 52,28% ở Qwen và từ 54,24% lên 61,54% ở "
      "Gemma (p < 10^{−27}), không làm sai câu nào, với 1,27–1,36 lần gọi mỗi câu. Báo lỗi hoặc báo kết quả rỗng đóng "
      "góp nhiều nhất (+2,42 và +3,65 điểm), kiểm tra kết quả đáng ngờ đứng thứ hai (+1,56 và +2,41 điểm), gợi ý giá "
      "trị thêm khoảng 1,2–1,4 điểm, còn gợi ý lược đồ và chẩn đoán nguyên nhân không thay đổi EX có ý nghĩa. Câu "
      "không sửa được có hai nguồn: lỗi im lặng không kích hoạt vòng sửa, và trong nhóm được kích hoạt mô hình chỉ sửa "
      "đúng 22,0% (Qwen) và 36,5% (Gemma). Mức tăng đến từ thông tin thực thi chứ không từ việc gọi thêm. Tự xem lại "
      "tốn gấp đôi lượt gọi mà làm giảm EX ở Qwen và chỉ tăng 1,56 điểm ở Gemma. Few-shot cũng không giúp Qwen và làm Gemma "
      "giảm 2,81 điểm.",
      "**RQ3 (SFT thay đổi gì).** Tinh chỉnh LoRA trên 8.162 mẫu tăng EX lên 53,46% ở Qwen (+7,18 điểm) và 57,56% ở "
      "Gemma (+3,32 điểm). SFT giảm mạnh lỗi thực thi (câu SQL lỗi ở lần đầu từ 181 xuống 87 ở Qwen) và gần như loại "
      "bỏ chuỗi tiếng Việt trong SQL, nhưng không chọn lọc. Mô hình đúng thêm 219 và 126 câu, đồng thời làm sai 109 và "
      "75 câu vốn đúng. SFT có sửa được một phần lỗi im lặng (112 câu ở Qwen, 68 câu ở Gemma) nhưng cũng tạo ra lỗi "
      "im lặng mới với số lượng tương đương, nên tỷ lệ lỗi im lặng gần như không đổi (26,47% → 26,34% và 25,75% → "
      "25,03%).",
      "**RQ4 (kết hợp hai hướng).** PHTT vẫn tăng thêm 4,56 điểm trên Qwen-SFT và 6,32 điểm trên Gemma-SFT mà không "
      "làm sai câu nào, đạt 58,02% và 63,89%, cao nhất ở cả hai mô hình. Trên mô hình SFT, PHTT còn tốn ít token hơn "
      "trên mô hình gốc vì ít câu cần sửa hơn. Chi phí thêm của SFT là một lần huấn luyện 4,9–8,0 giờ trên một GPU A100.")
    P("Gộp lại, hai hướng bổ sung cho nhau theo cách khác nhau. PHTT an toàn nhưng chỉ chạm tới câu có dấu hiệu lỗi. "
      "SFT chạm tới mọi câu, sửa được cả lỗi im lặng, nhưng cũng làm hỏng một phần câu vốn đúng. Sau cả hai, khoảng "
      "một phần tư tập kiểm tra vẫn là lỗi im lặng. Đây là giới hạn chính còn lại, vì chưa có cách phát hiện câu SQL "
      "chạy được nhưng sai nghĩa khi không có đáp án.")
    P("Ngoài ra, nhóm xây dựng ứng dụng web cục bộ ViSQL dùng lại đúng prompt, vòng lặp phản hồi và hàm thực thi chỉ "
      "đọc của hệ thống thực nghiệm, để minh họa quá trình tự sửa SQL với câu hỏi tiếng Việt. Khi kết nối với "
      "Gemma-SFT, ViSQL cho cùng EX với hệ thống thực nghiệm trên 30 câu của tập kiểm tra, trả lời trong khoảng 6 "
      "giây mỗi câu, và phân loại đúng 20/20 tin nhắn của các đoạn hội thoại thử (mục 5.4).")

    H(2, "2. ƯU ĐIỂM VÀ HẠN CHẾ")
    P("**Ưu điểm.**", keep_next=True)
    B("**Đánh giá tái lập và công bằng.** Mọi lựa chọn (mô hình, cấu hình phản hồi, checkpoint, hệ số α) được làm "
      "trên tập kiểm định. Tập kiểm tra chỉ chạy một lần cho mỗi cấu hình cuối, không lọc câu nào. Mọi lần gọi mô "
      "hình và chạy SQL đều được lưu, nên mọi bảng ở Chương 4 tính lại được từ nhật ký. Mỗi so sánh có khoảng tin "
      "cậy 95% và kiểm định McNemar.",
      "**PHTT an toàn và rẻ.** PHTT không cần huấn luyện, không gọi thêm mô hình để tạo phản hồi và không làm sai "
      "câu nào vốn đúng trên tập kiểm tra, với 1,27–1,36 lần gọi mỗi câu. PHTT dùng được cho cả mô hình gốc lẫn mô "
      "hình SFT.",
      "**Kết quả tốt với mô hình nhỏ.** SFT kết hợp PHTT đạt 58,02% (Qwen) và 63,89% (Gemma), cao nhất ở cả hai mô "
      "hình, với mô hình mở dưới 10 tỉ tham số chạy trên một GPU.",
      "**Giải thích được vì sao mỗi hướng có ích.** Phân tích theo loại lỗi cho thấy PHTT sửa lỗi lộ ra khi chạy, "
      "SFT sửa cả lỗi im lặng nhưng cũng làm sai câu đúng, nên hai hướng bổ sung cho nhau.",
      "**Có ứng dụng minh họa.** ViSQL dùng lại đúng prompt, vòng lặp phản hồi và hàm thực thi chỉ đọc của hệ "
      "thống thực nghiệm.")
    P("**Hạn chế.**", keep_next=True)
    B("**Phản hồi thực thi không thấy lỗi ngữ nghĩa.** Khoảng 25–26% câu của tập kiểm tra là lỗi im lặng, ở cả mô "
      "hình gốc lẫn mô hình SFT, nên không kích hoạt vòng sửa.",
      "**SFT có tác dụng phụ.** SFT làm sai 109 câu (Qwen) và 75 câu (Gemma) vốn đúng, phần lớn thành lỗi im lặng, và "
      "làm một số cơ sở dữ liệu giảm EX (financial giảm 4,72 điểm ở Gemma). Nguyên nhân chưa được phân tích ở mức "
      "từng truy vấn.",
      "**SFT chỉ thử một công thức.** Hai mô hình dùng chung một công thức (r = 16, 2 epoch, SFT trực tiếp) và chỉ "
      "chọn checkpoint và hệ số α, chưa thử dữ liệu sinh có lọc hay các siêu tham số khác. Mức tăng của Gemma-SFT trên "
      "tập kiểm tra (+3,32 điểm) thấp hơn nhiều so với trên tập kiểm định (+7,26 điểm).",
      "**Tập kiểm định chỉ có 7 cơ sở dữ liệu.** Các quyết định so trên cùng một mô hình (cấu hình phản hồi) chuyển "
      "sang tập kiểm tra tốt, nhưng xếp hạng giữa các mô hình thì không: Qwen2.5-Coder-7B dẫn trên tập kiểm định nhưng "
      "thua Gemma ở 9/11 cơ sở dữ liệu của tập kiểm tra ở zero-shot và ở cả 11/11 sau PHTT.",
      "**EX chấm sai một số câu trả lời chấp nhận được.** Ví dụ, nhãn 'Có'/'Không' thay cho 'YES'/'NO' bị tính là "
      "sai. Báo cáo chưa có phân tích lỗi thủ công để đo tỷ lệ những trường hợp như vậy.",
      "**Giới hạn của dữ liệu và hạ tầng.** BIRD không công bố tập test nên mọi kết quả cuối đo trên tập kiểm tra. "
      "Tập này có 7 câu đáp án không hoàn toàn tất định và toàn bộ được dịch bằng mô hình mở. vLLM cũng không hoàn toàn "
      "tất định giữa các phiên (lệch tới 0,3–0,4 điểm), và đề tài chỉ xét mô hình mở ≤ 10B đã tắt chế độ suy nghĩ.")

    H(2, "3. HƯỚNG PHÁT TRIỂN")
    B("Tìm cách giảm số câu SFT làm sai: phân tích từng câu bị làm sai, thử hạng LoRA và số epoch khác, và thử "
      "lấy mẫu có lọc theo kết quả thực thi (rejection sampling) để tạo thêm dữ liệu huấn luyện.",
      "Kết hợp phản hồi với sinh nhiều ứng viên rồi chọn theo kết quả thực thi, để chạm tới nhóm câu chạy ra dữ "
      "liệu nhưng sai mà không có dấu hiệu đáng ngờ nào.",
      "Nâng tỷ lệ sửa đúng trong nhóm được kích hoạt, hiện mới 22–37%. Thông điệp chi tiết hơn (chẩn đoán nguyên "
      "nhân) không giúp, nên hướng hợp lý hơn là dùng mô hình tự sửa tốt hơn (như Gemma) làm bộ sửa cho câu do mô "
      "hình khác sinh ra.",
      "Chọn mô hình trên tập kiểm định có nhiều cơ sở dữ liệu hơn, và phân tích thủ công một mẫu câu sai để đo phần EX "
      "chấm sai câu trả lời chấp nhận được.",
      "Thử học tăng cường với phần thưởng từ kết quả thực thi, theo hướng của SQL-R1 và Arctic-Text2SQL-R1, và so "
      "sánh chế độ suy nghĩ có giới hạn token với cách “viết nhanh rồi sửa bằng phản hồi”.",
      "Phát triển ViSQL: kết nối PostgreSQL và MySQL, hỗ trợ hội thoại nhiều lượt và dùng mô hình SFT kèm "
      "phản hồi thực thi.")
    return c
