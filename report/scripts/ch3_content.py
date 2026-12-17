"""Chapter 3 (method). Facts follow src/vitext2sql and docs/phuong-phap.md."""

from pathlib import Path

from doc import Chapter

HINH = Path(__file__).resolve().parents[1] / "hinh"


def build(media):
    c = Chapter(3, [f"_Toc{i}" for i in (*range(21, 37), *range(100, 110), *range(150, 170))], media)
    H, P, B, T, F, Q = c.H, c.P, c.B, c.T, c.F, c.Q

    H(1, "CHƯƠNG 3: PHƯƠNG PHÁP NGHIÊN CỨU")
    H(2, "3.1. TỔNG QUAN PHƯƠNG PHÁP")
    P("Với mỗi câu hỏi tiếng Việt, hệ thống sử dụng mô hình ngôn ngữ lớn để sinh truy vấn SQL dựa trên câu "
          "hỏi, lược đồ cơ sở dữ liệu và thông tin bổ sung. Đề tài khảo sát hai cách cải thiện độ chính xác "
          "của truy vấn. Trong giai đoạn huấn luyện, nhóm tinh chỉnh có giám sát (SFT) bằng LoRA để mô hình "
          "học từ các cặp câu hỏi và truy vấn chuẩn. Trong giai đoạn suy luận, hệ thống sử dụng phản hồi thực "
          "thi (PHTT) để mô hình sửa truy vấn khi phát hiện dấu hiệu bất thường.")
    P("Hình {F:arch} minh họa cấu hình kết hợp SFT và PHTT. Hệ thống ghép chỉ dẫn, toàn bộ lược đồ cơ sở dữ "
          "liệu, các mô tả cột có sẵn, kiến thức ngoài và câu hỏi thành một prompt. Mô hình đã nạp bộ điều hợp "
          "LoRA sử dụng prompt này để sinh truy vấn SQL đầu tiên.")
    F("arch", HINH / "hinh-3-1-kien-truc-he-thong.png", "Kiến trúc hệ thống với hai hướng cải thiện")
    P("Hệ thống chạy thử truy vấn trên SQLite. Khi phát hiện dấu hiệu cần sửa và còn lượt sửa, hệ thống "
          "gửi phản hồi cho chính mô hình đã sinh truy vấn. Các tham số của mô hình và bộ điều hợp LoRA được "
          "giữ cố định trong suốt quá trình này. Khi vòng phản hồi kết thúc, hệ thống chọn truy vấn cuối cùng "
          "theo quy tắc ở mục 3.4.3. Truy vấn chuẩn của câu hỏi đang xử lý chỉ được dùng ở bước đánh giá.")
    T("steps", "Các giai đoạn của quy trình nghiên cứu",
          ["Giai đoạn", "Đầu vào", "Đầu ra"],
          [["Chuẩn bị dữ liệu", "ViBIRD và các cơ sở dữ liệu SQLite", "Tập huấn luyện, tập kiểm định và tập kiểm tra"],
           ["Tinh chỉnh mô hình", "Mô hình gốc và các mẫu huấn luyện SFT", "Bộ điều hợp LoRA"],
           ["Sinh truy vấn", "Câu hỏi, thông tin về cơ sở dữ liệu và kiến thức ngoài", "Truy vấn SQL ban đầu"],
           ["Phản hồi thực thi", "Truy vấn dự đoán và kết quả chạy thử", "Truy vấn được giữ lại hoặc sửa đổi"],
           ["Đánh giá", "Truy vấn cuối cùng, truy vấn chuẩn và nhật ký xử lý", "Các thước đo, nhóm lỗi và chi phí tính toán"]],
          [2200, 3300, 3571], "lll")
    H(2, "3.2. DỮ LIỆU VÀ TIỀN XỬ LÝ DỮ LIỆU")
    H(3, "3.2.1. Bộ dữ liệu ViBIRD")
    P("ViBIRD là phiên bản tiếng Việt của BIRD (Li et al., 2023). Câu hỏi và kiến thức ngoài được dịch "
          "sang tiếng Việt. Các cơ sở dữ liệu SQLite cùng tên bảng, tên cột, giá trị và mô tả cột được giữ như "
          "trong BIRD. Do đó, mô hình cần liên hệ các khái niệm trong câu hỏi tiếng Việt với cách biểu diễn "
          "tương ứng trong cơ sở dữ liệu.")
    P("ViBIRD công bố hai phần dữ liệu. Phần train gồm 9.428 câu hỏi trên 69 cơ sở dữ liệu. Phần dev gồm "
          "1.534 câu hỏi trên 11 cơ sở dữ liệu. Do tập kiểm tra của BIRD không được công bố, nhóm sử dụng toàn "
          "bộ phần dev làm tập kiểm tra và chia phần train thành tập huấn luyện và tập kiểm định. Bảng D.1 đối "
          "chiếu tên các tập trong báo cáo với tên trong mã nguồn.")
    H(3, "3.2.2. Làm sạch dữ liệu")
    P("Nhóm chạy lại các truy vấn chuẩn của phần train trên cơ sở dữ liệu tương ứng để xác định những mẫu "
          "có kết quả tham chiếu thiếu tin cậy. Trong số 607 mẫu bị loại, 350 truy vấn báo lỗi SQLite, 129 "
          "truy vấn quá hạn hoặc có thời gian thực thi không ổn định, 103 truy vấn dùng giá trị lọc không khớp "
          "với dữ liệu và 25 truy vấn đọc bảng rỗng. Riêng cơ sở dữ liệu retail_world có 330 truy vấn tham "
          "chiếu đến bảng hoặc cột không tồn tại.")
    P("Nhóm phát hiện vấn đề về giá trị lọc trong quá trình khảo sát phản hồi thực thi trên tập kiểm định "
          "(mục 4.2.2). Chẳng hạn, truy vấn chuẩn dùng giá trị 'Little Mermaid' trong khi dữ liệu lưu 'The "
          "Little Mermaid'. Bảng D.2 trình bày tiêu chí loại mẫu của từng nhóm. Sau bước làm sạch, phần train "
          "còn 8.821 câu hỏi.")
    P("Hình {F:filtering} cho thấy số mẫu còn lại sau mỗi bước, kể cả bước sàng lọc riêng cho SFT ở mục 3.2.4.")
    F("filtering", HINH / "hinh-3-3-sang-loc-du-lieu.png", "Các bước sàng lọc và phân chia dữ liệu từ phần train của ViBIRD")
    H(3, "3.2.3. Phân chia và đặc điểm các tập dữ liệu")
    P("Nhóm chia dữ liệu theo cơ sở dữ liệu để các câu hỏi trong tập kiểm định thuộc những lược đồ chưa "
          "xuất hiện trong tập huấn luyện. Quy mô dự kiến của tập kiểm định là khoảng 500 câu, đủ để so sánh "
          "nhiều cấu hình trong phạm vi tài nguyên hiện có và dành phần lớn dữ liệu cho SFT.")
    P("Nhóm chỉ xét các cơ sở dữ liệu có tối đa 120 câu khi lập tập kiểm định. Trong 200 cách chia ngẫu "
          "nhiên, nhóm chọn cách chia có phân bố loại truy vấn SQL trên tập kiểm định gần nhất với phân bố của "
          "phần train sau khi làm sạch. Gọi $P(c)$ và $Q(c)$ là tỷ lệ truy vấn thuộc loại $c$ trong hai tập "
          "tương ứng. Khoảng cách biến phân toàn phần giữa hai phân bố là")
    c.EQL(r"""
d_{\mathrm{TV}}(P,Q)=\frac{1}{2}\sum_c |P(c)-Q(c)|.
""")
    P("Với cách chia được chọn (seed 123), khoảng cách này bằng 2,19%. Chênh lệch tỷ lệ của từng loại truy "
          "vấn không vượt quá 1,2 điểm phần trăm.")
    T("data", "Quy mô và vai trò của các tập dữ liệu",
          ["Tập", "Số câu hỏi", "Số cơ sở dữ liệu", "Vai trò"],
          [["Huấn luyện", "8.270", "62", "Chuẩn bị dữ liệu SFT và chọn ví dụ few-shot"],
           ["Kiểm định", "551", "7", "Lựa chọn mô hình, cấu hình phản hồi, cách chọn ví dụ few-shot, checkpoint và hệ số LoRA"],
           ["Kiểm tra", "1.534", "11", "Đánh giá và phân tích lỗi trên toàn bộ phần dev"]],
          [1400, 1300, 1500, 4871], "lrrl")
    P("Ba tập có phân bố loại truy vấn tương đối gần nhau nhưng khác nhau về nguồn dịch (Hình {F:profile}). Mô "
          "hình mở dịch toàn bộ câu hỏi trong tập kiểm tra, trong khi 23% câu hỏi trong tập kiểm định do người "
          "dịch.")
    F("profile", HINH / "hinh-3-2-dac-diem-du-lieu.png", "Nguồn dịch, kiến thức ngoài và loại truy vấn SQL của ba tập dữ liệu")
    P("Trong tập huấn luyện, 545 câu hỏi thiếu kiến thức ngoài ngay từ bản tiếng Anh. Mô tả cột có sẵn cho "
          "3.052 trong số 3.272 cột của các cơ sở dữ liệu huấn luyện và 652 trong số 798 cột của tập kiểm tra. "
          "Trên tập kiểm tra, 300 câu hỏi (19,6%) liên quan đến ít nhất một cột có tên khó diễn giải mà kiến "
          "thức ngoài không giải thích, chẳng hạn cột A2 lưu tên quận.")
    P("Chỉ tập kiểm tra có nhãn độ khó, gồm 925 câu dễ, 464 câu trung bình và 145 câu khó. Các quy tắc "
          "kiểm tra bản dịch phát hiện 20 câu có dấu hiệu bất thường như lẫn chữ Hán hoặc thiếu giá trị lọc. "
          "Ngoài ra, 7 truy vấn chuẩn trả về kết quả khác khi thay đổi thứ tự quét bảng. Nhóm giữ cả các "
          "trường hợp này trong tập kiểm tra.")
    H(3, "3.2.4. Xây dựng dữ liệu huấn luyện SFT")
    P("Từ 8.270 câu hỏi của tập huấn luyện, nhóm loại thêm 108 mẫu trước khi tinh chỉnh. Trong đó, 66 mẫu "
          "có dấu hiệu không khớp giữa câu hỏi và truy vấn chuẩn, 18 mẫu có giá trị lọc thiếu căn cứ, 12 mẫu "
          "có kiến thức ngoài không hợp lệ, 10 mẫu trùng hoặc xung đột đầu vào và 2 mẫu không xác nhận được "
          "kết quả khi chạy lại (Bảng D.3). Tập dữ liệu SFT còn 8.162 mẫu. Nhóm sử dụng 551 mẫu kiểm định để "
          "theo dõi hàm mất mát trong quá trình huấn luyện.")
    P("Mỗi mẫu gồm ba tin nhắn. Tin nhắn hệ thống nêu nhiệm vụ, tin nhắn người dùng cung cấp thông tin về "
          "cơ sở dữ liệu và câu hỏi, còn tin nhắn của trợ lý chứa truy vấn SQL chuẩn. Nội dung đầu vào tuân "
          "theo mẫu prompt ở mục 3.3.1. Hai mô hình dùng cùng nội dung hội thoại, mỗi mô hình áp dụng mẫu định "
          "dạng riêng (*chat template*).")
    H(2, "3.3. PHƯƠNG PHÁP SINH TRUY VẤN SQL")
    H(3, "3.3.1. Xây dựng prompt")
    P("Ở cấu hình cơ sở (*zero-shot*), mô hình nhận yêu cầu sinh một truy vấn SQLite mà không có ví dụ "
          "mẫu. Nhóm dùng chung chỉ dẫn hệ thống bằng tiếng Anh cho các mô hình để quy định cách sử dụng tên "
          "bảng, tên cột, giá trị và định dạng đầu ra.")
    Q("You are an expert in SQLite. Given a database schema and a question, write one SQLite query that "
          "answers the question. Table names, column names and stored values are in their original language, "
          "so use them exactly as they appear in the schema. Return only the SQL query inside a ```sql code "
          "block.")
    P("Tin nhắn người dùng bắt đầu bằng lược đồ dưới dạng các câu lệnh CREATE TABLE lấy từ SQLite, bao gồm "
          "khóa chính, khóa ngoại và tên cột. Tiếp theo là mô tả cột, kiến thức ngoài và câu hỏi tiếng Việt. "
          "Khi thiếu kiến thức ngoài, prompt ghi “Không có thông tin.”")
    P("Ở giai đoạn sàng lọc ban đầu (Điều kiện A), prompt chưa có mô tả cột. Với đầu vào D, nhóm bổ sung "
          "toàn bộ mô tả có sẵn trong các tệp CSV của BIRD, gồm tên đầy đủ, ý nghĩa, định dạng và cách mã hóa "
          "giá trị. Việc đưa mô tả vào prompt không phụ thuộc vào các cột xuất hiện trong truy vấn chuẩn. Đầu "
          "vào D được dùng cho SFT và làm cơ sở xây dựng prompt trong các so sánh chính. Phụ lục A.1 và A.2 "
          "trình bày hai mẫu prompt.")
    H(3, "3.3.2. Sinh và trích xuất truy vấn SQL")
    P("Mô hình sinh câu trả lời bằng phương pháp giải mã tham lam (mục 2.1.3). Với zero-shot, hệ thống gọi "
          "mô hình một lần cho mỗi câu hỏi. Nếu câu trả lời có nhiều khối mã, hệ thống lấy khối cuối cùng. Nếu "
          "không có khối mã, hệ thống tìm đoạn bắt đầu bằng WITH hoặc SELECT. Trong cả hai trường hợp, hệ "
          "thống chỉ giữ câu lệnh đầu tiên. Nếu không trích xuất được SQL, hệ thống ghi nhận dự đoán rỗng. Câu "
          "hỏi đó vẫn được tính khi đánh giá.")
    H(3, "3.3.3. Thực thi truy vấn SQL")
    P("Hệ thống mở cơ sở dữ liệu SQLite ở chế độ chỉ đọc. Vòng phản hồi và bước đánh giá dùng chung hàm "
          "thực thi. Giới hạn thời gian phụ thuộc vào mục đích chạy truy vấn. Trong vòng phản hồi, mỗi lần "
          "chạy thử có giới hạn 30 giây.")
    P("Khi đánh giá trên tập kiểm định, giới hạn thực thi là 30 giây cho cả truy vấn dự đoán và truy vấn "
          "chuẩn. Khi chấm lại trên tập kiểm tra, hệ thống đọc toàn bộ kết quả, cho phép truy vấn dự đoán chạy "
          "tối đa 300 giây và để truy vấn chuẩn chạy đến khi hoàn tất. Cách xử lý này tránh việc một truy vấn "
          "chuẩn chạy lâu làm mất kết quả tham chiếu cho mọi mô hình. Mục 4.1 trình bày ảnh hưởng của việc "
          "thay đổi giới hạn thời gian đến kết quả đánh giá.")
    H(2, "3.4. PHẢN HỒI THỰC THI TRONG TEXT-TO-SQL")
    P("PHTT sử dụng kết quả chạy thử để quyết định khi nào cần yêu cầu mô hình xem xét lại truy vấn (Chen "
          "et al., 2024). Khác với cách tra cứu giá trị trước khi sinh SQL của CodeS và CHESS (mục 1.2.2), hệ "
          "thống chỉ tìm thông tin bổ sung sau khi truy vấn đã bộc lộ dấu hiệu cần kiểm tra. Các quy tắc phân "
          "tích truy vấn và tra cứu cơ sở dữ liệu tạo thông điệp phản hồi mà không cần gọi thêm mô hình ngôn "
          "ngữ.")
    H(3, "3.4.1. Phân loại kết quả thực thi")
    P("Hệ thống phân loại mỗi lần thử theo năm trạng thái trong Bảng {T:status}. Ba trạng thái empty, null và ok "
          "đều tương ứng với truy vấn thực thi thành công theo định nghĩa ở mục 2.5.3. Trong vòng sửa, hệ "
          "thống phân biệt ba trạng thái này để xác định thông tin cần gửi cho mô hình.")
    T("status", "Phân loại kết quả của một lần thử",
          ["Trạng thái", "Điều kiện"],
          [["error", "SQLite báo lỗi (sai cú pháp, sai tên bảng hoặc cột, ...) hoặc không tách được SQL"],
           ["timeout", "Truy vấn vượt giới hạn thời gian"],
           ["empty", "Chạy thành công nhưng trả về 0 dòng"],
           ["null", "Chạy thành công, có ít nhất một dòng và mọi ô đều là NULL"],
           ["ok", "Chạy thành công và có ít nhất một giá trị khác NULL"]],
          [1600, 7471], "ll")
    P("Cấu hình PHTT đầy đủ yêu cầu mô hình xem xét lại các trường hợp lỗi, quá hạn, kết quả rỗng hoặc "
          "toàn NULL. Với trạng thái ok, hệ thống kiểm tra thêm hai dấu hiệu. Dấu hiệu thứ nhất là kết quả chỉ "
          "gồm một giá trị bằng 0. Dấu hiệu thứ hai là điều kiện lọc sử dụng một chuỗi tiếng Việt không có "
          "trong cột tương ứng. Cả hai đều có thể xuất hiện khi mô hình dùng sai giá trị lọc.")
    P("Một truy vấn đúng vẫn có thể trả về 0 dòng hoặc giá trị 0. Vì vậy, khi nhận phản hồi về kết quả bất "
          "thường, mô hình có thể giữ nguyên truy vấn nếu xét thấy kết quả phù hợp với câu hỏi.")
    H(3, "3.4.2. Xây dựng thông tin phản hồi")
    P("Thông điệp phản hồi mô tả kết quả vừa quan sát được, cung cấp thông tin liên quan đến truy vấn và "
          "yêu cầu mô hình kiểm tra lại câu SQL. Tùy theo trạng thái ở Bảng {T:status}, hệ thống bổ sung những thông "
          "tin sau.")
    B("**Gợi ý lược đồ.** Khi SQLite báo sai tên bảng, sai tên cột hoặc tên cột không rõ thuộc bảng nào, "
          "hệ thống tìm các tên gần giống và xác định bảng chứa cột cần tra cứu.",
      "**Chẩn đoán nguyên nhân.** Hệ thống phân tích cây cú pháp SQL bằng thư viện sqlglot và dùng các "
          "truy vấn thăm dò chỉ đọc. Chẳng hạn, khi kết quả rỗng, hệ thống kiểm tra từng điều kiện lọc và phép "
          "nối để xác định bước làm mất các dòng dữ liệu.",
      "**Gợi ý giá trị.** Với kết quả rỗng hoặc toàn NULL, hệ thống đối chiếu các hằng chuỗi trong điều "
          "kiện lọc với dữ liệu thực tế. Nếu giá trị không khớp, phản hồi có thể kèm các giá trị gần giống "
          "hoặc ví dụ về cách mã hóa trong cột.")
    P("Với kết quả thuộc trạng thái ok nhưng có dấu hiệu đáng ngờ, hệ thống gửi bằng chứng từ bước kiểm "
          "tra dấu hiệu đó. Phụ lục A.5 trình bày quy tắc tra cứu và các mã chẩn đoán.")
    T("phtt", "Thành phần và điều kiện kích hoạt của cấu hình PHTT đầy đủ",
          ["Thành phần", "Cách áp dụng"],
          [["Phản hồi cơ bản", "Báo lỗi, quá hạn, kết quả rỗng hoặc toàn NULL"],
           ["Gợi ý lược đồ", "Tra cứu khi SQLite báo lỗi về tên bảng hoặc cột"],
           ["Gợi ý giá trị", "Đối chiếu giá trị lọc khi kết quả rỗng hoặc toàn NULL"],
           ["Kiểm tra kết quả đáng ngờ", "Kiểm tra giá trị 0 và chuỗi tiếng Việt không có trong cột"],
           ["Chẩn đoán nguyên nhân", "Bổ sung bằng chứng khi xác định được nguyên nhân"],
           ["Dòng dữ liệu trả về", "Không gửi kèm các dòng kết quả của truy vấn"],
           ["Giới hạn sửa", "Tối đa hai lượt sau lần sinh đầu tiên"]],
          [2900, 6171], "ll")
    H(3, "3.4.3. Quy trình sửa truy vấn SQL")
    P("Hệ thống chạy thử truy vấn trên SQLite ở chế độ chỉ đọc. Nếu không trích xuất được SQL từ câu trả "
          "lời của mô hình, hệ thống ghi nhận lỗi và bỏ qua bước chạy thử.")
    P("Khi phát hiện một trong các dấu hiệu ở mục 3.4.1 và còn lượt sửa, hệ thống gửi phản hồi cho mô "
          "hình. Chỉ truy vấn chưa từng xuất hiện trong các lần thử trước mới được chạy lại. Nếu không có dấu "
          "hiệu cần sửa, đã hết lượt sửa hoặc mô hình trả lại truy vấn đã thử, hệ thống dừng vòng lặp và chọn "
          "truy vấn cuối cùng theo Thuật toán 3.1.")
    F("loopfull", HINH / "hinh-3-2-vong-lap-phan-hoi.png", "PHTT: vòng lặp có kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân (ô xám: bước gọi mô hình)")
    c.ALG("Thuật toán 3.1. Sửa truy vấn dựa trên phản hồi thực thi",
          None,
              ['Đầu vào: mô hình M, hội thoại H gồm prompt và câu trả lời ban đầu,',
               '         truy vấn ban đầu s, cơ sở dữ liệu D, giới hạn sửa R',
               'Đầu ra: truy vấn SQL cuối cùng',
               '',
               ' 1  T ← danh sách rỗng',
               ' 2  for r = 0, ..., R:',
               ' 3      kq ← thực thi s trên D và phân loại kết quả',
               ' 4      thêm (s, kq) vào T',
               ' 5      nếu không có dấu hiệu cần sửa hoặc r = R: dừng',
               ' 6      p ← tạo phản hồi từ s, kq và thông tin tra cứu trên D',
               ' 7      thêm p vào H, gọi M với H và lưu câu trả lời vào H',
               ' 8      s ← trích xuất SQL từ câu trả lời mới',
               ' 9      nếu s đã xuất hiện trong T: dừng',
               '10  nếu s gặp lỗi hoặc quá hạn trong T:',
               '11      nếu T có truy vấn thực thi thành công:',
               '12          trả về truy vấn thực thi thành công gần nhất trong T',
               '13  trả về s'])
    P("Nếu mô hình lặp lại truy vấn vừa sinh hoặc quay lại một truy vấn trước đó, hệ thống dùng trạng thái "
          "đã lưu của truy vấn đó để chọn kết quả cuối cùng. Quy tắc ở các dòng 10 đến 12 giúp giữ lại một "
          "truy vấn đã chạy thành công nếu lần sửa sau gặp lỗi. Việc đánh giá truy vấn có trả lời đúng câu hỏi "
          "hay không diễn ra ở bước chấm điểm.")
    H(3, "3.4.4. Ví dụ minh họa")
    P("Trong câu hỏi bird-dev-00012 của cơ sở dữ liệu california_schools, người dùng yêu cầu liệt kê mã "
          "các trường có tổng số học sinh vượt quá 500. Ví dụ được trích từ nhật ký của Qwen ở Điều kiện A "
          "(Phụ lục A.4). Truy vấn ban đầu dùng dấu gạch dưới để thay cho khoảng trắng và dấu ngoặc trong tên "
          "cột.")
    c.CODE("""\
SELECT CDSCode FROM frpm
WHERE Enrollment_K_12 + Enrollment_Ages_5_17 > 500""", "sql")
    P("SQLite báo lỗi vì không tìm thấy cột `Enrollment_K_12`. Hệ thống đối chiếu với lược đồ và gợi ý tên "
          "cột `Enrollment (K-12)` trong bảng `frpm`. Sau khi nhận phản hồi, mô hình sửa tên cả hai cột và đặt "
          "chúng trong dấu nháy ngược.")
    c.CODE("""\
SELECT CDSCode FROM frpm
WHERE `Enrollment (K-12)` + `Enrollment (Ages 5-17)` > 500""", "sql")
    P("Truy vấn sau khi sửa thực thi thành công và trả về cùng tập dòng với truy vấn chuẩn. Thông tin dùng "
          "để sửa tên cột được lấy từ lược đồ. Truy vấn chuẩn chỉ dùng để xác nhận kết quả sau khi sửa.")
    H(2, "3.5. TINH CHỈNH CÓ GIÁM SÁT BẰNG LoRA")
    H(3, "3.5.1. Quy trình tinh chỉnh mô hình")
    P("Một truy vấn có thể cho kết quả sai mà không kích hoạt vòng phản hồi. Để khảo sát khả năng giảm "
          "những lỗi này ngay từ lần sinh đầu tiên, nhóm tinh chỉnh hai mô hình Qwen2.5-Coder-7B-Instruct và "
          "Gemma 4 E4B-it trên dữ liệu đã chuẩn bị ở mục 3.2.4. Cả hai đều là phiên bản đã được tinh chỉnh "
          "theo chỉ dẫn. Nhóm gọi hai mô hình sau khi huấn luyện thêm cho tác vụ Text-to-SQL tiếng Việt là "
          "Qwen-SFT và Gemma-SFT.")
    P("Mỗi mẫu cung cấp đầu vào D và truy vấn SQL chuẩn tương ứng. Nhóm không đưa lịch sử sửa truy vấn "
          "hoặc câu trả lời do mô hình tự sinh vào dữ liệu SFT. Cách xây dựng mẫu này cho phép đánh giá khả "
          "năng sinh truy vấn ban đầu của mô hình đã tinh chỉnh trước khi áp dụng phản hồi thực thi.")
    P("Nhóm gắn các ma trận LoRA vào những lớp tuyến tính được chọn và giữ cố định trọng số gốc (mục "
          "2.4.3). Khi huấn luyện, mô hình dự đoán từng token của đáp án dựa trên prompt và phần truy vấn "
          "chuẩn đứng trước. Hàm mất mát chỉ tính trên các token SQL và token kết thúc lượt. Gradient của hàm "
          "mất mát được dùng để cập nhật các ma trận LoRA.")
    H(3, "3.5.2. Cấu hình LoRA và phương pháp huấn luyện")
    P("Nhóm sử dụng PyTorch và PEFT để huấn luyện hai mô hình với các siêu tham số chung trong Bảng {T:train}. "
          "Đối với Gemma, phạm vi tinh chỉnh chỉ gồm bộ giải mã văn bản. Trong mỗi lần tích lũy gradient, nhóm "
          "chia tổng mất mát cho tổng số token có nhãn của tất cả các mẫu trong lần tích lũy đó (mục 2.4.2).")
    P("QLoRA (Dettmers et al., 2023) giảm bộ nhớ cần thiết bằng cách lượng tử hóa trọng số gốc xuống 4 "
          "bit. Trong thực nghiệm này, GPU A100 80 GB đủ bộ nhớ để tinh chỉnh bằng LoRA với trọng số gốc ở "
          "định dạng bf16. Nhóm giữ cùng định dạng trọng số khi huấn luyện và khi nạp bộ điều hợp vào vLLM để "
          "suy luận.")
    T("train", "Cấu hình huấn luyện LoRA cho hai mô hình",
          ["Thành phần", "Cấu hình"],
          [["Trọng số gốc", "bf16, không lượng tử hóa"],
           ["Adapter LoRA", "r = 16, α = 32, dropout 0,05, gắn vào 7 phép chiếu tuyến tính của khối attention và MLP"],
           ["Phạm vi ở Gemma", "Chỉ các lớp của bộ giải mã văn bản (258 module, 34,9 triệu tham số), không gắn vào phần xử lý ảnh "
            "và âm thanh"],
           ["Phạm vi ở Qwen", "Toàn bộ 28 lớp (40,4 triệu tham số)"],
           ["Token kết thúc", "Token kết thúc lượt của từng mẫu hội thoại (Qwen: <|im_end|>, Gemma: <turn|>)"],
           ["Bộ tối ưu", "AdamW, tốc độ học đỉnh 10^{−4}, khởi động 3%, giảm theo cosine, weight decay 0,01, cắt chuẩn "
            "gradient tại 1,0"],
           ["Lô và số bước", "Lô hiệu dụng 16 (1 × tích lũy 16), 2 epoch = 1.022 bước cập nhật"],
           ["Hàm mất mát", "NLL trên SQL và token kết thúc, chia cho tổng token có nhãn trong cửa sổ tích lũy"],
           ["Phần cứng", "1 × NVIDIA A100 80 GB, lưu checkpoint mỗi 50 bước và cuối mỗi epoch"]],
          [2300, 6771], "ll")
    P("Trước khi huấn luyện, nhóm kiểm tra nội dung prompt của từng mẫu với prompt dựng từ dữ liệu gốc và "
          "kiểm tra các vị trí có nhãn trên cả tập SFT lẫn tập kiểm định. Mẫu dài nhất có 13.435 token đối với "
          "Qwen và 14.590 token đối với Gemma. Độ dài ngữ cảnh 16.384 token cho phép giữ toàn bộ lược đồ và mô "
          "tả cột. Nhóm kiểm tra khả năng xử lý mẫu dài nhất trên GPU trước khi huấn luyện toàn bộ dữ liệu.")
    H(3, "3.5.3. Lựa chọn checkpoint và hệ số LoRA")
    P("Nhóm theo dõi hàm mất mát trên tập kiểm định và dùng EX để chọn checkpoint. Khi tính mất mát, mô "
          "hình nhận các token chuẩn đứng trước vị trí cần dự đoán. Khi sinh truy vấn, mô hình dựa vào các "
          "token do chính nó sinh ra. Vì vậy, checkpoint có mất mát thấp nhất chưa chắc tạo ra nhiều truy vấn "
          "đúng nhất.")
    P("Quá trình lựa chọn gồm hai bước. Trước hết, nhóm so sánh EX của hai checkpoint cuối epoch thứ nhất "
          "và thứ hai với hệ số α = 32. Sau khi chọn checkpoint có EX cao hơn, nhóm giữ nguyên checkpoint đó "
          "và so sánh α = 32 với α = 16 trên cùng máy chủ. Với cùng hạng LoRA, việc giảm α từ 32 xuống 16 làm "
          "giảm một nửa hệ số nhân của nhánh LoRA. Nhóm cố định checkpoint và hệ số được chọn trước khi đánh "
          "giá mô hình SFT trên tập kiểm tra (mục 4.2.4).")
    H(2, "3.6. KẾT HỢP TINH CHỈNH VÀ PHẢN HỒI THỰC THI")
    P("Nhóm nạp bộ điều hợp LoRA đã chọn vào mô hình gốc rồi dùng mô hình đã tinh chỉnh cho cả lần sinh "
          "đầu tiên và các lượt sửa. Trong quá trình suy luận, các tham số được giữ cố định. Điều kiện kích "
          "hoạt, nội dung phản hồi và quy tắc chọn truy vấn cuối cùng tuân theo mục 3.4.")
    T("four", "Bốn cấu hình chính trên mỗi mô hình",
          ["Cấu hình", "Tinh chỉnh trên dữ liệu tiếng Việt", "Phản hồi thực thi"],
          [["Zero-shot", "Không", "Không"],
           ["PHTT", "Không", "Có"],
           ["SFT", "Có", "Không"],
           ["SFT + PHTT", "Có", "Có"]],
          [3600, 2900, 2571], "lcc")
    P("Với mỗi mô hình, nhóm thực hiện một lượt đánh giá có phản hồi trên mô hình gốc và một lượt trên mô "
          "hình đã tinh chỉnh. Ở mỗi lượt, hệ thống lưu cả truy vấn đầu tiên lẫn truy vấn cuối cùng. Lần sinh "
          "đầu tiên của PHTT cung cấp kết quả zero-shot, còn lần sinh đầu tiên của SFT + PHTT cung cấp kết quả "
          "SFT. Nhờ đó, mỗi so sánh trước và sau phản hồi đều xuất phát từ cùng một truy vấn ban đầu.")
    H(2, "3.7. CÁC PHƯƠNG PHÁP ĐỐI CHỨNG")
    H(3, "3.7.1. Self-review")
    P("Khi áp dụng PHTT, mô hình có thêm cơ hội sửa truy vấn và nhận thông tin từ cơ sở dữ liệu. Để khảo "
          "sát khả năng tự sửa khi thiếu thông tin thực thi (Huang et al., 2024), nhóm yêu cầu mô hình tự xem "
          "lại truy vấn (*self-review*) với lời nhắc sau.")
    Q("Review your query against the question and the database schema: the tables and columns it uses, the "
          "joins, the filter values, and the columns it returns. If the query is correct, return the same "
          "query unchanged. If it is not, return a corrected query. Return only the SQL query inside a ```sql "
          "code block.")
    P("Hệ thống yêu cầu mô hình xem lại mọi câu hỏi, tối đa hai lượt sửa. Trạng thái thực thi được lưu để "
          "phân tích nhưng không ảnh hưởng đến lời nhắc hoặc việc chọn truy vấn cuối cùng. Trong khi đó, PHTT "
          "chỉ yêu cầu sửa khi phát hiện dấu hiệu bất thường và có thể chọn lại một truy vấn đã thực thi thành "
          "công. Vì vậy, chênh lệch giữa hai phương pháp phản ánh cả nội dung phản hồi, điều kiện gọi lại và "
          "quy tắc chọn truy vấn. Phụ lục C trình bày thêm các đối chứng có cùng điều kiện kích hoạt ở Điều "
          "kiện A.")
    H(3, "3.7.2. Few-shot prompting")
    P("Nhóm khảo sát việc cung cấp ví dụ trước khi sinh truy vấn theo hướng tiếp cận của Gao và cộng sự "
          "(2024). Các ví dụ thuộc tập huấn luyện và đến từ các cơ sở dữ liệu khác với câu hỏi đang đánh giá. "
          "Mỗi ví dụ gồm câu hỏi, kiến thức ngoài và truy vấn SQL chuẩn. Nhóm lược bỏ lược đồ của các ví dụ để "
          "giới hạn độ dài prompt.")
    P("Trên tập kiểm định, nhóm so sánh cách chọn ngẫu nhiên ba ví dụ với cách chọn ba hoặc năm câu hỏi "
          "gần nhất theo độ tương đồng TF-IDF. Cấu hình ba ví dụ ngẫu nhiên được dùng để đánh giá trên tập "
          "kiểm tra (mục 4.2.2). Khối ví dụ đặt sau lược đồ của câu hỏi đang xét để tận dụng bộ nhớ đệm tiền "
          "tố của vLLM. Khi kết hợp few-shot với PHTT, nhóm chỉ thêm ví dụ vào prompt ban đầu.")
    H(3, "3.7.3. Phân tích đóng góp của từng thành phần")
    P("Nhóm lần lượt bổ sung từng thành phần của PHTT vào cấu hình trước đó. Với cách phân tích này "
          "(*ablation study*), chênh lệch EX giữa hai cấu hình liên tiếp cho biết mức thay đổi khi thêm một "
          "thành phần vào các thành phần đã có. Kết quả phụ thuộc vào thứ tự bổ sung và có thể thay đổi khi "
          "các thành phần được kết hợp theo cách khác.")
    T("configs", "Các cấu hình phản hồi và đối chứng tự xem lại",
          ["Cấu hình", "Điều kiện gọi lại", "Thông tin cung cấp ở lượt sửa"],
          [["Zero-shot", "Không gọi lại", "Không có"],
           ["+ Báo lỗi/rỗng", "Lỗi, quá hạn, rỗng hoặc toàn NULL", "Thông báo về trạng thái thực thi"],
           ["+ Gợi ý giá trị", "Như trên", "Thêm giá trị trong cột khi kết quả rỗng hoặc toàn NULL"],
           ["+ Gợi ý lược đồ", "Như trên", "Thêm thông tin về tên bảng và cột khi có lỗi liên quan"],
           ["+ Kết quả đáng ngờ", "Bổ sung hai dấu hiệu ở mục 3.4.1", "Thêm bằng chứng về dấu hiệu đã phát hiện"],
           ["PHTT đầy đủ", "Như trên", "Thêm chẩn đoán nguyên nhân nếu có"],
           ["Tự xem lại", "Mọi câu hỏi", "Chỉ yêu cầu rà soát truy vấn"]],
          [2200, 3000, 3871], "lll")
    P("Các cấu hình có bước sửa trong Bảng {T:configs} đều cho phép tối đa hai lượt sửa. Trong giai đoạn khảo sát "
          "trên tập kiểm định, nhóm còn thay đổi số lượt sửa và điều kiện kích hoạt. Phụ lục A.6 mô tả cách sử "
          "dụng nhật ký để đánh giá các giới hạn khác nhau.")
    H(2, "3.8. PHƯƠNG PHÁP ĐÁNH GIÁ")
    H(3, "3.8.1. Thiết kế so sánh")
    P("Nhóm đánh giá 12 mô hình mở ở chế độ zero-shot trên tập kiểm định, sau đó chọn hai mô hình để khảo "
          "sát PHTT và SFT. Với từng mô hình, các cấu hình trong một phép so sánh được đánh giá trên cùng tập "
          "câu hỏi và trong cùng điều kiện suy luận. Bảng 4.1 trình bày các thiết lập tương ứng với Điều kiện "
          "A và đầu vào D.")
    T("rq", "Phép so sánh và tiêu chí đánh giá theo câu hỏi nghiên cứu",
          ["Câu hỏi", "Phép so sánh", "Tiêu chí phân tích"],
          [["RQ1", "Các mô hình gốc và các cặp câu hỏi tiếng Việt, tiếng Anh", "EX, tỷ lệ thực thi thành công và chênh lệch EX theo ngôn ngữ"],
           ["RQ2", "PHTT với zero-shot, các cấu hình thành phần và đối chứng", "EX, Soft F1, số câu sửa đúng và số câu bị sửa sai"],
           ["RQ3", "SFT với mô hình gốc ở lần sinh đầu tiên", "EX, Soft F1 và sự thay đổi của từng nhóm lỗi"],
           ["RQ4", "SFT + PHTT với từng phương pháp riêng lẻ", "EX, thời gian huấn luyện, số lượt gọi và số token"]],
          [900, 3900, 4271], "cll")
    P("Để so sánh theo ngôn ngữ, nhóm ghép mỗi câu hỏi tiếng Việt với câu hỏi gốc trong BIRD. Cả câu hỏi "
          "và kiến thức ngoài cùng thay đổi ngôn ngữ, còn cơ sở dữ liệu và truy vấn chuẩn được giữ nguyên. Với "
          "hai mô hình gốc, nhóm so sánh lần sinh đầu tiên và kết quả sau PHTT cơ bản. Cấu hình cơ bản gồm "
          "phản hồi lỗi, quá hạn, rỗng hoặc toàn NULL cùng gợi ý giá trị và lược đồ.")
    P("Trong giai đoạn khảo sát, nhóm đã đánh giá Điều kiện A trên tập kiểm tra trước khi sử dụng đầu vào "
          "D (Phụ lục C). Phân tích lỗi ở giai đoạn này gợi ý hai dấu hiệu cần kiểm tra thêm ở mục 3.4.1 (xem "
          "mục 4.4.4). Nhóm đánh giá các dấu hiệu và chọn cấu hình phản hồi trên tập kiểm định. Do một số ý "
          "tưởng thiết kế xuất phát từ việc phân tích tập kiểm tra, cần tính đến giới hạn này khi diễn giải "
          "khả năng khái quát của PHTT.")
    H(3, "3.8.2. Đánh giá và phân tích lỗi")
    P("Với từng câu hỏi, nhóm lưu truy vấn ban đầu, các lần sửa, trạng thái thực thi và truy vấn cuối "
          "cùng. Các thước đo ở mục 2.5 được tính trên toàn bộ tập câu hỏi, kể cả những câu không trích xuất "
          "được SQL. Nhóm sử dụng khoảng tin cậy Wilson 95% cho EX và kiểm định McNemar chính xác hai phía để "
          "so sánh các kết quả đúng, sai theo cặp ở mức ý nghĩa 0,05 (mục 2.6).")
    P("Khi phân tích lần sinh đầu tiên, nhóm đối chiếu kết quả chấm EX với quyết định kích hoạt của PHTT "
          "đầy đủ. Mỗi câu hỏi thuộc một trong ba nhóm.")
    B("**Đúng ngay lần đầu.** Kết quả truy vấn khớp với kết quả chuẩn, kể cả khi hệ thống yêu cầu kiểm tra "
          "lại.",
      "**Sai có dấu hiệu.** Truy vấn không đạt EX và thỏa mãn ít nhất một điều kiện kích hoạt phản hồi.",
      "**Lỗi im lặng.** Truy vấn không đạt EX nhưng không có dấu hiệu kích hoạt phản hồi.")
    P("Tỷ lệ lỗi im lặng bằng số câu thuộc nhóm thứ ba chia cho tổng số câu hỏi. Với điều kiện kích hoạt "
          "cố định, nếu mọi câu sai có dấu hiệu đều được sửa đúng và các câu đúng vẫn được giữ đúng, EX tối đa "
          "bằng 1 trừ tỷ lệ lỗi im lặng. Tỷ lệ sửa đúng trong nhóm sai có dấu hiệu được tính bằng số câu sửa "
          "đúng chia cho số câu sai đã kích hoạt phản hồi. Để đánh giá PHTT, nhóm so sánh dự đoán ban đầu và "
          "dự đoán cuối cùng của cùng một lượt chạy. Câu chuyển từ sai sang đúng được tính là sửa đúng, còn "
          "câu chuyển từ đúng sang sai được tính là sửa sai. Để đánh giá SFT, nhóm đối chiếu lần sinh đầu tiên "
          "của mô hình gốc với lần sinh đầu tiên của mô hình đã tinh chỉnh trên từng câu hỏi. Cách đối chiếu "
          "này phân biệt những lỗi đã được khắc phục với những lỗi mới phát sinh.")
    H(3, "3.8.3. Đánh giá chi phí tính toán")
    P("Nhóm ghi nhận thời gian huấn luyện và bộ nhớ GPU sử dụng ở mức cao nhất cho từng mô hình. Khi suy "
          "luận, hệ thống lưu số token đầu vào và đầu ra của từng lần gọi mô hình. Các lượt sửa vẫn được tính "
          "vào chi phí kể cả khi mô hình trả lại truy vấn đã thử. Nhóm tính số lượt gọi và tổng số token trung "
          "bình trên mỗi câu hỏi theo mục 2.5.4, sau đó so sánh các cấu hình của cùng một mô hình.")

    return c
