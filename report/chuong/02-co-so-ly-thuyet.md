# Chương 2. Cơ sở lý thuyết

## 2.1. Mô hình ngôn ngữ lớn và mô hình chỉ dẫn

<!-- Transformer decoder (ngắn gọn), tiền huấn luyện, tinh chỉnh theo chỉ dẫn.
Chat template, vai trò system/user/assistant (liên quan: Gemma 2 không có vai trò system).
Chế độ suy nghĩ (thinking) và lý do tắt trong đề tài. -->

## 2.2. Sinh văn bản: giải mã tham lam và lấy mẫu

<!-- Greedy (temperature = 0) cho baseline tái lập được; lấy mẫu có nhiệt độ cho bước sinh nhiều mẫu khi fine-tune.
Lưu ý: vLLM gom batch nên greedy không hoàn toàn tất định (lệch tối đa 0,3 điểm EX, docs/ket-qua-dev-test.md). -->

## 2.3. Kỹ thuật prompt cho Text-to-SQL

<!-- Biểu diễn schema (CREATE TABLE), zero-shot, few-shot, kiến thức ngoài (evidence). -->

## 2.4. Fine-tune hiệu quả tham số

<!-- SFT; LoRA: công thức W + BA, hạng r, alpha; ưu điểm khi chỉ có 1 GPU 24 GB. -->

## 2.5. Độ đo Execution Accuracy (EX)

<!-- Nguồn: CLAUDE.md "Evaluation rules", src/vitext2sql/evaluate.py.
- Đúng khi câu SQL dự đoán chạy được và trả về cùng TẬP dòng với SQL chuẩn; bỏ qua thứ tự dòng và dòng trùng; thứ tự cột có ý nghĩa.
- Mẫu số là mọi câu trong tập; câu không có dự đoán tính là sai.
- Timeout 30 giây mỗi câu.
- So với Exact Match và bộ chấm test-suite của Spider. -->

## 2.6. Kiểm định thống kê

<!-- Khoảng tin cậy Wilson 95% cho một tỉ lệ.
McNemar chính xác cho hai phương pháp trên cùng tập câu: chỉ dựa vào số câu bất đồng (b, c).
Nguồn cài đặt: scripts/report_final.py. -->
