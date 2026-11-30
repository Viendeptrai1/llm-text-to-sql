"""Phụ lục A–D. Table data is copied cell by cell from the committed DOCX (appendix_tables.json)."""

import json
from pathlib import Path

from doc import Chapter

DATA = json.loads((Path(__file__).resolve().parent / "appendix_tables.json").read_text(encoding="utf-8"))


def box_text(k):
    """Cell text of an original prompt/trace box, with the two-space indent removed."""
    lines = DATA[k][0][0].split("\n")
    return "\n".join(line[2:] if line.startswith("  ") else line.strip() for line in lines)


SHORT = {"Qwen vi L0": "Qwen\nvi L0", "Qwen vi L4": "Qwen\nvi L4", "Qwen en L0": "Qwen\nen L0",
         "Qwen en L4": "Qwen\nen L4", "Gemma 4 vi L0": "Gemma\nvi L0", "Gemma 4 vi L4": "Gemma\nvi L4",
         "Gemma 4 en L0": "Gemma\nen L0", "Gemma 4 en L4": "Gemma\nen L4", "Qwen SFT vi L4 (ĐK B)": "SFT\nvi L4",
         "Revision (10 ký tự đầu)": "Revision"}


def rows(k):
    return [SHORT.get(h, h) for h in DATA[k][0]], DATA[k][1:]


