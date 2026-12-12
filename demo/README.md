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

Ứng dụng liệt kê mọi database ViBIRD có trên máy: 69 database của phần train và 11 database
của phần dev (tập kiểm tra), trong `data/bird/` hoặc thư mục do `VITS_DATA_DIR` trỏ đến.
`trains` và `retail_world` đứng đầu với câu hỏi viết tay; các database khác có tối đa 4 câu
hỏi mẫu lấy từ ViBIRD. Cần tải database train bằng
`uv run python scripts/download_data.py --only bird --bird-train`.

## Hai chế độ

**Người dùng** ([127.0.0.1:8765](http://127.0.0.1:8765)) là giao diện chat:

- Mỗi đoạn chat gắn với một cơ sở dữ liệu, chọn khi mở đoạn chat mới; đổi đoạn chat là đổi
  cơ sở dữ liệu. Lịch sử chat lưu trong trình duyệt (`localStorage`), không gửi đi đâu.
- Mỗi câu hỏi chạy cấu hình tốt nhất của báo cáo: phản hồi thực thi bản cuối, kèm mô tả cột.
  Sau đó mô hình được gọi thêm một lần để viết câu trả lời tiếng Việt từ kết quả truy vấn
  (chỉ thấy câu hỏi và các dòng kết quả, không đọc cơ sở dữ liệu). Bảng kết quả và câu SQL nằm
  trong hai mục **Xem bảng kết quả** và **Xem câu SQL**.
- Gõ `/` ở bất kỳ đâu trong câu để mở lệnh: `/evidence` thêm kiến thức ngoài cho câu hỏi đang
  gõ, `/new` mở đoạn chat mới. Nút **+** có thêm mục kết nối API key và xem lược đồ.
- Nút **Lược đồ** ở góc phải mở sơ đồ các bảng và khóa ngoại: kéo nền để di chuyển, cuộn để
  phóng to, kéo từng bảng để sắp lại, di chuột vào bảng để làm nổi các khóa ngoại của nó.
- Nút tên mô hình ở ô chat đổi giữa mô hình MLX và endpoint API.

**Nhà phát triển** ([127.0.0.1:8765/dev](http://127.0.0.1:8765/dev)) giữ giao diện thí
nghiệm: chọn từng chế độ phản hồi, bật hoặc tắt mô tả cột, so sánh SQL trước và sau khi sửa,
xem nhật ký thực thi và các thông điệp gửi mô hình.

## Đổi mô hình

Ở chế độ nhà phát triển, bấm tên mô hình ở góc phải trên để mở **Cài đặt mô hình** (chế độ người dùng có cùng các lựa chọn trong menu mô hình của ô chat):

- **Chạy trên máy (MLX)**: Qwen2.5-Coder-3B BF16 (mặc định) hoặc Qwen3.5-0.8B BF16
  (`mlx-community/Qwen3.5-0.8B-bf16`, tắt chế độ suy nghĩ). Mỗi lúc chỉ chạy một tiến
  trình MLX; đổi mô hình thì tiến trình cũ tắt sau khi mô hình mới sẵn sàng. Tải trước
  bằng `hf download mlx-community/Qwen3.5-0.8B-bf16`. Mở thẳng mô hình này khi khởi
  động: `uv run --frozen python -m demo --model qwen3.5-0.8b`.
- **Endpoint API**: URL tương thích OpenAI (có hậu tố `/v1`), tên mô hình, API key và tên
  hiển thị. Demo thử gọi `/models` trước khi nhận endpoint. API key chỉ nằm trong bộ nhớ
  của tiến trình demo, không gửi lại trình duyệt và mất khi tắt demo; để trống ô key thì
  giữ key đã lưu cho cùng URL.

## Thử luồng bảo vệ

Chọn cơ sở dữ liệu, nhập câu hỏi tiếng Việt và bật **Tự sửa SQL**. Tab **So sánh SQL** dùng lần sinh SQL đầu làm đối chứng và đặt cạnh truy vấn cuối của nhánh có phản hồi. Tab **Nhật ký thực thi** có SQL theo từng lần thử, phản hồi SQLite và nội dung các thông điệp gửi mô hình.

Ví dụ, chọn **Đoàn tàu** và hỏi **Có bao nhiêu đoàn tàu chạy theo hướng đông?**.
Giá trị `direction` trong database được lưu bằng tiếng Anh (`east`, `west`).

Thẻ **Đã thực thi** cho biết truy vấn chạy được. Để kiểm tra câu trả lời đúng về ngữ nghĩa trước hội đồng, đối chiếu bảng kết quả với đáp án đã kiểm tra độc lập cho câu đó.

## Dùng một endpoint có sẵn

Đặt `VISQL_MODEL_URL` thành endpoint tương thích OpenAI có hậu tố `/v1` và `VISQL_MODEL` thành tên đã serve. Backend đọc khóa từ `VISQL_MODEL_API_KEY` nếu endpoint cần xác thực. Dùng `VISQL_MODEL_LABEL` để đặt tên hiển thị ở đầu trang.
