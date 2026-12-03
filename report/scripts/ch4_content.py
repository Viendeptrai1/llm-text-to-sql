"""Chapter 4, shortened. Numbers come from outputs/ via the notebooks."""

from pathlib import Path

from doc import Chapter
from wx import mdelim, mfrac, mr, msub, msum

REPO = Path(__file__).resolve().parents[2]
FIG = REPO / "report" / "hinh"


def build(media):
    c = Chapter(4, [f"_Toc{i}" for i in range(37, 63)], media)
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

    H(3, "4.1.2. Thiết lập đo")
    P("Thực nghiệm đi qua ba giai đoạn trên hai hạ tầng phục vụ mô hình (Bảng {T:conditions}). Giai đoạn sàng lọc "
      "chọn mô hình và thiết kế phản hồi ban đầu trên tập kiểm định, khi prompt chưa có mô tả cột (Điều kiện A). "
      "Mọi kết quả chính trên tập kiểm tra, cùng việc chọn hai thành phần cuối của PHTT, dùng đầu vào D (mục 3.3) "
      "trên cùng hạ tầng vLLM. Qwen-SFT được đánh giá ở Điều kiện B (mục 3.6.3). Báo cáo chỉ so sánh trong cùng "
      "một thiết lập.")
    T("conditions", "Các thiết lập đo",
      ["Thành phần", "Điều kiện A (sàng lọc)", "Đầu vào D (kết quả chính)", "Điều kiện B (Qwen-SFT)"],
      [["Dùng cho", "Chọn mô hình, thiết kế phản hồi ban đầu, few-shot trên tập kiểm định",
        "Chọn thành phần cuối của PHTT trên tập kiểm định; mọi kết quả của hai mô hình gốc trên tập kiểm tra",
        "Chọn checkpoint; so sánh trước/sau SFT"],
       ["Phục vụ mô hình", "vLLM 0.34.0, bf16, NVIDIA L4", "vLLM 0.34.0, bf16, NVIDIA L40S",
        "Transformers + PEFT, NF4, NVIDIA T4"],
       ["Mô tả cột trong prompt", "Không", "Có, toàn bộ", "Có, toàn bộ"],
       ["Giới hạn chạy SQL", "30 giây", "30 giây", "Không giới hạn"]],
      [1700, 2300, 2900, 2171], "llll")
    P("Mọi thí nghiệm dùng giải mã tham lam (temperature = 0), tối đa 1.024 token sinh, tắt chế độ suy nghĩ "
      "ở mọi mô hình và ghim phiên bản trọng số. Không prompt nào bị cắt. Do vLLM gom batch động, hai lần chạy "
      "độc lập có thể lệch tới 0,3–0,4 điểm EX, nên lần thử đầu của các cấu hình trong cùng bảng có thể lệch nhau "
      "vài câu; vì vậy số câu sửa đúng và làm sai luôn được tính so với lần thử đầu của chính lượt chạy đó. Kết "
      "quả thang L0–L4 ở Điều kiện A trên tập kiểm tra, đo trước khi có đầu vào D, được giữ ở Phụ lục C.")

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
    F("models", FIG / "hinh-4-1-chon-mo-hinh-tune.png", "EX zero-shot của 12 mô hình trên tập kiểm định", width_cm=13.5)
    P("Ba mô hình đầu bỏ xa phần còn lại khoảng 8 điểm. Theo kiểm định McNemar, Qwen2.5-Coder-7B hơn Gemma 4 E4B "
      "(72 câu chỉ Qwen đúng so với 46 câu chỉ Gemma đúng, p = 0,021) và hơn Qwen3.5-9B (p = 0,003); Gemma và "
      "Qwen3.5-9B không khác biệt có ý nghĩa (p = 0,53). Mô hình mới hơn chưa chắc tốt hơn: Qwen3-8B thấp hơn "
      "Qwen2.5-Coder-7B 13,8 điểm. Nhóm chọn Qwen2.5-Coder-7B làm mô hình chính và Gemma 4 E4B làm mô hình thứ "
      "hai, khác hãng và khác thế hệ, để kiểm tra phản hồi thực thi có hiệu quả trên nhiều họ mô hình hay không.")

    # 4.3 --------------------------------------------------------------
    H(2, "4.3. THIẾT KẾ PHẢN HỒI THỰC THI TRÊN TẬP KIỂM ĐỊNH")
    H(3, "4.3.1. Điều kiện kích hoạt, gợi ý và số vòng (Điều kiện A)")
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
      "song hai phiên bản trong cùng một phiên máy: trên Qwen, gợi ý lược đồ nâng EX từ 60,80% lên 62,43% (9 câu "
      "sửa thêm, không câu nào bị làm sai, p = 0,004); trên Gemma, vốn ít viết sai tên cột, kết quả gần như "
      "không đổi (57,89% và 57,71%, p = 1,00). Mốc 60,80% của Qwen thấp hơn 60,98% ở Bảng {T:design} vì đây là "
      "lượt chạy lại trong phiên mới (mục 4.1.2). Cấu hình chốt ở giai đoạn này, gọi là **PHTT cơ bản**, gồm kích "
      "hoạt empty, gợi ý giá trị, gợi ý lược đồ và tối đa 2 vòng (cột cuối của Hình {F:design}).")
    P("Bước này cũng làm lộ ra lỗi trong dữ liệu. Ở phiên bản tập kiểm định cũ (560 câu), gợi ý giá trị bị ghi nhận 9 "
      "câu “làm sai” ở mỗi mô hình; khi xem lại, 17/18 trường hợp rơi vào 9 câu có SQL chuẩn lọc sai dạng giá "
      "trị (chẳng hạn 'Little Mermaid' thay vì 'The Little Mermaid'). Mô hình đã truy vấn đúng dữ liệu thật, "
      "nhưng EX lại thưởng cho kết quả rỗng của SQL chuẩn. Phát hiện này dẫn tới bước kiểm tra SQL chuẩn tự "
      "động ở mục 4.1.1.")
    P("Cũng trên tập kiểm định, nhóm thử ba cấu hình few-shot. Không cấu hình nào vượt zero-shot; chọn ví dụ gần "
      "nhất theo TF-IDF còn làm Qwen giảm 4,35–4,72 điểm (p < 0,05). Cấu hình ba ví dụ ngẫu nhiên (random-k3) được "
      "giữ làm đại diện few-shot khi chạy trên tập kiểm tra.")

    H(3, "4.3.2. Kết quả đáng ngờ và chẩn đoán nguyên nhân (đầu vào D)")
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
    P("Hai dấu hiệu đầu gắn cờ câu sai nhiều gấp 7–17 lần câu đúng nên được giữ; dấu hiệu thứ ba không gắn cờ câu "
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
      "(p = 0,001). Chẩn đoán nguyên nhân không làm EX thay đổi có ý nghĩa, dù đứng riêng hay thêm vào sau kiểm "
      "tra đáng ngờ (+4/−1, p = 0,38 ở Qwen; +5/−6, p = 1,00 ở Gemma). Chẩn đoán vẫn được giữ trong cấu hình cuối "
      "vì hai lý do: chi phí không đáng kể (thông điệp dài thêm khoảng 55–65 ký tự, tức khoảng 15 token, tổng token "
      "mỗi câu tăng dưới 1%), và mã nguyên nhân ghi trong nhật ký là căn cứ cho phân tích lỗi ở mục 4.6.1. Cấu hình "
      "cuối này được gọi là **PHTT**. Bảng kết quả trên tập kiểm tra vẫn tách riêng đóng góp của từng thành phần.")

    # 4.4 --------------------------------------------------------------
    H(2, "4.4. KẾT QUẢ TRÊN TẬP KIỂM TRA")
    P("Mọi kết quả trong mục này được đo trên đủ 1.534 câu của tập kiểm tra, không thiếu dự đoán nào. Trừ mục "
      "4.4.3, mọi cấu hình dùng đầu vào D.")
    H(3, "4.4.1. Bảng kết quả cuối")
    P("Bảng {T:final} và Hình {F:final} trình bày thang cấu hình của mục 3.5.1 trên hai mô hình gốc. Mỗi cột cộng "
      "thêm một thành phần của phản hồi; cột PHTT là cấu hình cuối; cột tự xem lại là đối chứng.")
    T("final", "EX và Soft F1 (%) trên tập kiểm tra (đầu vào D)",
      ["Cấu hình", "Qwen: EX", "Qwen: Soft F1", "Gemma: EX", "Gemma: Soft F1", "Lần gọi / câu"],
      [["Zero-shot", "46,22", "49,32", "54,17", "56,80", "1,00"],
       ["+ Báo lỗi/rỗng", "48,63 (34/0)", "52,17", "57,82 (56/0)", "60,94", "1,23–1,29"],
       ["+ Gợi ý giá trị", "49,80 (57/0)", "53,66", "59,26 (79/0)", "62,60", "1,21–1,30"],
       ["+ Gợi ý lược đồ", "50,52 (71/0)", "54,51", "58,87 (73/0)", "62,25", "1,21–1,30"],
       ["+ Kết quả đáng ngờ", "52,09 (89/0)", "56,02", "61,28 (104/0)", "64,75", "1,26–1,36"],
       ["PHTT (+ Chẩn đoán)", "52,22 (92/0)", "56,13", "61,47 (112/0)", "65,01", "1,27–1,36"],
       ["Tự xem lại", "45,31 (16/29)", "48,34", "55,74 (45/21)", "58,29", "2,22–2,25"]],
      [2700, 1450, 1250, 1450, 1250, 1171], "lccccc",
      notes="Trong ngoặc: số câu sửa đúng / làm sai so với lần thử đầu của chính lượt chạy. Zero-shot là lần thử "
            "đầu của lượt PHTT. Khoảng tin cậy Wilson 95% của PHTT: [49,71; 54,71] ở Qwen và [59,01; 63,88] ở Gemma.",
      bold_rows=(5,))
    F("final", FIG / "hinh-4-3-bang-cuoi-dev.png", "EX trên tập kiểm tra theo thang cấu hình (đầu vào D)")
    P("So với zero-shot, PHTT tăng EX 6,00 điểm ở Qwen2.5-Coder-7B (46,22% → 52,22%) và 7,30 điểm ở Gemma 4 E4B "
      "(54,17% → 61,47%), với khoảng 1,3 lần gọi mỗi câu. Trong cùng lượt chạy, PHTT sửa đúng 92 câu ở Qwen và 112 "
      "câu ở Gemma mà không làm sai câu nào (p < 10^{−27}). Tỷ lệ SQL chạy được tăng từ 88,20% lên 98,24% ở Qwen "
      "và từ 94,26% lên 99,35% ở Gemma. Soft F1 đi cùng chiều với EX ở mọi cột và luôn cao hơn EX khoảng 3–4 "
      "điểm, nghĩa là phần lớn câu sai không gần đúng mà sai hẳn (mục 4.6.1).")
    P("Đọc theo từng bậc của thang:")
    B("**Báo lỗi/rỗng** mang lại mức tăng lớn nhất: +2,41 điểm ở Qwen và +3,65 điểm ở Gemma.",
      "**Gợi ý giá trị** thêm 1,17 và 1,44 điểm.",
      "**Gợi ý lược đồ** thêm 0,72 điểm ở Qwen nhưng bớt 0,39 điểm ở Gemma; cả hai đều không có ý nghĩa thống kê "
      "(p = 0,06 và 0,11). Gemma ít khi viết sai tên cột nên ít được kích hoạt hơn.",
      "**Kết quả đáng ngờ** thêm 1,57 điểm ở Qwen và 2,41 điểm ở Gemma, mức tăng lớn thứ hai của thang, trên nhóm "
      "câu chạy ra dữ liệu mà các bậc trước không chạm tới.",
      "**Chẩn đoán nguyên nhân** thêm 0,13 và 0,19 điểm, không có ý nghĩa thống kê, khớp với kết quả trên tập kiểm "
      "định (mục 4.3.2).",
      "**Tự xem lại** tốn gần gấp đôi lượt gọi nhưng làm Qwen giảm 0,91 điểm và chỉ giúp Gemma 1,57 điểm, kém xa "
      "mọi cấu hình có thông tin thực thi. Phần quyết định là nội dung phản hồi, không phải việc được gọi thêm một "
      "lượt.")
    P("Mức tăng trên tập kiểm tra tương đương mức đã thấy trên tập kiểm định (+5,63 điểm ở Qwen và +6,71 điểm ở "
      "Gemma). Gemma vượt Qwen ở cả zero-shot và PHTT (p < 10^{−10}), ngược với thứ hạng trên tập kiểm định; mục "
      "4.6.4 phân tích sự đảo chiều này.")

    H(3, "4.4.2. So sánh với few-shot")
    F("fewshot", FIG / "hinh-4-4-fewshot-dev.png", "EX trên tập kiểm tra của few-shot (3 ví dụ ngẫu nhiên) và PHTT cơ bản (đầu vào D)",
      width_cm=13.5)
    P("Với đầu vào D, few-shot không giúp Qwen (46,61% so với 46,22% của zero-shot, p = 0,73) và làm Gemma giảm 2,87 "
      "điểm (51,30% so với 54,17%, p = 0,001; Hình {F:fewshot}), trong khi tốn thêm 360–380 token mỗi câu. Kết "
      "quả này lặp lại kết luận ở Điều kiện A (Phụ lục C): ví dụ thuộc cơ sở dữ liệu khác không giúp mô hình bám "
      "lược đồ mục tiêu. Ghép few-shot với PHTT cơ bản cho Qwen 52,28%, cao hơn PHTT cơ bản 1,76 điểm nhưng chưa "
      "có ý nghĩa thống kê (p = 0,065) và ngang PHTT (52,22%). Cấu hình ghép này chưa được chạy cho Gemma.")

    H(3, "4.4.3. Tinh chỉnh QLoRA và kết hợp với phản hồi thực thi (Điều kiện B)")
    P("Mục này đo ở Điều kiện B, nên không so trực tiếp với Bảng {T:final} (mục 3.6.3). Phiên huấn luyện chính thức chạy đủ 2 epoch (1.022 bước cập nhật) trên 8.162 mẫu, mất 5,81 giờ trên một "
      "GPU A100 80 GB, bộ nhớ cấp phát đỉnh 20,8 GiB; cấu hình chi tiết ở mục 3.6.2. Hai checkpoint cuối epoch được "
      "chấm EX trên tập kiểm định ở Điều kiện B (Bảng {T:ckpt}).")
    T("ckpt", "Chọn checkpoint trên tập kiểm định (Điều kiện B)",
      ["Mốc", "Loss trên tập kiểm định", "EX (%)", "SQL chạy được (%)", "Câu SQL lỗi"],
      [["Mô hình gốc", "0,188", "57,17", "92,74", "40"],
       ["SFT, epoch 1 (bước 511)", "0,118", "64,07", "96,37", "20"],
       ["SFT, epoch 2 (bước 1.022)", "0,129", "64,61", "97,10", "16"]],
      [3000, 1500, 1400, 1750, 1421], "lcccc", bold_rows=(2,))
    F("loss", FIG / "hinh-4-5-loss-sft.png", "Loss trên dữ liệu SFT và tập kiểm định theo bước cập nhật")
    P("Loss trên tập kiểm định chạm đáy rất sớm (0,115 ở bước 100) rồi tăng nhẹ, trong khi EX trên tập kiểm định vẫn tăng tới cuối "
      "epoch 2 (Hình {F:loss}, Bảng {T:ckpt}). Vì loss và EX đi ngược nhau, nhóm chọn checkpoint theo EX và cố định "
      "checkpoint 1022 trước khi chạy trên tập kiểm tra.")
    T("sft", "Qwen gốc và Qwen-SFT trên tập kiểm tra (Điều kiện B, zero-shot)",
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
    P("Áp dụng PHTT cơ bản (cấu hình L4 trong Phụ lục C) lên Qwen-SFT tăng thêm 3,52 điểm, đạt 56,13%, tức cao "
      "hơn mô hình gốc cùng Điều kiện B 9,00 điểm. Trong cùng lượt chạy, PHTT cơ bản sửa đúng 54 câu và không làm "
      "sai câu nào (p = 1,1 × 10^{−16}); 51 câu được sửa ngay ở vòng thứ nhất. Hai hướng nhắm cùng một loại lỗi "
      "nhưng ở hai thời điểm khác nhau: SFT giảm lỗi tên cột ngay ở lần thử đầu, còn phản hồi thực thi sửa phần "
      "lỗi và lệch giá trị còn lại khi có tín hiệu thực thi (mục 4.6.1). PHTT (có kiểm tra đáng ngờ và chẩn đoán) "
      "chưa được chạy trên Qwen-SFT.")

    # 4.5 --------------------------------------------------------------
    H(2, "4.5. PHÂN TÍCH")
    H(3, "4.5.1. Phản hồi thực thi sửa được những lỗi nào")
    F("repair", FIG / "hinh-4-6-sua-theo-trang-thai.png", "Tỷ lệ câu sai được PHTT sửa đúng theo trạng thái lần thử đầu",
      width_cm=13.5)
    P("Hình {F:repair} cho thấy tỷ lệ câu sai được PHTT sửa đúng theo trạng thái của lần thử đầu. Với câu báo lỗi, "
      "PHTT sửa được 23,9% ở Qwen và 35,4% ở Gemma; với câu trả về 0 dòng, 18,8% và 33,3%; với câu trả về toàn "
      "NULL, 25,7% và 51,7%; với câu chạy ra dữ liệu nhưng bị gắn cờ đáng ngờ, 21,6% (16/74 câu) và 41,3% (26/63 "
      "câu). Không câu quá hạn nào được sửa (1 câu ở Qwen, 7 câu ở Gemma). Số câu SQL nộp cuối còn lỗi hoặc quá hạn "
      "giảm từ 181 xuống 27 ở Qwen và từ 89 xuống 11 ở Gemma.")
    P("Ở cả hai mô hình, PHTT không làm sai câu nào. Điều này không có nghĩa mô hình luôn sửa đúng: gần như mọi câu "
      "được kích hoạt đều đã sai từ đầu (418/419 câu ở Qwen, 307/309 câu ở Gemma), và quy tắc chọn câu nộp còn lùi "
      "về lần chạy được gần nhất. Con số 0 cho thấy cách chọn câu cần sửa là an toàn; mô hình sửa giỏi đến đâu thì "
      "đo bằng tỷ lệ sửa đúng ở trên. Phần còn lại của giới hạn, các câu chạy ra dữ liệu nhưng sai mà không có dấu "
      "hiệu nào, được bàn ở mục 4.6.1.")

    H(3, "4.5.2. Theo độ khó")
    F("difficulty", FIG / "hinh-4-7-do-kho.png", "EX trước và sau PHTT theo độ khó trên tập kiểm tra (đầu vào D)")
    P("PHTT tăng EX ở cả ba nhóm độ khó (Hình {F:difficulty}). Ở Qwen, mức tăng là +5,73 điểm ở nhóm dễ, +5,82 "
      "điểm ở nhóm trung bình và +8,28 điểm ở 145 câu khó; ở Gemma là +6,59, +8,62 và +7,59 điểm. Câu trung bình "
      "và khó thường dài, nhiều phép nối và nhiều điều kiện lọc chuỗi, nên dễ sai tên cột hoặc sai dạng giá trị, "
      "đúng loại lỗi mà các gợi ý nhắm tới. Kết quả theo loại câu SQL ở mục 4.6.1 và Phụ lục C.")

    H(3, "4.5.3. Khoảng cách tiếng Việt – tiếng Anh")
    F("language", FIG / "hinh-4-8-viet-anh.png",
      "EX với câu hỏi tiếng Việt và tiếng Anh gốc trên tập kiểm tra (đầu vào D, PHTT cơ bản)", width_cm=13.5)
    P("Chạy lại hai mô hình gốc với câu hỏi và kiến thức ngoài tiếng Anh gốc của BIRD trên cùng 1.534 câu, với PHTT "
      "cơ bản (cấu hình duy nhất đã chạy bằng tiếng Anh), cho thấy câu hỏi tiếng Việt thấp hơn 6,52 điểm ở "
      "zero-shot và 7,17 điểm sau PHTT cơ bản ở Qwen, 2,61 và 2,28 điểm ở Gemma (Hình {F:language}; p ≤ 0,013). "
      "Phản hồi tăng EX gần như nhau ở hai ngôn ngữ (tiếng Anh: +5,28 điểm ở Qwen, +4,44 điểm ở Gemma), nên không "
      "thu hẹp khoảng cách. So với Điều kiện A (5,21 và 3,19 điểm ở zero-shot, Phụ lục C), mô tả cột nới khoảng "
      "cách của Qwen và thu hẹp khoảng cách của Gemma. Gemma tiếng Việt sau PHTT (61,47%) đã vượt chính nó ở "
      "zero-shot tiếng Anh (56,71%). Mục 4.6.3 phân tích phần chênh lệch này theo loại lỗi.")

    H(3, "4.5.4. Chi phí suy luận")
    T("cost", "Chi phí suy luận trung bình mỗi câu trên tập kiểm tra (đầu vào D)",
      ["Mô hình", "Cấu hình", "EX (%)", "Lần gọi / câu", "Token / câu (vào + ra)"],
      [["Qwen2.5-Coder-7B", "Zero-shot", "46,22", "1,00", "1.975"],
       ["", "Few-shot", "46,61", "1,00", "2.336"],
       ["", "PHTT", "52,22", "1,36", "2.756"],
       ["", "Tự xem lại", "45,31", "2,22", "4.669"],
       ["Gemma 4 E4B", "Zero-shot", "54,17", "1,00", "2.137"],
       ["", "Few-shot", "51,30", "1,00", "2.516"],
       ["", "PHTT", "61,47", "1,27", "2.807"],
       ["", "Tự xem lại", "55,74", "2,25", "5.049"]],
      [2900, 1600, 1300, 1600, 1671], "llccc",
      notes="Token đếm theo tokenizer của từng mô hình, cộng mọi lần gọi.")
    F("cost", FIG / "hinh-4-9-chi-phi.png", "EX theo số token mỗi câu: zero-shot, PHTT và tự xem lại (đầu vào D)",
      width_cm=13.5)
    P("So với zero-shot, PHTT tăng tổng token 40% ở Qwen và 31% ở Gemma (Bảng {T:cost}, Hình {F:cost}), vì trung "
      "bình mỗi câu chỉ cần thêm 0,27–0,36 lượt gọi. Few-shot thêm token vào mọi câu (18%) mà không tăng EX. Tự xem "
      "lại tốn 2,4 lần token mà chỉ đổi EX −0,91 và +1,57 điểm. Chi phí huấn luyện SFT là một lần: 5,81 giờ huấn "
      "luyện, 8,67 giờ cho cả phiên tính cả chấm EX trên tập kiểm định và sao lưu.")

    # 4.6 --------------------------------------------------------------
    H(2, "4.6. THẢO LUẬN")
    P("Các mục trên cho biết mỗi phương pháp tăng bao nhiêu điểm. Mục này đặt các kết quả cạnh nhau để trả lời "
      "bốn câu hỏi: phản hồi thực thi còn sai ở đâu và vì sao, tinh chỉnh thay đổi hành vi mô hình ra sao, phần "
      "chênh lệch Việt–Anh nằm ở đâu, và các quyết định đưa ra trên tập kiểm định đáng tin đến mức nào. Trừ khi ghi "
      "khác, “lần thử đầu” là câu SQL đầu tiên trong chính lượt chạy PHTT.")

    H(3, "4.6.1. Phản hồi thực thi còn sai ở đâu")
    P("Bảng {T:status} chia 1.534 câu của tập kiểm tra theo trạng thái lần thử đầu.")
    T("status", "Trạng thái lần thử đầu và số câu PHTT sửa đúng trên tập kiểm tra (đầu vào D)",
      ["Mô hình", "Đúng ngay", "Lỗi hoặc quá hạn", "Rỗng hoặc toàn NULL", "Đáng ngờ", "Chạy ra dữ liệu, không dấu hiệu",
       "PHTT sửa đúng", "EX sau PHTT (%)", "Trần (%)"],
      [["Qwen2.5-Coder-7B", "709", "181", "163", "74", "407", "92 (22,0%)", "52,22", "73,47"],
       ["Gemma 4 E4B", "831", "89", "155", "63", "396", "112 (36,5%)", "61,47", "74,19"]],
      [1800, 800, 900, 1000, 800, 1300, 1100, 900, 800], "lcccccccc",
      notes="Các nhóm sau cột “Đúng ngay” chỉ gồm câu sai ở lần thử đầu. Trong ngoặc: tỷ lệ sửa đúng trong nhóm "
            "được kích hoạt (lỗi, quá hạn, rỗng, toàn NULL, đáng ngờ). Trần: EX đạt được nếu mọi câu được kích hoạt "
            "đều được sửa đúng, tức giới hạn trên của mọi phương pháp chỉ kích hoạt theo tín hiệu thực thi.")
    P("Bảng này cho ba nhận xét.")
    P("**Thứ nhất, phương pháp kích hoạt theo tín hiệu thực thi có trần khoảng 73–74%.** Kiểm tra kết quả đáng ngờ "
      "nâng trần này thêm khoảng 4–5 điểm so với chỉ kích hoạt khi lỗi hoặc rỗng, nhưng vẫn còn 407 câu ở Qwen và "
      "396 câu ở Gemma (26–27% tập kiểm tra) chạy ra dữ liệu mà không có dấu hiệu nào để vòng sửa bám vào.")
    P("**Thứ hai, PHTT còn cách xa trần của chính nó.** PHTT sửa đúng 22,0% số câu được kích hoạt ở Qwen và 36,5% ở "
      "Gemma, nên còn cách trần 21,3 và 12,7 điểm. Thêm vòng sửa không thu hẹp khoảng này: ở giai đoạn thiết kế, "
      "vòng thứ ba và thứ tư chỉ thêm tối đa 0,18 điểm (mục 4.3.1). Trên tập kiểm định, khoảng hai phần ba số câu "
      "sửa trượt kết thúc bằng một câu chạy ra dữ liệu nhưng vẫn sai, tức mô hình đã sửa hết lỗi mà thông điệp chỉ "
      "ra nhưng chọn sai ý; chỉ khoảng một phần ba còn lỗi hoặc rỗng. Nút thắt vì vậy nằm ở khả năng của mô hình, "
      "không nằm ở khâu phát hiện câu sai hay ở lượng thông tin trong thông điệp, điều cũng khớp với việc thêm "
      "chẩn đoán nguyên nhân gần như không đổi EX.")
    P("**Thứ ba, khả năng dùng phản hồi khác nhau giữa các mô hình.** Gemma sửa được 36,5% số câu được kích hoạt, "
      "gần 1,7 lần Qwen. Khác biệt này cũng xuất hiện ở cấu hình tự xem lại, không có thông tin thực thi. Qwen đổi SQL "
      "ở 18,8% số câu (289 câu); trong 79 câu đúng bị đổi, 29 câu thành sai, và chỉ 8 câu thuộc nhóm chạy ra dữ liệu "
      "nhưng sai được sửa đúng. Gemma đổi SQL ở 21,3% số câu (326 câu); trong 100 câu đúng bị đổi, chỉ 21 câu thành "
      "sai, và có 23 câu thuộc nhóm chạy ra dữ liệu nhưng sai được sửa đúng. Như vậy nhận định của Huang et al. "
      "(2024) rằng mô hình khó tự sửa khi không có tín hiệu bên ngoài đúng với Qwen2.5-Coder-7B nhưng không hoàn toàn "
      "đúng với Gemma: khả năng tự sửa là thuộc tính của từng mô hình, không phải giới hạn chung của LLM cỡ nhỏ.")
    P("Bảng {T:wrong} phân rã các câu còn sai sau PHTT theo hình dạng kết quả so với đáp án chuẩn.")
    T("wrong", "Câu còn sai sau PHTT theo hình dạng kết quả trả về (tập kiểm tra, đầu vào D)",
      ["Kết quả so với đáp án", "Qwen: không kích hoạt", "Qwen: kích hoạt, sửa trượt",
       "Gemma: không kích hoạt", "Gemma: kích hoạt, sửa trượt"],
      [["Không chạy được", "0", "27", "1", "12"],
       ["Rỗng", "0", "74", "0", "39"],
       ["Sai số cột", "86", "26", "73", "21"],
       ["Đúng số cột, sai số dòng", "122", "47", "127", "38"],
       ["Cùng kích thước, sai giá trị", "199", "152", "195", "85"],
       ["Tổng", "407", "326", "396", "195"]],
      [2900, 1550, 1550, 1550, 1521], "lcccc", bold_rows=(5,))
    P("Phân rã này cho thấy bốn điều.")
    B("**Loại sai nhiều nhất là cùng kích thước nhưng sai giá trị** (48% số câu sai ở cả hai mô hình): câu trả lời "
      "đúng cấu trúc nhưng chọn nhầm thực thể, nhầm cột hoặc nhầm điều kiện. Đây là lỗi về nghĩa thuần túy.",
      "**Câu sai thường sai hẳn chứ không gần đúng.** Soft F1 trung bình của các câu sai chỉ là 8,6 ở Qwen và 10,2 "
      "ở Gemma; 75% câu sai của Qwen có Soft F1 bằng 0, chỉ khoảng 10% có Soft F1 từ 0,5 trở lên.",
      "**Sai số cột (15–16% số câu sai) một phần là sai hình thức**: mô hình trả thừa hoặc thiếu cột so với câu "
      "hỏi, mà EX của BIRD chấm chặt số và thứ tự cột.",
      "**Trong nhóm đã kích hoạt mà sửa trượt**, ba mã chẩn đoán chiếm phần lớn: sai tên cột (122 câu ở Qwen, 41 ở "
      "Gemma), điều kiện lọc không khớp (94 và 74) và kết quả là một số 0 (57 và 37). Qwen yếu rõ ở khâu ghép tên cột "
      "với lược đồ.")
    P("Theo loại câu SQL chuẩn, tỷ lệ sai cao nhất ở câu có truy vấn con lồng nhau (64,2% ở Qwen, 56,1% ở Gemma), "
      "câu GROUP BY (61,8% và 44,7%) và câu nối bảng có sắp xếp (60,0% và 45,0%), thấp nhất ở câu chỉ gộp (31,3% và "
      "32,7%) và câu chỉ lọc (39,5% và 27,7%). Tóm lại, phản hồi thực thi đã xử lý phần lớn lỗi mà thực thi phát hiện "
      "được; phần còn lại là lỗi hiểu câu hỏi, không để lại dấu vết trong cơ sở dữ liệu. Đây là lý do cần hướng thay "
      "đổi chính mô hình (mục 4.6.2).")

    H(3, "4.6.2. Tinh chỉnh thay đổi hành vi mô hình như thế nào")
    P("Mục này dùng kết quả Điều kiện B (mục 4.4.3). Ngoài việc giảm lỗi tên cột, SFT để lại ba dấu vết trong nhật ký.")
    B("**Không còn viết chuỗi tiếng Việt vào câu SQL.** Qwen2.5-Coder-7B gốc ở Điều kiện A viết chuỗi tiếng Việt "
      "vào SQL ở 29 câu của tập kiểm tra (mục 4.6.3); Qwen-SFT không còn câu nào. Vì Điều kiện B còn thêm mô tả cột vào "
      "prompt, phần này chưa tách được tác dụng riêng của SFT.",
      "**Ít đổi câu trả lời khi được yêu cầu xem lại.** Ở cấu hình tự xem lại (L1, Phụ lục C), Qwen-SFT chỉ đổi SQL "
      "ở 9,0% số câu (138 câu), so với 18,1% của Qwen gốc ở Điều kiện A. Lời nhắc chung chung ở L2 và L3 chỉ làm "
      "Qwen-SFT sửa được 3 câu, còn thông điệp cụ thể của PHTT cơ bản sửa được 54 câu.",
      "**Đổi đúng và đổi sai cùng lúc.** So với mô hình gốc trong cùng Điều kiện B, SFT sửa đúng 193 câu nhưng làm "
      "sai 109 câu vốn đúng, và nhóm 145 câu khó giảm từ 37,93% xuống 28,97%. Báo cáo chưa phân tích từng câu trong "
      "109 câu bị làm sai, nên chưa xác định được nguyên nhân.")
    P("Về mặt thực tế, Qwen-SFT kèm PHTT cơ bản đạt 56,13% ở Điều kiện B, còn Gemma gốc kèm PHTT đạt 61,47% với "
      "đầu vào D mà không cần huấn luyện. Hai con số này không so trực tiếp được vì khác điều kiện đo (mục 3.6.3). "
      "Muốn biết SFT có xứng với 8,67 giờ A100 hay không, cần huấn luyện lại adapter trên mô hình gốc bf16 rồi đo "
      "cùng thiết lập với hai mô hình gốc. Phân tích ở mục 4.6.1 cho thấy đây là hướng đáng làm: phần lớn câu còn "
      "sai là lỗi hiểu câu hỏi mà phản hồi thực thi không chạm tới, còn SFT tác động trực tiếp lên cách mô hình đọc "
      "câu hỏi và lược đồ.")

    H(3, "4.6.3. Phần chênh lệch tiếng Việt – tiếng Anh nằm ở đâu")
    P("Phân tích theo loại lỗi dưới đây được làm ở Điều kiện A, trước khi có đầu vào D, với PHTT cơ bản (L4). Bảng "
      "{T:langstatus} so lần thử đầu của cùng mô hình khi câu hỏi bằng tiếng Việt và khi câu hỏi bằng tiếng Anh gốc.")
    T("langstatus", "Trạng thái lần thử đầu theo ngôn ngữ câu hỏi (tập kiểm tra, Điều kiện A)",
      ["Mô hình", "Ngôn ngữ", "Đúng", "Lỗi hoặc quá hạn", "Rỗng hoặc toàn NULL", "Chạy ra dữ liệu nhưng sai",
       "PHTT cơ bản sửa đúng / được kích hoạt"],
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
      "tiếng Anh. Dù đây đúng là loại lỗi phản hồi nhắm tới, khoảng cách vẫn không thu hẹp vì hai lý do: bản tiếng "
      "Anh cũng được sửa với tỷ lệ tương đương, và với Qwen, phản hồi kém hiệu quả hơn khi câu hỏi bằng tiếng Việt "
      "(16,8% so với 24,1%). Vì thế khoảng cách của Qwen nới từ 5,21 lên 5,74 điểm, còn ở Gemma, nơi hai tỷ lệ gần nhau, "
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
      "CASE vẫn được xem là có dữ liệu; sau phản hồi vẫn còn 26 và 17 câu chứa chuỗi tiếng Việt. Cùng các câu đó, "
      "bản tiếng Anh sau phản hồi đúng 10 câu ở mỗi mô hình, bản tiếng Việt chỉ đúng 3 câu (Qwen) và 6 câu (Gemma). "
      "Phần chênh này tương đương 0,3–0,5 điểm, chưa tới một phần mười khoảng cách Việt–Anh. Phát hiện này dẫn tới "
      "hai dấu hiệu đáng ngờ của PHTT (kết quả là một số 0, chuỗi tiếng Việt không có trong cột). Với đầu vào D, "
      "dấu hiệu chuỗi tiếng Việt chỉ còn kích hoạt 1 câu ở mỗi mô hình, vì mô tả cột giúp mô hình dùng đúng giá "
      "trị được lưu.")

    H(3, "4.6.4. Các quyết định trên tập kiểm định đáng tin đến mức nào")
    P("Tập kiểm định được dùng cho hai loại quyết định, và hai loại này chuyển sang tập kiểm tra với mức độ khác nhau. Các quyết định "
      "về phương pháp, so trên cùng một mô hình, chuyển sang tập kiểm tra tốt: mức tăng của PHTT so với lần thử đầu là "
      "+5,63 và +6,71 điểm trên tập kiểm định so với +6,00 và +7,30 điểm trên tập kiểm tra; kiểm tra kết quả đáng ngờ "
      "tăng EX ở cả hai tập còn chẩn đoán nguyên nhân không đổi EX ở cả hai tập; few-shot không vượt zero-shot trên "
      "tập kiểm định và không giúp hoặc làm giảm EX trên tập kiểm tra; SFT tăng 7,44 điểm trên tập kiểm định và 5,48 "
      "điểm trên tập kiểm tra. Đây là so sánh cặp (cùng mô hình, cùng câu hỏi, chỉ "
      "khác phương pháp), nên ít phụ thuộc vào việc tập kiểm định có những cơ sở dữ liệu nào.")
    P("Xếp hạng giữa hai mô hình thì không chuyển sang tập kiểm tra. Trên tập kiểm định, Qwen2.5-Coder-7B hơn Gemma 4 E4B 4,72 điểm, "
      "và khi lấy mẫu lại có hoàn lại theo cơ sở dữ liệu (10.000 lần), Qwen thắng trong 99,6% số lần, nên thứ hạng "
      "trên tập kiểm định không phải do nhiễu (Điều kiện A). Trên tập kiểm tra với đầu vào D, Gemma thắng ở 9/11 cơ sở dữ "
      "liệu ở zero-shot và ở cả 11/11 sau PHTT, cách xa nhất ở debit_card_specializing (56,2% so với 32,8% ở "
      "zero-shot) và thrombosis_prediction (50,9% so với 31,3%); Gemma cũng thắng với câu hỏi tiếng Anh (56,71% so "
      "với 52,41%), nên sự đảo chiều không do ngôn ngữ. Độ phức tạp SQL "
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
       ["Đề tài (đầu vào D)", "Anh", "Qwen2.5-Coder-7B", "Zero-shot + PHTT cơ bản", "57,69"],
       ["Đề tài (đầu vào D)", "Anh", "Gemma 4 E4B", "Zero-shot + PHTT cơ bản", "61,15"],
       ["Đề tài (đầu vào D)", "Việt", "Qwen2.5-Coder-7B", "Zero-shot + PHTT", "52,22"],
       ["Đề tài (đầu vào D)", "Việt", "Gemma 4 E4B", "Zero-shot + PHTT", "61,47"],
       ["Đề tài (B)", "Việt", "Qwen2.5-Coder-7B", "QLoRA SFT + PHTT cơ bản", "56,13"]],
      [2900, 800, 1900, 2500, 971], "llllc")
    P("Các con số trong bảng không so sánh trực tiếp được, vì khác nhau về ngôn ngữ câu hỏi, cỡ mô hình, chế độ "
      "suy luận và cách lọc lược đồ. Bảng chỉ cho thấy vị trí tương đối. Với câu hỏi tiếng Anh, mô hình mở 4,5–7,6B "
      "tắt chế độ suy nghĩ cùng vòng phản hồi khoảng 1,2–1,3 lần gọi mỗi câu đạt 57,69–61,15%, cùng khoảng với "
      "các hệ thống dùng GPT-4 năm 2023 và với CodeS-7B. Với câu hỏi tiếng Việt, Gemma 4 E4B kèm PHTT đạt 61,47%. "
      "Các hệ thống học tăng cường có suy luận dài vẫn cao hơn khoảng 6–9 điểm. Đây là hướng mở rộng được bàn ở phần Kết luận.")
    return c
