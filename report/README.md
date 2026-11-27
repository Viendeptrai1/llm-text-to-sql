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
  - kết quả trên ViBIRD dev là kết quả báo cáo chính, mỗi cấu hình cuối chạy một lần; thử bổ sung sau khi đã xem dev phải ghi rõ.
- Không báo cáo EX trên train ngoài các tập con `tune` dùng để phát triển.
- Khi so với bài báo khác, nêu EX ở đây so tập dòng kết quả theo định nghĩa BIRD và chỉ rõ khác biệt về bộ chấm, tập dữ liệu.
- Thuật ngữ theo [thuat-ngu.md](thuat-ngu.md).

## Checklist công việc

Phần viết từng mục nằm trong [muc-luc.md](muc-luc.md). Dưới đây là các việc phải làm để có đủ nội dung.

### Thực nghiệm

- [x] Chia train thành `tune` / `fit` theo database, loại câu có SQL chuẩn lỗi
- [x] Chọn mô hình: 12 mô hình zero-shot trên `tune` của hai bộ trong lần chọn lịch sử, gồm ViBIRD
- [x] Phản hồi thực thi: vòng 1 và vòng 2 (gợi ý schema) trên `tune`
- [x] ViBIRD dev cho 4 cấu hình (2 mô hình × zero-shot / phản hồi), câu hỏi tiếng Việt và tiếng Anh
- [x] Đối chứng self-review trên `tune` và ViBIRD dev; L2 suy ra từ L1, không phải lần chạy độc lập
- [x] Gói SFT tiếng Việt: 8.162 train thuộc `fit`, 551 tune, toàn bộ mô tả cột có sẵn
- [x] SFT trực tiếp câu hỏi/evidence tiếng Việt → gold SQL với `Qwen/Qwen2.5-Coder-7B-Instruct`
  - [x] Trainer/preflight; nhật ký trong [kế hoạch](../notebooks/training/ke-hoach-fine-tuning.md) và [checklist](../notebooks/training/checklist.md)
  - [x] Smoke/recovery và full run thực tế trên Modal A100 80 GB, không phải L4 đề xuất ban đầu
  - [x] Qwen2.5-Coder-7B và checkpoint 511/1022 trên 551 tune
  - [x] Huấn luyện trên 8.162 train, chọn checkpoint 1022 trên tune
  - [x] Benchmark base/SFT trên 1.534 ViBIRD dev; [số liệu và nguồn](../docs/ket-qua.md)

Phản hồi thực thi ở trên là thí nghiệm inference đã có. Không tạo trajectory
sửa SQL, không sinh SQL rồi lọc bằng thực thi để train, không yêu cầu thí nghiệm
kết hợp SFT với phản hồi trong hướng hiện tại. Các kết quả lịch sử tiếng Anh giữ
vai trò đối chứng ngôn ngữ, không đổi nhãn thành kết quả SFT.

### Phân tích

- [ ] Phân tích lỗi thủ công khoảng 100 câu sai trên ViBIRD, chia giữa 2 mô hình
- [ ] Bảng so sánh với các công trình đã công bố
- [ ] Ghi thông số máy còn thiếu: CPU, RAM, driver, CUDA, PyTorch (lần mở Colab tới)
- [ ] Hình vẽ
  - [ ] Sơ đồ luồng hệ thống
  - [ ] Sơ đồ vòng lặp phản hồi thực thi
  - [ ] Sơ đồ chia dữ liệu tune/fit cho ViBIRD
  - [ ] Biểu đồ kết quả chính, kết quả theo độ khó, khoảng cách Việt–Anh

### Kỹ thuật

- [x] Commit phần web demo (`demo/`) và các thay đổi đi kèm trong `executor.py`, `feedback.py`, `methods/`
- [x] Merge nhánh `exec-feedback-v1` vào `main`; việc mới làm trên nhánh riêng tách từ `main`
- [ ] Sửa số tham số Gemma 4 trong `docs/chon-mo-hinh.md` thành "8,0B (4,5B hiệu dụng)"

### Hình thức

- [ ] Lấy mẫu trình bày của khoa (font, lề, cách đánh số, trích dẫn)
- [ ] Hạn nộp: ____ (điền vào)
- [ ] Gửi bản nháp cho giảng viên hướng dẫn
