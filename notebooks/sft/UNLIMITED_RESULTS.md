# EX theo tính đúng đắn, không giới hạn thời gian SQL

Đã chuyển cấu hình chấm SFT sang `sql_timeout_s: null`. Đang chạy lại các SQL từng timeout trên CPU, giữ nguyên prediction và mẫu số. Chưa có bảng EX mới hoàn tất.

File này được `finalize_unlimited.py` cập nhật tự động khi đủ kết quả và đã backup. Theo dõi bằng `notebooks\sft\watch_dev.cmd`. Không cần và không mở thêm GPU; giữ laptop hoạt động trong lúc SQLite chạy.

Kết quả 30 giây và lịch sử được giữ riêng; không lấy số cũ làm kết quả đã chấm không deadline. Chi tiết mỗi lượt ở `unlimited_scoring_audit.json`, kết quả cuối ở `dev_results.json` và `selection.json`.
