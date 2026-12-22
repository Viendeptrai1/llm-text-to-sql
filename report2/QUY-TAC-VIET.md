# Quy tắc viết báo cáo (bản nháp, chờ chốt)

Đọc file này trước khi viết hoặc sửa bất kỳ mục nào trong `chuong/`.

## 1. Người đọc và điều muốn nói

Người đọc là giảng viên phản biện: biết học máy và SQL, chưa biết ViBIRD, chưa biết tên cấu hình của nhóm.

Cả báo cáo chứng minh một ý: **truy vấn sai có loại để lộ dấu hiệu và loại im lặng. PHTT sửa được loại thứ nhất mà không làm hỏng câu đúng. SFT nâng EX nhưng không làm giảm loại thứ hai. Kết hợp hai cách cho EX cao nhất, và lỗi im lặng là giới hạn còn lại.**

| Phần | Người đọc xong phải nhớ |
|:---|:---|
| Mở đầu | Vì sao SQL chạy được vẫn có thể sai, và bốn câu hỏi cần trả lời |
| Chương 1 | Các hướng đã có dừng ở đâu với câu hỏi tiếng Việt trên lược đồ tiếng Anh |
| Chương 2 | Hệ thống nhận ra lỗi bằng gì, sửa ra sao, dừng khi nào |
| Chương 3 | Dữ liệu đáng tin, phép so sánh công bằng, và câu trả lời cho bốn câu hỏi |
| Chương 4 | Phương pháp chạy được trong một ứng dụng thật, và chỗ nó còn sai |
| Chương 5 | Trả lời ngắn bốn câu hỏi, giới hạn, việc làm tiếp |

## 2. Trước khi viết một mục

Viết ra một câu: "Đọc xong mục này, người đọc tin rằng …". Không viết được thì gộp hoặc bỏ mục. Chi tiết nào không giúp người đọc tin câu đó thì chuyển xuống phụ lục hoặc bỏ.

## 3. Cách trình bày

- Mục phương pháp và dữ liệu (Chương 2, 3.1, 3.2) viết như phát biểu bài toán: Xét, Ký hiệu, Khi đó, Do đó. Đặt ký hiệu chỉ khi dùng lại.
- Mục kết quả (3.3) nêu kết luận trước, số liệu làm bằng chứng ngay sau, rồi giải thích nguyên nhân nếu có căn cứ.
- Mở đầu viết như đề toán có lời văn: tình huống cụ thể, dữ kiện, rồi câu hỏi. Không đặt ký hiệu.
- Chương 4 và Chương 5 viết văn xuôi thường, không đặt ký hiệu.
- Không viết câu bình luận, ẩn dụ hay câu chuyển ý (ví dụ: “Text-to-SQL bỏ bớt rào cản đó”, “Với câu hỏi tiếng Việt, việc này khó hơn”). Nêu thẳng sự việc hoặc số liệu.
- Không viết câu chỉ để giới thiệu bảng hay hình (ví dụ: “Bảng 1.2 nêu năm cách thường dùng.”). Nêu nội dung rồi dẫn số bảng trong chính câu đó.
- Mỗi đoạn một ý. Lập luận viết thành đoạn; gạch đầu dòng chỉ dùng cho các mục ngang hàng.
- Ví dụ phải cho thấy vấn đề, không chỉ cho thấy định dạng.

## 4. Số liệu

- Số đã có trong bảng hoặc hình thì chỉ nhắc lại số nào chứng minh cho kết luận, tối đa khoảng bốn số mỗi đoạn.
- Số phải lấy từ dữ liệu hoặc kết quả chạy, không chép từ tài liệu cũ khi chưa đếm lại.
- Chênh lệch EX tính từ số câu, ghi theo điểm phần trăm. Chênh lệch chưa có ý nghĩa thống kê thì nói rõ.

## 5. Thuật ngữ và ký hiệu

- Mỗi khái niệm có một tên và được định nghĩa một lần, ở nơi xuất hiện đầu tiên.
- Dùng: lượt sửa, truy vấn chuẩn, tập huấn luyện / kiểm định / kiểm tra, lỗi im lặng, lỗi có dấu hiệu.
- Mỗi ký hiệu có một nghĩa trong cả báo cáo. `r` là hạng LoRA, `n` là số lượt sửa đã dùng, `R` là số lượt sửa tối đa. Các chỗ đang trùng: `D`, `S`, `T`, `P`, `L4`.

## 6. Mỗi nội dung ở một nơi

- Công thức chi tiết và cấu hình kỹ thuật: phụ lục. Thân bài nêu ý nghĩa và dẫn tới.
- Hạn chế của thực nghiệm: mục 3.3.4. Chương 5 chỉ giữ hạn chế ảnh hưởng tới kết luận.
