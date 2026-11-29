"""Chapter 3 (method), shortened. Facts follow src/vitext2sql and docs/phuong-phap.md."""

from pathlib import Path

from doc import Chapter

HINH = Path(__file__).resolve().parents[1] / "hinh"


def build(media):
    c = Chapter(3, [f"_Toc{i}" for i in range(21, 37)], media)
    H, P, B, T, F, Q = c.H, c.P, c.B, c.T, c.F, c.Q

    H(1, "CHƯƠNG 3: PHƯƠNG PHÁP")
    P("Chương này mô tả hệ thống thực nghiệm và hai hướng cải thiện mô hình mở cỡ nhỏ cho Text-to-SQL tiếng "
      "Việt: phản hồi thực thi lúc suy luận (mục 3.4) và tinh chỉnh có giám sát bằng QLoRA (mục 3.6). Hai hướng "
      "được thiết kế độc lập, nên có thể đo riêng từng hướng và đo khi kết hợp. Các phương pháp đối chứng ở mục "
      "3.5 dùng chung hạ tầng với phản hồi thực thi.")

    # 3.1 ----------------------------------------------------------------
    H(2, "3.1. TỔNG QUAN HỆ THỐNG")
    P("Mỗi lần chạy đi qua cùng một quy trình (Hình {F:arch}). Với mỗi câu hỏi, hệ thống dựng prompt từ câu hỏi, "
      "kiến thức ngoài và lược đồ của cơ sở dữ liệu, gọi mô hình để sinh SQL, có thể chạy thử SQL và gửi phản hồi "
      "lại cho mô hình, rồi ghi câu SQL cuối cùng cùng toàn bộ nhật ký. Sau đó, bộ chấm chạy câu SQL dự đoán và "
      "SQL chuẩn trên cùng cơ sở dữ liệu để tính EX. Mô hình đã tinh chỉnh được dùng bằng cách nạp adapter QLoRA "
      "vào mô hình gốc; mọi bước còn lại giữ nguyên.")
    F("arch", HINH / "hinh-3-1-kien-truc-he-thong.png",
      "Kiến trúc hệ thống với hai hướng cải thiện")
    P("Hệ thống tuân theo ba nguyên tắc:")
    B("**Một hàm chạy SQL duy nhất.** Mọi câu SQL, dù để tạo phản hồi hay để chấm điểm, đều đi qua cùng một hàm "
      "(mục 3.2), nên điều mô hình thấy trong vòng sửa khớp với điều bộ chấm thấy.",
      "**Không đọc SQL chuẩn khi suy luận.** SQL chuẩn chỉ dùng ở bước chấm EX và khi đóng gói dữ liệu huấn luyện "
      "từ tập huấn luyện. Phản hồi chỉ dựa trên cơ sở dữ liệu và chính câu SQL mô hình vừa viết.",
      "**Lưu đủ nhật ký thô.** Mỗi lần gọi mô hình (prompt, câu trả lời, số token, thời gian) và mỗi lần chạy SQL "
      "(trạng thái, thông báo lỗi, số dòng, gợi ý đã gửi) đều được lưu, nên mọi phân tích ở Chương 4 tính lại "
      "được từ nhật ký mà không cần gọi lại mô hình. Câu nào thiếu dự đoán vẫn nằm trong mẫu số và bị tính sai.")

    # 3.2 ----------------------------------------------------------------
    H(2, "3.2. THỰC THI SQL AN TOÀN")
    P("SQL do mô hình sinh ra được coi là đầu vào không đáng tin: có thể sai cú pháp, gọi nhầm tên hoặc tạo phép "
      "nối chéo chạy rất lâu. Hàm thực thi mở cơ sở dữ liệu SQLite ở chế độ chỉ đọc, nên mọi lệnh ghi hay sửa lược "
      "đồ đều bị từ chối, và chỉ chạy câu lệnh đầu tiên. Giới hạn thời gian được thực hiện bằng một hàm kiểm tra "
      "tiến trình mà SQLite gọi định kỳ; truy vấn quá hạn bị ngắt mà không phải dừng chương trình. Mọi kết quả "
      "(thành công, lỗi hay quá hạn) được trả về dưới cùng một cấu trúc gồm các dòng, tên cột và thông báo lỗi "
      "nguyên văn của SQLite, thay vì ném ngoại lệ. Khi chạy để tạo phản hồi, số dòng đọc về được giới hạn để một "
      "truy vấn thiếu điều kiện lọc không làm tràn bộ nhớ.")

    # 3.3 ----------------------------------------------------------------
    H(2, "3.3. BASELINE ZERO-SHOT")
    P("Baseline zero-shot gọi mô hình đúng một lần với hai tin nhắn. Tin nhắn hệ thống giữ bằng tiếng Anh cho mọi "
      "mô hình và nói rõ đặc thù của ViBIRD: câu hỏi có thể bằng tiếng Việt, còn tên bảng, tên cột và giá trị phải "
      "giữ đúng như trong lược đồ:", keep_next=True)
    Q("You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers "
      "the question. The question may be in Vietnamese; table names, column names and stored values are in their "
      "original language, so use them exactly as they appear in the schema. Return only the SQL query inside a "
      "```sql code block.")
    P("Tin nhắn người dùng gồm bốn phần: lược đồ dưới dạng các câu lệnh CREATE TABLE lấy trực tiếp từ tệp SQLite "
      "(giữ khóa chính, khóa ngoại và tên cột có khoảng trắng); khối mô tả cột; kiến thức ngoài tiếng Việt nếu có; "
      "và câu hỏi. Khối mô tả cột lấy từ các tệp CSV đi kèm cơ sở dữ liệu của BIRD, gồm tên đầy đủ, ý nghĩa, định "
      "dạng và cách mã hóa giá trị của từng cột; mọi cột có mô tả đều được đưa vào, không chọn lọc theo SQL chuẩn. "
      "Báo cáo gọi prompt này là **đầu vào D**. Đầu vào D dùng chung cho mọi mô hình và mọi cấu hình trong các kết "
      "quả trên tập kiểm tra, và trùng từng byte với prompt dùng khi huấn luyện Qwen-SFT. Các bước sàng lọc mô hình "
      "và thiết kế phản hồi trên tập kiểm định (mục 4.2 và 4.3) được làm trước, với prompt chưa có khối mô tả cột. "
      "Mẫu prompt đầy đủ ở Phụ lục A.")
    P("Vì mô hình đôi khi kèm lời giải thích, câu SQL được tách theo quy tắc cố định: lấy khối mã cuối cùng nếu "
      "có; nếu không, lấy đoạn bắt đầu từ WITH hoặc SELECT; sau đó giữ câu lệnh đầu tiên. Nếu không tách được, "
      "dự đoán là chuỗi rỗng và bị chấm sai.")

    # 3.4 ----------------------------------------------------------------
    H(2, "3.4. PHẢN HỒI THỰC THI LÚC SUY LUẬN")
    P("Phương pháp thuộc nhóm tự sửa lỗi dựa trên phản hồi từ môi trường thực thi (Chen et al., 2024), với ba "
      "điểm thiết kế riêng cho cơ sở dữ liệu kiểu BIRD. Thứ nhất, vòng sửa được kích hoạt không chỉ khi SQLite báo "
      "lỗi mà cả khi truy vấn chạy được nhưng trả về 0 dòng, toàn NULL, hoặc trả về kết quả đáng ngờ. Thứ hai, thông "
      "điệp phản hồi kèm gợi ý giá trị và gợi ý lược đồ lấy trực tiếp từ cơ sở dữ liệu. Thứ ba, hệ thống chẩn đoán "
      "nguyên nhân thất bại bằng các truy vấn thăm dò, chẳng hạn điều kiện lọc hay phép nối nào làm mất hết dòng. "
      "Phần tạo phản hồi hoàn toàn tất định, không gọi thêm mô hình và không đọc SQL chuẩn. Báo cáo gọi cấu hình "
      "cuối cùng, gồm đủ các thành phần trên, là **PHTT**.")
    P("Cả hai thành phần đều có tiền lệ: tác tử Refiner của MAC-SQL (Wang et al., 2025) chạy thử SQL và sửa khi "
      "gặp lỗi, còn CodeS (Li et al., 2024) và CHESS (Talaei et al., 2024) truy xuất giá trị lưu trong cơ sở dữ liệu "
      "để đưa vào prompt trước khi sinh SQL. Khác biệt của đề tài là chỉ tra giá trị khi kết quả rỗng hoặc toàn "
      "NULL và chỉ cho đúng các hằng chuỗi mô hình đã viết, nên prompt ban đầu giữ nguyên và chi phí chỉ phát sinh ở "
      "những câu cần sửa.")

    H(3, "3.4.1. Phân loại kết quả thực thi")
    P("Mỗi lần chạy SQL được xếp vào một trong năm trạng thái (Bảng {T:status}).")
    T("status", "Năm trạng thái của một lần chạy SQL",
      ["Trạng thái", "Điều kiện"],
      [["error", "SQLite báo lỗi (sai cú pháp, sai tên bảng hoặc cột, ...) hoặc không tách được SQL"],
       ["timeout", "Truy vấn vượt giới hạn thời gian"],
       ["empty", "Chạy thành công nhưng trả về 0 dòng"],
       ["null", "Chạy thành công, mọi ô kết quả đều là NULL"],
       ["ok", "Chạy thành công và có ít nhất một giá trị khác NULL"]],
      [1600, 7471], "ll")
    P("Trạng thái ok không bảo đảm câu SQL đúng nghĩa, và empty cũng không chắc là sai vì một số câu hỏi có đáp án "
      "rỗng thật. Vì vậy thông điệp cho empty và null luôn cho phép mô hình giữ nguyên câu cũ nếu chắc chắn kết quả "
      "rỗng là đúng.")
    P("**Kiểm tra kết quả đáng ngờ.** Với trạng thái ok, hệ thống còn kiểm tra hai dấu hiệu cho thấy kết quả "
      "nhiều khả năng sai dù chạy ra dữ liệu: kết quả chỉ là một số 0 (thường do đếm hoặc cộng trên một điều kiện "
      "lọc không khớp dữ liệu), và câu SQL lọc theo một hằng chuỗi tiếng Việt mà cột không lưu. Nếu có, câu được "
      "xử lý như trạng thái thất bại: mô hình nhận thông điệp nêu dấu hiệu, kèm gợi ý giá trị và điều kiện gây ra "
      "kết quả 0, và vẫn được phép giữ câu cũ nếu chắc chắn. Hai dấu hiệu này được chọn trên tập kiểm định vì "
      "hiếm khi gắn cờ nhầm câu đúng (mục 4.3.2); dấu hiệu thứ ba đã cài là phép chia số nguyên làm tròn kết quả, "
      "nhưng không gắn cờ câu nào trên tập kiểm định nên không được dùng.")

    H(3, "3.4.2. Thông điệp phản hồi và các gợi ý")
    P("Phản hồi được tham số hóa theo bảy trục, mỗi trục ứng với một chiều thí nghiệm trên tập kiểm định ở mục 4.3 "
      "(Bảng {T:axes}).")
    T("axes", "Các trục thiết kế của phản hồi thực thi và cấu hình được chọn",
      ["Trục", "Các giá trị đã thử", "Cấu hình chốt"],
      [["Điều kiện kích hoạt", "error ⊂ empty ⊂ always", "empty (lỗi, quá hạn, rỗng, toàn NULL)"],
       ["Gợi ý giá trị", "bật / tắt", "bật"],
       ["Gợi ý lược đồ", "bật / tắt", "bật"],
       ["Kết quả đáng ngờ", "tắt / một số 0 / chuỗi tiếng Việt / chia số nguyên", "một số 0 và chuỗi tiếng Việt"],
       ["Chẩn đoán nguyên nhân", "bật / tắt", "bật"],
       ["Số dòng kết quả gửi kèm", "0–5", "0"],
       ["Số vòng sửa tối đa", "0–4", "2"]],
      [2700, 3000, 3371], "lll")
    P("Mức error chỉ sửa khi lỗi hoặc quá hạn; mức empty thêm hai trạng thái rỗng và toàn NULL; mức always phản hồi "
      "cả khi ok bằng cách gửi vài dòng kết quả đầu để mô hình tự kiểm tra.")
    P("**Gợi ý giá trị.** Khi truy vấn trả về rỗng hoặc toàn NULL, nguyên nhân thường gặp trên BIRD là hằng chuỗi "
      "trong điều kiện lọc không khớp cách dữ liệu được lưu, chẳng hạn 'narrator' thay vì 'Narrator', hay "
      "'Reading' trong khi cột chỉ lưu mã 'S'. Mô-đun gợi ý giá trị làm như sau:")
    B("Tìm tối đa 5 hằng chuỗi trong các phép so sánh với cột (=, !=, LIKE không có ký tự đại diện, phần tử đầu "
      "của IN) và xác định cột tương ứng, kể cả khi cột viết qua bí danh bảng.",
      "Nếu chuỗi đã có trong cột thì bỏ qua. Nếu không, tìm giá trị gần nhất theo thứ tự: trùng khi bỏ qua hoa/"
      "thường và khoảng trắng; giá trị chứa chuỗi đó; giá trị gần giống về ký tự; và nếu vẫn không có, đưa tối đa "
      "5 giá trị mẫu của cột để mô hình thấy cách mã hóa.",
      "Mỗi truy vấn dò bị giới hạn 5 giây để không làm chậm vòng sửa.")
    P("**Gợi ý schema.** Khi SQLite báo lỗi tên (no such column, no such table, ambiguous column name), thông báo "
      "gốc chỉ nêu tên bị thiếu. Mô-đun gợi ý lược đồ bổ sung thông tin đọc từ lược đồ (Bảng {T:schema}).")
    T("schema", "Thông tin gợi ý lược đồ bổ sung theo từng loại lỗi",
      ["Lỗi SQLite", "Thông tin bổ sung"],
      [["no such column: T.x (bảng của T không có x)", "Các bảng thực sự có x; các cột của bảng T"],
       ["no such column: x (bảng khác có x)", "Các bảng chứa x, nhắc nối bảng và ghi rõ tiền tố"],
       ["no such column: x (không bảng nào có x)", "Tối đa 3 tên cột gần giống nhất kèm tên bảng"],
       ["no such table: t", "Các tên bảng gần giống nhất"],
       ["ambiguous column name: x", "Các bảng trong truy vấn cùng có x, nhắc ghi rõ tiền tố"]],
      [4300, 4771], "ll")
    P("**Chẩn đoán nguyên nhân.** Thông báo của SQLite và câu “trả về 0 dòng” cho biết điều gì đã xảy ra nhưng "
      "không cho biết vì sao. Mô-đun chẩn đoán dựa vào cây cú pháp của câu SQL (thư viện sqlglot) và các truy vấn "
      "thăm dò chỉ đọc, mỗi truy vấn tối đa 5 giây, để chỉ ra nguyên nhân cụ thể. Mỗi nguyên nhân có một mã, ghi "
      "vào nhật ký của từng lần thử (Bảng {T:diag}). Mô-đun chỉ đưa bằng chứng, không viết sẵn câu SQL đúng.")
    T("diag", "Các nguyên nhân được chẩn đoán theo trạng thái",
      ["Trạng thái", "Mã", "Bằng chứng gửi cho mô hình"],
      [["error", "unknown_function", "Hàm không có trong SQLite (YEAR, CONCAT, DATEDIFF, ...) và dạng tương đương"],
       ["", "unquoted_name", "Tên cột có khoảng trắng hoặc ký hiệu chưa đặt trong dấu `"],
       ["", "dialect_syntax", "Cú pháp của hệ quản trị khác (TOP, ILIKE, ::, INTERVAL, EXTRACT)"],
       ["", "aggregate_misuse", "Hàm gộp đặt trong WHERE; gợi ý HAVING hoặc truy vấn con"],
       ["timeout", "cross_join", "Bảng được nối mà không có điều kiện nối"],
       ["", "correlated_subquery", "Truy vấn con chạy lại cho từng dòng (đọc từ EXPLAIN QUERY PLAN)"],
       ["empty", "filter_empty", "Điều kiện lọc tự nó không khớp dòng nào, kèm khoảng giá trị hoặc định dạng của cột"],
       ["", "filters_conflict", "Từng điều kiện đều khớp, nhưng không dòng nào thỏa tất cả"],
       ["", "join_empty", "Phép nối làm mất hết dòng, kèm khóa ngoại đúng giữa hai bảng"],
       ["", "having_empty, empty_table", "HAVING loại hết nhóm; bảng không có dữ liệu"],
       ["null", "aggregate_empty", "Hàm gộp chạy trên 0 dòng, kèm điều kiện gây rỗng"],
       ["", "divide_by_zero", "Mẫu số bằng 0 (SQLite trả NULL thay vì báo lỗi)"],
       ["", "null_column", "Cột được chọn để trống ở các dòng khớp"]],
      [1300, 2400, 5371], "lll")
    P("Lỗi sai tên bảng hoặc cột đã có gợi ý lược đồ nên chỉ được gán mã, không thêm bằng chứng. Thông điệp phản "
      "hồi ghép theo thứ tự: mô tả kết quả vừa chạy (lỗi SQLite nguyên văn, quá hạn, 0 dòng, toàn NULL hoặc dấu "
      "hiệu đáng ngờ), khối gợi ý lược đồ nếu có, khối bằng chứng chẩn đoán nếu có, khối gợi ý giá trị nếu có, và "
      "yêu cầu sửa câu SQL. Phụ lục A.4 trình bày hai vết sửa đầy đủ trên tập kiểm tra.")

    H(3, "3.4.3. Vòng lặp sửa và quy tắc chọn câu nộp")
    P("Thuật toán 3.1 mô tả vòng lặp cho một câu hỏi. Hình {F:loop} vẽ vòng lặp cơ bản, chỉ kích hoạt theo trạng "
      "thái thực thi; Hình {F:loopfull} vẽ PHTT với kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân (dòng 4 và "
      "dòng 7 của thuật toán).")
    c.ALG("Thuật toán 3.1. Vòng lặp phản hồi thực thi cho một câu hỏi",
          "Đầu vào: câu hỏi q, cơ sở dữ liệu D, mô hình M, cấu hình (kích hoạt, gợi ý, kiểm tra đáng ngờ, chẩn đoán, R vòng)",
          [" 1  H ← prompt ban đầu của q;  s ← tách SQL từ M(H);  T ← []",
           " 2  for r = 0, 1, …, R:",
           " 3      kq ← chạy(D, s);  tt ← phân loại(kq);  thêm (s, tt) vào T",
           " 4      ng ← dấu hiệu đáng ngờ(D, s, kq) nếu tt = ok",
           " 5      if tt không kích hoạt và không có ng:  dừng (accepted)",
           " 6      if r = R:  dừng (max_rounds)",
           " 7      cd ← chẩn đoán(D, s, kq) nếu tt thất bại",
           " 8      p ← thông điệp(kq, ng, cd, gợi ý lược đồ nếu lỗi,",
           "                          gợi ý giá trị nếu rỗng/NULL)",
           " 9      H ← H + [trả lời của M, p];  s' ← tách SQL từ M(H)",
           "10      if s' = s:  dừng (unchanged)",
           "11      if s' ∈ T:  dừng (repeated)",
           "12      s ← s'",
           "13  nộp lần thử cuối trong T; nếu lần đó lỗi hoặc quá hạn",
           "    mà T có lần chạy được, nộp lần chạy được gần nhất"])
    F("loop", HINH / "hinh-3-2-vong-lap-phan-hoi.png", "Vòng lặp phản hồi thực thi cơ bản")
    F("loopfull", HINH / "hinh-3-3-chan-doan-phan-hoi.png",
      "PHTT: vòng lặp có kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân (ô xám: bước gọi mô hình)")
    P("Bốn điều kiện dừng tránh lặp vô ích khi mô hình giữ nguyên ý kiến hoặc quay lại câu đã thử. Quy tắc ở "
      "bước 13 bảo đảm một lần sửa hỏng không kéo câu trả lời từ trạng thái chạy được xuống trạng thái lỗi; quy "
      "tắc này chỉ dùng cờ thực thi, không dùng đáp án.")

    H(3, "3.4.4. Suy ra cấu hình con từ một lượt chạy")
    P("Toàn bộ việc thiết kế được làm trên tập kiểm định; tập kiểm tra không được dùng cho tới khi chốt cấu hình. Vì thông điệp "
      "cho các trạng thái thất bại không phụ thuộc vào mức kích hoạt hay số vòng, với giải mã tham lam, một cấu "
      "hình yếu hơn đi trùng quỹ đạo với cấu hình mạnh nhất cho tới bước đầu tiên nó không kích hoạt rồi dừng. Nhờ "
      "tính chất này, được kiểm tra bằng unit test, chỉ cần một lượt chạy ở cấu hình rộng nhất (always, 5 dòng, "
      "4 vòng) để suy ra chính xác kết quả của mọi mức kích hoạt và số vòng nhỏ hơn. Ba thành phần bổ sung sau (gợi "
      "ý lược đồ, kiểm tra kết quả đáng ngờ, chẩn đoán nguyên nhân) thay đổi nội dung thông điệp hoặc điều kiện "
      "kích hoạt, nên mỗi thành phần được đánh giá bằng một lượt chạy thật trên tập kiểm định (mục 4.3).")

    # 3.5 ----------------------------------------------------------------
    H(2, "3.5. CÁC PHƯƠNG PHÁP ĐỐI CHỨNG")
    H(3, "3.5.1. Các cấu hình của phản hồi thực thi và đối chứng tự xem lại")
    P("So với zero-shot, phản hồi thực thi (PHTT) khác ở hai điểm cùng lúc: mô hình có thêm lượt để sửa, và mô "
      "hình nhận thông tin cụ thể từ cơ sở dữ liệu. Vì LLM được cho là khó tự sửa khi thiếu tín hiệu bên ngoài "
      "(Huang et al., 2024), cần tách hai điểm này, đồng thời đo riêng từng thành phần của thông điệp. Đề tài đánh "
      "giá bảy cấu hình trên cùng vòng lặp, cùng prompt ban đầu và cùng giới hạn 2 vòng sửa (Bảng {T:configs}). Năm "
      "cấu hình phản hồi cộng dần từng thành phần, nên hiệu giữa hai cột liền nhau là đóng góp của thành phần vừa "
      "thêm; cấu hình cuối của thang là PHTT. Cấu hình tự xem lại là đối chứng cho việc gọi thêm mô hình mà không "
      "có thông tin thực thi.")
    T("configs", "Các cấu hình được đánh giá",
      ["Cấu hình", "Khi nào gọi lại", "Mô hình nhận được"],
      [["Zero-shot", "Không gọi lại", "Không có"],
       ["+ Báo lỗi/rỗng", "Lỗi, quá hạn, rỗng, NULL", "Lỗi SQLite nguyên văn hoặc thông báo kết quả rỗng, toàn NULL"],
       ["+ Gợi ý giá trị", "Như trên", "Như trên, thêm giá trị thật trong cột khi kết quả rỗng hoặc toàn NULL"],
       ["+ Gợi ý lược đồ", "Như trên", "Như trên, thêm gợi ý lược đồ khi SQLite báo sai tên bảng hoặc cột"],
       ["+ Kết quả đáng ngờ", "Như trên, thêm kết quả đáng ngờ", "Như trên, thêm dấu hiệu đáng ngờ và bằng chứng của nó"],
       ["PHTT (+ Chẩn đoán)", "Như trên", "Như trên, thêm bằng chứng về nguyên nhân thất bại (Bảng {T:diag})"],
       ["Tự xem lại (đối chứng)", "Mọi câu", "Lời nhắc rà soát, không có thông tin thực thi"]],
      [2400, 2300, 4371], "lll", bold_rows=(5,))
    P("Lời nhắc của cấu hình tự xem lại:", keep_next=True)
    Q("Review your query against the question and the database schema: the tables and columns it uses, the joins, "
      "the filter values, and the columns it returns. If the query is correct, return the same query unchanged. If "
      "it is not, return a corrected query. Return only the SQL query inside a ```sql code block.")
    P("Để so sánh công bằng, cấu hình tự xem lại không dùng kết quả thực thi ở bất kỳ khâu nào, kể cả quy tắc "
      "chọn câu nộp, và lời nhắc không thay đổi theo kết quả chạy. Nếu cấu hình này tăng EX ngang PHTT thì mức "
      "tăng đến từ việc gọi thêm một lượt; nếu không, phần quyết định là nội dung phản hồi. Cột zero-shot được lấy "
      "từ lần thử đầu của chính lượt chạy PHTT.")

    H(3, "3.5.2. Few-shot")
    P("Đối chứng few-shot trả lời hai câu hỏi: phản hồi thực thi có tốt hơn cách chỉ thêm ví dụ vào prompt "
      "(theo hướng của Gao et al., 2024) hay không, và ghép hai cách có cộng dồn hay không. Ví dụ được lấy từ tập "
      "huấn luyện, thuộc các cơ sở dữ liệu khác với tập kiểm định và tập kiểm tra, gồm câu hỏi, kiến thức ngoài và SQL chuẩn, không kèm "
      "lược đồ vì lược đồ BIRD dài hàng nghìn token. Hai cách chọn được thử trên tập kiểm định: ngẫu nhiên 3 ví dụ, và 3 "
      "hoặc 5 câu gần nhất theo độ tương đồng TF-IDF của câu hỏi. Khối ví dụ được đặt sau lược đồ để tận dụng bộ "
      "nhớ đệm tiền tố của vLLM. Khi ghép với phản hồi, prompt few-shot chỉ dùng cho lần thử đầu.")

    # 3.6 ----------------------------------------------------------------
    H(2, "3.6. TINH CHỈNH CÓ GIÁM SÁT BẰNG QLORA")
    P("Phản hồi thực thi chỉ can thiệp khi câu SQL lỗi, trả về rỗng hoặc có dấu hiệu đáng ngờ, trong khi phần lớn "
      "câu còn sai là câu chạy ra dữ liệu nhưng sai nghĩa (mục 4.6.1). Để cải thiện chính mô hình, đề tài tinh chỉnh có giám sát "
      "Qwen2.5-Coder-7B-Instruct bằng QLoRA (Dettmers et al., 2023; Hu et al., 2022). Mô hình học trực tiếp từ "
      "lược đồ, mô tả cột, kiến thức ngoài và câu hỏi tiếng Việt sang SQL chuẩn; không dùng quỹ đạo sửa lỗi hay "
      "dữ liệu tự sinh, để hai hướng cải thiện độc lập với nhau.")

    H(3, "3.6.1. Dữ liệu huấn luyện")
    P("Dữ liệu xuất phát từ tập huấn luyện (8.270 câu, 62 cơ sở dữ liệu) đã loại các câu SQL chuẩn không chấm được (mục "
      "4.1.1). Trước khi huấn luyện, nhóm loại thêm 108 câu: 66 câu có nghi vấn giữa câu hỏi và SQL chuẩn, 18 câu "
      "lọc theo giá trị không có căn cứ trong câu hỏi hay kiến thức ngoài, 12 câu có kiến thức ngoài gốc không hợp "
      "lệ, 10 câu trùng hoặc xung đột đầu vào và 2 câu không xác nhận lại được khi chạy (chi tiết ở Phụ lục D). "
      "Dữ liệu SFT cuối cùng gồm 8.162 mẫu huấn luyện và 551 mẫu kiểm định; tập kiểm tra không tham gia.")
    P("Mỗi mẫu là một hội thoại ba lượt. Tin nhắn người dùng gồm lược đồ, toàn bộ mô tả cột có sẵn của cơ sở dữ "
      "liệu (không dùng SQL chuẩn để chọn cột), kiến thức ngoài (ghi “Không có thông tin.” khi thiếu) và câu hỏi "
      "tiếng Việt; lượt trả lời là SQL chuẩn trong khối mã. Theo tokenizer của Qwen2.5-Coder, mẫu dài nhất có "
      "13.435 token và không mẫu nào vượt 16.384 token, nên độ dài ngữ cảnh được đặt là 16.384 để không phải cắt "
      "lược đồ hay mô tả cột; các mẫu không được ghép chung (no packing).")

    H(3, "3.6.2. Cấu hình huấn luyện")
    P("Bộ huấn luyện được viết trực tiếp trên PyTorch và PEFT, để kiểm soát cách chuẩn hóa hàm mất mát và tiết "
      "kiệm bộ nhớ với ngữ cảnh dài. Hàm mất mát chỉ tính trên phần SQL và token kết thúc; toàn bộ prompt bị che "
      "(mục 2.4). Bảng {T:train} tóm tắt cấu hình.")
    T("train", "Cấu hình huấn luyện QLoRA cho Qwen2.5-Coder-7B-Instruct",
      ["Thành phần", "Cấu hình"],
      [["Lượng tử hóa", "NF4 4-bit, lượng tử hóa kép, tính toán bfloat16"],
       ["Adapter LoRA", "r = 16, α = 32, dropout 0,05, gắn vào cả 7 phép chiếu tuyến tính; 40,4 triệu tham số (0,53%)"],
       ["Bộ tối ưu", "AdamW, tốc độ học đỉnh 10^{−4}, khởi động 3%, giảm theo cosine về 0, weight decay 0,01, cắt "
                     "chuẩn gradient tại 1,0"],
       ["Lô và số bước", "Lô hiệu dụng 16 (1 × tích lũy 16), 2 epoch = 1.022 bước cập nhật"],
       ["Ngữ cảnh", "16.384 token, không ghép mẫu, gradient checkpointing"],
       ["Hàm mất mát", "NLL trên SQL và token kết thúc, chuẩn hóa theo tổng token có nhãn trong cửa sổ tích lũy"],
       ["Phần cứng", "1 × NVIDIA A100 80 GB; lưu checkpoint mỗi 50 bước và cuối mỗi epoch"]],
      [2300, 6771], "ll")
    P("Trước khi huấn luyện chính thức, hệ thống kiểm tra mặt nạ nhãn trên toàn bộ 8.162 + 551 mẫu (không có lỗi) "
      "và chạy thử 20 bước có chứa mẫu dài nhất, kèm kiểm tra khôi phục từ checkpoint.")

    H(3, "3.6.3. Chọn checkpoint và điều kiện đánh giá")
    P("Checkpoint được chọn theo EX trên tập kiểm định sau mỗi epoch, không theo loss, vì loss khi mô hình được mớm đáp án "
      "(teacher forcing) không phản ánh lỗi lúc tự sinh SQL; tập kiểm tra không được dùng để chọn. Qwen-SFT được "
      "đánh giá đúng như lúc huấn luyện: Transformers + PEFT, mô hình gốc ở NF4, trên GPU T4, không giới hạn thời "
      "gian chạy SQL (Điều kiện B, mục 4.1.2).")
    P("Điều kiện B khác thiết lập của hai mô hình gốc trên tập kiểm tra (vLLM, bf16, 30 giây). Nhóm đã thử đưa "
      "Qwen-SFT về cùng thiết lập bằng cách nạp adapter lên mô hình gốc bf16 trong vLLM, nhưng adapter học trên "
      "trọng số NF4 không chuyển được nguyên vẹn sang trọng số bf16: EX giảm từ 56,13% xuống 51,37% (cùng cấu "
      "hình phản hồi), và câu SQL đầu tiên chỉ trùng với bản NF4 ở 610/1.534 câu. Vì vậy báo cáo giữ kết quả Điều "
      "kiện B cho Qwen-SFT và không so trực tiếp với hai mô hình gốc. Huấn luyện lại bằng LoRA trên mô hình gốc "
      "bf16, để Qwen-SFT chạy được cùng thiết lập, là việc tiếp theo của đề tài.")
    return c
