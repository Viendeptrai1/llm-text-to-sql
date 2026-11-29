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

Ứng dụng đọc hai database ViBIRD train `trains` và `retail_world` trong
`data/bird/train_databases/` hoặc thư mục do `VITS_DATA_DIR` trỏ đến. Cần tải
database train bằng `uv run python scripts/download_data.py --only bird --bird-train`.

## Thử luồng bảo vệ

Chọn cơ sở dữ liệu, nhập câu hỏi tiếng Việt và bật **Tự sửa SQL**. Tab **So sánh SQL** dùng lần sinh SQL đầu làm đối chứng và đặt cạnh truy vấn cuối của nhánh có phản hồi. Tab **Nhật ký thực thi** có SQL theo từng lần thử, phản hồi SQLite và nội dung các thông điệp gửi mô hình.

Ví dụ, chọn **Đoàn tàu** và hỏi **Có bao nhiêu đoàn tàu chạy theo hướng đông?**.
Giá trị `direction` trong database được lưu bằng tiếng Anh (`east`, `west`).

Thẻ **Đã thực thi** cho biết truy vấn chạy được. Để kiểm tra câu trả lời đúng về ngữ nghĩa trước hội đồng, đối chiếu bảng kết quả với đáp án đã kiểm tra độc lập cho câu đó.

## Dùng một endpoint có sẵn

Đặt `VISQL_MODEL_URL` thành endpoint tương thích OpenAI có hậu tố `/v1` và `VISQL_MODEL` thành tên đã serve. Backend đọc khóa từ `VISQL_MODEL_API_KEY` nếu endpoint cần xác thực. Dùng `VISQL_MODEL_LABEL` để đặt tên hiển thị ở đầu trang.
