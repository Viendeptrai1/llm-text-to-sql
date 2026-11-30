"""Chapter 5 (ViSQL demo), shortened, with screenshots taken from the running app."""

from pathlib import Path

from doc import Chapter

HINH = Path(__file__).resolve().parents[1] / "hinh"


def build(media):
    c = Chapter(5, [f"_Toc{i}" for i in range(63, 67)], media)
    H, P, B, T, F = c.H, c.P, c.B, c.T, c.F

    H(1, "CHƯƠNG 5: ỨNG DỤNG MINH HỌA VISQL")
    P("Để minh họa cách phản hồi thực thi hoạt động trong một tình huống tra cứu thực tế, nhóm xây dựng ứng dụng "
      "web cục bộ ViSQL. Người dùng nhập câu hỏi tiếng Việt trên một cơ sở dữ liệu SQLite, xem câu SQL của lần "
      "thử đầu đặt cạnh câu SQL sau vòng sửa, và xem lại từng thông điệp đã gửi cho mô hình.")

    H(2, "5.1. KIẾN TRÚC VÀ CƠ CHẾ AN TOÀN")
    P("ViSQL gồm một máy chủ Python chạy trên địa chỉ nội bộ 127.0.0.1 và một giao diện viết bằng HTML, CSS và "
      "JavaScript thuần. Máy chủ không viết lại logic mà gọi trực tiếp các thành phần của hệ thống thực nghiệm: "
      "prompt, hai phương pháp zero-shot và phản hồi thực thi, và hàm thực thi SQL. Vì vậy thông điệp phản hồi, "
      "gợi ý giá trị và gợi ý lược đồ trong ứng dụng giống hệt cấu hình PHTT cơ bản đã đánh giá ở Chương 4.")
    P("Mặc định, ứng dụng tự khởi chạy Qwen2.5-Coder-3B-Instruct (BF16) qua MLX trên máy Mac dùng chip Apple. Khi "
      "đặt biến môi trường trỏ tới một endpoint tương thích OpenAI, ứng dụng có thể dùng mô hình 7B hoặc mô hình "
      "đã tinh chỉnh đang được phục vụ ở nơi khác. Câu SQL do mô hình sinh ra phải qua hai lớp kiểm tra trước khi "
      "chạy: phải bắt đầu bằng SELECT hoặc WITH, và được chạy ở chế độ chỉ đọc với các giới hạn ở Bảng {T:config}.")
    T("config", "Các tham số vận hành mặc định của ViSQL",
      ["Thành phần", "Giá trị mặc định"],
      [["Mô hình cục bộ", "Qwen2.5-Coder-3B-Instruct, BF16, qua MLX"],
       ["Giải mã", "Tham lam (temperature = 0), tối đa 512 token"],
       ["Phản hồi thực thi", "PHTT cơ bản: kích hoạt khi lỗi, quá hạn, rỗng hoặc toàn NULL; tối đa 2 vòng"],
       ["Thực thi SQL", "Chỉ SELECT/WITH, chỉ đọc, tối đa 5 giây và 100 dòng"],
       ["Câu hỏi", "Tối đa 1.500 ký tự; xử lý lần lượt từng câu"]],
      [2600, 6471], "ll")

    H(2, "5.2. GIAO DIỆN VÀ LUỒNG SỬ DỤNG")
    F("main", HINH / "hinh-5-1-giao-dien-visql.png", "Giao diện chính của ViSQL", width_cm=15.5)
    P("Giao diện (Hình {F:main}) gồm cột chính và một thanh bên. Thanh bên cho chọn cơ sở dữ liệu, xem lược đồ "
      "(tên cột, kiểu dữ liệu, khóa chính, khóa ngoại) và chọn câu hỏi mẫu. Ứng dụng có sẵn hai cơ sở dữ liệu "
      "lấy từ tập nguồn ViBIRD-train: Đoàn tàu (trains) và Cửa hàng bán lẻ (retail_world). Cột chính có ô nhập câu hỏi, công "
      "tắc Tự sửa SQL và ba tab: Kết quả, So sánh SQL và Nhật ký thực thi.")
    P("Ví dụ trong hình là câu hỏi “Liệt kê mã các đoàn tàu chạy theo hướng đông.” trên cơ sở dữ liệu Đoàn tàu. Ở "
      "lần thử đầu, mô hình viết điều kiện lọc bằng tiếng Việt (direction = 'đông'); truy vấn chạy được nhưng trả về "
      "0 dòng. Tab So sánh SQL (Hình {F:compare}) đặt câu này cạnh câu sau vòng sửa, đã đổi thành 'east' và trả về "
      "10 dòng.")
    F("compare", HINH / "hinh-5-2-so-sanh-sql.png", "Tab So sánh SQL: lần thử đầu và câu sau vòng sửa",
      width_cm=13.5)
    P("Tab Nhật ký thực thi (Hình {F:trace}) cho thấy lý do của thay đổi: thông điệp gửi lại cho mô hình báo rằng "
      "cột trains.direction không có giá trị 'đông' và các giá trị đang lưu là 'east', 'west'. Đây chính là gợi ý "
      "giá trị mô tả ở mục 3.4.2. Nhật ký cũng ghi lý do dừng vòng lặp và cho xem toàn bộ đầu vào, đầu ra của mô "
      "hình ở mỗi lượt.")
    F("trace", HINH / "hinh-5-3-nhat-ky-thuc-thi.png", "Tab Nhật ký thực thi với thông điệp phản hồi đã gửi",
      width_cm=13.5)
    P("Nhãn Đã thực thi chỉ cho biết câu SQL chạy được và có dữ liệu, không bảo đảm câu trả lời đúng ý câu hỏi. Vì "
      "ứng dụng không có SQL chuẩn khi dùng thật, người dùng vẫn cần đối chiếu câu SQL và bảng kết quả.")

    H(2, "5.3. GIỚI HẠN CỦA ỨNG DỤNG")
    B("Mô hình mặc định chỉ có 3 tỉ tham số để chạy được trên máy cá nhân, nhỏ hơn các mô hình đã đánh giá ở "
      "Chương 4. Muốn có chất lượng tương đương, cần trỏ ứng dụng tới endpoint phục vụ mô hình 7B hoặc Qwen-SFT.",
      "Ứng dụng chỉ làm việc với tệp SQLite và hai cơ sở dữ liệu cấu hình sẵn; chưa cho tải cơ sở dữ liệu khác "
      "hay kết nối PostgreSQL, MySQL.",
      "Mỗi câu hỏi được xử lý độc lập, không có hội thoại nhiều lượt, và ô kiến thức ngoài để trống.",
      "Điểm mù của phản hồi thực thi vẫn còn. Với câu mẫu “Có bao nhiêu đoàn tàu chạy theo hướng đông?”, mô hình "
      "3B cũng viết direction = 'đông', nhưng COUNT(*) trả về một dòng có giá trị 0 nên được xem là chạy thành công "
      "và vòng sửa không được kích hoạt. Người dùng cần tự kiểm tra những trường hợp như vậy.")
    return c
