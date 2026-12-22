# KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 1. KẾT QUẢ ĐẠT ĐƯỢC

Đề tài đánh giá phản hồi thực thi (PHTT) và tinh chỉnh có giám sát bằng LoRA (SFT) cho Text-to-SQL tiếng Việt trên ViBIRD. Nhóm dùng tập kiểm định để chọn mô hình, cấu hình phản hồi, checkpoint và hệ số LoRA. Đợt khảo sát ban đầu trên tập kiểm tra cũng ghi nhận hai dấu hiệu bất thường, sau đó được dùng để thiết kế quy tắc kích hoạt vòng sửa (mục 5.6.2). Trong đợt đánh giá chính, các cấu hình được so sánh trên cùng câu hỏi của tập kiểm tra.

- **RQ1.** Trong 12 mô hình khảo sát trên tập kiểm định, EX zero-shot dao động từ 22,87% đến 58,80%. Qwen dẫn đầu ở tập này, còn Gemma đạt EX cao hơn trên tập kiểm tra. Với các cặp câu hỏi tương ứng ở lần sinh đầu của cấu hình PHTT cơ bản, EX tiếng Việt thấp hơn tiếng Anh 6,45 điểm phần trăm ở Qwen và 2,61 điểm ở Gemma (p ≤ 0,013). Lỗi im lặng chiếm khoảng 26% số câu trên tập kiểm tra.
- **RQ2.** PHTT nâng EX của Qwen từ 46,28% lên 52,28% và của Gemma từ 54,24% lên 61,54% (p < 10<sup>−27</sup>). Vòng sửa giữ đúng mọi câu vốn đúng trong các lượt này, với trung bình 1,27 đến 1,36 lần gọi mỗi câu. Thông báo lỗi hoặc kết quả rỗng và cảnh báo kết quả bất thường là các thành phần đóng góp nhiều nhất (mục 5.3.2). Trong số câu sai có kích hoạt vòng sửa, PHTT sửa đúng 22,0% ở Qwen và 36,5% ở Gemma. Các đối chứng tự xem lại và few-shot đều có EX thấp hơn PHTT trên hai mô hình (mục 5.5.1).
- **RQ3.** SFT trên 8.162 mẫu nâng EX lên 53,46% ở Qwen (+7,17 điểm phần trăm) và 57,56% ở Gemma (+3,32 điểm). Qwen trả lời đúng 219 câu vốn sai và làm sai 109 câu vốn đúng. Ở Gemma, hai số tương ứng là 126 và 75 (Hình 5.5). SFT khắc phục 112 lỗi im lặng cũ ở Qwen và 68 ở Gemma, đồng thời phát sinh lỗi im lặng mới. Tỷ lệ lỗi im lặng vì vậy chỉ chuyển từ 26,47% xuống 26,34% ở Qwen và từ 25,75% xuống 25,03% ở Gemma.
- **RQ4.** Sau SFT, PHTT tăng thêm 4,56 điểm phần trăm ở Qwen và 6,32 điểm ở Gemma. Trong các lượt này, vòng sửa giữ đúng mọi câu vốn đúng sau SFT. Hai cấu hình kết hợp đạt EX cao nhất trong nhóm cấu hình đã thử, tương ứng 58,02% và 63,89%. SFT làm giảm số câu cần kích hoạt vòng sửa, nên cấu hình kết hợp dùng ít token suy luận hơn PHTT trên mô hình gốc. Mỗi lượt tinh chỉnh tốn khoảng từ 4,9 đến 8,0 giờ trên một GPU A100.

ViSQL dùng lại prompt, vòng sửa SQL và hàm thực thi chỉ đọc để minh họa truy vấn tiếng Việt. Khi giữ nguyên đầu vào của 30 câu trong tập kiểm tra, ViSQL với Gemma-SFT đạt cùng EX với lượt thực nghiệm. Qua đầy đủ các bước xử lý của ứng dụng, thời gian phản hồi trung vị là 5,8 giây. Bộ định tuyến cũng phân loại đúng 20/20 tin nhắn trong các đoạn hội thoại thử (mục 6.4).

## 2. ƯU ĐIỂM VÀ HẠN CHẾ

**Ưu điểm.**