def build(media):
    c = Chapter("A", [f"_Toc{i}" for i in range(72, 81)], media)
    H, P, B, T = c.H, c.P, c.B, c.T

    H(1, "PHỤ LỤC")
    H(2, "PHỤ LỤC A. PROMPT VÀ VÍ DỤ VẾT PHẢN HỒI")
    H(3, "A.1. Prompt ở Điều kiện A")
    P("Tin nhắn hệ thống, dùng chung cho mọi mô hình:", keep_next=True)
    c.CODE(box_text(0))
    P("Tin nhắn người dùng ở chế độ zero-shot:", keep_next=True)
    c.CODE(box_text(1))
    P("Tin nhắn người dùng ở chế độ few-shot (3 ví dụ ngẫu nhiên). Lược đồ được đặt lên đầu để tận dụng bộ nhớ đệm "
      "tiền tố của vLLM:", keep_next=True)
    c.CODE(box_text(2))

    H(3, "A.2. Prompt ở Điều kiện B")
    P("Ở Điều kiện B (Qwen-SFT và mốc so sánh), tin nhắn hệ thống bỏ câu “The question may be in Vietnamese;”, "
      "và tin nhắn người dùng có thêm khối mô tả cột cùng dòng kiến thức ngoài luôn hiện diện:", keep_next=True)
    c.CODE(box_text(3))

    H(3, "A.3. Thông điệp của các cấu hình")
    P("Mọi thông điệp đều tất định, không dùng thêm mô hình và không đọc SQL chuẩn. Cấu hình tự xem lại gửi cùng "
      "một lời nhắc rà soát cho mọi câu, không kèm kết quả chạy:", keep_next=True)
    c.CODE(box_text(4))
    P("Các cấu hình PHTT dựng thông điệp theo trạng thái của lần chạy. Cấu hình + báo lỗi/rỗng gửi phần mô tả "
      "trạng thái; + gợi ý giá trị thêm khối gợi ý giá trị; PHTT đầy đủ thêm khối gợi ý lược đồ:")
    B("Khi lỗi: “I executed your query on the database and it failed: <lỗi SQLite>”, kèm khối gợi ý lược đồ nếu lỗi "
      "liên quan đến tên, rồi yêu cầu sửa câu SQL.",
      "Khi quá hạn: “I executed your query on the database and it did not finish within 30 seconds. Write a more "
      "efficient query.”",
      "Khi rỗng hoặc toàn NULL: “It ran but returned 0 rows.” (hoặc “returned only NULL”), kèm khối gợi ý giá trị "
      "nếu có, rồi yêu cầu kiểm tra giá trị lọc và phép nối, cho phép giữ nguyên câu cũ nếu chắc chắn đáp án rỗng.")

    H(3, "A.4. Hai vết phản hồi trên tập kiểm tra")
    P("Hai ví dụ dưới đây lấy từ nhật ký của Qwen2.5-Coder-7B với PHTT đầy đủ trên tập kiểm tra, trong đợt chạy "
      "với prompt chưa có mô tả cột.")
    P("**Ví dụ 1: gợi ý giá trị** (bird-dev-00011, california_schools). Câu hỏi: “Đối với trường có điểm trung bình "
      "cao nhất trong bài kiểm tra SAT ở môn Reading, số lượng FRPM cho học sinh từ 5 đến 17 tuổi là bao nhiêu?”. "
      "Lần thử đầu trả về 0 dòng vì cột rtype không lưu chuỗi 'Reading':", keep_next=True)
    c.CODE(box_text(6))
    P("Thông điệp phản hồi gửi lại mô hình:", keep_next=True)
    c.CODE(box_text(7))
    P("Lần thử thứ hai chạy được, trả về 1 dòng và khớp SQL chuẩn:", keep_next=True)
    c.CODE(box_text(8))
    P("**Ví dụ 2: gợi ý lược đồ** (bird-dev-00012, california_schools). Câu hỏi: “Vui lòng liệt kê các mã trường có "
      "tổng số học sinh vượt quá 500.”, với kiến thức ngoài cho biết tổng số học sinh là `Enrollment (K-12)` + "
      "`Enrollment (Ages 5-17)`. Ở lần thử đầu, mô hình tự thay khoảng trắng và dấu ngoặc bằng dấu gạch dưới:",
      keep_next=True)
    c.CODE(box_text(9))
    P("Thông điệp phản hồi gửi lại mô hình:", keep_next=True)
    c.CODE(box_text(10))
    P("Lần thử thứ hai chạy được và khớp SQL chuẩn:", keep_next=True)
    c.CODE(box_text(11))

    H(2, "PHỤ LỤC B. CẤU HÌNH 12 MÔ HÌNH ỨNG VIÊN")
    P("Cả 12 mô hình được ghim phiên bản trọng số, chạy bằng vLLM 0.34.0 (bf16) trên một GPU NVIDIA L4 24 GB, giải "
      "mã tham lam với tối đa 1.024 token và tắt chế độ suy nghĩ ở mọi mô hình có hỗ trợ.")
    header, body = rows(12)
    T("models", "Cấu hình phục vụ vLLM của 12 mô hình ứng viên", header, body,
      [1400, 2150, 1350, 850, 2100, 2100], "lllcll", num="B.1", sz=18)

    H(2, "PHỤ LỤC C. KẾT QUẢ Ở ĐIỀU KIỆN A VÀ KẾT QUẢ CHI TIẾT TRÊN TẬP KIỂM TRA")
    P("Trước khi có đầu vào D, hai mô hình gốc được đánh giá trên tập kiểm tra ở Điều kiện A (prompt không có mô tả "
      "cột, vLLM bf16 trên L4, giới hạn 30 giây) theo thang thông tin L0–L4: L0 là zero-shot; L1 gọi lại mọi câu với "
      "lời nhắc tự xem lại; L2 gọi lại chỉ những câu lỗi, rỗng hoặc toàn NULL với cùng lời nhắc; L3 báo cho mô hình "
      "biết câu đó có vấn đề mà không nêu chi tiết; L4 là PHTT cơ bản (lỗi SQLite, gợi ý giá trị, gợi ý lược đồ). "
      "Qwen-SFT được đo cùng thang ở Điều kiện B. Bảng C.1 giữ lại các kết quả này; Bảng C.2 tóm tắt các kết quả phụ "
      "khác ở Điều kiện A. Các kết luận rút ra từ chúng trùng với kết quả chính ở mục 4.4: phần quyết định là nội "
      "dung thông điệp, few-shot không giúp, và câu hỏi tiếng Việt thấp hơn tiếng Anh.")
    T("ladder_a", "EX (%) trên tập kiểm tra theo thang thông tin L0–L4 (Điều kiện A và B)",
      ["Mô hình (điều kiện)", "L0", "L1", "L2", "L3", "L4", "L4 − L0", "Gọi/câu (L4)"],
      [["Qwen2.5-Coder-7B (A)", "47,59", "46,61\n(18/34)", "48,50\n(13/0)", "49,15\n(23/0)", "51,56\n(59/0)", "+3,97", "1,30"],
       ["Gemma 4 E4B (A)", "51,37", "53,46\n(58/24)", "53,26\n(31/0)", "54,63\n(50/0)", "56,58\n(84/0)", "+5,21", "1,24"],
       ["Qwen2.5-Coder-7B SFT (B)", "52,61", "51,76\n(8/21)", "52,80\n(3/0)", "52,80\n(3/0)", "56,13\n(54/0)", "+3,52", "1,21"]],
      [2450, 850, 950, 950, 950, 950, 950, 1021], "lcccccrc", num="C.1",
      notes="Trong ngoặc: số câu sửa đúng / số câu làm sai so với lần thử đầu trong cùng lượt chạy. Ở Điều kiện A, "
            "L0 là một lượt chạy zero-shot riêng. L1 tốn 2,10–2,28 lần gọi mỗi câu; L2–L4 tốn 1,19–1,30.")
    T("other_a", "Các kết quả phụ trên tập kiểm tra ở Điều kiện A, EX (%)",
      ["So sánh", "Qwen2.5-Coder-7B", "Gemma 4 E4B"],
      [["Few-shot (3 ví dụ ngẫu nhiên) / L0", "44,78 / 47,59 (p = 0,005)", "48,57 / 51,37 (p = 0,004)"],
       ["Few-shot + L4 / L4", "50,72 / 51,56 (p = 0,39)", "55,80 / 56,58 (p = 0,43)"],
       ["Tiếng Anh / tiếng Việt, L0", "52,80 / 47,59", "54,56 / 51,37"],
       ["Tiếng Anh / tiếng Việt, L4", "57,30 / 51,56", "59,52 / 56,58"],
       ["L4 chỉ báo lỗi/rỗng, so với L0 (cùng phiên)", "+2,74 điểm", "+3,85 điểm"],
       ["Thêm gợi ý giá trị (cùng phiên)", "+1,04 điểm (p = 0,002)", "+1,17 điểm (p = 0,003)"],
       ["Thêm gợi ý lược đồ (cùng phiên)", "khoảng +0,5 điểm (p = 0,077)", "khoảng +0,5 điểm (p = 0,057)"]],
      [3600, 2735, 2735], "lcc", num="C.2")
    P("Các bảng C.3–C.5 phân rã EX (%) trên 1.534 câu của tập kiểm tra ở Điều kiện A. “Qwen” và “Gemma” là "
      "Qwen2.5-Coder-7B và Gemma 4 E4B với câu hỏi tiếng Việt (vi) hoặc tiếng Anh gốc (en); cột “SFT” là Qwen-SFT với "
      "L4, thuộc Điều kiện B. Ở các bảng này, L0 là lượt chạy zero-shot riêng. Phân rã theo độ khó và theo loại câu "
      "SQL với đầu vào D ở mục 4.5.2 và 4.6.1.")
    widths = [1600, 600] + [763] * 9
    header, body = rows(13)
    T("sql_class", "EX (%) theo loại câu SQL trên tập kiểm tra (Điều kiện A, B)", header, body, widths, "l" + "c" * 10,
      num="C.3", sz=18, bold_rows=(len(body) - 1,))
    header, body = rows(14)
    T("db", "EX (%) theo cơ sở dữ liệu trên tập kiểm tra (Điều kiện A, B)", header, body, widths, "l" + "c" * 10,
      num="C.4", sz=18)
    header, body = rows(15)
    T("difficulty", "EX (%) theo độ khó trên tập kiểm tra (Điều kiện A, B)", header, body, widths, "l" + "c" * 10,
      num="C.5", sz=18)

    H(2, "PHỤ LỤC D. CÁC CÂU BỊ LOẠI KHỎI TẬP NGUỒN VIBIRD-TRAIN VÀ DỮ LIỆU SFT")
    P("Mọi bước loại câu chỉ áp dụng trên tập nguồn ViBIRD-train; tập kiểm tra giữ nguyên. Danh sách từng câu và lý do được lưu trong "
      "kho mã nguồn (splits/vibird_train.json và tệp loại trừ của dữ liệu SFT).")
    header, body = rows(16)
    T("split", "Các câu bị loại khi chia tập nguồn ViBIRD-train thành tập kiểm định và tập huấn luyện", header, body,
      [3000, 900, 1300, 3871], "lccl", num="D.1", bold_rows=(len(body) - 1,))
    header, body = rows(17)
    T("sft", "Các câu bị loại thêm khi đóng gói dữ liệu SFT", header, body,
      [2400, 5500, 1171], "llc", num="D.2", bold_rows=(len(body) - 1,))
    return c
