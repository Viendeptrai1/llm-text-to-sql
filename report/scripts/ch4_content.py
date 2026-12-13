"""Chapter 4, shortened. Numbers come from outputs/ via the notebooks."""

from pathlib import Path

from doc import Chapter

REPO = Path(__file__).resolve().parents[2]
FIG = REPO / "report" / "hinh"


def build(media):
    c = Chapter(4, [f"_Toc{i}" for i in (*range(37, 63), *range(110, 120))], media)
    H, P, B, T, F = c.H, c.P, c.B, c.T, c.F

    H(1, "CHƯƠNG 4: THỰC NGHIỆM VÀ ĐÁNH GIÁ")
    P("Chương này trình bày thiết lập thực nghiệm (mục 4.1), các lựa chọn trên tập kiểm định (mục 4.2), kết quả của "
      "bốn cấu hình zero-shot, PHTT, SFT và SFT + PHTT trên tập kiểm tra (mục 4.3), phân tích lỗi (mục 4.4) và thảo "
      "luận (mục 4.5). Mọi lựa chọn được làm trên tập kiểm định, tập kiểm tra chỉ dùng để báo cáo.")

    # 4.1 --------------------------------------------------------------
    H(2, "4.1. THIẾT LẬP THỰC NGHIỆM")
    P("Thực nghiệm dùng hai thiết lập (Bảng {T:conditions}). Điều kiện A, với prompt chưa có mô tả cột, chỉ dùng cho "
      "giai đoạn sàng lọc trên tập kiểm định, và kết quả của nó trên tập kiểm tra nằm ở Phụ lục C. Mọi kết quả còn lại, "
      "kể cả của mô hình SFT, dùng đầu vào D (mục 3.4) trên cùng một hạ tầng vLLM. Báo cáo chỉ so sánh trong cùng một "
      "thiết lập.")
    T("conditions", "Các thiết lập đo",
      ["Thành phần", "Điều kiện A (sàng lọc)", "Đầu vào D (kết quả chính)"],
      [["Dùng cho", "Chọn mô hình, thiết kế phản hồi ban đầu, few-shot trên tập kiểm định",
        "Chọn thành phần cuối của PHTT, checkpoint và α trên tập kiểm định. Mọi kết quả của mô hình gốc và mô "
        "hình SFT trên tập kiểm tra"],
       ["Phục vụ mô hình", "vLLM 0.34.0, bf16, NVIDIA L4", "vLLM 0.34.0, bf16, NVIDIA L40S. Adapter LoRA nạp "
        "cạnh mô hình gốc"],
       ["Mô tả cột trong prompt", "Không", "Có, toàn bộ"],
       ["Giới hạn chạy SQL", "30 giây", "30 giây trong vòng sửa. Khi chấm trên tập kiểm tra, SQL của mô hình được "
        "300 giây, SQL chuẩn không giới hạn"]],
      [2000, 3200, 3871], "lll")
    P("Mọi lượt chạy dùng giải mã tham lam, tối đa 1.024 token sinh, tắt chế độ suy nghĩ và ghim phiên bản trọng "
      "số. Không prompt nào bị cắt. vLLM gom batch động nên hai lần chạy độc lập có thể lệch 0,3–0,4 điểm EX, vì vậy "
      "số câu sửa đúng và làm sai luôn được tính so với lần thử đầu của chính lượt chạy đó.")
    P("Kết quả trên tập kiểm định được chấm như lúc chạy, với giới hạn 30 giây cho cả hai câu SQL. Kết quả trên tập "
      "kiểm tra được chấm lại theo mục 3.3. Việc này chỉ đổi kết quả của hai câu: bird-dev-00702 (SQL chuẩn chạy 456 "
      "giây, EX tăng 0,07 điểm ở những lượt trả lời đúng câu này) và một câu ở lượt few-shot của Gemma, có SQL của "
      "mô hình từng bị tính quá hạn nay chạy xong trong 13 giây.")

    # 4.2 --------------------------------------------------------------
    H(2, "4.2. CÁC LỰA CHỌN TRÊN TẬP KIỂM ĐỊNH")
    P("Trước khi chạy tập kiểm tra, nhóm chốt trên tập kiểm định: mô hình (mục 4.2.1), cấu hình phản hồi thực thi "
      "(mục 4.2.2 và 4.2.3) và checkpoint của SFT (mục 4.2.4).")
    H(3, "4.2.1. Chọn mô hình")
    P("Nhóm đánh giá zero-shot 12 mô hình mở cỡ tối đa khoảng 10 tỉ tham số, phát hành 2024–2026, trên 551 câu "
      "của tập kiểm định ở Điều kiện A (Bảng {T:models}, Hình {F:models}). Llama 3.1 8B được thay bằng Olmo 3 7B vì kho trọng "
      "số bị giới hạn truy cập. Cấu hình phục vụ từng mô hình nằm ở Phụ lục B.")
    T("models", "EX zero-shot của 12 mô hình ứng viên trên tập kiểm định",
      ["#", "Mô hình", "Hãng", "Năm", "Tham số", "EX (%)", "SQL chạy được (%)"],
      [["1", "Qwen2.5-Coder-7B-Instruct", "Alibaba", "2024", "7,6B", "58,80", "92,2"],
       ["2", "Gemma 4 E4B-it", "Google", "2026", "8,0B (4,5B hiệu dụng)", "54,08", "96,2"],
       ["3", "Qwen3.5-9B", "Alibaba", "2026", "9,7B", "52,81", "93,3"],
       ["4", "Qwen3-8B", "Alibaba", "2025", "8,2B", "45,01", "89,7"],
       ["5", "Seed-Coder-8B-Instruct", "ByteDance", "2025", "8,2B", "41,20", "90,6"],
       ["6", "Gemma 2 9B-it", "Google", "2024", "9,2B", "39,56", "77,7"],
       ["7", "Ministral 3 8B Instruct", "Mistral AI", "2025", "8,9B", "38,11", "83,8"],
       ["8", "Granite 4.2 8B", "IBM", "2026", "8,8B", "37,39", "89,7"],
       ["8", "Nemotron Nano 9B v2", "NVIDIA", "2025", "8,9B", "37,39", "80,0"],
       ["10", "EXAONE 3.5 7.8B", "LG AI Research", "2024", "7,8B", "31,22", "77,0"],
       ["11", "Olmo 3 7B Instruct", "AI2", "2025", "7,3B", "24,14", "67,0"],
       ["12", "Phi-4-mini-instruct", "Microsoft", "2025", "3,8B", "22,87", "70,2"]],
      [450, 2700, 1350, 700, 1700, 900, 1271], "clllcrr",
      notes="Ghi chú: lúc chạy, tập kiểm định có 560 câu. EX được tính lại trên 551 câu sau khi loại 9 câu SQL chuẩn lọc sai "
            "dạng giá trị (thứ hạng ba mô hình đầu không đổi).",
      bold_rows=(0, 1))
    F("models", FIG / "hinh-4-1-chon-mo-hinh-tune.png", "EX zero-shot của 12 mô hình trên tập kiểm định", width_cm=13.5)
    P("Ba mô hình đầu bỏ xa phần còn lại khoảng 8 điểm. Theo kiểm định McNemar, Qwen2.5-Coder-7B hơn Gemma 4 E4B "
      "(72 câu chỉ Qwen đúng so với 46 câu chỉ Gemma đúng, p = 0,021) và hơn Qwen3.5-9B (p = 0,003), còn Gemma và "
      "Qwen3.5-9B không khác biệt có ý nghĩa (p = 0,53). Mô hình mới hơn chưa chắc tốt hơn: Qwen3-8B thấp hơn "
      "Qwen2.5-Coder-7B 13,8 điểm. Nhóm chọn Qwen2.5-Coder-7B làm mô hình chính và Gemma 4 E4B làm mô hình thứ "
      "hai, khác hãng và khác thế hệ, để kiểm tra phản hồi thực thi có hiệu quả trên nhiều họ mô hình hay không.")

    H(3, "4.2.2. Điều kiện kích hoạt, gợi ý và số vòng (Điều kiện A)")
    P("Nhờ tính chất suy ra cấu hình con (mục 3.5.4), chỉ cần một lần chạy ở cấu hình rộng nhất để có kết quả "
      "của mọi mức kích hoạt và số vòng nhỏ hơn. Bảng {T:design} và Hình {F:design} so sánh các mức kích hoạt, "
      "tác dụng của gợi ý giá trị và số vòng sửa.")
    T("design", "EX (%) trên tập kiểm định theo điều kiện kích hoạt và gợi ý giá trị (tối đa 2 vòng)",
      ["Cấu hình", "Qwen2.5-Coder-7B", "Gemma 4 E4B", "Lần gọi / câu"],
      [["Lần thử đầu (không phản hồi)", "58,44", "53,90", "1,00"],
       ["Kích hoạt khi lỗi (error)", "60,44 (11/0)", "55,54 (9/0)", "1,05–1,10"],
       ["Thêm rỗng/NULL (empty), không gợi ý", "60,62 (11/0)", "56,99 (16/0)", "1,18–1,21"],
       ["empty + gợi ý giá trị", "60,98 (15/1)", "57,89 (22/0)", "1,19–1,20"],
       ["Mọi câu (always) + gợi ý giá trị", "59,17 (18/14)", "57,53 (31/11)", "2,15–2,43"]],
      [3600, 1900, 1900, 1671], "lccc",
      notes="Trong ngoặc: số câu sửa đúng / số câu làm sai so với lần thử đầu của cùng lượt chạy.",
      bold_rows=(3,))
    F("design", FIG / "hinh-4-2-thiet-ke-phan-hoi-tune.png",
      "EX trên tập kiểm định theo cấu hình phản hồi (trái) và theo số vòng sửa tối đa (phải)")
    B("Kích hoạt khi lỗi tăng 1,6–2,0 điểm và không làm sai câu nào.",
      "Mở rộng sang kết quả rỗng hoặc toàn NULL kèm gợi ý giá trị cho EX cao nhất ở cả hai mô hình "
      "(p < 0,001 so với lần thử đầu), với khoảng 1,2 lần gọi mỗi câu.",
      "Phản hồi cả câu đã chạy ra dữ liệu (always) tốn hơn gấp đôi lượt gọi và làm sai 11–14 câu vốn đúng, "
      "nên kém mức empty.")
    P("Về số vòng, vòng sửa thứ nhất mang lại phần lớn mức tăng (+2,18 điểm ở Qwen, +3,27 điểm ở Gemma), vòng "
      "thứ hai thêm 0,36–0,72 điểm, còn vòng thứ ba và thứ tư thêm không quá 0,18 điểm. Cấu hình chốt dùng tối đa "
      "2 vòng.")
    P("Sau bước này, lỗi còn nhiều nhất ở Qwen là sai tên cột (28 câu). Nhóm bổ sung gợi ý lược đồ và chạy song "
      "song hai phiên bản trong cùng một phiên máy. Trên Qwen, gợi ý lược đồ nâng EX từ 60,80% lên 62,43% (9 câu "
      "sửa thêm, không câu nào bị làm sai, p = 0,004). Trên Gemma, vốn ít viết sai tên cột, kết quả gần như "
      "không đổi (57,89% và 57,71%, p = 1,00). Mốc 60,80% của Qwen thấp hơn 60,98% ở Bảng {T:design} vì đây là "
      "lượt chạy lại trong phiên mới (mục 4.1). Cấu hình chốt ở giai đoạn này, gọi là **PHTT cơ bản**, gồm kích "
      "hoạt empty, gợi ý giá trị, gợi ý lược đồ và tối đa 2 vòng (cột cuối của Hình {F:design}).")
    P("Bước này cũng làm lộ ra lỗi trong dữ liệu. Ở phiên bản tập kiểm định cũ (560 câu), 17/18 trường hợp gợi ý giá "
      "trị bị tính “làm sai” rơi vào 9 câu có SQL chuẩn lọc sai dạng giá trị. Mô hình đã truy vấn đúng dữ liệu thật, "
      "nhưng EX lại thưởng cho kết quả rỗng của SQL chuẩn. Phát hiện này dẫn tới bước kiểm tra SQL chuẩn ở mục 3.2.2.")
    P("Cũng trên tập kiểm định, nhóm thử ba cấu hình few-shot. Không cấu hình nào vượt zero-shot, và chọn ví dụ gần "
      "nhất theo TF-IDF còn làm Qwen giảm 4,35–4,72 điểm (p < 0,05). Cấu hình ba ví dụ ngẫu nhiên (random-k3) được "
      "giữ làm đại diện few-shot khi chạy trên tập kiểm tra.")

    H(3, "4.2.3. Kết quả đáng ngờ và chẩn đoán nguyên nhân (đầu vào D)")
    P("PHTT cơ bản không động tới câu chạy ra dữ liệu, mà đây là nhóm sai lớn nhất. Trước khi gọi mô hình, nhóm đo "
      "trên các lần thử đầu đã có của tập kiểm định xem mỗi dấu hiệu đáng ngờ gắn cờ bao nhiêu câu sai và bao nhiêu "
      "câu đúng (Bảng {T:suspect}). Phép đo này chỉ chạy lại SQL trên cơ sở dữ liệu, không cần mô hình.")
    T("suspect", "Số câu bị gắn cờ theo từng dấu hiệu đáng ngờ trên tập kiểm định (lần thử đầu, Điều kiện A)",
      ["Dấu hiệu", "Qwen: câu sai / câu đúng", "Gemma: câu sai / câu đúng"],
      [["Kết quả chỉ là một số 0", "22 / 3", "34 / 2"],
       ["Lọc theo hằng chuỗi tiếng Việt không có trong cột", "1 / 0", "3 / 0"],
       ["Phép chia số nguyên làm tròn kết quả", "0 / 0", "0 / 0"]],
      [4300, 2400, 2371], "lcc",
      notes="Tính trên 469 (Qwen) và 475 (Gemma) lần thử đầu có trạng thái ok.")
    P("Hai dấu hiệu đầu gắn cờ câu sai nhiều gấp 7–17 lần câu đúng nên được giữ, còn dấu hiệu thứ ba không gắn cờ câu "
      "nào nên bị bỏ. Sau đó nhóm chạy bốn cấu hình trên tập kiểm định với đầu vào D, trên cùng hạ tầng sẽ dùng cho "
      "tập kiểm tra (Bảng {T:final_tune}).")
    T("final_tune", "Hai thành phần cuối của PHTT trên tập kiểm định (đầu vào D)",
      ["Cấu hình", "Qwen: EX (%)", "Gemma: EX (%)", "Lần gọi / câu"],
      [["PHTT cơ bản", "61,89", "57,53", "1,19–1,20"],
       ["+ Chẩn đoán", "61,71 (+2/−3)", "57,35 (+2/−3)", "1,19"],
       ["+ Kết quả đáng ngờ", "63,52 (+11/−2)", "60,25 (+18/−3)", "1,24–1,28"],
       ["+ Kết quả đáng ngờ + Chẩn đoán (PHTT)", "64,07 (+12/−0)", "60,07 (+19/−5)", "1,25–1,29"]],
      [3800, 1800, 1800, 1671], "lccc",
      notes="Trong ngoặc: số câu đúng thêm / sai thêm so với PHTT cơ bản. Lần thử đầu của các lượt: 57,53–58,26% "
            "(Qwen), 52,99–53,36% (Gemma).", bold_rows=(3,))
    P("Kiểm tra kết quả đáng ngờ mang lại toàn bộ mức tăng: +1,63 điểm ở Qwen (p = 0,022) và +2,72 điểm ở Gemma "
      "(p = 0,001). Chẩn đoán nguyên nhân không làm EX thay đổi có ý nghĩa (p ≥ 0,38), nhưng vẫn được giữ vì gần như "
      "không tốn thêm (khoảng 15 token mỗi thông điệp, dưới 1% tổng token) và mã nguyên nhân là căn cứ cho phân tích "
      "lỗi ở mục 4.4.1. Cấu hình cuối này được gọi là **PHTT**.")

    H(3, "4.2.4. Huấn luyện và chọn checkpoint SFT")
    P("Hai mô hình được huấn luyện với cùng công thức (mục 3.7.1), mỗi mô hình 2 epoch (1.022 bước cập nhật) trên "
      "một GPU A100 80 GB: Qwen mất 4,92 giờ, Gemma mất 8,04 giờ, bộ nhớ cấp phát đỉnh khoảng 24,4–24,6 GiB. Loss "
      "trên tập kiểm định chạm đáy sớm (bước 100 ở Qwen, bước 300 ở Gemma) rồi tăng nhẹ (Hình {F:loss}), nhưng EX "
      "trên tập kiểm định không đi theo loss. Ở Gemma, checkpoint cuối có loss cao hơn mà EX cao hơn 2,36 điểm "
      "(Bảng {T:ckpt}). Vì vậy checkpoint và hệ số α được chọn theo EX (mục 3.7.2) và cố định trước khi chạy trên "
      "tập kiểm tra.")
    F("loss", FIG / "hinh-4-5-loss-sft.png", "Loss trên dữ liệu SFT và tập kiểm định theo bước cập nhật")
    T("ckpt", "EX (%) trên tập kiểm định khi chọn checkpoint và hệ số α",
      ["Mô hình", "Gốc (zero-shot)", "Bước 511", "Bước 1.022", "Cấu hình chọn"],
      [["Qwen2.5-Coder-7B", "58,26", "64,25", "64,07", "Bước 511, α = 32 (64,43)"],
       ["Gemma 4 E4B", "53,18", "56,62", "58,98", "Bước 1.022, α = 16 (60,44)"]],
      [2300, 1600, 1300, 1300, 2571], "lcccl",
      notes="Cột gốc là lần thử đầu của lượt PHTT trên tập kiểm định. Hai cột checkpoint dùng α = 32, cột cuối là EX "
            "của cấu hình chọn trong lượt so sánh α (mục 3.7.2).")

    # 4.4 --------------------------------------------------------------
    H(2, "4.3. KẾT QUẢ TRÊN TẬP KIỂM TRA")
    P("Mọi kết quả trong mục này được đo trên đủ 1.534 câu của tập kiểm tra, không thiếu dự đoán nào, với đầu vào D "
      "và cách chấm ở mục 3.3.")
    H(3, "4.3.1. Bảng kết quả chính")
    P("Bảng {T:main} và Hình {F:methods} so sánh bốn cấu hình trên hai mô hình: zero-shot, PHTT, SFT và SFT + PHTT. Mỗi mô hình chỉ "
      "cần hai lượt chạy: lần thử đầu của lượt PHTT là câu trả lời zero-shot, lần thử đầu của lượt SFT + PHTT là "
      "câu trả lời của mô hình SFT (mục 3.7.2). Bảng {T:pairs} so từng cặp cấu hình trên cùng câu hỏi.")
    T("main", "EX và Soft F1 (%) của bốn cấu hình trên tập kiểm tra",
      ["Cấu hình", "Qwen: EX", "Qwen: Soft F1", "Gemma: EX", "Gemma: Soft F1", "Lần gọi / câu"],
      [["Zero-shot", "46,28", "49,38", "54,24", "56,88", "1,00"],
       ["PHTT", "52,28", "56,20", "61,54", "65,08", "1,27–1,36"],
       ["SFT", "53,46", "56,12", "57,56", "59,85", "1,00"],
       ["SFT + PHTT", "58,02", "61,28", "63,89", "66,77", "1,22–1,25"]],
      [2700, 1450, 1250, 1450, 1250, 1171], "lccccc",
      notes="Khoảng tin cậy Wilson 95% của EX: zero-shot [43,80; 48,79] và [51,74; 56,72], SFT + PHTT "
            "[55,53; 60,46] và [61,45; 66,25] (Qwen và Gemma).",
      bold_rows=(3,))
    F("methods", FIG / "hinh-4-3a-so-sanh-bon-cau-hinh.png", "EX trên tập kiểm tra của bốn cấu hình", width_cm=14)
    T("pairs", "So sánh từng cặp cấu hình trên cùng câu hỏi của tập kiểm tra",
      ["So sánh", "Qwen: chênh EX", "Qwen: sửa đúng / làm sai", "Gemma: chênh EX", "Gemma: sửa đúng / làm sai"],
      [["PHTT so với zero-shot", "+6,00", "92 / 0", "+7,30", "112 / 0"],
       ["SFT so với zero-shot", "+7,18", "219 / 109", "+3,32", "126 / 75"],
       ["SFT + PHTT so với SFT", "+4,56", "70 / 0", "+6,32", "97 / 0"],
       ["SFT + PHTT so với PHTT", "+5,74", "206 / 118", "+2,35", "106 / 70"]],
      [2900, 1300, 1700, 1300, 1871], "lcccc",
      notes="Sửa đúng là số câu cấu hình thứ nhất đúng còn cấu hình thứ hai sai, làm sai là ngược lại. Mọi chênh lệch có "
            "ý nghĩa theo kiểm định McNemar chính xác (p ≤ 0,008).")
    P("Bảng cho bốn nhận xét.")
    B("**PHTT không làm sai câu nào, trên cả mô hình gốc lẫn mô hình SFT.** Trên mô hình gốc, PHTT tăng 6,00 điểm "
      "ở Qwen và 7,30 điểm ở Gemma. Trên mô hình SFT, PHTT vẫn tăng thêm 4,56 và 6,32 điểm. Lý do là vòng sửa chỉ "
      "chạm vào câu có dấu hiệu lỗi, mà gần như mọi câu như vậy đều đã sai từ đầu (mục 4.4.1).",
      "**SFT tăng EX nhưng không chọn lọc.** SFT tăng 7,18 điểm ở Qwen và 3,32 điểm ở Gemma, nhưng phần tăng là "
      "hiệu của hai dòng ngược chiều: Qwen-SFT trả lời đúng thêm 219 câu và làm sai 109 câu vốn đúng, còn Gemma-SFT "
      "đúng thêm 126 câu và làm sai 75 câu.",
      "**Hai hướng cộng được với nhau.** SFT + PHTT cao nhất ở cả hai mô hình: 58,02% ở Qwen và 63,89% ở Gemma, "
      "hơn PHTT trên mô hình gốc 5,74 và 2,35 điểm. Mức tăng của PHTT trên mô hình SFT nhỏ hơn trên mô hình gốc "
      "vì mô hình SFT ít câu có dấu hiệu lỗi hơn (mục 4.3.3).",
      "**Với Qwen, SFT một mình đã vượt PHTT** (53,46% so với 52,28%), còn với Gemma thì ngược lại (57,56% so với "
      "61,54%). Qwen gốc sai tên cột nhiều nên được SFT giúp nhiều, còn Gemma vốn đã tự sửa tốt nên được PHTT giúp "
      "nhiều (mục 4.4.1).")
    P("Soft F1 luôn cao hơn EX khoảng 2–4 điểm, nghĩa là phần lớn câu sai không gần đúng mà sai hẳn (mục 4.4.1). "
      "Riêng ở Qwen, SFT có EX cao hơn PHTT nhưng Soft F1 thấp hơn một chút (56,12 so với 56,20), vì câu PHTT sửa được "
      "thường là câu trước đó rỗng hoặc lỗi, tức Soft F1 bằng 0, nên mỗi câu sửa được nâng Soft F1 nhiều hơn.")

    H(3, "4.3.2. Đóng góp của từng thành phần phản hồi")
    P("Bảng {T:final} và Hình {F:final} trình bày thang cấu hình của mục 3.6.1 trên hai mô hình gốc. Mỗi cột cộng "
      "thêm một thành phần của phản hồi. Cột PHTT là cấu hình cuối, cột tự xem lại là đối chứng.")
    T("final", "EX và Soft F1 (%) của thang phản hồi trên tập kiểm tra (mô hình gốc)",
      ["Cấu hình", "Qwen: EX", "Qwen: Soft F1", "Gemma: EX", "Gemma: Soft F1", "Lần gọi / câu"],
      [["Zero-shot", "46,28", "49,38", "54,24", "56,88", "1,00"],
       ["+ Báo lỗi/rỗng", "48,70 (34/0)", "52,24", "57,89 (56/0)", "61,00", "1,23–1,29"],
       ["+ Gợi ý giá trị", "49,87 (57/0)", "53,73", "59,32 (79/0)", "62,67", "1,21–1,30"],
       ["+ Gợi ý lược đồ", "50,59 (71/0)", "54,57", "58,93 (73/0)", "62,32", "1,21–1,30"],
       ["+ Kết quả đáng ngờ", "52,15 (89/0)", "56,09", "61,34 (104/0)", "64,82", "1,26–1,36"],
       ["PHTT (+ Chẩn đoán)", "52,28 (92/0)", "56,20", "61,54 (112/0)", "65,08", "1,27–1,36"],
       ["Tự xem lại", "45,37 (16/29)", "48,41", "55,80 (45/21)", "58,38", "2,22–2,25"]],
      [2700, 1450, 1250, 1450, 1250, 1171], "lccccc",
      notes="Trong ngoặc: số câu sửa đúng / làm sai so với lần thử đầu của chính lượt chạy. Zero-shot là lần thử "
            "đầu của lượt PHTT.",
      bold_rows=(5,))
    F("final", FIG / "hinh-4-3-bang-cuoi-dev.png", "EX trên tập kiểm tra theo thang cấu hình phản hồi (mô hình gốc)")
    P("Tỷ lệ SQL chạy được tăng từ 88,20% lên 98,31% ở Qwen và từ 94,59% lên 99,35% ở Gemma. Đọc theo từng bậc "
      "của thang:")
    B("**Báo lỗi/rỗng** mang lại mức tăng lớn nhất: +2,42 điểm ở Qwen và +3,65 điểm ở Gemma.",
      "**Gợi ý giá trị** thêm 1,17 và 1,43 điểm.",
      "**Gợi ý lược đồ** thêm 0,72 điểm ở Qwen nhưng bớt 0,39 điểm ở Gemma, cả hai đều không có ý nghĩa thống kê "
      "(p = 0,06 và 0,11). Gemma ít khi viết sai tên cột nên ít được kích hoạt hơn.",
      "**Kết quả đáng ngờ** thêm 1,56 điểm ở Qwen và 2,41 điểm ở Gemma, mức tăng lớn thứ hai của thang, trên nhóm "
      "câu chạy ra dữ liệu mà các bậc trước không chạm tới.",
      "**Chẩn đoán nguyên nhân** thêm 0,13 và 0,20 điểm, không có ý nghĩa thống kê, khớp với kết quả trên tập kiểm "
      "định (mục 4.2.3).",
      "**Tự xem lại** tốn gần gấp đôi lượt gọi nhưng làm Qwen giảm 0,91 điểm và chỉ giúp Gemma 1,56 điểm, kém xa "
      "mọi cấu hình có thông tin thực thi. Phần quyết định là nội dung phản hồi, không phải việc được gọi thêm một "
      "lượt.")
    P("Mức tăng trên tập kiểm tra tương đương mức đã thấy trên tập kiểm định (+5,81 điểm ở Qwen và +6,90 điểm ở "
      "Gemma). Gemma vượt Qwen ở cả zero-shot và PHTT (p < 10^{−10}), ngược với thứ hạng trên tập kiểm định. Mục "
      "4.5.1 phân tích sự đảo chiều này.")

    H(3, "4.3.3. Tinh chỉnh LoRA và kết hợp với phản hồi thực thi")
    P("Trên tập kiểm tra, SFT tăng EX 7,18 điểm ở Qwen (46,28% → 53,46%) và 3,32 điểm ở Gemma (54,24% → 57,56%). "
      "SFT giảm mạnh lỗi thực thi. Số câu SQL lỗi hoặc quá hạn ở lần thử đầu giảm từ 181 xuống 87 ở Qwen (riêng lỗi "
      "sai tên cột từ 157 xuống 84) và từ 89 xuống 57 ở Gemma. Nhưng phần lớn câu được SFT làm đúng không phải câu "
      "lỗi. Trong 219 câu Qwen-SFT đúng thêm, 128 câu ở mô hình gốc đã chạy ra dữ liệu (ở Gemma là 74/126 câu), tức "
      "SFT sửa cả lỗi về nghĩa. Chuỗi tiếng Việt lọt vào câu SQL gần như "
      "biến mất (18 → 1 câu ở Qwen, 19 → 4 câu ở Gemma). Mức tăng không đều giữa các cơ sở dữ liệu. Ở Qwen, "
      "thrombosis_prediction tăng 22,09 điểm, debit_card_specializing 14,06 điểm, còn student_club giảm 0,63 điểm. "
      "Ở Gemma, thrombosis_prediction tăng 6,75 điểm còn financial giảm 4,72 điểm. Theo độ khó, SFT tăng ở cả ba "
      "nhóm của hai mô hình: +6,60, +9,70 và +2,76 điểm ở nhóm dễ, trung bình và khó của Qwen, và +2,70, +3,88 và "
      "+5,52 điểm ở Gemma.")
    P("Mức tăng của Gemma trên tập kiểm tra (+3,32 điểm) thấp hơn nhiều so với trên tập kiểm định (+7,26 điểm), còn ở "
      "Qwen hai mức gần nhau (+7,18 và +6,17 điểm). Hệ số α = 16 của Gemma được chọn trên tập kiểm định với cách "
      "biệt 1,27 điểm (7 câu), nên một phần lợi thế có thể không chuyển sang tập kiểm tra.")
    P("Áp dụng PHTT lên mô hình SFT, số câu kích hoạt vòng sửa giảm từ 419 xuống 311 ở Qwen và từ 309 xuống 268 ở "
      "Gemma, vì mô hình SFT ít viết câu lỗi hơn. PHTT sửa đúng 70 câu ở Qwen-SFT và 97 câu ở Gemma-SFT, không làm "
      "sai câu nào, với 1,25 và 1,22 lần gọi mỗi câu. Tỷ lệ sửa đúng trong nhóm được kích hoạt là 22,6% và 36,3%, "
      "gần như bằng trên mô hình gốc (22,0% và 36,5%): SFT không làm mô hình dùng phản hồi tốt hơn hay kém đi, mà "
      "chỉ làm giảm số câu cần sửa.")

    H(3, "4.3.4. So sánh với few-shot")
    F("fewshot", FIG / "hinh-4-4-fewshot-dev.png", "EX trên tập kiểm tra của few-shot (3 ví dụ ngẫu nhiên) và PHTT cơ bản",
      width_cm=13.5)
    P("Few-shot không giúp Qwen (46,61% so với 46,28% của zero-shot, p = 0,79) và làm Gemma giảm 2,81 điểm "
      "(51,43% so với 54,24%, p = 0,002, Hình {F:fewshot}), trong khi tốn thêm 360–380 token mỗi câu. Kết quả này "
      "lặp lại kết luận ở Điều kiện A (Phụ lục C), vì ví dụ thuộc cơ sở dữ liệu khác không giúp mô hình bám lược đồ "
      "mục tiêu. Ghép few-shot với PHTT cơ bản cho Qwen 52,35%, cao hơn PHTT cơ bản 1,76 điểm nhưng chưa có ý nghĩa "
      "thống kê (p = 0,065) và ngang PHTT (52,28%). Ở Gemma, cấu hình ghép đạt 56,98%, thấp hơn PHTT cơ bản 1,95 "
      "điểm (p = 0,021). Few-shot vì vậy không đáng thêm vào phản hồi thực thi.")

    H(3, "4.3.5. Chi phí suy luận")
    T("cost", "Chi phí suy luận trung bình mỗi câu trên tập kiểm tra",
      ["Mô hình", "Cấu hình", "EX (%)", "Lần gọi / câu", "Token / câu (vào + ra)"],
      [["Qwen2.5-Coder-7B", "Zero-shot", "46,28", "1,00", "1.975"],
       ["", "Few-shot", "46,61", "1,00", "2.336"],
       ["", "PHTT", "52,28", "1,36", "2.756"],
       ["", "Tự xem lại", "45,37", "2,22", "4.669"],
       ["", "SFT", "53,46", "1,00", "1.972"],
       ["", "SFT + PHTT", "58,02", "1,25", "2.528"],
       ["Gemma 4 E4B", "Zero-shot", "54,24", "1,00", "2.137"],
       ["", "Few-shot", "51,43", "1,00", "2.516"],
       ["", "PHTT", "61,54", "1,27", "2.807"],
       ["", "Tự xem lại", "55,80", "2,25", "5.049"],
       ["", "SFT", "57,56", "1,00", "2.122"],
       ["", "SFT + PHTT", "63,89", "1,22", "2.650"]],
      [2900, 1600, 1300, 1600, 1671], "llccc",
      notes="Token đếm theo tokenizer của từng mô hình, cộng mọi lần gọi.")
    F("cost", FIG / "hinh-4-9-chi-phi.png", "EX theo số token mỗi câu: zero-shot, PHTT và tự xem lại (mô hình gốc)",
      width_cm=13.5)
    P("So với zero-shot, PHTT tăng tổng token 40% ở Qwen và 31% ở Gemma (Bảng {T:cost}, Hình {F:cost}), vì trung "
      "bình mỗi câu chỉ cần thêm 0,27–0,36 lượt gọi. Few-shot thêm token vào mọi câu (18%) mà không tăng EX. Tự xem "
      "lại tốn 2,4 lần token mà chỉ đổi EX −0,91 và +1,56 điểm. SFT không tốn thêm token lúc suy luận, vì adapter LoRA "
      "được vLLM nạp cạnh mô hình gốc và câu trả lời còn ngắn hơn một chút. SFT + PHTT tốn ít token hơn PHTT trên "
      "mô hình gốc (2.528 so với 2.756 ở Qwen, 2.650 so với 2.807 ở Gemma) vì ít câu cần sửa hơn. Đổi lại, SFT có "
      "chi phí huấn luyện một lần: 4,92 giờ (Qwen) và 8,04 giờ (Gemma) trên một GPU A100 80 GB.")

    # 4.4 --------------------------------------------------------------
    H(2, "4.4. PHÂN TÍCH LỖI")
    P("Mục này giải thích các kết quả trên theo loại lỗi. Trừ khi ghi khác, “lần thử đầu” là câu SQL đầu tiên trong "
      "chính lượt chạy PHTT, tức câu trả lời zero-shot.")
    H(3, "4.4.1. Phản hồi thực thi sửa được gì và còn sai ở đâu")
    P("Bảng {T:status} chia 1.534 câu của tập kiểm tra theo trạng thái lần thử đầu, còn Hình {F:repair} cho tỷ lệ PHTT "
      "sửa đúng trong từng nhóm.")
    T("status", "Trạng thái lần thử đầu và số câu PHTT sửa đúng trên tập kiểm tra (mô hình gốc)",
      ["Mô hình", "Đúng ngay", "Lỗi hoặc quá hạn", "Rỗng hoặc toàn NULL", "Đáng ngờ", "Chạy ra dữ liệu, không dấu hiệu",
       "PHTT sửa đúng", "EX sau PHTT (%)", "Trần (%)"],
      [["Qwen2.5-Coder-7B", "710", "181", "163", "74", "406", "92 (22,0%)", "52,28", "73,53"],
       ["Gemma 4 E4B", "832", "89", "155", "63", "395", "112 (36,5%)", "61,54", "74,25"]],
      [1800, 800, 900, 1000, 800, 1300, 1100, 900, 800], "lcccccccc",
      notes="Các nhóm sau cột “Đúng ngay” chỉ gồm câu sai ở lần thử đầu. Trong ngoặc: tỷ lệ sửa đúng trong nhóm "
            "được kích hoạt (lỗi, quá hạn, rỗng, toàn NULL, đáng ngờ). Trần: EX đạt được nếu mọi câu được kích hoạt "
            "đều được sửa đúng, tức giới hạn trên của mọi phương pháp chỉ kích hoạt theo tín hiệu thực thi.")
    F("repair", FIG / "hinh-4-6-sua-theo-trang-thai.png", "Tỷ lệ câu sai được PHTT sửa đúng theo trạng thái lần thử đầu",
      width_cm=13.5)
    P("**Lỗi im lặng đặt trần cho PHTT.** 406 câu ở Qwen và 395 câu ở Gemma (khoảng 26% tập kiểm tra) chạy ra dữ "
      "liệu sai mà không có dấu hiệu nào để vòng sửa bám vào. Dù sửa đúng mọi câu được kích hoạt, EX cũng chỉ đạt "
      "73,53% và 74,25%. Kiểm tra kết quả đáng ngờ đã nâng trần này thêm khoảng 4–5 điểm so với chỉ kích hoạt khi "
      "lỗi hoặc rỗng.")
    P("**PHTT an toàn nhưng còn xa trần.** PHTT không làm sai câu nào vì gần như mọi câu được kích hoạt đều đã sai "
      "từ đầu (418/419 câu ở Qwen, 307/309 ở Gemma) và quy tắc chọn câu nộp lùi về lần chạy được gần nhất. Số câu "
      "nộp cuối còn lỗi giảm từ 181 xuống 26 ở Qwen và từ 89 xuống 10 ở Gemma. Nhưng mô hình chỉ sửa đúng 22,0% (Qwen) "
      "và 36,5% (Gemma) số câu được kích hoạt, nên còn cách trần 21,25 và 12,71 điểm. Không câu quá hạn nào được "
      "sửa. Thêm vòng sửa không giúp (vòng thứ ba và thứ tư thêm tối đa 0,18 điểm, mục 4.2.2). Trên tập kiểm định, "
      "khoảng hai phần ba số câu sửa trượt kết thúc bằng một câu chạy ra dữ liệu nhưng vẫn sai, tức mô hình đã sửa lỗi "
      "mà thông điệp chỉ ra nhưng chọn sai ý. Nút thắt vì vậy là khả năng của mô hình, không phải khâu phát hiện câu "
      "sai, điều cũng khớp với việc thêm chẩn đoán nguyên nhân gần như không đổi EX.")
    P("**Gemma dùng phản hồi tốt hơn Qwen**, ở mọi trạng thái (Hình {F:repair}) và cả khi không có thông tin thực "
      "thi. Ở cấu hình tự xem lại, Qwen đổi SQL ở 289 câu: 29/79 câu đúng bị đổi thành sai, chỉ 8 câu chạy ra dữ liệu "
      "nhưng sai được sửa đúng. Gemma đổi SQL ở 326 câu: 21/100 câu đúng bị đổi thành sai, 23 câu chạy ra dữ liệu "
      "nhưng sai được sửa đúng. Nhận định của Huang et al. (2024) rằng mô hình khó tự sửa khi không có tín hiệu bên "
      "ngoài đúng với Qwen nhưng không hoàn toàn đúng với Gemma, nên khả năng tự sửa là thuộc tính của từng mô hình.")
    P("Bảng {T:wrong} phân rã các câu còn sai sau PHTT theo hình dạng kết quả so với đáp án chuẩn.")
    T("wrong", "Câu còn sai sau PHTT theo hình dạng kết quả trả về (tập kiểm tra, mô hình gốc)",
      ["Kết quả so với đáp án", "Qwen: không kích hoạt", "Qwen: kích hoạt, sửa trượt",
       "Gemma: không kích hoạt", "Gemma: kích hoạt, sửa trượt"],
      [["Không chạy được", "0", "26", "0", "10"],
       ["Rỗng", "0", "75", "0", "39"],
       ["Sai số cột", "87", "26", "73", "22"],
       ["Đúng số cột, sai số dòng", "120", "47", "126", "38"],
       ["Cùng kích thước, sai giá trị", "199", "152", "196", "86"],
       ["Tổng", "406", "326", "395", "195"]],
      [2900, 1550, 1550, 1550, 1521], "lcccc", bold_rows=(5,))
    P("Phân rã này cho thấy:")
    B("**Loại sai nhiều nhất là cùng kích thước nhưng sai giá trị** (48% số câu sai ở cả hai mô hình): câu trả lời "
      "đúng cấu trúc nhưng chọn nhầm thực thể, nhầm cột hoặc nhầm điều kiện. Đây là lỗi về nghĩa thuần túy.",
      "**Câu sai thường sai hẳn chứ không gần đúng.** Soft F1 trung bình của các câu sai chỉ là 8,6 ở Qwen và 10,2 "
      "ở Gemma. 79% câu sai của Qwen có Soft F1 bằng 0, chỉ khoảng 10% có Soft F1 từ 0,5 trở lên.",
      "**Sai số cột (15–16% số câu sai) một phần là sai hình thức**: mô hình trả thừa hoặc thiếu cột so với câu "
      "hỏi, mà EX của BIRD chấm chặt số và thứ tự cột.",
      "**Trong nhóm đã kích hoạt mà sửa trượt**, ba mã chẩn đoán chiếm phần lớn: sai tên cột (122 câu ở Qwen, 41 ở "
      "Gemma), điều kiện lọc không khớp (94 và 74) và kết quả là một số 0 (57 và 37). Qwen yếu rõ ở khâu ghép tên cột "
      "với lược đồ.")
    P("Theo loại câu SQL chuẩn, tỷ lệ sai cao nhất ở câu có truy vấn con lồng nhau (63,4% ở Qwen, 55,3% ở Gemma), "
      "câu GROUP BY (61,8% và 44,7%) và câu nối bảng có sắp xếp (60,0% và 45,0%), thấp nhất ở câu chỉ gộp (31,3% và "
      "32,7%) và câu chỉ lọc (39,5% và 27,7%). Tóm lại, phản hồi thực thi đã xử lý phần lớn lỗi mà thực thi phát hiện "
      "được, phần còn lại là lỗi hiểu câu hỏi, không để lại dấu vết trong cơ sở dữ liệu. Đây là lý do cần hướng thay "
      "đổi chính mô hình (mục 4.4.2).")

    H(3, "4.4.2. Tinh chỉnh thay đổi các nhóm lỗi như thế nào")
    P("Hình {F:budget} chia 1.534 câu của tập kiểm tra thành bốn nhóm như ở Bảng {T:status}, cho mô hình gốc và mô "
      "hình SFT. Ba nhóm đầu là mức EX cao nhất mà phương pháp kích hoạt theo tín hiệu thực thi có thể đạt, còn nhóm "
      "cuối, lỗi im lặng, nằm ngoài tầm của PHTT.")
    F("budget", FIG / "hinh-4-10-nhom-loi.png", "Bốn nhóm câu trên tập kiểm tra: mô hình gốc và mô hình SFT")
    P("SFT làm nhóm đúng ngay lần đầu lớn lên và nhóm có dấu hiệu lỗi nhỏ đi, nhưng tỷ lệ lỗi im lặng gần như "
      "không đổi: 26,47% → 26,34% ở Qwen và 25,75% → 25,03% ở Gemma. Trần của phương pháp kích hoạt theo tín hiệu thực "
      "thi vì vậy chỉ nhích từ khoảng 73,5–74,3% lên 73,7–75,0%. Bảng {T:transitions} cho thấy con số gần như "
      "không đổi này là kết quả của hai dòng ngược chiều.")
    T("transitions", "Nhóm của từng câu trước và sau SFT (tập kiểm tra)",
      ["Nhóm ở mô hình gốc", "Mô hình", "Đúng ngay", "PHTT sửa đúng", "Kích hoạt, sửa trượt", "Lỗi im lặng"],
      [["Đúng ngay", "Qwen", "601", "11", "27", "71"],
       ["", "Gemma", "757", "23", "8", "44"],
       ["PHTT sửa đúng", "Qwen", "41", "31", "10", "10"],
       ["", "Gemma", "36", "58", "13", "5"],
       ["Kích hoạt, sửa trượt", "Qwen", "66", "18", "169", "73"],
       ["", "Gemma", "22", "15", "123", "35"],
       ["Lỗi im lặng", "Qwen", "112", "10", "34", "250"],
       ["", "Gemma", "68", "1", "26", "300"]],
      [2300, 900, 1300, 1400, 1500, 1271], "llcccc",
      notes="Hàng là nhóm của câu ở mô hình gốc, cột là nhóm của cùng câu ở mô hình SFT. Đường chéo là số câu giữ "
            "nguyên nhóm.")
    B("**SFT sửa được một phần lỗi im lặng.** Trong 406 câu lỗi im lặng của Qwen gốc, Qwen-SFT trả lời "
      "đúng ngay 112 câu, ở Gemma là 68/395 câu. Đây là loại lỗi PHTT không chạm tới được, nên đúng là "
      "phần SFT đóng góp riêng.",
      "**SFT cũng tạo ra lỗi im lặng mới.** 71 câu Qwen gốc trả lời đúng ngay thành lỗi im lặng "
      "sau SFT, và 73 câu trước đây có dấu hiệu lỗi (vòng sửa kích hoạt nhưng sửa trượt) nay chạy ra "
      "một kết quả sai mà không còn dấu hiệu gì. Ở Gemma, hai con số này là 44 và 35 câu. Ở Qwen, số lỗi im lặng có cùng kích thước với đáp án nhưng sai giá trị tăng từ "
      "199 lên 227 câu. Nói cách khác, SFT dạy mô hình viết câu SQL "
      "chạy được với tên cột đúng, nhưng khi mô hình vẫn hiểu sai câu hỏi thì câu sai không còn báo lỗi nữa, và PHTT "
      "mất tín hiệu để sửa.",
      "**Mô hình sửa giỏi đến đâu thì vẫn vậy.** Nhóm kích hoạt nhưng sửa trượt thu hẹp (326 → 240 câu ở Qwen, "
      "195 → 170 câu ở Gemma) chủ yếu vì có ít câu được kích hoạt hơn, còn tỷ lệ sửa đúng trong nhóm được kích hoạt "
      "gần như không đổi (mục 4.3.3).")
    P("Kết hợp với Bảng {T:pairs}, hai hướng cải thiện khác nhau về cách tác động. PHTT là một bộ lọc an toàn vì chỉ "
      "đụng tới câu có dấu hiệu lỗi, nên không làm sai câu nào, nhưng không với tới lỗi im lặng. SFT thay đổi chính "
      "cách mô hình viết SQL cho mọi câu, nên sửa được cả lỗi có dấu hiệu lẫn lỗi im lặng, nhưng cũng làm sai 109 câu "
      "(Qwen) và 75 câu (Gemma) vốn đúng, phần lớn trong số đó thành lỗi im lặng. Vì hai hướng sửa những câu khác "
      "nhau, dùng cả hai cho kết quả cao nhất. Nhưng khoảng một phần tư tập kiểm tra vẫn là lỗi im lặng sau cả hai.")

    H(3, "4.4.3. Theo độ khó")
    F("difficulty", FIG / "hinh-4-7-do-kho.png", "EX trước và sau PHTT theo độ khó trên tập kiểm tra (đầu vào D)")
    P("PHTT tăng EX ở cả ba nhóm độ khó (Hình {F:difficulty}). Ở Qwen, mức tăng là +5,73 điểm ở nhóm dễ, +5,82 "
      "điểm ở nhóm trung bình và +8,28 điểm ở 145 câu khó, còn ở Gemma là +6,59, +8,62 và +7,59 điểm. Câu trung bình "
      "và khó thường dài, nhiều phép nối và nhiều điều kiện lọc chuỗi, nên dễ sai tên cột hoặc sai dạng giá trị, "
      "đúng loại lỗi mà các gợi ý nhắm tới. Kết quả theo loại câu SQL ở mục 4.4.1 và Phụ lục C.")

    H(3, "4.4.4. Khoảng cách tiếng Việt – tiếng Anh")
    F("language", FIG / "hinh-4-8-viet-anh.png",
      "EX với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra (đầu vào D, PHTT cơ bản)", width_cm=13.5)
    P("Chạy lại hai mô hình gốc với câu hỏi và kiến thức ngoài tiếng Anh gốc của BIRD trên cùng 1.534 câu, với PHTT "
      "cơ bản (cấu hình duy nhất đã chạy bằng tiếng Anh), cho thấy câu hỏi tiếng Việt thấp hơn 6,45 điểm ở "
      "zero-shot và 7,17 điểm sau PHTT cơ bản ở Qwen, 2,61 và 2,28 điểm ở Gemma (Hình {F:language}, p ≤ 0,013). "
      "Phản hồi tăng EX gần như nhau ở hai ngôn ngữ (tiếng Anh: +5,35 điểm ở Qwen, +4,43 điểm ở Gemma), nên không "
      "thu hẹp khoảng cách. So với Điều kiện A (5,21 và 3,13 điểm ở zero-shot, Phụ lục C), mô tả cột nới khoảng "
      "cách của Qwen và thu hẹp khoảng cách của Gemma. Gemma tiếng Việt sau PHTT (61,54%) đã vượt chính nó ở "
      "zero-shot tiếng Anh (56,78%).")
    P("Để biết phần chênh lệch nằm ở loại lỗi nào, nhóm dùng các lượt chạy ở Điều kiện A, trước khi có đầu vào D, "
      "với PHTT cơ bản (L4). Bảng {T:langstatus} so lần thử đầu của cùng mô hình khi câu hỏi bằng tiếng Việt và khi câu hỏi bằng tiếng Anh gốc.")
    T("langstatus", "Trạng thái lần thử đầu theo ngôn ngữ câu hỏi (tập kiểm tra, Điều kiện A)",
      ["Mô hình", "Ngôn ngữ", "Đúng", "Lỗi hoặc quá hạn", "Rỗng hoặc toàn NULL", "Chạy ra dữ liệu nhưng sai",
       "PHTT cơ bản sửa đúng / được kích hoạt"],
      [["Qwen2.5-Coder-7B", "Việt", "732", "172", "180", "450", "60 / 352 (17,0%)"],
       ["", "Anh", "810", "144", "142", "438", "70 / 286 (24,5%)"],
       ["", "Chênh lệch", "−78", "+28", "+38", "+12", ""],
       ["Gemma 4 E4B", "Việt", "785", "98", "173", "478", "84 / 271 (31,0%)"],
       ["", "Anh", "834", "76", "161", "463", "79 / 237 (33,3%)"],
       ["", "Chênh lệch", "−49", "+22", "+12", "+15", ""]],
      [1900, 1100, 800, 1100, 1150, 1250, 1771], "llccccc", bold_rows=(2, 5))
    P("Phần lớn số câu đúng bị mất khi chuyển sang tiếng Việt rơi vào nhóm lỗi hoặc rỗng: 66/78 câu (85%) ở Qwen "
      "và 34/49 câu (69%) ở Gemma. Nhóm chạy ra dữ liệu nhưng sai chỉ tăng 12–15 câu. Câu hỏi tiếng Việt vì vậy "
      "chủ yếu làm mô hình nối sai sang tên cột hoặc giá trị tiếng Anh, còn mức hiểu ý câu hỏi gần như ngang bản "
      "tiếng Anh. Dù đây đúng là loại lỗi phản hồi nhắm tới, khoảng cách vẫn không thu hẹp vì hai lý do: bản tiếng "
      "Anh cũng được sửa với tỷ lệ tương đương, và với Qwen, phản hồi kém hiệu quả hơn khi câu hỏi bằng tiếng Việt "
      "(17,0% so với 24,5%). Vì thế khoảng cách của Qwen nới từ 5,21 lên 5,74 điểm, còn ở Gemma, nơi hai tỷ lệ gần nhau, "
      "khoảng cách hẹp lại chút ít (3,13 xuống 2,87 điểm).")
    P("Một nguyên nhân dễ thấy nhưng chiếm phần nhỏ là chuỗi tiếng Việt lọt vào câu SQL, gặp ở 29 câu với Qwen "
      "(1,9%) và 26 câu với Gemma (1,7%). Có hai dạng:")
    B("**Nhãn đầu ra tiếng Việt**, chẳng hạn CASE WHEN label = '+' THEN 'Có' ELSE 'Không' END trong khi SQL chuẩn "
      "trả 'YES'/'NO'. Dạng này chiếm 21/29 câu ở Qwen. Về nội dung, câu trả lời không sai, nhưng EX chấm sai vì so khớp "
      "chuỗi.",
      "**Giá trị lọc bị dịch**, chẳng hạn A3 = 'Đông Bohemia' thay cho giá trị được lưu 'east Bohemia'. Dạng này "
      "chiếm 15/26 câu ở Gemma.")
    P("Trong 26/29 và 23/26 trường hợp, chuỗi tiếng Việt được chép từ câu hỏi hoặc kiến thức ngoài đã dịch. Có chỗ "
      "chính bản dịch đã đổi nghĩa: câu bird-dev-00090 dịch “east Bohemia” thành “Đông Bắc Bohemia”. Phản hồi thực "
      "thi gần như không cứu được nhóm này. Chỉ 8/29 và 10/26 câu được kích hoạt, vì truy vấn đếm trả về 0 hoặc nhãn "
      "CASE vẫn được xem là có dữ liệu. Sau phản hồi vẫn còn 26 và 17 câu chứa chuỗi tiếng Việt. Cùng các câu đó, "
      "bản tiếng Anh sau phản hồi đúng 10 câu ở mỗi mô hình, bản tiếng Việt chỉ đúng 3 câu (Qwen) và 6 câu (Gemma). "
      "Phần chênh này tương đương 0,3–0,5 điểm, chưa tới một phần mười khoảng cách Việt–Anh. Phát hiện này dẫn tới "
      "hai dấu hiệu đáng ngờ của PHTT (kết quả là một số 0, chuỗi tiếng Việt không có trong cột). Với đầu vào D, "
      "dấu hiệu chuỗi tiếng Việt chỉ còn kích hoạt 1 câu ở mỗi mô hình, vì mô tả cột giúp mô hình dùng đúng giá "
      "trị được lưu.")

    # 4.5 --------------------------------------------------------------
    H(2, "4.5. THẢO LUẬN")
    H(3, "4.5.1. Độ tin cậy của các lựa chọn trên tập kiểm định")
    P("Tập kiểm định được dùng cho hai loại quyết định, và hai loại này chuyển sang tập kiểm tra với mức độ khác nhau. Các quyết định "
      "về phương pháp, so trên cùng một mô hình, chuyển sang tập kiểm tra tốt. Mức tăng của PHTT so với lần thử đầu là "
      "+5,81 và +6,90 điểm trên tập kiểm định so với +6,00 và +7,30 điểm trên tập kiểm tra. Kiểm tra kết quả đáng ngờ "
      "tăng EX ở cả hai tập, còn chẩn đoán nguyên nhân không đổi EX ở cả hai tập. Few-shot không vượt zero-shot trên "
      "tập kiểm định và không giúp hoặc làm giảm EX trên tập kiểm tra. Đây là so sánh cặp (cùng mô hình, cùng câu "
      "hỏi, chỉ khác phương pháp), nên ít phụ thuộc vào việc tập kiểm định có những cơ sở dữ liệu nào. SFT là ngoại "
      "lệ một phần. Mức tăng chuyển sang tập kiểm tra tốt ở Qwen (+6,17 điểm trên tập kiểm định, +7,18 điểm trên tập "
      "kiểm tra) nhưng giảm hơn một nửa ở Gemma (+7,26 và +3,32 điểm). SFT thay đổi cách mô hình viết SQL cho mọi câu, "
      "nên tác dụng của nó phụ thuộc vào cơ sở dữ liệu nhiều hơn tác dụng của PHTT (mục 4.3.3).")
    P("Xếp hạng giữa hai mô hình thì không chuyển sang tập kiểm tra. Trên tập kiểm định, Qwen2.5-Coder-7B hơn Gemma 4 E4B 4,72 điểm, "
      "và khi lấy mẫu lại có hoàn lại theo cơ sở dữ liệu (10.000 lần), Qwen thắng trong 99,6% số lần, nên thứ hạng "
      "trên tập kiểm định không phải do nhiễu (Điều kiện A). Trên tập kiểm tra với đầu vào D, Gemma thắng ở 9/11 cơ sở dữ "
      "liệu ở zero-shot và ở cả 11/11 sau PHTT, cách xa nhất ở debit_card_specializing (56,2% so với 32,8% ở "
      "zero-shot) và thrombosis_prediction (50,9% so với 31,3%). Gemma cũng thắng với câu hỏi tiếng Anh (56,78% so "
      "với 52,41%), nên sự đảo chiều không do ngôn ngữ. Độ phức tạp SQL "
      "không giải thích được sự đảo chiều (SQL chuẩn của tập kiểm định trung bình 176 ký tự so với 161 ký tự ở tập kiểm tra, cùng "
      "khoảng 0,9 phép JOIN mỗi câu), nguồn dịch cũng vậy (trên tập kiểm định, Qwen dẫn ở cả ba nhóm dịch bởi người, GPT và "
      "mô hình mở). Cách giải thích còn lại là mỗi mô hình mạnh yếu khác nhau theo từng cơ sở dữ liệu, trong khi tập kiểm định "
      "chỉ có 7 cơ sở dữ liệu, một trong số đó chỉ có 6 câu.")
    P("Hệ quả là việc chọn cấu hình phản hồi trên tập kiểm định đáng tin, việc chọn checkpoint và hệ số α cho SFT tin "
      "được ở mức vừa phải, còn việc chọn Qwen2.5-Coder-7B "
      "làm mô hình chính chỉ đúng với 7 cơ sở dữ liệu của tập kiểm định. Giữ Gemma trong toàn bộ thực nghiệm là biện pháp "
      "phòng ngừa, và trên tập kiểm tra nó đã phát huy tác dụng. Nếu làm lại, nên chọn mô hình trên một tập kiểm định có nhiều cơ "
      "sở dữ liệu hơn, kể cả khi mỗi cơ sở dữ liệu có ít câu hơn.")

    H(3, "4.5.2. So sánh với các công trình đã công bố")
    P("Hiện chưa có nhiều kết quả công bố trên ViBIRD với mô hình mở cỡ nhỏ. Công trình gần nhất "
      "(Dinh & Tran, 2026) tập trung vào cách chọn ví dụ few-shot. Bảng {T:related} vì vậy đặt kết quả của đề tài "
      "cạnh các công trình trên BIRD dev tiếng Anh để tham khảo.")
    T("related", "Kết quả của đề tài (tập kiểm tra) và một số công trình trên BIRD dev",
      ["Công trình", "Câu hỏi", "Mô hình nền", "Phương pháp", "EX (%)"],
      [["BIRD (Li et al., 2023)", "Anh", "GPT-4", "Zero-shot + kiến thức ngoài", "46,35"],
       ["DIN-SQL (Pourreza & Rafiei, 2023)", "Anh", "GPT-4", "Phân rã nhiều bước, tự sửa", "50,72"],
       ["DAIL-SQL (Gao et al., 2024)", "Anh", "GPT-4", "Chọn ví dụ few-shot", "54,76"],
       ["CodeS-7B (Li et al., 2024)", "Anh", "CodeS-7B", "Tiền huấn luyện SQL + SFT", "57,00"],
       ["SQL-R1 (Ma et al., 2025)", "Anh", "Qwen2.5-Coder-14B", "Học tăng cường, suy luận dài, chọn trong 8 ứng viên", "67,10"],
       ["Arctic-Text2SQL-R1 (Yao et al., 2025)", "Anh", "Mô hình mở 32B", "Học tăng cường, suy luận dài", "70,47"],
       ["Đề tài (đầu vào D)", "Anh", "Qwen2.5-Coder-7B", "Zero-shot + PHTT cơ bản", "57,76"],
       ["Đề tài (đầu vào D)", "Anh", "Gemma 4 E4B", "Zero-shot + PHTT cơ bản", "61,21"],
       ["Đề tài (đầu vào D)", "Việt", "Qwen2.5-Coder-7B", "Zero-shot + PHTT", "52,28"],
       ["Đề tài (đầu vào D)", "Việt", "Gemma 4 E4B", "Zero-shot + PHTT", "61,54"],
       ["Đề tài (đầu vào D)", "Việt", "Qwen2.5-Coder-7B", "LoRA SFT + PHTT", "58,02"],
       ["Đề tài (đầu vào D)", "Việt", "Gemma 4 E4B", "LoRA SFT + PHTT", "63,89"]],
      [2900, 800, 1900, 2500, 971], "llllc")
    P("Các con số trong bảng không so sánh trực tiếp được, vì khác nhau về ngôn ngữ câu hỏi, cỡ mô hình, chế độ "
      "suy luận và cách lọc lược đồ. Bảng chỉ cho thấy vị trí tương đối. Với câu hỏi tiếng Anh, mô hình mở 4,5–7,6B "
      "tắt chế độ suy nghĩ cùng vòng phản hồi khoảng 1,2–1,3 lần gọi mỗi câu đạt 57,76–61,21%, cùng khoảng với "
      "các hệ thống dùng GPT-4 năm 2023 và với CodeS-7B. Với câu hỏi tiếng Việt, Gemma 4 E4B kèm PHTT đạt 61,54%, và "
      "63,89% khi thêm SFT. "
      "Các hệ thống học tăng cường có suy luận dài vẫn cao hơn khoảng 3–7 điểm. Đây là hướng mở rộng được bàn ở phần Kết luận.")
    return c