- Kết quả theo từng câu cho phép đối chiếu khi phương pháp sửa được một truy vấn sai hoặc làm mất một đáp án đúng. Nhật ký lưu các lượt gọi mô hình và thực thi SQL để tính lại số liệu. Chương 5 dùng khoảng tin cậy 95% cho EX và kiểm định McNemar cho các phép so sánh theo cặp.
- PHTT có thể áp dụng cho cả mô hình gốc lẫn mô hình đã tinh chỉnh. Hệ thống soạn phản hồi từ thông tin thực thi mà không cần huấn luyện hoặc gọi thêm mô hình riêng ở bước soạn phản hồi.
- Hai mô hình mở dưới 10 tỉ tham số chạy trên một GPU. Nhóm theo dõi cả EX, lượt gọi và token để mô tả chi phí đi kèm với mức cải thiện.
- Phân tích theo loại lỗi xác định được những câu SFT sửa đúng và những câu trở thành sai sau tinh chỉnh. So sánh này cũng cho thấy phạm vi của PHTT khi hệ thống chỉ có thể kích hoạt vòng sửa dựa trên dấu hiệu quan sát được.

**Hạn chế.**

- Các lỗi im lặng không kích hoạt vòng sửa, cả ở mô hình gốc và sau SFT. Sau khi kết hợp hai phương pháp, nhóm này vẫn chiếm khoảng một phần tư tập kiểm tra (mục 5.6.1).
- Phần lớn các câu đúng bị làm sai sau SFT trở thành lỗi im lặng. Tại cơ sở dữ liệu financial, EX của Gemma giảm 4,72 điểm phần trăm. Nhóm chưa phân tích nguyên nhân ở mức từng truy vấn.
- Nhóm thử cùng một thiết lập SFT trực tiếp cho hai mô hình (r = 16, 2 epoch), chỉ chọn checkpoint và hệ số α. Dữ liệu sinh có lọc và các siêu tham số khác chưa được khảo sát. Mức tăng EX của Gemma-SFT trên tập kiểm tra là 3,32 điểm phần trăm, so với 7,26 điểm trên tập kiểm định.
- Tập kiểm định gồm 7 cơ sở dữ liệu. Cấu hình phản hồi được chọn vẫn cải thiện EX trên tập kiểm tra. Thứ hạng mô hình quan sát trên tập kiểm định thay đổi khi sang tập kiểm tra. Gemma vượt Qwen ở 9/11 cơ sở dữ liệu trong chế độ zero-shot và cả 11/11 sau PHTT.
- EX có thể tính sai những câu trả lời chấp nhận được nếu kết quả biểu diễn khác truy vấn chuẩn. Chẳng hạn, kết quả 'Có'/'Không' có thể bị chấm sai khi truy vấn chuẩn trả về 'YES'/'NO'. Nhóm chưa kiểm tra thủ công để ước lượng tỷ lệ này.
- BIRD chưa công bố tập test, nên các kết quả cuối được đo trên tập kiểm tra của đề tài. Tập này được giữ nguyên, gồm 7 câu có đáp án không hoàn toàn tất định. Câu hỏi và kiến thức ngoài đều do mô hình mở dịch. Đề tài chỉ xét mô hình mở ≤ 10B đã tắt chế độ suy nghĩ. Giữa các phiên vLLM, EX quan sát được có thể lệch từ 0,3 đến 0,4 điểm phần trăm.

## 3. HƯỚNG PHÁT TRIỂN

- Phân tích từng câu vốn đúng nhưng trở thành sai sau SFT. Từ các trường hợp đó, thử thay đổi hạng LoRA, số epoch và bổ sung dữ liệu huấn luyện qua lấy mẫu có lọc theo kết quả thực thi (rejection sampling).
- Thử sinh nhiều truy vấn ứng viên rồi dùng kết quả thực thi để chọn hoặc yêu cầu sửa. Đánh giá riêng hiệu quả trên các câu có kết quả trông hợp lý nhưng sai với yêu cầu.
- Đánh giá một mô hình sửa riêng, chẳng hạn dùng Gemma để sửa SQL của mô hình khác. Trong các câu sai kích hoạt PHTT, tỷ lệ sửa đúng hiện nằm trong khoảng 22% đến 37%. Thêm chẩn đoán nguyên nhân chưa cho thấy mức cải thiện EX có ý nghĩa ở thiết lập đã thử.
- Chọn mô hình trên tập kiểm định có nhiều cơ sở dữ liệu hơn. Rà soát thủ công một mẫu câu sai để ước lượng tỷ lệ câu trả lời chấp nhận được mà EX chấm sai.
- Thử học tăng cường với phần thưởng từ kết quả thực thi theo hướng SQL-R1 và Arctic-Text2SQL-R1. So sánh suy luận có giới hạn token với quy trình sinh SQL rồi sửa bằng phản hồi.
- Mở rộng ViSQL để kết nối PostgreSQL và MySQL. Đánh giá hội thoại nhiều lượt ở quy mô lớn hơn với mô hình SFT kèm PHTT.
