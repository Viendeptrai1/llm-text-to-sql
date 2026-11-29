"""Chapter 4, shortened. Numbers come from outputs/ via the notebooks."""

from pathlib import Path

from doc import Chapter
from wx import mdelim, mfrac, mr, msub, msum

REPO = Path(__file__).resolve().parents[2]
FIG = REPO / "notebooks" / "benchmark" / "figures" / "report"


def build(media):
    c = Chapter(4, [f"_Toc{i}" for i in range(37, 58)], media)
    H, P, B, T, F = c.H, c.P, c.B, c.T, c.F

    H(1, "CHƯƠNG 4: THỰC NGHIỆM VÀ ĐÁNH GIÁ")
    P("Chương này trình bày dữ liệu và thiết lập đo, các bước chọn mô hình và thiết kế phản hồi thực thi "
      "trên tập kiểm định, kết quả trên tập kiểm tra, các phân tích đi kèm và phần thảo luận về loại lỗi mà mỗi hướng "
      "cải thiện sửa được. Mọi quyết định thiết kế được đưa ra trên tập kiểm định; tập kiểm tra chỉ dùng để báo cáo.")

    # 4.1 --------------------------------------------------------------
    H(2, "4.1. DỮ LIỆU VÀ THIẾT LẬP THỰC NGHIỆM")
    H(3, "4.1.1. Dữ liệu ViBIRD và cách chia tập")
    P("ViBIRD giữ nguyên cơ sở dữ liệu SQLite, tên bảng, tên cột, giá trị và mô tả cột tiếng Anh của BIRD, "
      "chỉ dịch câu hỏi và kiến thức ngoài sang tiếng Việt, và công bố hai tập: train và dev. Báo cáo đặt tên các "
      "tập theo vai trò của chúng trong thực nghiệm (Bảng {T:data}). Tập train của ViBIRD, gọi là tập nguồn "
      "ViBIRD-train, được tách thành tập huấn luyện và tập kiểm định. Vì BIRD không công bố tập test, tập dev của "
      "ViBIRD được dùng làm tập kiểm tra: chỉ để báo cáo kết quả cuối, không dùng cho bất kỳ lựa chọn nào. Cột "
      "cuối của bảng ghi tên tương ứng trong mã nguồn và thư mục kết quả.")
    T("data", "Các tập dữ liệu và vai trò trong thực nghiệm",
      ["Tập", "Số câu", "Số CSDL", "Nguồn dịch câu hỏi", "Vai trò", "Tên trong mã nguồn"],
      [["Tập nguồn ViBIRD-train", "9.428", "69", "Người 15%, GPT 25%,\nmô hình mở 60%",
        "Nguồn của hai tập dưới (loại 607 câu, xem dưới)", "train"],
       ["Tập huấn luyện", "8.270", "62", "Mô hình mở 60,4%", "Kho ví dụ few-shot; nguồn của dữ liệu SFT", "fit"],
       ["Dữ liệu SFT", "8.162", "62", "Mô hình mở 60,4%", "Tinh chỉnh QLoRA (loại thêm 108 câu, mục 3.6.1)",
        "vibird_sft_vi"],
       ["Tập kiểm định", "551", "7", "Mô hình mở 37,6%", "Chọn mô hình, thiết kế phản hồi, chọn few-shot và checkpoint",
        "tune"],
       ["Tập kiểm tra", "1.534", "11", "Mô hình mở 100%",
        "Báo cáo; mỗi cấu hình chốt chạy một lần, không lọc câu nào", "dev"]],
      [1700, 800, 750, 1500, 2921, 1400], "lccllc")
    P("Tập nguồn ViBIRD-train được chia theo nguyên cơ sở dữ liệu, nên mọi câu hỏi của cùng một cơ sở dữ liệu nằm trọn về "
      "một phía; nhờ đó tập kiểm định mô phỏng đúng tình huống gặp lược đồ chưa từng thấy như ở tập kiểm tra. Các cơ sở dữ liệu "
      "có hơn 120 câu không được đưa vào tập kiểm định. Trong 200 hạt giống ngẫu nhiên, nhóm chọn hạt giống làm phân bố "
      "loại câu SQL của tập kiểm định gần với tập nguồn ViBIRD-train nhất theo khoảng cách biến phân toàn phần:", keep_next=True)
    c.EQ(msub(mr("d"), mr("TV", plain=True)) + mdelim(mr("P,Q")) + mr("=") + mfrac(mr("1"), mr("2"))
         + msum(mr("c"), mdelim(mr("P") + mdelim(mr("c")) + mr("−Q") + mdelim(mr("c")), "|", "|")))
    P("Hạt giống 123 cho d_{TV} = 2,19%, với 7 cơ sở dữ liệu ở tập kiểm định và 62 ở tập huấn luyện; phân bố loại câu SQL "
      "của hai phần chênh với tập nguồn không quá 1,2 điểm phần trăm ở mọi loại.")
    P("Trước khi chia, toàn bộ SQL chuẩn của tập nguồn ViBIRD-train được chạy lại tự động. Có 607 câu bị loại vì không chấm "
      "được một cách đáng tin cậy bằng thực thi: 350 câu SQL chuẩn báo lỗi (330 câu thuộc retail_world, nơi SQL "
      "gọi bảng và cột không có trong tệp SQLite), 129 câu quá 30 giây hoặc lúc kịp lúc không, 25 câu đọc bảng "
      "rỗng và 103 câu lọc theo giá trị không khớp với dữ liệu lưu trữ. Dữ liệu SFT loại thêm 108 câu có nghi vấn "
      "về nội dung (mục 3.6.1). Tập kiểm tra được giữ nguyên.")
    P("Kiểm tra tự động trên tập kiểm tra ghi nhận ba điểm cần lưu ý khi đọc kết quả:")
    B("Có 300 câu (19,6%) dùng ít nhất một cột có tên viết tắt khó đoán (chẳng hạn A2 là tên quận) mà kiến thức "
      "ngoài không nêu tên cột đó. Đây là lý do nhánh SFT đưa toàn bộ mô tả cột vào prompt.",
      "Có 7 câu mà SQL chuẩn trả về tập dòng khác khi đổi thứ tự quét bảng, tức đáp án chuẩn không hoàn toàn tất định.",
      "Bộ luật kiểm tra hình thức bản dịch gắn cờ 20/1.534 câu (1,30%), như lẫn chữ Hán hoặc mất giá trị lọc "
      "trong kiến thức ngoài. Không có câu hỏi nào trùng giữa tập nguồn ViBIRD-train và tập kiểm tra.")
    P("Để kiểm tra đường ống chấm, nhóm nộp chính SQL chuẩn làm dự đoán. Kết quả đạt 99,87% trên tập kiểm tra với giới "
      "hạn 30 giây (2 câu SQL chuẩn chạy quá hạn, vẫn giữ trong mẫu số) và 100% khi không giới hạn thời gian.")

    H(3, "4.1.2. Hai điều kiện đo và cấu hình sinh")
    P("Thí nghiệm trên mô hình gốc và thí nghiệm SFT được chạy trên hai hạ tầng khác nhau. Báo cáo gọi chúng là "
      "Điều kiện A và Điều kiện B (Bảng {T:conditions}) và chỉ so sánh trong cùng một điều kiện, vì hai điều kiện "
      "khác nhau đồng thời ở mô tả cột, độ chính xác số và giới hạn thời gian.")
    T("conditions", "Hai điều kiện đo",
      ["Thành phần", "Điều kiện A (mô hình gốc)", "Điều kiện B (SFT và mốc so sánh)"],
      [["Dùng cho", "Chọn mô hình, thiết kế phản hồi, few-shot, L0–L4 trên hai mô hình gốc, so sánh Việt–Anh",
        "Chọn checkpoint, so sánh trước/sau SFT, L0–L4 trên Qwen-SFT"],
       ["Phục vụ mô hình", "vLLM 0.34.0, bf16, 1 × NVIDIA L4 24 GB", "Transformers 4.57.6 + PEFT 0.17.1, NF4/fp16, NVIDIA T4"],
       ["Mô tả cột trong prompt", "Không", "Có, toàn bộ mô tả cột có sẵn"],
       ["Giới hạn chạy SQL", "30 giây", "Không giới hạn"]],
      [1900, 3600, 3571], "lll")
    P("Mọi thí nghiệm dùng giải mã tham lam (temperature = 0), tối đa 1.024 token sinh, tắt chế độ suy nghĩ "
      "ở mọi mô hình và ghim phiên bản trọng số. Chỉ 2 câu của Gemma trên tập kiểm tra chạm giới hạn token; không prompt "
      "nào bị cắt. Do vLLM gom batch động, hai lần chạy độc lập ở Điều kiện A có thể lệch tới 0,3–0,4 điểm EX, "
      "nên các so sánh nhỏ (gợi ý lược đồ, ablation nội dung thông điệp) được chạy trong cùng một phiên máy. "
      "Ở Điều kiện B, suy luận tuần tự nên lần thử đầu của các mức L1–L4 trùng hoàn toàn với L0.")

    # 4.2 --------------------------------------------------------------
    H(2, "4.2. CHỌN MÔ HÌNH TRÊN TẬP KIỂM ĐỊNH")
    P("Nhóm đánh giá zero-shot 12 mô hình mở cỡ tối đa khoảng 10 tỉ tham số, phát hành 2024–2026, trên 551 câu "
      "của tập kiểm định ở Điều kiện A (Bảng {T:models}, Hình {F:models}). Llama 3.1 8B được thay bằng Olmo 3 7B vì kho trọng "
      "số bị giới hạn truy cập; cấu hình phục vụ từng mô hình ở Phụ lục B.")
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
      notes="Ghi chú: lúc chạy, tập kiểm định có 560 câu; EX được tính lại trên 551 câu sau khi loại 9 câu SQL chuẩn lọc sai "
            "dạng giá trị (thứ hạng ba mô hình đầu không đổi).",
      bold_rows=(0, 1))
    F("models", FIG / "model_selection_tune.png", "EX zero-shot của 12 mô hình trên tập kiểm định", width_cm=13.5)
    P("Ba mô hình đầu bỏ xa phần còn lại khoảng 8 điểm. Theo kiểm định McNemar, Qwen2.5-Coder-7B hơn Gemma 4 E4B "
      "(72 câu chỉ Qwen đúng so với 46 câu chỉ Gemma đúng, p = 0,021) và hơn Qwen3.5-9B (p = 0,003); Gemma và "
      "Qwen3.5-9B không khác biệt có ý nghĩa (p = 0,53). Mô hình mới hơn chưa chắc tốt hơn: Qwen3-8B thấp hơn "
      "Qwen2.5-Coder-7B 13,8 điểm. Nhóm chọn Qwen2.5-Coder-7B làm mô hình chính và Gemma 4 E4B làm mô hình thứ "
      "hai, khác hãng và khác thế hệ, để kiểm tra phản hồi thực thi có hiệu quả trên nhiều họ mô hình hay không.")

    # 4.3 --------------------------------------------------------------
    H(2, "4.3. THIẾT KẾ PHẢN HỒI THỰC THI TRÊN TẬP KIỂM ĐỊNH")
    P("Nhờ tính chất suy ra cấu hình con (mục 3.4.4), chỉ cần một lần chạy ở cấu hình rộng nhất để có kết quả "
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
    F("design", FIG / "feedback_design_tune.png",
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
      "song hai phiên bản trong cùng một phiên máy: trên Qwen, gợi ý lược đồ nâng EX từ 60,80% lên 62,43% (9 câu "
      "sửa thêm, không câu nào bị làm sai, p = 0,004); trên Gemma, vốn ít viết sai tên cột, kết quả gần như "
      "không đổi (57,89% và 57,71%, p = 1,00). Mốc 60,80% của Qwen thấp hơn 60,98% ở Bảng {T:design} vì đây là "
      "lượt chạy lại trong phiên mới (mục 4.1.2). Cấu hình cuối cùng, gọi là L4, gồm kích hoạt empty, gợi ý giá trị, "
      "gợi ý lược đồ và tối đa 2 vòng (cột cuối của Hình {F:design}).")
    P("Bước này cũng làm lộ ra lỗi trong dữ liệu. Ở phiên bản tập kiểm định cũ (560 câu), gợi ý giá trị bị ghi nhận 9 "
      "câu “làm sai” ở mỗi mô hình; khi xem lại, 17/18 trường hợp rơi vào 9 câu có SQL chuẩn lọc sai dạng giá "
      "trị (chẳng hạn 'Little Mermaid' thay vì 'The Little Mermaid'). Mô hình đã truy vấn đúng dữ liệu thật, "
      "nhưng EX lại thưởng cho kết quả rỗng của SQL chuẩn. Phát hiện này dẫn tới bước kiểm tra SQL chuẩn tự "
      "động ở mục 4.1.1.")
    P("Cũng trên tập kiểm định, nhóm thử thang L0–L4 và ba cấu hình few-shot. L4 cho EX cao nhất ở cả hai mô hình. Không "
      "cấu hình few-shot nào vượt zero-shot; chọn ví dụ gần nhất theo TF-IDF còn làm Qwen giảm 4,35–4,72 điểm "
      "(p < 0,05). Cấu hình ba ví dụ ngẫu nhiên (random-k3) được giữ làm đại diện few-shot khi chạy trên tập kiểm tra.")

    # 4.4 --------------------------------------------------------------
    H(2, "4.4. KẾT QUẢ TRÊN TẬP KIỂM TRA")
    P("Mọi kết quả trong mục này được đo trên đủ 1.534 câu của tập kiểm tra, không thiếu dự đoán nào.")
    H(3, "4.4.1. Phản hồi thực thi và thang thông tin L0–L4")
    P("Bảng {T:ladder} và Hình {F:ladder} trình bày thang thông tin trên ba mô hình: hai mô hình gốc ở Điều kiện A "
      "và Qwen2.5-Coder-7B sau SFT ở Điều kiện B.")
    T("ladder", "EX (%) trên tập kiểm tra theo thang thông tin L0–L4",
      ["Mô hình (điều kiện)", "L0", "L1", "L2", "L3", "L4", "L4 − L0", "Gọi/câu (L4)"],
      [["Qwen2.5-Coder-7B (A)", "47,59", "46,61\n(18/34)", "48,50\n(13/0)", "49,15\n(23/0)", "51,56\n(59/0)", "+3,97", "1,30"],
       ["Gemma 4 E4B (A)", "51,37", "53,46\n(58/24)", "53,26\n(31/0)", "54,63\n(50/0)", "56,58\n(84/0)", "+5,21", "1,24"],
       ["Qwen2.5-Coder-7B SFT (B)", "52,61", "51,76\n(8/21)", "52,80\n(3/0)", "52,80\n(3/0)", "56,13\n(54/0)", "+3,52", "1,21"]],
      [2450, 850, 950, 950, 950, 950, 950, 1021], "lcccccrc",
      notes="Trong ngoặc: số câu sửa đúng / số câu làm sai so với lần thử đầu trong cùng lượt chạy. Ở Điều kiện A, "
            "L0 là một lượt chạy zero-shot riêng nên lần thử đầu của L1–L4 có thể lệch nhẹ so với L0. L1 tốn "
            "2,10–2,28 lần gọi mỗi câu; L2–L4 tốn 1,19–1,30.")
    F("ladder", FIG / "ex_all_levels.png", "EX trên tập kiểm tra theo thang thông tin L0–L4")
    P("So với zero-shot, L4 tăng EX 3,97 điểm ở Qwen2.5-Coder-7B (47,59% → 51,56%), 5,21 điểm ở Gemma 4 E4B "
      "(51,37% → 56,58%) và 3,52 điểm ở Qwen-SFT (52,61% → 56,13%), cả ba đều có p < 0,001 theo McNemar. Tỷ "
      "lệ SQL chạy được tăng lên 98,6–99,2%. Mức tăng trên tập kiểm tra tương đương mức +3,8 đến +4,0 điểm đã thấy trên "
      "tập kiểm định.")
    P("Thang thông tin cho biết mức tăng này đến từ đâu:")
    B("**L1** (gọi lại mọi câu, không có thông tin thực thi) tốn hơn gấp đôi lượt gọi. Trên Qwen gốc và Qwen-SFT, L1 làm sai nhiều câu hơn số câu sửa được (34 so với 18 và 21 so với 8), phù hợp với nhận định của "
      "Huang et al. (2024) rằng mô hình khó tự sửa khi không có tín hiệu bên ngoài. Gemma thì ngược lại: L1 "
      "sửa đúng 58 câu và làm sai 24 câu. Mục 4.6.1 cho thấy đây là khác biệt về khả năng tự sửa giữa hai mô hình.",
      "**L2 và L3** chỉ gọi lại những câu lỗi, rỗng hoặc toàn NULL, nên mức tăng còn nhỏ, đặc biệt trên Qwen-SFT (3 câu). Các mức này không làm sai câu nào vì gần như mọi câu được gọi lại đều đã sai từ đầu; đây là "
      "hệ quả của cách chọn câu cần sửa (mục 4.6.1).",
      "**L3 → L4** là bước đóng góp nhiều nhất: +2,41 điểm ở Qwen, +1,95 điểm ở Gemma và +3,33 điểm ở Qwen-SFT. Trên cả hai mô hình gốc, L4 vượt từng mức L1, L2, L3 với p < 0,001. Nói cách khác, phần quyết định là "
      "nội dung thông điệp (lỗi SQLite, gợi ý giá trị, gợi ý lược đồ), không phải việc được gọi thêm một lượt.")
    P("Khoảng tin cậy Wilson 95% của L4 là [49,06; 54,06] ở Qwen, [54,09; 59,04] ở Gemma và [53,63; 58,59] ở "
      "Qwen-SFT. Trên tập kiểm tra, Gemma vượt Qwen ở cả L0 (p = 0,003) và L4 (p < 0,001), ngược với thứ hạng trên "
      "tập kiểm định; mục 4.6.4 phân tích sự đảo chiều này.")

    H(3, "4.4.2. So sánh với few-shot")
    F("fewshot", FIG / "fewshot_dev.png", "EX trên tập kiểm tra của few-shot (3 ví dụ ngẫu nhiên) và L4 (Điều kiện A)",
      width_cm=13.5)
    P("Few-shot làm giảm EX 2,80 điểm ở cả hai mô hình (p = 0,005 và 0,004; Hình {F:fewshot}). Số câu SQL báo lỗi "
      "tăng từ 172 lên 246 ở Qwen và từ 100 lên 129 ở Gemma, chủ yếu do sai tên cột. Mô hình hiếm khi chép tên "
      "cột từ ví dụ (12/119 câu lỗi mới ở Qwen, 1/57 ở Gemma); phần lớn là tự đặt tên cột không có trong lược "
      "đồ. Như vậy, ví dụ thuộc cơ sở dữ liệu khác không truyền tên cột sai sang câu trả lời, mà làm mô hình bám "
      "lược đồ mục tiêu kém đi; cơ chế cụ thể chưa được kiểm chứng. L4 cao hơn "
      "few-shot 6,78 và 8,01 điểm (p < 0,001). Ghép few-shot với L4 không tốt hơn L4 đơn lẻ (50,72% và 55,80%; "
      "p = 0,39 và 0,43).")

    H(3, "4.4.3. Tinh chỉnh QLoRA và kết hợp với phản hồi thực thi")
    P("Phiên huấn luyện chính thức chạy đủ 2 epoch (1.022 bước cập nhật) trên 8.162 mẫu, mất 5,81 giờ trên một "
      "GPU A100 80 GB, bộ nhớ cấp phát đỉnh 20,8 GiB; cấu hình chi tiết ở mục 3.6.2. Hai checkpoint cuối epoch được "
      "chấm EX trên tập kiểm định ở Điều kiện B (Bảng {T:ckpt}).")
    T("ckpt", "Chọn checkpoint trên tập kiểm định (Điều kiện B)",
      ["Mốc", "Loss trên tập kiểm định", "EX (%)", "SQL chạy được (%)", "Câu SQL lỗi"],
      [["Mô hình gốc", "0,188", "57,17", "92,74", "40"],
       ["SFT, epoch 1 (bước 511)", "0,118", "64,07", "96,37", "20"],
       ["SFT, epoch 2 (bước 1.022)", "0,129", "64,61", "97,10", "16"]],
      [3000, 1500, 1400, 1750, 1421], "lcccc", bold_rows=(2,))
    F("loss", REPO / "report" / "hinh" / "hinh-4-5-loss-sft.png", "Loss trên dữ liệu SFT và tập kiểm định theo bước cập nhật")
    P("Loss trên tập kiểm định chạm đáy rất sớm (0,115 ở bước 100) rồi tăng nhẹ, trong khi EX trên tập kiểm định vẫn tăng tới cuối "
      "epoch 2 (Hình {F:loss}, Bảng {T:ckpt}). Vì loss và EX đi ngược nhau, nhóm chọn checkpoint theo EX và cố định "
      "checkpoint 1022 trước khi chạy trên tập kiểm tra.")
    T("sft", "Qwen gốc và Qwen-SFT trên tập kiểm tra (Điều kiện B, L0)",
      ["Chỉ số", "Qwen2.5-Coder-7B gốc", "Sau SFT (checkpoint 1022)", "Chênh lệch"],
      [["Số câu đúng / 1.534", "723", "807", "+84"],
       ["EX (%)", "47,13", "52,61", "+5,48"],
       ["KTC Wilson 95% (%)", "[44,64; 49,63]", "[50,11; 55,10]", ""],
       ["Sửa đúng / làm sai", "", "193 / 109", "p = 1,5 × 10^{−6}"],
       ["SQL chạy được (%)", "89,37", "94,98", "+5,61"],
       ["Chạy được nhưng sai (%)", "42,24", "42,37", "+0,13"],
       ["Thời gian sinh trung bình (s/câu, T4)", "7,62", "9,89", "+2,27"]],
      [3000, 2000, 2400, 1671], "lccc")
    P("SFT tăng EX 5,48 điểm (Bảng {T:sft}), thấp hơn mức +7,44 điểm trên tập kiểm định, tức có suy giảm khi chuyển sang "
      "11 cơ sở dữ liệu mới nhưng vẫn rõ rệt. Phần tăng đến chủ yếu từ việc giảm lỗi thực thi: số câu SQL lỗi giảm "
      "từ 163 xuống 77, riêng lỗi sai tên cột từ 139 xuống 68. Tỷ lệ câu chạy được nhưng sai nghĩa gần như không "
      "đổi, nên SFT chủ yếu giúp mô hình đọc đúng tên cột và mô tả cột hơn là hiểu đúng ý câu hỏi.")
    P("Mức tăng không đều. Theo độ khó, SFT tăng 9,70 điểm ở nhóm trung bình và 5,62 điểm ở nhóm dễ, nhưng giảm "
      "8,97 điểm ở 145 câu khó (37,93% → 28,97%). Theo cơ sở dữ liệu, thrombosis_prediction và "
      "debit_card_specializing tăng khoảng 20 điểm, còn formula_1, toxicology và european_football_2 giảm 3–4 "
      "điểm. Ngoài ra, adapter chưa gộp vào trọng số gốc làm thời gian sinh tăng khoảng 2,3 giây mỗi câu trên T4.")
    P("Áp dụng L4 lên Qwen-SFT tăng thêm 3,52 điểm, đạt 56,13%, tức cao hơn mô hình gốc cùng Điều kiện B "
      "9,00 điểm. Trong cùng lượt chạy, L4 sửa đúng 54 câu và không làm sai câu nào (p = 1,1 × 10^{−16}); 51 câu "
      "được sửa ngay ở vòng thứ nhất. Hai hướng nhắm cùng một loại lỗi nhưng ở hai thời điểm khác nhau: SFT giảm "
      "lỗi tên cột ngay ở lần thử đầu, còn L4 sửa phần lỗi và lệch giá trị còn lại khi có tín hiệu thực thi "
      "(mục 4.6.1).")

    # 4.5 --------------------------------------------------------------
    H(2, "4.5. PHÂN TÍCH")
    H(3, "4.5.1. Phản hồi thực thi sửa được những lỗi nào")
    F("repair", FIG / "repairs_by_status.png", "Tỷ lệ câu sai được L4 sửa đúng theo trạng thái lần thử đầu",
      width_cm=13.5)
    P("Hình {F:repair} cho thấy tỷ lệ câu sai được sửa đúng theo trạng thái của lần thử đầu. Với câu báo lỗi, L4 "
      "sửa được 21% ở Qwen, 34% ở Gemma và 25% ở Qwen-SFT; với câu trả về 0 dòng, tỷ lệ tương ứng là 14%, "
      "31% và 22%; với câu trả về toàn NULL là 9%, 22% và 11%. Ở cả ba mô hình, L4 không làm sai câu nào và EX nộp cuối bằng đúng tỷ lệ câu có ít nhất một lần "
      "thử đúng, tức quy tắc chọn câu nộp không bỏ lỡ lần sửa đúng nào. Số câu SQL nộp cuối còn lỗi giảm từ 172 "
      "xuống 22 (Qwen), từ 100 xuống 13 (Gemma) và từ 77 xuống 16 (SFT); lỗi sai tên cột, vốn chiếm 78–85% lỗi "
      "ở zero-shot, giảm từ 146 xuống 18 ở Qwen và từ 78 xuống 9 ở Gemma.")
    P("Để tách đóng góp của từng thành phần thông điệp, nhóm chạy lại bốn biến thể của L4 trong cùng một phiên "
      "máy (Hình {F:hints}).")
    F("hints", FIG / "hint_ablation_dev.png",
      "EX trên tập kiểm tra khi bỏ từng thành phần của thông điệp phản hồi (Điều kiện A, cùng phiên máy)")
    B("Chỉ riêng việc báo lỗi SQLite hoặc báo kết quả rỗng đã mang lại phần lớn mức tăng: +2,74 điểm ở Qwen và "
      "+3,85 điểm ở Gemma (p < 0,001).",
      "Gợi ý giá trị cộng thêm 1,04 và 1,17 điểm (p = 0,002 và 0,003). Với các câu trả về rỗng hoặc toàn NULL, "
      "tỷ lệ sửa đúng khi thông điệp có gợi ý giá trị là 18,8% (Qwen), 36,7% (Gemma) và 28,6% (SFT), so với "
      "5,3%, 17,5% và 3,1% khi không có gợi ý.",
      "Gợi ý schema cộng thêm khoảng 0,5 điểm trên nền đã có gợi ý giá trị (p = 0,077 và 0,057). Mức này chưa "
      "đạt ngưỡng 0,05 trên tập kiểm tra, dù trên tập kiểm định gợi ý lược đồ có ý nghĩa thống kê ở Qwen (p = 0,004, mục 4.3).")
    P("Bản đủ hai gợi ý trong phiên này cao hơn lượt chạy chính khoảng 0,33 điểm (51,89% và 56,91%) do vLLM không "
      "hoàn toàn tất định giữa các phiên; mọi so sánh ở trên là trong cùng phiên. Giới hạn của phương pháp nằm ở "
      "chỗ phần lớn câu còn sai sau L4 có lần thử đầu chạy ra dữ liệu nên không kích hoạt vòng sửa: 450/743 câu "
      "ở Qwen (60,6%), 479/666 câu ở Gemma (71,9%) và 468/673 câu ở Qwen-SFT (69,5%). Đây là lỗi ngữ nghĩa "
      "(chọn sai cột có thật, hiểu sai điều kiện lọc hoặc cách gộp nhóm), mà nếu không có đáp án thì chỉ dựa "
      "vào kết quả thực thi không phát hiện được. Mục 4.6.1 bàn về giới hạn này.")

    H(3, "4.5.2. Theo độ khó")
    F("difficulty", FIG / "difficulty_l0_l4.png", "EX trước và sau L4 theo độ khó trên tập kiểm tra")
    P("Ở cả ba mô hình, L4 tăng nhiều nhất ở nhóm câu khó: +6,21 điểm ở Qwen, +8,28 điểm ở Gemma và +5,52 "
      "điểm ở Qwen-SFT, so với +2,70 đến +4,76 điểm ở nhóm dễ (Hình {F:difficulty}; L0 ở đây là lần thử đầu "
      "trong chính lượt chạy L4). Câu khó thường dài, nhiều phép nối và nhiều điều kiện lọc chuỗi, nên dễ sai tên "
      "cột hoặc sai dạng giá trị, đúng loại lỗi mà hai gợi ý nhắm tới. Tuy vậy, trên Qwen-SFT, nhóm câu khó sau "
      "L4 (34,48%) vẫn thấp hơn mô hình gốc ở L0 (37,93%), nên mức giảm do SFT ở nhóm này chưa được bù hết. Kết quả "
      "theo loại câu SQL và theo cơ sở dữ liệu ở Phụ lục C.")

    H(3, "4.5.3. Khoảng cách tiếng Việt – tiếng Anh")
    F("language", FIG / "language_gap.png",
      "EX với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra (Điều kiện A)", width_cm=13.5)
    P("Chạy lại hai mô hình gốc với câu hỏi và kiến thức ngoài tiếng Anh gốc của BIRD trên cùng 1.534 câu cho "
      "thấy câu hỏi tiếng Việt thấp hơn 5,21 điểm (L0) và 5,74 điểm (L4) ở Qwen, 3,19 và 2,94 điểm ở Gemma "
      "(Hình {F:language}); cả bốn khác biệt đều có ý nghĩa thống kê (p ≤ 0,003). L4 tăng EX gần như nhau ở hai "
      "ngôn ngữ (tiếng Anh: +4,50 và +4,96 điểm), nên không thu hẹp khoảng cách. Dù vậy, Gemma với câu hỏi "
      "tiếng Việt và L4 (56,58%) đã vượt chính nó ở zero-shot tiếng Anh (54,56%), còn Qwen tiếng Việt với L4 "
      "(51,56%) tiến gần mức zero-shot tiếng Anh (52,80%). Mục 4.6.3 phân tích phần chênh lệch này theo loại lỗi.")

    H(3, "4.5.4. Chi phí suy luận")
    T("cost", "Chi phí suy luận trung bình mỗi câu trên tập kiểm tra",
      ["Mô hình (điều kiện)", "Cấu hình", "EX (%)", "Lần gọi / câu", "Token / câu (vào + ra)"],
      [["Qwen2.5-Coder-7B (A)", "L0", "47,59", "1,00", "1.018"],
       ["", "Few-shot", "44,78", "1,00", "1.380"],
       ["", "L1", "46,61", "2,25", "2.624"],
       ["", "L4", "51,56", "1,30", "1.398"],
       ["Gemma 4 E4B (A)", "L0", "51,37", "1,00", "1.171"],
       ["", "Few-shot", "48,57", "1,00", "1.550"],
       ["", "L1", "53,46", "2,28", "2.934"],
       ["", "L4", "56,58", "1,24", "1.522"],
       ["Qwen2.5-Coder-7B SFT (B)", "L0", "52,61", "1,00", "1.972"],
       ["", "L1", "51,76", "2,10", "4.330"],
       ["", "L4", "56,13", "1,21", "2.437"]],
      [2900, 1300, 1300, 1600, 1971], "llccc",
      notes="Token đếm theo tokenizer của từng mô hình. Prompt ở Điều kiện B dài hơn vì có mô tả cột.")
    P("So với L0, L4 tăng tổng token 37% ở Qwen, 30% ở Gemma và 24% ở Qwen-SFT (Bảng {T:cost}), vì trung "
      "bình mỗi câu chỉ cần thêm 0,21–0,30 lượt gọi. Few-shot thêm token vào mọi câu nên tốn gần bằng L4 nhưng lại "
      "làm giảm EX. L1 tốn 2,2–2,6 lần token và làm giảm EX ở hai trong ba mô hình. Chi phí huấn luyện SFT là một "
      "lần: 5,81 giờ huấn luyện, 8,67 giờ cho cả phiên tính cả chấm EX trên tập kiểm định và sao lưu.")

    # 4.6 --------------------------------------------------------------
    H(2, "4.6. THẢO LUẬN")
    P("Các mục trên cho biết mỗi phương pháp tăng bao nhiêu điểm. Mục này đặt các kết quả cạnh nhau để trả lời "
      "bốn câu hỏi: hai hướng cải thiện sửa loại lỗi nào, tinh chỉnh thay đổi hành vi mô hình ra sao, phần chênh "
      "lệch Việt–Anh nằm ở đâu, và các quyết định đưa ra trên tập kiểm định đáng tin đến mức nào. Trừ khi ghi khác, “lần "
      "thử đầu” là câu SQL đầu tiên trong chính lượt chạy L4, nên có thể lệch 1–2 câu so với lượt zero-shot riêng "
      "ở Bảng {T:ladder}.")

    H(3, "4.6.1. Hai hướng cải thiện sửa cùng một loại lỗi")
    P("Bảng {T:status} chia 1.534 câu của tập kiểm tra theo trạng thái lần thử đầu.")
    T("status", "Trạng thái lần thử đầu và số câu L4 sửa đúng trên tập kiểm tra",
      ["Mô hình (điều kiện)", "Đúng ngay", "Lỗi hoặc quá hạn", "Rỗng hoặc toàn NULL", "Chạy ra dữ liệu nhưng sai",
       "L4 sửa đúng", "EX sau L4 (%)", "Trần (%)"],
      [["Qwen2.5-Coder-7B (A)", "732", "172", "180", "450", "59 (16,8%)", "51,56", "70,66"],
       ["Gemma 4 E4B (A)", "784", "98", "173", "479", "84 (31,0%)", "56,58", "68,77"],
       ["Qwen2.5-Coder-7B SFT (B)", "807", "77", "182", "468", "54 (20,8%)", "56,13", "69,49"]],
      [2271, 900, 1000, 1000, 1200, 1100, 800, 800], "lccccccc",
      notes="Trong ngoặc: tỷ lệ sửa đúng trong nhóm được kích hoạt (lỗi, quá hạn, rỗng hoặc toàn NULL). Trần: EX "
            "đạt được nếu mọi câu trong nhóm được kích hoạt đều được sửa đúng, tức giới hạn trên của mọi phương "
            "pháp chỉ kích hoạt theo trạng thái thực thi.")
    P("Bảng này cho ba nhận xét.")
    P("**Thứ nhất, phương pháp chỉ kích hoạt theo trạng thái thực thi có trần khoảng 69–71%.** Khoảng 30% câu của tập kiểm tra "
      "(450–479 câu) có lần thử đầu chạy ra dữ liệu nhưng sai. Với những câu này, cơ sở dữ liệu không phát ra tín "
      "hiệu nào để vòng sửa bám vào. SFT cũng không làm nhóm này nhỏ đi: tỷ lệ chạy được nhưng sai là 42,24% "
      "trước và 42,37% sau SFT (Bảng {T:sft}), và Qwen-SFT vẫn có 468 câu thuộc nhóm này. SFT chuyển câu lỗi "
      "thành câu đúng; L4 chuyển câu lỗi hoặc rỗng thành câu đúng. Cả hai cùng tác động lên những câu sai vì neo "
      "vào cơ sở dữ liệu chưa đúng (sai tên cột, sai dạng giá trị), còn nhóm câu hiểu sai ý câu hỏi thì chưa hướng "
      "nào chạm tới. Kết hợp hai hướng vẫn có lợi vì SFT giảm số câu lỗi từ 163 xuống 77 trước khi L4 bắt đầu, và "
      "L4 sửa tiếp phần còn lại.")
    P("**Thứ hai, L4 còn cách xa trần của chính nó.** L4 chỉ sửa đúng 16,8% số câu được kích hoạt ở Qwen, 31,0% ở "
      "Gemma và 20,8% ở Qwen-SFT, nên còn cách trần 19,1, 12,2 và 13,4 điểm. Thêm vòng sửa không thu hẹp "
      "khoảng này: trên tập kiểm định, vòng thứ ba và thứ tư chỉ thêm tối đa 0,18 điểm (mục 4.3). Nút thắt vì vậy nằm ở khả "
      "năng của mô hình trong việc dùng thông tin phản hồi, không nằm ở khâu phát hiện câu sai.")
    P("**Thứ ba, khả năng dùng phản hồi khác nhau giữa các mô hình.** Gemma sửa được 31,0% số câu được kích hoạt, "
      "gần gấp đôi Qwen. Khác biệt này cũng xuất hiện ở L1, mức tự xem lại không có thông tin thực thi. Qwen đổi "
      "SQL ở 18,1% số câu (277 câu); trong 74 câu đúng bị đổi, 34 câu thành sai, và chỉ 7 câu thuộc nhóm chạy ra "
      "dữ liệu nhưng sai được sửa đúng. Gemma đổi SQL ở 23,3% số câu (357 câu); trong 98 câu đúng bị đổi, chỉ 24 "
      "câu thành sai, và có tới 32 câu thuộc nhóm chạy ra dữ liệu nhưng sai được sửa đúng, đúng nhóm mà L4 không "
      "chạm tới. Như vậy nhận định của Huang et al. (2024) đúng với Qwen2.5-Coder-7B nhưng không hoàn toàn đúng với "
      "Gemma: khả năng tự sửa là thuộc tính của từng mô hình, không phải giới hạn chung của LLM cỡ nhỏ.")
    P("Kết quả “L4 không làm sai câu nào” cũng cần đọc đúng nghĩa. Ở cả ba mô hình, chỉ có 1 câu vừa đúng ngay ở lần "
      "thử đầu vừa bị kích hoạt (đáp án chuẩn của câu đó là rỗng), và câu này vẫn được giữ đúng. Mọi câu khác mà L4 "
      "động tới đều đã sai từ đầu, và quy tắc chọn câu nộp còn lùi về lần chạy được gần nhất. Con số 0 vì vậy cho "
      "thấy cách chọn câu cần sửa là an toàn; còn mô hình sửa giỏi đến đâu thì đo bằng tỷ lệ 16,8–31,0% ở trên.")

    H(3, "4.6.2. Tinh chỉnh thay đổi hành vi mô hình như thế nào")
    P("Ngoài việc giảm lỗi tên cột (mục 4.4.3), SFT để lại ba dấu vết trong nhật ký.")
    B("**Không còn viết chuỗi tiếng Việt vào câu SQL.** Qwen2.5-Coder-7B gốc ở Điều kiện A viết chuỗi tiếng Việt "
      "vào SQL ở 29 câu của tập kiểm tra (mục 4.6.3); Qwen-SFT không còn câu nào. Vì Điều kiện B còn thêm mô tả cột vào "
      "prompt, phần này chưa tách được tác dụng riêng của SFT.",
      "**Ít đổi câu trả lời khi được yêu cầu xem lại.** Ở L1, Qwen-SFT chỉ đổi SQL ở 9,0% số câu (138 câu), so "
      "với 18,1% của Qwen gốc. Lời nhắc chung chung ở L2 và L3 chỉ làm Qwen-SFT sửa được 3 câu, còn thông điệp "
      "cụ thể của L4 sửa được 54 câu.",
      "**Đổi đúng và đổi sai cùng lúc.** So với mô hình gốc trong cùng Điều kiện B, SFT sửa đúng 193 câu nhưng làm "
      "sai 109 câu vốn đúng, và nhóm 145 câu khó giảm từ 37,93% xuống 28,97%. Báo cáo chưa phân tích từng câu trong "
      "109 câu bị làm sai, nên chưa xác định được nguyên nhân.")
    P("Về mặt thực tế, Qwen SFT kèm L4 đạt 56,13% ở Điều kiện B, còn Gemma gốc kèm L4 đạt 56,58% ở Điều kiện A mà "
      "không cần huấn luyện. Hai con số này không so trực tiếp được vì khác điều kiện đo. Muốn biết SFT có xứng với "
      "8,67 giờ A100 hay không, cần đo hai mô hình trên cùng một điều kiện.")

    H(3, "4.6.3. Phần chênh lệch tiếng Việt – tiếng Anh nằm ở đâu")
    P("Bảng {T:langstatus} so lần thử đầu của cùng mô hình khi câu hỏi bằng tiếng Việt và khi câu hỏi bằng tiếng "
      "Anh gốc.")
    T("langstatus", "Trạng thái lần thử đầu theo ngôn ngữ câu hỏi (tập kiểm tra, Điều kiện A)",
      ["Mô hình", "Ngôn ngữ", "Đúng", "Lỗi hoặc quá hạn", "Rỗng hoặc toàn NULL", "Chạy ra dữ liệu nhưng sai",
       "L4 sửa đúng / được kích hoạt"],
      [["Qwen2.5-Coder-7B", "Việt", "732", "172", "180", "450", "59 / 352 (16,8%)"],
       ["", "Anh", "810", "144", "142", "438", "69 / 286 (24,1%)"],
       ["", "Chênh lệch", "−78", "+28", "+38", "+12", ""],
       ["Gemma 4 E4B", "Việt", "784", "98", "173", "479", "84 / 271 (31,0%)"],
       ["", "Anh", "834", "76", "161", "463", "79 / 237 (33,3%)"],
       ["", "Chênh lệch", "−50", "+22", "+12", "+16", ""]],
      [1900, 1100, 800, 1100, 1150, 1250, 1771], "llccccc", bold_rows=(2, 5))
    P("Phần lớn số câu đúng bị mất khi chuyển sang tiếng Việt rơi vào nhóm lỗi hoặc rỗng: 66/78 câu (85%) ở Qwen "
      "và 34/50 câu (68%) ở Gemma. Nhóm chạy ra dữ liệu nhưng sai chỉ tăng 12–16 câu. Câu hỏi tiếng Việt vì vậy "
      "chủ yếu làm mô hình nối sai sang tên cột hoặc giá trị tiếng Anh, còn mức hiểu ý câu hỏi gần như ngang bản "
      "tiếng Anh. Dù đây đúng là loại lỗi L4 nhắm tới, khoảng cách vẫn không thu hẹp vì hai lý do: bản tiếng Anh "
      "cũng được L4 sửa với tỷ lệ tương đương, và với Qwen, L4 kém hiệu quả hơn khi câu hỏi bằng tiếng Việt (16,8% "
      "so với 24,1%). Vì thế khoảng cách của Qwen nới từ 5,21 lên 5,74 điểm, còn ở Gemma, nơi hai tỷ lệ gần nhau, "
      "khoảng cách hẹp lại chút ít (3,19 xuống 2,94 điểm).")
    P("Một nguyên nhân dễ thấy nhưng chiếm phần nhỏ là chuỗi tiếng Việt lọt vào câu SQL, gặp ở 29 câu với Qwen "
      "(1,9%) và 26 câu với Gemma (1,7%). Có hai dạng:")
    B("**Nhãn đầu ra tiếng Việt**, chẳng hạn CASE WHEN label = '+' THEN 'Có' ELSE 'Không' END trong khi SQL chuẩn "
      "trả 'YES'/'NO'. Dạng này chiếm 21/29 câu ở Qwen. Về nội dung, câu trả lời không sai; EX chấm sai vì so khớp "
      "chuỗi.",
      "**Giá trị lọc bị dịch**, chẳng hạn A3 = 'Đông Bohemia' thay cho giá trị được lưu 'east Bohemia'. Dạng này "
      "chiếm 15/26 câu ở Gemma.")
    P("Trong 26/29 và 23/26 trường hợp, chuỗi tiếng Việt được chép từ câu hỏi hoặc kiến thức ngoài đã dịch. Có chỗ "
      "chính bản dịch đã đổi nghĩa: câu bird-dev-00090 dịch “east Bohemia” thành “Đông Bắc Bohemia”. Phản hồi thực "
      "thi gần như không cứu được nhóm này: chỉ 8/29 và 10/26 câu được kích hoạt, vì truy vấn đếm trả về 0 hoặc nhãn "
      "CASE vẫn được xem là có dữ liệu; sau L4 vẫn còn 26 và 17 câu chứa chuỗi tiếng Việt. Cùng các câu đó, bản "
      "tiếng Anh sau L4 đúng 10 câu ở mỗi mô hình, bản tiếng Việt chỉ đúng 3 câu (Qwen) và 6 câu (Gemma). Phần "
      "chênh này tương đương 0,3–0,5 điểm, chưa tới một phần mười khoảng cách Việt–Anh.")

    H(3, "4.6.4. Các quyết định trên tập kiểm định đáng tin đến mức nào")
    P("Tập kiểm định được dùng cho hai loại quyết định, và hai loại này chuyển sang tập kiểm tra với mức độ khác nhau. Các quyết định "
      "về phương pháp, so trên cùng một mô hình, chuyển sang tập kiểm tra tốt: mức tăng của L4 là +3,99 và +3,81 điểm trên "
      "tập kiểm định so với +3,97 và +5,21 điểm trên tập kiểm tra; few-shot không vượt zero-shot trên tập kiểm định và làm giảm 2,80 điểm trên "
      "tập kiểm tra; SFT tăng 7,44 điểm trên tập kiểm định và 5,48 điểm trên tập kiểm tra. Đây là so sánh cặp (cùng mô hình, cùng câu hỏi, chỉ "
      "khác phương pháp), nên ít phụ thuộc vào việc tập kiểm định có những cơ sở dữ liệu nào.")
    P("Xếp hạng giữa hai mô hình thì không chuyển sang tập kiểm tra. Trên tập kiểm định, Qwen2.5-Coder-7B hơn Gemma 4 E4B 4,72 điểm, "
      "và khi lấy mẫu lại có hoàn lại theo cơ sở dữ liệu (10.000 lần), Qwen thắng trong 99,6% số lần, nên thứ hạng "
      "trên tập kiểm định không phải do nhiễu. Trên tập kiểm tra, Gemma thắng ở 8/11 cơ sở dữ liệu, cách xa nhất ở "
      "debit_card_specializing (57,8% so với 34,4%) và thrombosis_prediction (47,9% so với 34,4%); Gemma cũng "
      "thắng với câu hỏi tiếng Anh (54,56% so với 52,80%), nên sự đảo chiều không do ngôn ngữ. Độ phức tạp SQL "
      "không giải thích được sự đảo chiều (SQL chuẩn của tập kiểm định trung bình 176 ký tự so với 161 ký tự ở tập kiểm tra, cùng "
      "khoảng 0,9 phép JOIN mỗi câu), nguồn dịch cũng vậy (trên tập kiểm định, Qwen dẫn ở cả ba nhóm dịch bởi người, GPT và "
      "mô hình mở). Cách giải thích còn lại là mỗi mô hình mạnh yếu khác nhau theo từng cơ sở dữ liệu, trong khi tập kiểm định "
      "chỉ có 7 cơ sở dữ liệu, một trong số đó chỉ có 6 câu.")
    P("Hệ quả là việc chọn cấu hình phản hồi và chọn checkpoint trên tập kiểm định đáng tin, còn việc chọn Qwen2.5-Coder-7B "
      "làm mô hình chính chỉ đúng với 7 cơ sở dữ liệu của tập kiểm định. Giữ Gemma trong toàn bộ thực nghiệm là biện pháp "
      "phòng ngừa, và trên tập kiểm tra nó đã phát huy tác dụng. Nếu làm lại, nên chọn mô hình trên một tập kiểm định có nhiều cơ "
      "sở dữ liệu hơn, kể cả khi mỗi cơ sở dữ liệu có ít câu hơn.")

    # 4.7 --------------------------------------------------------------
    H(2, "4.7. SO SÁNH VỚI CÁC CÔNG TRÌNH ĐÃ CÔNG BỐ")
    P("Hiện chưa có nhiều kết quả công bố trên ViBIRD dev với mô hình mở cỡ nhỏ; công trình gần nhất "
      "(Dinh & Tran, 2026) tập trung vào cách chọn ví dụ few-shot. Bảng {T:related} vì vậy đặt kết quả của đề tài "
      "cạnh các công trình trên BIRD dev tiếng Anh để tham khảo.")
    T("related", "Kết quả của đề tài và một số công trình trên BIRD dev / ViBIRD dev",
      ["Công trình", "Câu hỏi", "Mô hình nền", "Phương pháp", "EX (%)"],
      [["BIRD (Li et al., 2023)", "Anh", "GPT-4", "Zero-shot + kiến thức ngoài", "46,35"],
       ["DIN-SQL (Pourreza & Rafiei, 2023)", "Anh", "GPT-4", "Phân rã nhiều bước, tự sửa", "50,72"],
       ["DAIL-SQL (Gao et al., 2024)", "Anh", "GPT-4", "Chọn ví dụ few-shot", "54,76"],
       ["CodeS-7B (Li et al., 2024)", "Anh", "CodeS-7B", "Tiền huấn luyện SQL + SFT", "57,00"],
       ["SQL-R1 (Ma et al., 2025)", "Anh", "Qwen2.5-Coder-7B", "Học tăng cường, suy luận dài", "67,10"],
       ["Arctic-Text2SQL-R1 (Yao et al., 2025)", "Anh", "Mô hình mở 32B", "Học tăng cường, suy luận dài", "70,47"],
       ["Đề tài (A)", "Anh", "Qwen2.5-Coder-7B", "Zero-shot + L4", "57,30"],
       ["Đề tài (A)", "Anh", "Gemma 4 E4B", "Zero-shot + L4", "59,52"],
       ["Đề tài (A)", "Việt", "Qwen2.5-Coder-7B", "Zero-shot + L4", "51,56"],
       ["Đề tài (A)", "Việt", "Gemma 4 E4B", "Zero-shot + L4", "56,58"],
       ["Đề tài (B)", "Việt", "Qwen2.5-Coder-7B", "QLoRA SFT + L4", "56,13"]],
      [2900, 800, 1900, 2500, 971], "llllc")
    P("Các con số trong bảng không so sánh trực tiếp được, vì khác nhau về ngôn ngữ câu hỏi, cỡ mô hình, chế độ "
      "suy luận và cách lọc lược đồ. Bảng chỉ cho thấy vị trí tương đối. Với câu hỏi tiếng Anh, mô hình mở 4,5–7,6B "
      "tắt chế độ suy nghĩ cùng vòng phản hồi khoảng 1,2–1,3 lần gọi mỗi câu đạt 57,30–59,52%, cùng khoảng với "
      "các hệ thống dùng GPT-4 năm 2023 và với CodeS-7B. Các hệ thống học tăng cường có suy luận dài vẫn cao hơn "
      "khoảng 10 điểm. Đây là hướng mở rộng được bàn ở phần Kết luận.")
    return c
