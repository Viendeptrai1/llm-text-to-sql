# Báo cáo tiểu luận

**Đề tài:** Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi.

Thư mục này chứa bản nháp báo cáo, viết bằng Markdown, mỗi chương một file. Khi nội dung ổn mới chuyển sang mẫu trình bày của khoa (Word hoặc LaTeX).

| File | Nội dung |
|---|---|
| [muc-luc.md](muc-luc.md) | Mục lục chi tiết, đánh dấu mục nào đã viết, mục nào còn thiếu số liệu |
| [chuong/](chuong/) | Bản nháp từng chương; mỗi mục ghi nguồn số liệu |
| [thuat-ngu.md](thuat-ngu.md) | Cách dịch và viết tắt thống nhất cho cả bài |
| [tai-lieu-tham-khao.md](tai-lieu-tham-khao.md) | Tài liệu cần đọc và trích dẫn |
| [hinh/](hinh/) | Hình vẽ, biểu đồ |

## Quy ước khi viết

- Mọi con số lấy từ `docs/` hoặc `outputs/`, ghi rõ nguồn ngay dưới bảng trong bản nháp. Không gõ tay số không có file gốc.
- Phân biệt rõ hai loại kết quả:
  - kết quả trên `tune` (một phần của train) chỉ dùng cho chọn mô hình, thiết kế phương pháp, ablation;
  - kết quả trên ViSpider dev, ViSpider test, ViBIRD dev là kết quả báo cáo chính, mỗi cấu hình chạy đúng một lần.
- Không báo cáo EX trên train.
- Nhắc mỗi lần so với số của bài báo khác: EX ở đây so tập dòng kết quả (định nghĩa của BIRD), có thể lệch nhẹ so với bộ chấm test-suite của Spider.
- Thuật ngữ theo [thuat-ngu.md](thuat-ngu.md).

## Checklist công việc

Phần viết từng mục nằm trong [muc-luc.md](muc-luc.md). Dưới đây là các việc phải làm để có đủ nội dung.

### Thực nghiệm

- [x] Chia train thành `tune` / `fit` theo database, loại câu có SQL chuẩn lỗi
- [x] Chọn mô hình: 12 mô hình zero-shot trên `tune`
- [x] Phản hồi thực thi: vòng 1 và vòng 2 (gợi ý schema) trên `tune`
- [x] Dev/test cho 4 cấu hình (2 mô hình × zero-shot / phản hồi), câu hỏi tiếng Việt và tiếng Anh
- [x] Đối chứng "thang thông tin" (tự xem lại, tín hiệu sai): `tune` và dev/test, 19/11/2026
- [x] Baseline few-shot (ví dụ lấy từ `fit`), và few-shot + phản hồi thực thi: `tune` và dev/test, 19/11/2026
- [ ] Fine-tune
  - [ ] Chốt ngân sách: (A) mua thêm CU, làm đủ cả 2 mô hình; (B) giữ 9,12 CU còn lại, ưu tiên Qwen
  - [ ] Script: tạo dữ liệu SFT, huấn luyện LoRA, sinh nhiều mẫu + lọc bằng thực thi, nạp adapter vào vLLM (thử local trước)
  - [ ] SFT trên SQL chuẩn của `fit`
  - [ ] SFT trên dữ liệu tự sinh đã lọc bằng thực thi
  - [ ] Bảng 2×2: có/không fine-tune × có/không phản hồi thực thi
- [ ] (Tùy thời gian) Chọn SQL bằng thực thi: sinh 5–8 mẫu, chọn kết quả xuất hiện nhiều nhất
- [ ] (Tùy thời gian) Một mô hình lớn làm mốc tham chiếu

### Phân tích

- [x] Ablation nội dung thông điệp phản hồi trên dev/test (không gợi ý / giá trị / schema / cả hai), 20/11/2026
- [x] Phân tích lỗi 100 câu chạy ra dữ liệu nhưng sai: nhãn lượt đầu của Claude
- [x] Kiểm tra chất lượng bản dịch 397 câu: nhãn lượt đầu của Claude
- [ ] **Tác giả rà nhãn** cả hai việc trên tab Rà nhãn (`uv run --frozen python -m demo --review-only`), rồi chạy lại `scripts/report_error_analysis.py`, `scripts/report_translation.py` và cập nhật mục 4.6.3, 4.6.4 (bỏ nhãn [CHỜ RÀ], thêm độ đồng thuận)
- [ ] (Tùy) Coi "COUNT trả về 0" như kết quả rỗng khi kích hoạt phản hồi: thiết kế và đánh giá trên `tune`
- [ ] Bảng so sánh với các công trình đã công bố
- [x] Ghi thông số máy: CPU, RAM, driver, CUDA, PyTorch
- [ ] Hình vẽ
  - [ ] Sơ đồ luồng hệ thống
  - [ ] Sơ đồ vòng lặp phản hồi thực thi
  - [x] Chia dữ liệu tune/fit (bản HTML: [hinh/data-split.html](hinh/data-split.html), cần xuất ảnh)
  - [ ] Biểu đồ kết quả chính, kết quả theo độ khó, khoảng cách Việt–Anh

### Kỹ thuật

- [x] Commit phần web demo (`demo/`) và các thay đổi đi kèm trong `executor.py`, `feedback.py`, `methods/`
- [x] Merge nhánh `exec-feedback-v1` vào `main`; việc mới làm trên nhánh riêng tách từ `main`
- [ ] Sửa số tham số Gemma 4 trong `docs/chon-mo-hinh.md` thành "8,0B (4,5B hiệu dụng)"

### Hình thức

- [ ] Lấy mẫu trình bày của khoa (font, lề, cách đánh số, trích dẫn)
- [ ] Hạn nộp: ____ (điền vào)
- [ ] Gửi bản nháp cho giảng viên hướng dẫn
