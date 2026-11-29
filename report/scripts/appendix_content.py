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

    H(2, "PHỤ LỤC C. KẾT QUẢ CHI TIẾT TRÊN TẬP KIỂM TRA")
    P("Các bảng dưới đây phân rã EX (%) trên 1.534 câu của tập kiểm tra. “Qwen” và “Gemma” là Qwen2.5-Coder-7B và Gemma 4 "
      "E4B với câu hỏi tiếng Việt (vi) hoặc tiếng Anh gốc (en), thuộc Điều kiện A; cột “SFT” là Qwen-SFT với L4, "
      "thuộc Điều kiện B. Ở các bảng này, L0 là lượt chạy zero-shot riêng, nên số liệu theo độ khó có "
      "thể lệch nhẹ so với Hình 4.8, nơi L0 là lần thử đầu trong chính lượt chạy L4.")
    widths = [1600, 600] + [763] * 9
    header, body = rows(13)
    T("sql_class", "EX (%) theo loại câu SQL trên tập kiểm tra", header, body, widths, "l" + "c" * 10,
      num="C.1", sz=18, bold_rows=(len(body) - 1,))
    header, body = rows(14)
    T("db", "EX (%) theo cơ sở dữ liệu trên tập kiểm tra", header, body, widths, "l" + "c" * 10, num="C.2", sz=18)
    header, body = rows(15)
    T("difficulty", "EX (%) theo độ khó trên tập kiểm tra", header, body, widths, "l" + "c" * 10, num="C.3", sz=18)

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
