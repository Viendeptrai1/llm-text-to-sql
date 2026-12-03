# So sánh alpha LoRA trên tune — 03/12/2026

Giảm alpha xuống 16 không cải thiện Qwen trong phép đối chứng này. Giữ alpha 32;
không thay đổi recipe, checkpoint hoặc kết quả chọn checkpoint trước đó.

| Alpha khi inference | Câu đúng / 551 | EX |
|---|---:|---:|
| 32 | 355 | 64,43% |
| 16 | 353 | 64,07% |

Alpha 16 sửa được 15 câu nhưng làm sai thêm 17 câu; chênh lệch tổng là −2 câu,
tương đương −0,36 điểm phần trăm. Đây là khác biệt nhỏ, chưa có bằng chứng cải thiện.
Không suy rộng kết quả giảm alpha của Gemma sang Qwen.

Cả hai dùng checkpoint 511 của run
`20261202T032616747452Z-99b5e38570524b87a2a97f07fdae3b8e`, rank 16,
model `Qwen/Qwen2.5-Coder-7B-Instruct`, revision
`c03e6d358207e414f1eca0bb1891e29f1db0e242`.
Trọng số adapter giống hệt nhau; bản alpha 16 chỉ sửa cấu hình trên thư mục tạm.

Chạy trên `huynghiem/main`, cùng một engine vLLM 0.34.0/L40S/BF16,
seed 42, greedy, repetition penalty 1, context 16.384, output tối đa 1.024 token,
batch 32. Prompt lấy từ hai message system/user của gói SFT đã chốt;
không đưa đáp án vào input. Đủ 551 ID mỗi cấu hình, không cắt prompt,
không lỗi gold, không câu đang chờ chấm, không đặt deadline thực thi SQL.

Kết quả alpha 32 trước đây là 354/551 với giao thức phục vụ khác.
Lượt này là đối chứng theo batch; chỉ so sánh 355 với 353 trong cùng lượt,
không thay thế số liệu lịch sử hoặc trộn hai giao thức.

Không train lại, không chạy dev. App `ap-av8mM4dqek8gTmdnLnGrDF`
đã dừng, 0 task. Thời gian app: 00:40:42–00:45:27 ngày 03/12/2026, UTC+7;
đây không phải phép đo thời gian GPU tính tiền.

Mã chạy: [compare_lora_alpha.py](compare_lora_alpha.py).
Chứng cứ local: `outputs/training/qwen_alpha_comparison/` gồm payload token,
SQL sinh ra, kết quả chấm từng câu, summary, source thực chạy và launch metadata.
Chứng cứ cloud: volume `vits-sft-backups`, thư mục
`/<run_id>/audits/tune-alpha16-v1/` trên `huynghiem/main`.
SQL trùng hoàn toàn với kết quả cũ đã thực thi thành công về mặt kết thúc
được tái dùng điểm sau khi xác minh hash 7 SQLite và nguồn gold không thay đổi;
SQL mới được thực thi bằng evaluator của dự án, không sửa SQL.

## Bổ sung dev alpha 16 — 03/12/2026

Theo yêu cầu chạy thêm dev, checkpoint 511 với alpha 16 đạt **795/1.534 câu
đúng, EX 51,83%**. Đã chấm đủ, không lỗi gold, không câu còn chờ,
không giới hạn thời gian thực thi SQL; cả 1.534 đầu ra đều kết thúc bằng stop.
Trọng số, model revision, BF16/L40S, seed và các giới hạn sinh giữ như trên;
prompt dev tạo bằng `zero_shot_messages` với toàn bộ mô tả cột, không có gold SQL.

Alpha 32 trên dev trước đây đạt 822/1.534 (53,59%) trong lượt phục vụ cũ;
đây là số tham chiếu lịch sử, không phải đối chứng alpha 32 mới cùng batch.
Kết quả mới không cho lý do thay khuyến nghị giữ alpha 32 của phép chọn trên tune.

Mã chạy thêm: `python -m modal run --detach --profile huynghiem --env main
notebooks/sft/qwen/compare_lora_alpha.py --split dev` (chạy thành một dòng).
Không chạy lại lệnh cho thí nghiệm đã hoàn tất: script từ chối ghi đè chứng cứ.
App `ap-uAT43sz4NPqmsJZffm9TcD` đã dừng, 0 task.
Chứng cứ local: `outputs/training/qwen_alpha_dev/`; cloud trên volume
`vits-sft-backups` tại `/<run_id>/audits/dev-alpha16-v1/` của `huynghiem/main`.
