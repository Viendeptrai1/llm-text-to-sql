"""Chapter 3 (method), shortened. Facts follow src/vitext2sql and docs/phuong-phap.md."""

from pathlib import Path

from doc import Chapter
from wx import mdelim, mfrac, mr, msub, msum

HINH = Path(__file__).resolve().parents[1] / "hinh"


def build(media):
    c = Chapter(3, [f"_Toc{i}" for i in (*range(21, 37), *range(100, 110))], media)
    H, P, B, T, F, Q = c.H, c.P, c.B, c.T, c.F, c.Q

    H(1, "CHƯƠNG 3: PHƯƠNG PHÁP")
    P("Chương này mô tả hệ thống thực nghiệm, dữ liệu và cách xử lý dữ liệu (mục 3.2), rồi hai hướng cải thiện mô "
      "hình mở cỡ nhỏ cho Text-to-SQL tiếng Việt: phản hồi thực thi lúc suy luận (mục 3.5) và tinh chỉnh có giám sát "
      "bằng LoRA (mục 3.7). Hai hướng được thiết kế độc lập, nên có thể đo riêng từng hướng và đo khi kết hợp. Các "
      "phương pháp đối chứng ở mục 3.6 dùng chung hạ tầng với phản hồi thực thi.")

    # 3.1 ----------------------------------------------------------------
    H(2, "3.1. TỔNG QUAN HỆ THỐNG")
    P("Mỗi lần chạy đi qua cùng một quy trình (Hình {F:arch}). Với mỗi câu hỏi, hệ thống dựng prompt từ câu hỏi, "
      "kiến thức ngoài và lược đồ của cơ sở dữ liệu, gọi mô hình để sinh SQL, có thể chạy thử SQL và gửi phản hồi "
      "lại cho mô hình, rồi ghi câu SQL cuối cùng cùng toàn bộ nhật ký. Sau đó, bộ chấm chạy câu SQL dự đoán và "
      "SQL chuẩn trên cùng cơ sở dữ liệu để tính EX. Mô hình đã tinh chỉnh được dùng bằng cách nạp adapter LoRA "
      "vào mô hình gốc, mọi bước còn lại giữ nguyên.")
    F("arch", HINH / "hinh-3-1-kien-truc-he-thong.png",
      "Kiến trúc hệ thống với hai hướng cải thiện")
    P("Hệ thống tuân theo ba nguyên tắc:")
    B("**Một hàm chạy SQL duy nhất.** Mọi câu SQL, dù để tạo phản hồi hay để chấm điểm, đều đi qua cùng một hàm "
      "(mục 3.3), nên điều mô hình thấy trong vòng sửa khớp với điều bộ chấm thấy.",
      "**Không đọc SQL chuẩn khi suy luận.** SQL chuẩn chỉ dùng ở bước chấm EX và khi đóng gói dữ liệu huấn luyện "
      "từ tập huấn luyện. Phản hồi chỉ dựa trên cơ sở dữ liệu và chính câu SQL mô hình vừa viết.",
      "**Lưu đủ nhật ký thô.** Mỗi lần gọi mô hình (prompt, câu trả lời, số token, thời gian) và mỗi lần chạy SQL "
      "(trạng thái, thông báo lỗi, số dòng, gợi ý đã gửi) đều được lưu, nên mọi phân tích ở Chương 4 tính lại "
      "được từ nhật ký mà không cần gọi lại mô hình. Câu nào thiếu dự đoán vẫn nằm trong mẫu số và bị tính sai.")
    P("Bảng {T:steps} nêu mục tiêu, đầu vào và đầu ra của từng bước. Cách làm và lý do chọn của mỗi bước được "
      "trình bày ở mục tương ứng.")
    T("steps", "Các bước của quy trình, đầu vào và đầu ra",
      ["Bước", "Mục tiêu", "Đầu vào", "Đầu ra", "Mục"],
      [["1. Làm sạch và chia dữ liệu", "Bỏ câu không chấm được bằng thực thi, tạo ba tập",
        "Phần train và dev của ViBIRD, cơ sở dữ liệu SQLite", "Tập huấn luyện, tập kiểm định, tập kiểm tra", "3.2"],
       ["2. Đóng gói dữ liệu SFT", "Tạo dữ liệu huấn luyện đúng định dạng prompt", "Tập huấn luyện",
        "8.162 hội thoại (prompt → SQL chuẩn)", "3.2.3"],
       ["3. Tinh chỉnh LoRA (tùy chọn)", "Dạy mô hình viết SQL theo cách của ViBIRD",
        "Mô hình gốc, dữ liệu SFT, tập kiểm định", "Adapter LoRA, checkpoint và hệ số α đã chọn", "3.7"],
       ["4. Dựng prompt", "Đưa đủ thông tin cần để viết SQL",
        "Câu hỏi, kiến thức ngoài, lược đồ, mô tả cột", "Prompt đầu vào D", "3.4"],
       ["5. Sinh SQL", "Có câu SQL đầu tiên", "Prompt, mô hình (gốc hoặc có adapter)", "Câu SQL đầu tiên", "3.4"],
       ["6. Thực thi an toàn", "Chạy SQL không đáng tin mà không hỏng dữ liệu",
        "Câu SQL, cơ sở dữ liệu", "Trạng thái, các dòng kết quả, thông báo lỗi", "3.3"],
       ["7. Phản hồi thực thi (tùy chọn)", "Sửa câu SQL có dấu hiệu lỗi",
        "Câu SQL, kết quả thực thi, cơ sở dữ liệu", "Câu SQL nộp, nhật ký các lần thử", "3.5"],
       ["8. Chấm điểm", "Đo độ chính xác", "Câu SQL nộp, SQL chuẩn, cơ sở dữ liệu",
        "EX, khoảng tin cậy, kiểm định McNemar", "2.5, 4.1"]],
      [2000, 2100, 2000, 2071, 900], "llllc", sz=20)
    P("Thuật toán 3.1 ghép các bước thành quy trình cho một cấu hình đánh giá. Vòng lặp phản hồi ở dòng 10 "
      "được trình bày chi tiết ở Thuật toán 3.2 (mục 3.5.3). Cấu hình phản hồi, checkpoint và hệ "
      "số α đều đã được chọn trên tập kiểm định trước khi chạy tập kiểm tra.")
    c.ALG("Thuật toán 3.1. Quy trình thực nghiệm cho một cấu hình",
          "Đầu vào: phần train và dev của ViBIRD, mô hình gốc M, có dùng SFT hay không, có dùng PHTT hay không",
          [" 1  (Tr, Tu) ← làm sạch và chia phần train;  Te ← phần dev",
           " 2  if dùng SFT:",
           " 3      S ← đóng gói hội thoại SFT từ Tr",
           " 4      huấn luyện adapter LoRA trên S, lưu các checkpoint",
           " 5      (c*, α*) ← checkpoint và hệ số α có EX cao nhất trên Tu",
           " 6      M ← M kèm adapter c* với hệ số α*",
           " 7  for mỗi câu x ∈ Te:",
           " 8      H ← prompt(câu hỏi, kiến thức ngoài, lược đồ, mô tả cột)",
           " 9      s ← tách SQL từ M(H)",
           "10      if dùng PHTT:  s ← vòng lặp phản hồi(x, M, H, s)",
           "11      lưu s cùng nhật ký",
           "12  for mỗi câu x ∈ Te:",
           "13      đúng(x) ← tập dòng của chạy(s) = tập dòng của chạy(SQL chuẩn)",
           "14  return EX = số câu đúng / |Te|"])

    # 3.2 ----------------------------------------------------------------
    H(2, "3.2. DỮ LIỆU VÀ XỬ LÝ DỮ LIỆU")
    P("Đề tài chỉ dùng ViBIRD, bản tiếng Việt của BIRD (Li et al., 2023). ViBIRD dịch câu hỏi và kiến thức ngoài "
      "sang tiếng Việt, còn cơ sở dữ liệu SQLite, tên bảng, tên cột, giá trị và mô tả cột giữ nguyên tiếng Anh "
      "(Bảng 1.1). Bộ dữ liệu công bố hai phần: train (9.428 câu, 69 cơ sở dữ liệu) và dev (1.534 câu, 11 cơ sở dữ "
      "liệu). Vì BIRD không công bố tập test, phần dev được dùng làm **tập kiểm tra**, giữ nguyên và chỉ dùng để báo "
      "cáo. Phần train được làm sạch rồi chia thành **tập huấn luyện** và **tập kiểm định**. Từ đây báo cáo chỉ dùng "
      "ba tên này. Bảng đối chiếu với tên gốc và tên trong mã nguồn nằm ở Phụ lục D.")

    H(3, "3.2.1. Đặc điểm dữ liệu")
    P("Hình {F:profile} so ba tập theo nguồn dịch câu hỏi, việc có kiến thức ngoài hay không, và loại câu SQL chuẩn. "
      "Ba tập có phân bố loại câu SQL gần như nhau, nhưng khác nhau rõ về nguồn dịch. Tập kiểm tra do mô hình mở dịch "
      "toàn bộ, trong khi tập kiểm định có 23% câu do người dịch.")
    F("profile", HINH / "hinh-3-2-dac-diem-du-lieu.png", "Nguồn dịch, kiến thức ngoài và loại câu SQL của ba tập")
    P("Ngoài ra có bốn điểm cần lưu ý khi đọc kết quả:")
    B("**Thiếu kiến thức ngoài không phải do dịch.** Đối chiếu 545 câu thiếu thuộc các cơ sở dữ liệu dùng để huấn "
      "luyện với BIRD gốc cho thấy chúng cũng thiếu ngay từ bản tiếng Anh.",
      "**Tên cột viết tắt.** Ở tập kiểm tra, 300 câu (19,6%) dùng ít nhất một cột có tên khó đoán (chẳng hạn A2 là "
      "tên quận) mà kiến thức ngoài không nêu. Đây là lý do prompt chính đưa toàn bộ mô tả cột vào (mục 3.4). Mô tả "
      "cột có ở 3.052/3.272 cột của các cơ sở dữ liệu huấn luyện và 652/798 cột của tập kiểm tra.",
      "**Độ khó.** Chỉ tập kiểm tra có nhãn độ khó: 925 câu dễ, 464 câu trung bình, 145 câu khó.",
      "**Lỗi bản dịch và đáp án.** Bộ luật kiểm tra hình thức gắn cờ 20 câu của tập kiểm tra (1,30%), như lẫn chữ Hán "
      "hoặc mất giá trị lọc. Ngoài ra, 7 câu có SQL chuẩn trả về tập dòng khác khi đổi thứ tự quét bảng.")

    H(3, "3.2.2. Làm sạch và chia tập")
    P("Toàn bộ SQL chuẩn của phần train được chạy lại tự động, và 607 câu bị loại vì không chấm được một cách đáng tin "
      "bằng thực thi (Hình {F:filtering}). Lớn nhất là 350 câu SQL chuẩn báo lỗi, 330 câu trong số đó thuộc "
      "retail_world, nơi SQL gọi bảng và cột không có trong tệp SQLite. 103 câu lọc theo giá trị không khớp dữ liệu, "
      "chẳng hạn 'Little Mermaid' trong khi cơ sở dữ liệu lưu 'The Little Mermaid'. Nhóm này được phát hiện khi thiết "
      "kế phản hồi thực thi (mục 4.2.2). Tập kiểm tra không bị loại câu nào. Nộp chính SQL chuẩn làm dự đoán đạt 100% "
      "khi không giới hạn thời gian.")
    F("filtering", HINH / "hinh-3-3-sang-loc-du-lieu.png", "Từ phần train của ViBIRD đến dữ liệu SFT")
    P("Phần còn lại được chia theo nguyên cơ sở dữ liệu, nên tập kiểm định gồm các lược đồ mô hình chưa thấy, giống "
      "tập kiểm tra (Bảng {T:data}). Cỡ mục tiêu là khoảng 500 câu, đủ nhỏ để chạy hàng chục lượt thử cấu hình "
      "với chi phí thấp và để dành phần lớn dữ liệu cho SFT. Vì phải lấy trọn từng cơ sở dữ liệu, tập kiểm định "
      "thực tế có 551 câu. Cơ sở dữ liệu có hơn 120 câu không được đưa vào tập kiểm định. Nhóm thử 200 cách "
      "chia ngẫu nhiên và chọn cách chia có phân bố loại câu SQL của tập kiểm định gần với phần train nhất, đo bằng "
      "khoảng cách biến phân toàn phần:", keep_next=True)
    c.EQ(msub(mr("d"), mr("TV", plain=True)) + mdelim(mr("P,Q")) + mr("=") + mfrac(mr("1"), mr("2"))
         + msum(mr("c"), mdelim(mr("P") + mdelim(mr("c")) + mr("−Q") + mdelim(mr("c")), "|", "|")))
    P("Cách chia được chọn (seed 123) cho d_{TV} = 2,19%, và mọi loại câu SQL chênh không quá 1,2 điểm phần trăm.")
    T("data", "Ba tập dữ liệu và vai trò trong thực nghiệm",
      ["Tập", "Số câu", "Số CSDL", "Vai trò"],
      [["Tập huấn luyện", "8.270 (8.162 cho SFT)", "62", "Huấn luyện SFT, kho ví dụ few-shot"],
       ["Tập kiểm định", "551", "7", "Mọi lựa chọn: mô hình, cấu hình phản hồi, few-shot, checkpoint"],
       ["Tập kiểm tra", "1.534", "11", "Chỉ báo cáo, không lọc câu nào"]],
      [2200, 2300, 1000, 3571], "lccl")

    H(3, "3.2.3. Dữ liệu huấn luyện SFT")
    P("Khi đóng gói dữ liệu SFT, nhóm loại thêm 108 câu của tập huấn luyện: 66 câu có nghi vấn giữa câu hỏi và SQL "
      "chuẩn, 18 câu lọc theo giá trị không có căn cứ trong câu hỏi hay kiến thức ngoài, 12 câu có kiến thức ngoài "
      "không hợp lệ, 10 câu trùng hoặc xung đột đầu vào và 2 câu không xác nhận lại được khi chạy (Phụ lục D). Dữ "
      "liệu SFT còn 8.162 mẫu, còn 551 mẫu của tập kiểm định dùng để theo dõi loss.")
    P("Mỗi mẫu là một hội thoại ba lượt: lời dặn hệ thống, tin nhắn người dùng theo đúng prompt dùng khi đánh giá "
      "(lược đồ, toàn bộ mô tả cột, kiến thức ngoài và câu hỏi tiếng Việt, thiếu kiến thức ngoài thì ghi “Không có "
      "thông tin.”) và lượt trả lời là SQL chuẩn. Hai mô hình dùng cùng bộ hội thoại, chỉ khác mẫu hội thoại (chat "
      "template). Mẫu dài nhất có 13.435 token (Qwen) và 14.590 token (Gemma), nên độ dài ngữ cảnh 16.384 đủ để "
      "không phải cắt lược đồ hay mô tả cột.")

    # 3.3 ----------------------------------------------------------------
    H(2, "3.3. THỰC THI SQL AN TOÀN")
    P("SQL do mô hình sinh ra được coi là đầu vào không đáng tin, vì có thể sai cú pháp, gọi nhầm tên hoặc tạo phép "
      "nối chéo chạy rất lâu. Hàm thực thi mở cơ sở dữ liệu SQLite ở chế độ chỉ đọc, nên mọi lệnh ghi hay sửa lược "
      "đồ đều bị từ chối, và chỉ chạy câu lệnh đầu tiên. Giới hạn thời gian được thực hiện bằng một hàm kiểm tra "
      "tiến trình mà SQLite gọi định kỳ, nên truy vấn quá hạn bị ngắt mà không phải dừng chương trình. Mọi kết quả "
      "(thành công, lỗi hay quá hạn) được trả về dưới cùng một cấu trúc gồm các dòng, tên cột và thông báo lỗi "
      "nguyên văn của SQLite, thay vì ném ngoại lệ. Khi chạy để tạo phản hồi, số dòng đọc về được giới hạn để một "
      "truy vấn thiếu điều kiện lọc không làm tràn bộ nhớ.")
    P("Trong vòng phản hồi, mỗi câu SQL được chạy tối đa 30 giây, quá hạn thì được báo lại cho mô hình như một lỗi "
      "cần sửa. Khi chấm EX, câu SQL của mô hình được chạy tối đa 300 giây, còn SQL chuẩn được chạy đến khi xong. "
      "Lý do: có câu SQL chuẩn cần tới 456 giây, nếu cắt ở 30 giây thì mọi phương pháp đều bị tính sai câu đó dù "
      "viết đúng. Nới giới hạn cho SQL của mô hình từ 30 lên 300 giây chỉ làm thêm một câu đúng, ở một lượt chạy (mục 4.1).")

    # 3.3 ----------------------------------------------------------------
    H(2, "3.4. BASELINE ZERO-SHOT")
    P("Baseline zero-shot gọi mô hình đúng một lần với hai tin nhắn. Tin nhắn hệ thống giữ bằng tiếng Anh cho mọi "
      "mô hình và nói rõ đặc thù của ViBIRD: tên bảng, tên cột và giá trị giữ nguyên ngôn ngữ gốc, nên phải viết "
      "đúng như trong lược đồ:", keep_next=True)
    Q("You are an expert in SQLite. Given a database schema and a question, write one SQLite query that answers "
      "the question. Table names, column names and stored values are in their original language, so use them "
      "exactly as they appear in the schema. Return only the SQL query inside a ```sql code block.")
    P("Tin nhắn người dùng gồm bốn phần: lược đồ dưới dạng các câu lệnh CREATE TABLE lấy trực tiếp từ tệp SQLite "
      "(giữ khóa chính, khóa ngoại và tên cột có khoảng trắng), khối mô tả cột, kiến thức ngoài tiếng Việt nếu có, "
      "và câu hỏi. Khối mô tả cột lấy từ các tệp CSV đi kèm cơ sở dữ liệu của BIRD, gồm tên đầy đủ, ý nghĩa, định "
      "dạng và cách mã hóa giá trị của từng cột. Mọi cột có mô tả đều được đưa vào, không chọn lọc theo SQL chuẩn. "
      "Báo cáo gọi prompt này là **đầu vào D**. Đầu vào D dùng chung cho mọi mô hình và mọi cấu hình trong các kết "
      "quả trên tập kiểm tra, và trùng từng byte với prompt dùng khi huấn luyện hai mô hình SFT. Các bước sàng lọc mô hình "
      "và thiết kế phản hồi trên tập kiểm định (mục 4.2) được làm trước, với prompt chưa có khối mô tả cột. "
      "Mẫu prompt đầy đủ ở Phụ lục A.")
    P("Vì mô hình đôi khi kèm lời giải thích, câu SQL được tách theo quy tắc cố định: lấy khối mã cuối cùng nếu "
      "có, nếu không thì lấy đoạn bắt đầu từ WITH hoặc SELECT, sau đó giữ câu lệnh đầu tiên. Nếu không tách được, "
      "dự đoán là chuỗi rỗng và bị chấm sai.")

    # 3.4 ----------------------------------------------------------------
    H(2, "3.5. PHẢN HỒI THỰC THI LÚC SUY LUẬN")
    P("Phương pháp thuộc nhóm tự sửa lỗi dựa trên phản hồi từ môi trường thực thi (Chen et al., 2024), với ba "
      "điểm thiết kế riêng cho cơ sở dữ liệu kiểu BIRD. Thứ nhất, vòng sửa được kích hoạt không chỉ khi SQLite báo "
      "lỗi mà cả khi truy vấn chạy được nhưng trả về 0 dòng, toàn NULL, hoặc trả về kết quả đáng ngờ. Thứ hai, thông "
      "điệp phản hồi kèm gợi ý giá trị và gợi ý lược đồ lấy trực tiếp từ cơ sở dữ liệu. Thứ ba, hệ thống chẩn đoán "
      "nguyên nhân thất bại bằng các truy vấn thăm dò, chẳng hạn điều kiện lọc hay phép nối nào làm mất hết dòng. "
      "Phần tạo phản hồi hoàn toàn tất định, không gọi thêm mô hình và không đọc SQL chuẩn. Báo cáo gọi cấu hình "
      "cuối cùng, gồm đủ các thành phần trên, là **PHTT**.")
    P("Việc chạy thử để sửa và việc tra giá trị đều có tiền lệ: tác tử Refiner của MAC-SQL (Wang et al., 2025) chạy thử SQL và sửa khi "
      "gặp lỗi, còn CodeS (Li et al., 2024) và CHESS (Talaei et al., 2024) truy xuất giá trị lưu trong cơ sở dữ liệu "
      "để đưa vào prompt trước khi sinh SQL. Khác biệt của đề tài là chỉ tra giá trị khi kết quả rỗng, toàn "
      "NULL hoặc đáng ngờ, và chỉ cho đúng các hằng chuỗi mô hình đã viết, nên prompt ban đầu giữ nguyên và chi phí chỉ phát sinh ở "
      "những câu cần sửa.")

    H(3, "3.5.1. Phân loại kết quả thực thi")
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
      "hiếm khi gắn cờ nhầm câu đúng (mục 4.2.3). Dấu hiệu thứ ba đã cài là phép chia số nguyên làm tròn kết quả, "
      "nhưng không gắn cờ câu nào trên tập kiểm định nên không được dùng.")

    H(3, "3.5.2. Thông điệp phản hồi và các gợi ý")
    P("Phản hồi được tham số hóa theo bảy trục, mỗi trục ứng với một chiều thí nghiệm trên tập kiểm định ở mục 4.2 "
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
    P("Mức error chỉ sửa khi lỗi hoặc quá hạn. Mức empty thêm hai trạng thái rỗng và toàn NULL. Mức always phản hồi "
      "cả khi ok bằng cách gửi vài dòng kết quả đầu để mô hình tự kiểm tra.")
    P("**Gợi ý giá trị.** Khi truy vấn trả về rỗng hoặc toàn NULL, nguyên nhân thường gặp trên BIRD là hằng chuỗi "
      "trong điều kiện lọc không khớp cách dữ liệu được lưu, chẳng hạn 'narrator' thay vì 'Narrator', hay "
      "'Reading' trong khi cột chỉ lưu mã 'S'. Mô-đun gợi ý giá trị làm như sau:")
    B("Tìm tối đa 5 hằng chuỗi trong các phép so sánh với cột (=, !=, LIKE không có ký tự đại diện, phần tử đầu "
      "của IN) và xác định cột tương ứng, kể cả khi cột viết qua bí danh bảng.",
      "Nếu chuỗi đã có trong cột thì bỏ qua. Nếu không, tìm giá trị gần nhất theo thứ tự: trùng khi bỏ qua hoa/"
      "thường và khoảng trắng, rồi giá trị chứa chuỗi đó, rồi giá trị gần giống về ký tự. Nếu vẫn không có, đưa tối đa "
      "5 giá trị mẫu của cột để mô hình thấy cách mã hóa.",
      "Mỗi truy vấn dò bị giới hạn 5 giây để không làm chậm vòng sửa.")
    P("**Gợi ý lược đồ.** Khi SQLite báo lỗi tên (no such column, no such table, ambiguous column name), thông báo "
      "gốc chỉ nêu tên bị thiếu. Mô-đun gợi ý lược đồ bổ sung thông tin đọc từ lược đồ (Bảng {T:schema}).")
    T("schema", "Thông tin gợi ý lược đồ bổ sung theo từng loại lỗi",
      ["Lỗi SQLite", "Thông tin bổ sung"],
      [["no such column: T.x (bảng của T không có x)", "Các bảng thực sự có x và các cột của bảng T"],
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
       ["", "aggregate_misuse", "Hàm gộp đặt trong WHERE, gợi ý HAVING hoặc truy vấn con"],
       ["timeout", "cross_join", "Bảng được nối mà không có điều kiện nối"],
       ["", "correlated_subquery", "Truy vấn con chạy lại cho từng dòng (đọc từ EXPLAIN QUERY PLAN)"],
       ["empty", "filter_empty", "Điều kiện lọc tự nó không khớp dòng nào, kèm khoảng giá trị hoặc định dạng của cột"],
       ["", "filters_conflict", "Từng điều kiện đều khớp, nhưng không dòng nào thỏa tất cả"],
       ["", "join_empty", "Phép nối làm mất hết dòng, kèm khóa ngoại đúng giữa hai bảng"],
       ["", "having_empty, empty_table", "HAVING loại hết nhóm, hoặc bảng không có dữ liệu"],
       ["null", "aggregate_empty", "Hàm gộp chạy trên 0 dòng, kèm điều kiện gây rỗng"],
       ["", "divide_by_zero", "Mẫu số bằng 0 (SQLite trả NULL thay vì báo lỗi)"],
       ["", "null_column", "Cột được chọn để trống ở các dòng khớp"]],
      [1300, 2400, 5371], "lll")
    P("Lỗi sai tên bảng hoặc cột đã có gợi ý lược đồ nên chỉ được gán mã, không thêm bằng chứng. Thông điệp phản "
      "hồi ghép theo thứ tự: mô tả kết quả vừa chạy (lỗi SQLite nguyên văn, quá hạn, 0 dòng, toàn NULL hoặc dấu "
      "hiệu đáng ngờ), khối gợi ý lược đồ nếu có, khối bằng chứng chẩn đoán nếu có, khối gợi ý giá trị nếu có, và "
      "yêu cầu sửa câu SQL. Phụ lục A.4 trình bày hai vết sửa đầy đủ trên tập kiểm tra.")

    H(3, "3.5.3. Vòng lặp sửa và quy tắc chọn câu nộp")
    P("Thuật toán 3.2 mô tả vòng lặp cho một câu hỏi và Hình {F:loopfull} vẽ lại dưới dạng lưu đồ. Phiên bản cơ "
      "bản chỉ kích hoạt theo trạng thái thực thi, còn PHTT cuối cùng thêm kiểm tra kết quả đáng ngờ và chẩn đoán "
      "nguyên nhân (dòng 4 và dòng 7 của thuật toán).")
    c.ALG("Thuật toán 3.2. Vòng lặp phản hồi thực thi cho một câu hỏi",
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
    F("loopfull", HINH / "hinh-3-2-vong-lap-phan-hoi.png",
      "PHTT: vòng lặp có kiểm tra kết quả đáng ngờ và chẩn đoán nguyên nhân (ô xám: bước gọi mô hình)")
    P("Bốn điều kiện dừng tránh lặp vô ích khi mô hình giữ nguyên ý kiến hoặc quay lại câu đã thử. Quy tắc ở "
      "bước 13 bảo đảm một lần sửa hỏng không kéo câu trả lời từ trạng thái chạy được xuống trạng thái lỗi. Quy "
      "tắc này chỉ dùng cờ thực thi, không dùng đáp án.")

    H(3, "3.5.4. Suy ra cấu hình con từ một lượt chạy")
    P("Toàn bộ việc thiết kế được làm trên tập kiểm định, tập kiểm tra không được dùng cho tới khi chốt cấu hình. Vì thông điệp "
      "cho các trạng thái thất bại không phụ thuộc vào mức kích hoạt hay số vòng, với giải mã tham lam, một cấu "
      "hình yếu hơn đi trùng quỹ đạo với cấu hình mạnh nhất cho tới bước đầu tiên nó không kích hoạt rồi dừng. Nhờ "
      "tính chất này, được kiểm tra bằng unit test, chỉ cần một lượt chạy ở cấu hình rộng nhất (always, 5 dòng, "
      "4 vòng) để suy ra chính xác kết quả của mọi mức kích hoạt và số vòng nhỏ hơn. Ba thành phần bổ sung sau (gợi "
      "ý lược đồ, kiểm tra kết quả đáng ngờ, chẩn đoán nguyên nhân) thay đổi nội dung thông điệp hoặc điều kiện "
      "kích hoạt, nên mỗi thành phần được đánh giá bằng một lượt chạy thật trên tập kiểm định (mục 4.2).")

    # 3.5 ----------------------------------------------------------------
    H(2, "3.6. CÁC PHƯƠNG PHÁP ĐỐI CHỨNG")
    H(3, "3.6.1. Các cấu hình của phản hồi thực thi và đối chứng tự xem lại")
    P("So với zero-shot, phản hồi thực thi (PHTT) khác ở hai điểm cùng lúc: mô hình có thêm lượt để sửa, và mô "
      "hình nhận thông tin cụ thể từ cơ sở dữ liệu. Vì LLM được cho là khó tự sửa khi thiếu tín hiệu bên ngoài "
      "(Huang et al., 2024), cần tách hai điểm này, đồng thời đo riêng từng thành phần của thông điệp. Đề tài đánh "
      "giá bảy cấu hình trên cùng vòng lặp, cùng prompt ban đầu và cùng giới hạn 2 vòng sửa (Bảng {T:configs}). Năm "
      "cấu hình phản hồi cộng dần từng thành phần, nên hiệu giữa hai cột liền nhau là đóng góp của thành phần vừa "
      "thêm. Cấu hình cuối của thang là PHTT. Cấu hình tự xem lại là đối chứng cho việc gọi thêm mô hình mà không "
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
      "tăng đến từ việc gọi thêm một lượt, còn nếu không thì phần quyết định là nội dung phản hồi. Cột zero-shot được lấy "
      "từ lần thử đầu của chính lượt chạy PHTT.")

    H(3, "3.6.2. Few-shot")
    P("Đối chứng few-shot trả lời hai câu hỏi: phản hồi thực thi có tốt hơn cách chỉ thêm ví dụ vào prompt "
      "(theo hướng của Gao et al., 2024) hay không, và ghép hai cách có cộng dồn hay không. Ví dụ được lấy từ tập "
      "huấn luyện, thuộc các cơ sở dữ liệu khác với tập kiểm định và tập kiểm tra, gồm câu hỏi, kiến thức ngoài và SQL chuẩn, không kèm "
      "lược đồ vì lược đồ BIRD dài hàng nghìn token. Hai cách chọn được thử trên tập kiểm định: ngẫu nhiên 3 ví dụ, và 3 "
      "hoặc 5 câu gần nhất theo độ tương đồng TF-IDF của câu hỏi. Khối ví dụ được đặt sau lược đồ để tận dụng bộ "
      "nhớ đệm tiền tố của vLLM. Khi ghép với phản hồi, prompt few-shot chỉ dùng cho lần thử đầu.")

    # 3.6 ----------------------------------------------------------------
    H(2, "3.7. TINH CHỈNH CÓ GIÁM SÁT BẰNG LORA")
    P("Phản hồi thực thi chỉ thấy được lỗi có dấu hiệu: câu SQL lỗi, trả về rỗng, toàn NULL hoặc có kết quả đáng "
      "ngờ. Câu SQL chạy bình thường nhưng sai nghĩa (lỗi im lặng) thì vòng sửa không biết để sửa. Muốn chạm tới "
      "loại lỗi này phải thay đổi chính mô hình. Đề tài tinh chỉnh có giám sát (SFT) cả hai mô hình chính, "
      "Qwen2.5-Coder-7B-Instruct và Gemma 4 E4B, bằng LoRA (Hu et al., 2022) trên trọng số gốc bf16. Mô hình học "
      "trực tiếp từ đầu vào D sang SQL chuẩn, không dùng quỹ đạo sửa lỗi hay dữ liệu tự sinh, để hai hướng cải thiện "
      "độc lập với nhau. Dữ liệu huấn luyện được mô tả ở mục 3.2.3. Hai mô hình sau tinh chỉnh được gọi là "
      "Qwen-SFT và Gemma-SFT.")

    H(3, "3.7.1. Cấu hình huấn luyện")
    P("Hai mô hình dùng chung một công thức huấn luyện, chỉ những điểm buộc phải khác do kiến trúc mới khác nhau "
      "(Bảng {T:train}). Bộ huấn luyện được viết trực tiếp trên PyTorch và PEFT để kiểm soát cách chuẩn hóa hàm "
      "mất mát với ngữ cảnh dài. Hàm mất mát là NLL chỉ tính trên phần SQL và token kết thúc lượt, còn toàn bộ prompt "
      "bị che (mục 2.4).")
    T("train", "Cấu hình huấn luyện LoRA cho hai mô hình",
      ["Thành phần", "Cấu hình"],
      [["Trọng số gốc", "bf16, không lượng tử hóa"],
       ["Adapter LoRA", "r = 16, α = 32, dropout 0,05, gắn vào 7 phép chiếu tuyến tính của khối attention và MLP"],
       ["Phạm vi ở Gemma", "Chỉ các lớp của bộ giải mã văn bản (258 module, 34,9 triệu tham số), không gắn vào "
                           "phần xử lý ảnh và âm thanh"],
       ["Phạm vi ở Qwen", "Toàn bộ 28 lớp (40,4 triệu tham số)"],
       ["Token kết thúc", "Token kết thúc lượt của từng mẫu hội thoại (Qwen: <|im_end|>, Gemma: <turn|>)"],
       ["Bộ tối ưu", "AdamW, tốc độ học đỉnh 10^{−4}, khởi động 3%, giảm theo cosine, weight decay 0,01, cắt "
                     "chuẩn gradient tại 1,0"],
       ["Lô và số bước", "Lô hiệu dụng 16 (1 × tích lũy 16), 2 epoch = 1.022 bước cập nhật"],
       ["Hàm mất mát", "NLL trên SQL và token kết thúc, chia cho tổng token có nhãn trong cửa sổ tích lũy"],
       ["Phần cứng", "1 × NVIDIA A100 80 GB, lưu checkpoint mỗi 50 bước và cuối mỗi epoch"]],
      [2300, 6771], "ll")
    P("Trước khi huấn luyện chính thức, hệ thống dựng lại toàn bộ prompt từ dữ liệu gốc và chỉ cho chạy nếu trùng "
      "từng byte với gói dữ liệu, kiểm tra mặt nạ nhãn trên toàn bộ 8.162 + 551 mẫu, rồi chạy thử trên GPU với mẫu "
      "dài nhất để chắc không thiếu bộ nhớ.")

    H(3, "3.7.2. Chọn checkpoint, hệ số LoRA và điều kiện đánh giá")
    P("Mọi lựa chọn đều làm trên tập kiểm định. Checkpoint được chọn theo EX, không theo loss, vì loss khi mô hình "
      "được mớm đáp án không phản ánh lỗi lúc tự sinh SQL. Sau khi chọn checkpoint trong hai checkpoint cuối epoch, "
      "hệ số α lúc suy luận được so giữa 32 (bằng lúc huấn luyện) và 16 (giảm một nửa mức tác động của adapter), cả "
      "hai trong cùng một lượt phục vụ. Kết quả chọn ở mục 4.2.4.")
    P("Mô hình SFT được đánh giá đúng như mô hình gốc: vLLM 0.34, bf16, GPU L40S, giải mã tham lam, đầu vào D. "
      "Adapter được nạp cạnh mô hình gốc trên cùng máy chủ. SFT + phản hồi thực thi dùng đúng cấu hình phản hồi "
      "cuối cùng của mục 3.5. Như với mô hình gốc, lần thử đầu của lượt SFT + phản hồi chính là câu trả lời của mô "
      "hình SFT khi không có phản hồi, nên mỗi mô hình chỉ cần hai lượt chạy để có đủ bốn cấu hình: zero-shot, "
      "phản hồi thực thi, SFT và SFT + phản hồi thực thi.")
    return c
