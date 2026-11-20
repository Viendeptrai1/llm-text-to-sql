# ViSQL Web Demo

Ứng dụng web local cho đề tài Text-to-SQL tiếng Việt. Giao diện dùng HTML, CSS và JavaScript. Backend Python dùng chung prompt, bộ phản hồi thực thi và trình chạy SQLite của repo.

## Chạy trên Mac

Từ thư mục gốc repo, chạy:

```bash
uv sync
uv run --frozen python -m demo
```

Mở [127.0.0.1:8765](http://127.0.0.1:8765). Lệnh tự mở MLX trên loopback và nạp Qwen2.5-Coder-3B-Instruct BF16 từ cache. Nhấn Ctrl+C để dừng ứng dụng và tiến trình MLX do ứng dụng mở.

Nếu máy chưa có model hoặc CLI MLX, cài `mlx-lm` cho Python chạy trên Apple Silicon, sau đó tải checkpoint:

```bash
hf download Qwen/Qwen2.5-Coder-3B-Instruct --revision 488639f1ff808d1d3d0ba301aef8c11461451ec5
```

Ứng dụng đọc SQLite trong `data/spider/database/` hoặc thư mục do `VITS_DATA_DIR` trỏ đến. Xem README của repo nếu cần tải dữ liệu.

## Thử luồng bảo vệ

Chọn cơ sở dữ liệu, nhập câu hỏi tiếng Việt và bật **Tự sửa SQL**. Tab **So sánh SQL** dùng lần sinh SQL đầu làm đối chứng và đặt cạnh truy vấn cuối của nhánh có phản hồi. Tab **Nhật ký thực thi** có SQL theo từng lần thử, phản hồi SQLite và nội dung các thông điệp gửi mô hình.

Ca đã thử với bản 3B BF16 dùng **Chuỗi cửa hàng** và câu mẫu **Tên của tất cả các cửa hàng nằm trong District Khanewal là gì?**. Lần chạy ban đầu trả 0 dòng. Vòng sửa dùng giá trị `Khanewal District` và trả hai cửa hàng, Miramichi và Neguac.

Thẻ **Đã thực thi** cho biết truy vấn chạy được. Để kiểm tra câu trả lời đúng về ngữ nghĩa trước hội đồng, đối chiếu bảng kết quả với đáp án đã kiểm tra độc lập cho câu đó.

## Dùng một endpoint có sẵn

Đặt `VISQL_MODEL_URL` thành endpoint tương thích OpenAI có hậu tố `/v1` và `VISQL_MODEL` thành tên đã serve. Backend đọc khóa từ `VISQL_MODEL_API_KEY` nếu endpoint cần xác thực. Dùng `VISQL_MODEL_LABEL` để đặt tên hiển thị ở đầu trang.

## Rà nhãn

Tab **Rà nhãn** (`/review`) dùng để tác giả rà lại nhãn do Claude gán lần đầu, cho hai việc:

- **Lỗi của mô hình** (`/review?task=errors`): 100 câu SQL chạy ra dữ liệu nhưng bị chấm sai ([docs/phan-tich-loi.md](../docs/phan-tich-loi.md)).
- **Chất lượng bản dịch** (`/review?task=translation`): 397 câu hỏi tiếng Việt đặt cạnh bản gốc tiếng Anh ([docs/chat-luong-ban-dich.md](../docs/chat-luong-ban-dich.md)). Trang không cho biết mô hình làm đúng hay sai câu nào.

Tab này không cần mô hình:

```bash
uv run --frozen python -m demo --review-only
```

Mở [127.0.0.1:8765/review](http://127.0.0.1:8765/review).

- **Tập gán mù:** mỗi việc có 30 câu cố định, chia đều theo các nhóm. Nhãn của Claude bị ẩn cho tới khi bạn lưu nhãn của mình. Nhãn lưu đầu tiên được giữ riêng để tính độ đồng thuận, kể cả khi sau đó bạn sửa nhãn cuối.
- **Các câu còn lại:** nhãn của Claude hiện sẵn và được điền sẵn vào form. Bấm **Đồng ý với Claude**, hoặc sửa rồi lưu.
- **Phím tắt:** `1`–`9` và `0` chọn nhãn; `←` / `→` chuyển câu.

Nhãn được ghi vào `review.jsonl` trong `outputs/error_analysis/` hoặc `outputs/translation_check/`. Chạy `scripts/report_error_analysis.py` hoặc `scripts/report_translation.py` để tổng hợp. Hai script dùng nhãn của bạn cho mọi câu đã rà, và báo độ đồng thuận (tỉ lệ trùng và Cohen's kappa) trên tập gán mù.
