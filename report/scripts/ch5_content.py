"""Chapter 5 (ViSQL demo): the user chat mode and the developer mode.

Screenshots must come from the app running a real model. A figure is included only when its
file exists under report/hinh/, so the chapter builds before the screenshots are taken.
"""

from pathlib import Path

from doc import Chapter

HINH = Path(__file__).resolve().parents[1] / "hinh"
SHOTS = {  # key: (file, caption)
    "chat": ("hinh-5-1-che-do-nguoi-dung.png", "Chế độ người dùng: một cuộc trò chuyện nhiều lượt"),
    "composer": ("hinh-5-2-o-chat.png", "Ô chat: gõ “/” ở giữa câu để mở danh sách lệnh"),
    "schema": ("hinh-5-3-luoc-do.png", "Sơ đồ lược đồ của cơ sở dữ liệu Cửa hàng bán lẻ"),
    "dev": ("hinh-5-4-che-do-nha-phat-trien.png", "Chế độ nhà phát triển: lần thử đầu và câu SQL sau vòng sửa"),
    "trace": ("hinh-5-5-nhat-ky-thuc-thi.png", "Nhật ký thực thi: gợi ý giá trị và chẩn đoán đã gửi cho mô hình"),
}


def build(media):
    c = Chapter(5, [f"_Toc{i}" for i in (*range(63, 67), *range(120, 124))], media)
    H, P, B, T, F = c.H, c.P, c.B, c.T, c.F

    def shot(key):
        """Insert the screenshot if it has been taken; return its reference for the text."""
        name, caption = SHOTS[key]
        if not (HINH / name).is_file():
            return ""
        F(key, HINH / name, caption, width_cm=15.5)
        return f" (Hình {{F:{key}}})"

    H(1, "CHƯƠNG 5: ỨNG DỤNG MINH HỌA VISQL")
    P("Để đưa kết quả của đề tài vào một tình huống sử dụng thật, nhóm xây dựng ứng dụng web cục bộ ViSQL. Ứng "
      "dụng có hai chế độ trên cùng một máy chủ: chế độ người dùng là một khung chat hỏi dữ liệu bằng tiếng Việt, "
      "còn chế độ nhà phát triển cho xem từng bước của vòng phản hồi thực thi.")

    H(2, "5.1. KIẾN TRÚC VÀ CƠ CHẾ AN TOÀN")
    P("ViSQL gồm một máy chủ Python chạy trên địa chỉ nội bộ 127.0.0.1 và hai trang web viết bằng HTML, CSS và "
      "JavaScript thuần. Máy chủ không viết lại logic mà gọi trực tiếp các thành phần của hệ thống thực nghiệm: "
      "prompt đầu vào D, các phương pháp zero-shot và phản hồi thực thi, và hàm thực thi SQL (mục 3.3). Vì vậy câu "
      "trả lời trong ứng dụng được tạo đúng như trong các thí nghiệm ở Chương 4.")
    P("Ứng dụng dùng được hai loại mô hình: mô hình nhỏ chạy ngay trên máy Mac qua MLX, hoặc bất kỳ endpoint nào "
      "tương thích OpenAI, chẳng hạn vLLM phục vụ Qwen2.5-Coder-7B hay mô hình SFT. API key chỉ nằm trong bộ nhớ "
      "của máy chủ, không gửi lại trình duyệt. Câu SQL do mô hình sinh ra phải bắt đầu bằng SELECT hoặc WITH và "
      "được chạy ở chế độ chỉ đọc với các giới hạn ở Bảng {T:config}.")
    T("config", "Các tham số vận hành mặc định của ViSQL",
      ["Thành phần", "Giá trị"],
      [["Mô hình", "MLX trên máy (Qwen2.5-Coder-3B, Qwen3.5-0.8B) hoặc endpoint tương thích OpenAI"],
       ["Giải mã", "Tham lam (temperature = 0), tối đa 512 token"],
       ["Phản hồi thực thi", "Chế độ người dùng: PHTT bản cuối kèm mô tả cột. Chế độ nhà phát triển: chọn một "
                             "trong bảy cấu hình của thang phản hồi (mục 4.3.2)"],
       ["Thực thi SQL", "Chỉ SELECT/WITH, chỉ đọc, tối đa 5 giây và 100 dòng"],
       ["Cơ sở dữ liệu", "80 cơ sở dữ liệu SQLite của ViBIRD (69 của phần train, 11 của tập kiểm tra)"],
       ["Câu hỏi và kiến thức ngoài", "Mỗi phần tối đa 1.500 ký tự, xử lý lần lượt từng câu"]],
      [2600, 6471], "ll")

    H(2, "5.2. CHẾ ĐỘ NGƯỜI DÙNG")
    P("Chế độ người dùng được thiết kế như một chatbot thông thường" + shot("chat") + ". Mỗi đoạn chat gắn với một "
      "cơ sở dữ liệu, được chọn khi mở đoạn chat mới, nên đổi đoạn chat là đổi cơ sở dữ liệu. Lịch sử các đoạn chat nằm "
      "ở cột bên trái và được lưu ngay trong trình duyệt.")
    P("Giữa người dùng và đường ống sinh SQL có một lớp hội thoại. Với mỗi tin nhắn, một lượt gọi mô hình quyết định "
      "tin nhắn có cần truy vấn dữ liệu hay không, dựa trên lược đồ rút gọn và khoảng tám lượt hội thoại gần nhất:")
    B("**Cần truy vấn** (hỏi một con số, danh sách, so sánh…): tin nhắn được viết lại thành một câu hỏi đứng riêng "
      "đủ nghĩa. Chẳng hạn sau câu “Có bao nhiêu đoàn tàu chạy theo hướng đông?”, tin nhắn “Còn hướng tây thì sao?” "
      "được hiểu là “Có bao nhiêu đoàn tàu chạy theo hướng tây?”, và ứng dụng hiện dòng “Đã hiểu là…” để người dùng "
      "kiểm tra. Câu hỏi này đi qua đúng cấu hình tốt nhất của báo cáo, PHTT bản cuối kèm toàn bộ mô tả cột, rồi mô "
      "hình viết câu trả lời tiếng Việt từ các dòng kết quả. Bảng kết quả, số lần hệ thống đã tự sửa truy vấn và câu "
      "SQL vẫn được giữ bên dưới để đối chiếu.",
      "**Không cần truy vấn** (lời chào, hỏi lược đồ, hỏi về câu SQL vừa chạy…): mô hình trả lời như một chatbot, "
      "dựa trên lược đồ và các lượt trước, kể cả câu SQL và vài dòng kết quả của chúng. Mô hình được dặn không nêu "
      "số liệu không có trong các kết quả trước, và mỗi câu trả lời loại này có nút “Truy vấn dữ liệu cho câu này” "
      "phòng khi lớp hội thoại phân loại sai.")
    P("Khi phân vân, lớp hội thoại chọn truy vấn, vì trả lời một câu hỏi dữ liệu mà không truy vấn là cách dễ bịa số "
      "nhất. Người dùng cũng có thể ép bằng lệnh /sql hoặc /chat. Mọi lượt gọi của lớp hội thoại và lượt viết câu trả "
      "lời chỉ có trong ứng dụng, không thuộc các thí nghiệm ở Chương 4, còn phần sinh SQL thì giữ nguyên. Khi câu SQL "
      "chạy được nhưng vẫn có dấu hiệu đáng ngờ sau vòng sửa (mục 3.5.1), như phép đếm trả về 0 hay điều kiện lọc "
      "bằng chuỗi tiếng Việt, ứng dụng hiện một dòng cảnh báo.")
    P("Ô chat" + shot("composer") + " gom các thao tác phụ để giao diện gọn:")
    B("**Lệnh gạch chéo.** Gõ “/” ở bất kỳ đâu trong câu để hiện danh sách lệnh: /sql và /chat ép cách trả lời, "
      "/evidence thêm kiến thức ngoài cho câu hỏi đang gõ (cách nhập kiến thức ngoài như trong ViBIRD mà không cần "
      "thêm ô nhập riêng), /new mở đoạn chat mới.",
      "**Nút +** mở menu gồm kết nối mô hình qua API key (URL, tên mô hình, khóa), thêm kiến thức ngoài và xem "
      "lược đồ.",
      "**Chọn mô hình** ở bên phải ô chat, đổi giữa các mô hình chạy trên máy và endpoint đã kết nối.")
    P("Nút Lược đồ ở góc phải mở sơ đồ của cơ sở dữ liệu" + shot("schema") + ": mỗi bảng là một khối liệt kê cột, "
      "kiểu dữ liệu, khóa chính và khóa ngoại, và các khóa ngoại được vẽ thành đường nối giữa đúng hai cột. Người dùng "
      "kéo, phóng to và sắp lại các bảng, và khi di chuột vào một bảng thì các đường nối của bảng đó được tô đậm. Nhờ vậy "
      "người dùng biết dữ liệu có gì trước khi hỏi.")

    H(2, "5.3. CHẾ ĐỘ NHÀ PHÁT TRIỂN")
    P("Chế độ nhà phát triển dành cho việc trình bày và kiểm tra phương pháp. Người dùng chọn một trong bảy cấu "
      "hình của thang phản hồi (từ zero-shot tới PHTT bản cuối, và tự xem lại), bật hoặc tắt mô tả cột, rồi xem ba "
      "tab: Kết quả, So sánh SQL (lần thử đầu đặt cạnh câu sau vòng sửa) và Nhật ký thực thi (từng câu SQL đã thử, "
      "phản hồi của SQLite, gợi ý giá trị, gợi ý lược đồ, chẩn đoán nguyên nhân và toàn bộ thông điệp gửi mô hình).")
    P("Các hình minh họa lấy từ một lượt chạy với mô hình DeepSeek V4 Flash qua API, câu hỏi “Liệt kê mã các "
      "đoàn tàu chạy theo hướng đông.” trên cơ sở dữ liệu Đoàn tàu" + shot("dev") + ". Ở lần thử đầu, mô hình lọc "
      "direction = 'đông' và nhận về 0 dòng. Nhật ký thực thi" + shot("trace") + " cho thấy thông điệp gửi lại mô "
      "hình: gợi ý giá trị báo cột trains.direction không có 'đông' mà chỉ lưu 'east', 'west', và chẩn đoán cho biết "
      "riêng điều kiện đó đã không khớp dòng nào. Ở lần thử thứ hai, mô hình đổi thành direction = 'east' và trả về "
      "10 đoàn tàu. Đây đúng là loại lỗi có dấu hiệu mà PHTT sửa được (mục 4.4.1).")

    H(2, "5.4. ĐÁNH GIÁ ỨNG DỤNG")
    P("Để kiểm tra ứng dụng sau khi tích hợp, nhóm kết nối ViSQL với cấu hình tốt nhất của Chương 4: Gemma 4 E4B "
      "kèm adapter SFT (checkpoint 1022, α = 16), phục vụ bằng vLLM ở bf16 trên một GPU L4. Một script đánh giá gọi "
      "trực tiếp các hàm của chế độ người dùng, nên mỗi câu đi đúng luồng như khi người dùng gõ vào khung chat: bộ "
      "định tuyến, PHTT kèm mô tả cột, rồi bước viết câu trả lời. Đánh giá gồm hai phần.")
    P("**Phần 1: câu hỏi dữ liệu.** Nhóm chọn ngẫu nhiên 30 câu của tập kiểm tra, phân tầng theo độ khó (18 dễ, "
      "9 trung bình, 3 khó, gần với tỷ lệ của cả tập). Prompt mà ViSQL gửi cho mô hình trùng từng byte với prompt "
      "của lượt chạy SFT + PHTT trên tập kiểm tra ở cả 30 câu. Bảng {T:appeval} tóm tắt kết quả.")
    T("appeval", "Kết quả của ViSQL trên 30 câu của tập kiểm tra",
      ["Chỉ số", "Kết quả"],
      [["EX ở lần sinh đầu", "19/30 (63,3%)"],
       ["EX sau PHTT, câu hỏi giữ nguyên", "20/30 (66,7%), lượt thực nghiệm trên cùng 30 câu cũng 20/30"],
       ["EX của toàn luồng (câu hỏi đã qua bộ định tuyến)", "21/30 (70,0%)"],
       ["Câu kích hoạt vòng sửa", "5/30, sửa đúng 1 câu, không làm sai câu nào"],
       ["Số lần gọi mô hình để sinh SQL", "Trung bình 1,30, tối đa 3"],
       ["Thời gian từ lúc hỏi tới lúc có câu trả lời", "Trung vị 5,8 giây, tối đa 26,5 giây"],
       ["Thời gian theo trường hợp", "Không kích hoạt: trung vị 5,6 giây. Có kích hoạt: trung vị 11,5 giây"]],
      [4200, 4871], "ll",
      notes="Ghi chú: thời gian gồm bước định tuyến (trung vị 1,5 giây), PHTT và bước viết câu trả lời. 30 câu là "
            "mẫu nhỏ, nên bảng này dùng để kiểm tra ứng dụng hoạt động như hệ thống thực nghiệm, không thay cho số "
            "liệu ở Chương 4.")
    P("Ứng dụng tái hiện đúng hệ thống thực nghiệm: 27/30 câu SQL cuối trùng hoàn toàn với lượt thực nghiệm, và EX "
      "bằng nhau. Hai câu đổi kết quả theo hai chiều ngược nhau, do vLLM không hoàn toàn tất định giữa các phiên và "
      "giữa hai loại GPU (L4 so với L40S). Với người dùng, mỗi câu hỏi mất khoảng 6 giây, và gấp đôi khi phải qua "
      "vòng sửa.")
    P("Bộ định tuyến xếp đúng cả 30 câu vào nhóm truy vấn dữ liệu, nhưng viết lại 21 câu dù câu gốc đã đầy đủ. Phần "
      "lớn chỉ đổi cách diễn đạt. Ba câu đổi kết quả: hai câu từ sai thành đúng và một câu từ đúng thành sai. Ở câu "
      "sai, “khách hàng thanh toán bằng euro” bị viết lại thành “khách hàng có Segment là 'Euro'”, trong khi tiền tệ "
      "nằm ở cột Currency. Đây là lý do ứng dụng hiện dòng “Đã hiểu là…” để người dùng kiểm tra.")
    P("**Phần 2: hội thoại nhiều lượt.** Nhóm soạn 4 đoạn hội thoại trên 4 cơ sở dữ liệu của tập kiểm tra, tổng "
      "cộng 20 tin nhắn có nhãn đúng: 9 tin nhắn trò chuyện (chào hỏi, cảm ơn, hỏi lược đồ, nhờ giải thích câu SQL "
      "hoặc kết quả vừa có) và 11 câu hỏi dữ liệu, trong đó 4 câu hỏi tiếp như “Còn quận Fresno thì sao?” hay “Trong "
      "số đó có bao nhiêu người là nữ?”. Bộ định tuyến phân loại đúng 20/20 tin nhắn. Cả 4 câu hỏi tiếp được viết "
      "lại thành câu độc lập đúng ý, chẳng hạn “Trong số 234 siêu anh hùng có mắt màu xanh dương, có bao nhiêu "
      "người là nữ?”. Mỗi tin nhắn mất trung vị 3,5 giây.")
    P("Điểm yếu quan sát được nằm ở bước viết câu trả lời. Với câu “Quận nào có nhiều tài khoản nhất?”, câu SQL "
      "trả về mã quận nhưng câu trả lời không nêu mã đó. Ở một câu của phần 1, bước này không trả về nội dung nên "
      "ứng dụng chỉ hiện bảng kết quả. Vì vậy bảng kết quả và câu SQL luôn được giữ trong câu trả lời để người dùng "
      "đối chiếu.")

    H(2, "5.5. GIỚI HẠN CỦA ỨNG DỤNG")
    B("Mô hình chạy trên máy chỉ có 0,8–3 tỉ tham số, nhỏ hơn các mô hình đã đánh giá ở Chương 4. Muốn có chất "
      "lượng như mục 5.4 phải kết nối endpoint phục vụ mô hình SFT trên GPU.",
      "Ứng dụng chỉ làm việc với tệp SQLite có sẵn, chưa cho tải cơ sở dữ liệu khác hay kết nối PostgreSQL, MySQL.",
      "Bộ định tuyến hay viết lại cả câu hỏi đã đầy đủ và đôi khi làm đổi nghĩa (mục 5.4). Dòng “Đã hiểu là…”, nút "
      "truy vấn lại và hai lệnh /sql, /chat giúp người dùng phát hiện và sửa. Đánh giá ở mục 5.4 còn nhỏ (30 câu và "
      "20 tin nhắn do nhóm soạn).",
      "Câu SQL chạy được không có nghĩa là đúng. Ứng dụng không có SQL chuẩn khi dùng thật, nên lỗi im lặng (mục "
      "4.4) vẫn có thể lọt qua, nên người dùng cần đối chiếu câu SQL và kết quả.")
    return c
