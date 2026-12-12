"""Chapter 2 (background), shortened; formulas as Word equations (OMML)."""

from doc import Chapter
from wx import mbinom, mdelim, mfrac, mhat, mlimlow, mnary, mr, msqrt, msub, msup


def t(text):
    """Upright (non-italic) text inside an equation."""
    return mr(text, plain=True)


def build(media):
    c = Chapter(2, [f"_Toc{i}" for i in range(14, 21)], media)
    H, P, B, EQ = c.H, c.P, c.B, c.EQ
    x_lt = msub(mr("x"), mr("<t"))
    p_theta = msub(mr("P"), mr("θ"))

    H(1, "CHƯƠNG 2: CƠ SỞ LÝ THUYẾT")
    P("Chương này tóm tắt các kiến thức nền được dùng ở Chương 3 và Chương 4.")

    H(2, "2.1. MÔ HÌNH NGÔN NGỮ LỚN VÀ MÔ HÌNH CHỈ DẪN")
    P("Các LLM dùng để sinh mã và SQL hiện nay chủ yếu là Transformer chỉ có bộ giải mã (decoder-only), dự đoán "
      "token tiếp theo dựa trên toàn bộ ngữ cảnh trước đó:", keep_next=True)
    EQ(mr("P") + mdelim(msub(mr("x"), mr("1")) + mr(",…,") + msub(mr("x"), mr("T")))
       + mr("=") + mnary("∏", mr("t=1"), mr("T"), p_theta + mdelim(msub(mr("x"), mr("t")) + mr("|") + x_lt)))
    P("Mô hình được tiền huấn luyện trên kho văn bản và mã nguồn lớn, sau đó tinh chỉnh theo chỉ dẫn (instruction "
      "tuning) để làm theo yêu cầu, chẳng hạn chỉ trả về một khối mã SQL. Mô hình chỉ dẫn nhận đầu vào là danh sách "
      "tin nhắn có vai trò system, user và assistant, được ghép thành chuỗi token theo mẫu hội thoại riêng của từng "
      "mô hình. Một số mô hình như Gemma 2 không nhận vai system, nên nội dung hệ thống phải ghép vào tin nhắn user.")
    P("Nhiều mô hình phát hành 2025–2026 (Qwen3, Qwen3.5, Gemma 4, Granite 4.2, Nemotron Nano v2) có chế độ suy "
      "nghĩ, sinh chuỗi lập luận trước câu trả lời. Chế độ này làm tăng mạnh số token và thời gian, và khiến việc "
      "so sánh với mô hình không có chế độ này kém công bằng. Đề tài tắt chế độ suy nghĩ ở mọi mô hình để so sánh "
      "ở cùng ngân sách sinh và tách riêng tác dụng của phản hồi thực thi.")

    H(2, "2.2. GIẢI MÃ THAM LAM VÀ ĐỘNG CƠ PHỤC VỤ VLLM")
    P("Giải mã tham lam (greedy decoding) luôn chọn token có xác suất cao nhất ở mỗi bước:", keep_next=True)
    EQ(msub(mhat(mr("x")), mr("t")) + mr("=")
       + mlimlow(t("arg max"), mr("v∈V")) + p_theta + mdelim(mr("v|") + x_lt))
    P("Cách giải mã này không có yếu tố ngẫu nhiên, nên kết quả tái lập được và cho phép suy ra cấu hình con từ cùng "
      "một nhật ký chạy (mục 3.5.4). Để chạy hàng nghìn câu hỏi trên một GPU 24 GB, đề tài dùng vLLM (Kwon et al., "
      "2023): bộ nhớ đệm khóa–giá trị được quản lý theo trang (PagedAttention), và phần prompt chung giữa các câu "
      "cùng cơ sở dữ liệu được tính một lần (prefix caching). Khi vLLM gom nhiều yêu cầu thành batch động, thứ tự "
      "phép cộng số thực thay đổi nhẹ giữa các lần chạy, nên ngay cả giải mã tham lam cũng không hoàn toàn tất định. "
      "Độ lệch đo được giữa hai lần chạy độc lập là tối đa 0,3–0,4 điểm EX.")

    H(2, "2.3. KỸ THUẬT PROMPT CHO TEXT-TO-SQL")
    P("Chất lượng SQL sinh ra phụ thuộc nhiều vào những gì được đưa vào prompt:")
    B("**Lược đồ dạng DDL:** các câu lệnh CREATE TABLE lấy trực tiếp từ cơ sở dữ liệu, giữ tên bảng, tên cột, kiểu "
      "dữ liệu, khóa chính và khóa ngoại. Dạng này gần với mã SQL mà mô hình đã thấy khi tiền huấn luyện.",
      "**Mô tả cột:** trên BIRD, nhiều cột có tên viết tắt khó đoán (chẳng hạn `A2` là tên quận). Thêm mô tả cột "
      "từ tệp CSV của cơ sở dữ liệu giúp liên kết lược đồ, đổi lại prompt dài gấp đôi (trung bình từ khoảng 960 "
      "lên khoảng 1.920 token trên tập kiểm tra).",
      "**Kiến thức ngoài:** đoạn chú thích nghiệp vụ đi kèm câu hỏi, giải thích công thức hoặc quy ước giá trị.",
      "**Zero-shot và few-shot:** zero-shot chỉ có chỉ dẫn, lược đồ, kiến thức ngoài và câu hỏi, còn few-shot thêm k "
      "cặp câu hỏi–SQL đã có lời giải làm ví dụ.")

    H(2, "2.4. TINH CHỈNH HIỆU QUẢ THAM SỐ BẰNG LORA")
    P("Tinh chỉnh toàn bộ một mô hình 7 tỉ tham số đòi hỏi lưu trọng số, gradient và trạng thái bộ tối ưu, vượt "
      "bộ nhớ của GPU cỡ trung. LoRA (Hu et al., 2022) giữ nguyên ma trận trọng số gốc W_{0} ∈ ℝ^{d×k} và chỉ "
      "huấn luyện một cập nhật hạng thấp:", keep_next=True)
    EQ(mr("W=") + msub(mr("W"), mr("0")) + mr("+") + mfrac(mr("α"), mr("r")) + mr("BA"))
    P("trong đó B ∈ ℝ^{d×r}, A ∈ ℝ^{r×k} với hạng r ≪ min(d, k), và α là hệ số tỉ lệ. B được khởi tạo bằng 0 nên ở "
      "bước đầu mô hình giữ nguyên hành vi ban đầu. QLoRA (Dettmers et al., 2023) tiết kiệm bộ nhớ hơn nữa bằng "
      "cách lượng tử hóa trọng số gốc xuống 4 bit trong lúc huấn luyện. Đề tài không dùng QLoRA: GPU A100 80 GB đủ "
      "bộ nhớ để huấn luyện trên trọng số gốc bf16, và adapter học trên trọng số đã lượng tử hóa không khớp hoàn toàn "
      "với trọng số bf16 mà vLLM dùng khi suy luận.")
    P("Trong Text-to-SQL, prompt (lược đồ, mô tả cột) dài hơn nhiều so với câu SQL cần học. Vì vậy hàm mất mát chỉ "
      "tính trên các token của câu SQL và token kết thúc, còn toàn bộ prompt bị che:", keep_next=True)
    sum_labels = mnary("∑", mr("i∈ℬ"), "", mdelim(msub(mr("T"), mr("i")), "|", "|"))
    log_p = (t("log") + msub(mr("P"), mr("θ₀,φ"))
             + mdelim(msub(mr("y"), mr("i,t")) + mr("|") + msub(mr("x"), mr("i")) + mr(",")
                      + msub(mr("y"), mr("i,<t"))))
    EQ(mr("ℒ") + mdelim(mr("φ")) + mr("=−") + mfrac(mr("1"), sum_labels)
       + mnary("∑", mr("i∈ℬ"), "", mnary("∑", msub(mr("t∈T"), mr("i")), "", log_p)))
    P("với φ là tham số LoRA, T_{i} là các vị trí token SQL của mẫu i trong một lần tích lũy gradient ℬ. Chuẩn hóa "
      "theo tổng số token có nhãn của cả lần tích lũy giúp câu SQL ngắn và dài được tính trọng số như nhau theo token.")

    H(2, "2.5. ĐỘ ĐO EXECUTION ACCURACY (EX)")
    P("Một câu hỏi có thể được trả lời đúng bằng nhiều câu SQL khác nhau, nên so khớp chuỗi dễ chấm sai câu đúng. "
      "Đề tài dùng độ chính xác thực thi (EX) theo định nghĩa của BIRD (Li et al., 2023): câu dự đoán ŷ đúng khi và "
      "chỉ khi cả ŷ và SQL chuẩn y đều chạy thành công trên cơ sở dữ liệu D và trả về cùng tập các dòng:",
      keep_next=True)
    run_pred = t("exec") + mdelim(mhat(mr("y")) + mr(",D"))
    EQ(t("EX") + mdelim(mhat(mr("y")) + mr(",y,D")) + mr("=")
       + mr("𝕀") + mdelim(run_pred + t(" chạy được ") + mr("∧") + t("set") + mdelim(run_pred) + mr("=")
                          + t("set") + mdelim(t("exec") + mdelim(mr("y,D"))), "[", "]"))
    B("Thứ tự dòng và dòng trùng lặp được bỏ qua, nhưng thứ tự cột được giữ, nên trả về (A, B) thay vì (B, A) bị tính "
      "là sai.",
      "Mẫu số luôn là toàn bộ tập đánh giá, nên câu thiếu dự đoán, lỗi hoặc quá thời gian đều bị tính sai.",
      "Khác với cách chấm bằng bộ cơ sở dữ liệu tổng hợp của Spider (Zhong et al., 2020), BIRD và đề tài chạy trên "
      "đúng cơ sở dữ liệu của từng câu hỏi, nên EX của đề tài tương thích với cách chấm của BIRD.")
    P("Ngoài EX, báo cáo dùng thêm tỷ lệ SQL chạy được (không lỗi, dù đúng hay sai) và tỷ lệ SQL lỗi, để tách lỗi "
      "kỹ thuật (sai cú pháp, sai tên) khỏi lỗi ngữ nghĩa (chạy ra dữ liệu nhưng sai đáp án).")
    P("EX chấm theo kiểu đúng hoặc sai, nên một câu chỉ thừa một cột cũng bị tính sai như một câu sai hoàn toàn. "
      "Để thấy câu sai cách đáp án bao xa, báo cáo dùng thêm **Soft F1** của bộ BIRD Mini-Dev, cài lại đúng theo mã "
      "chấm chính thức. Sau khi bỏ dòng trùng, dòng thứ i của kết quả dự đoán được so với dòng thứ i của kết quả "
      "chuẩn theo thứ tự SQLite trả về. Trong mỗi cặp dòng, số giá trị của dòng dự đoán có mặt trong dòng chuẩn "
      "(không xét thứ tự cột), chia cho số cột của dòng chuẩn, được cộng vào tp. Phần giá trị chỉ có ở dòng dự "
      "đoán cộng vào fp, phần chỉ có ở dòng chuẩn cộng vào fn, và mỗi dòng thừa ở một bên cộng 1 vào fp hoặc fn. Khi "
      "đó P = tp/(tp + fp), R = tp/(tp + fn) và:", keep_next=True)
    EQ(t("Soft F1") + mr("=") + mfrac(mr("2PR"), mr("P+R")))
    P("Soft F1 bằng 1 khi cả hai kết quả đều rỗng và bằng 0 khi câu dự đoán lỗi hoặc quá thời gian. Báo cáo lấy "
      "trung bình trên toàn tập đánh giá. Đây là độ đo phụ, mọi kết luận vẫn dựa trên EX.")

    H(2, "2.6. KIỂM ĐỊNH THỐNG KÊ")
    P("Vì tập đánh giá hữu hạn (551 câu của tập kiểm định, 1.534 câu của tập kiểm tra), báo cáo dùng hai công cụ thống kê. Với một tỷ lệ "
      "quan sát p̂ = k/n, khoảng tin cậy Wilson 95% (Wilson, 1927) với z = 1,96 là:", keep_next=True)
    ph = mhat(mr("p"))
    z2 = msup(mr("z"), mr("2"))
    EQ(mfrac(ph + mr("+") + mfrac(z2, mr("2n")) + mr("±z")
             + msqrt(mfrac(ph + mdelim(mr("1−") + ph), mr("n")) + mr("+") + mfrac(z2, mr("4") + msup(mr("n"), mr("2")))),
             mr("1+") + mfrac(z2, mr("n"))))
    P("Khác với xấp xỉ chuẩn, khoảng Wilson luôn nằm trong [0, 1] và vẫn đúng khi cỡ mẫu nhỏ hoặc tỷ lệ gần 0% hay "
      "100%, như ở các nhóm độ khó hay loại câu SQL ít mẫu.")
    P("Khi so sánh hai phương pháp A và B trên cùng tập câu hỏi, kết quả hai bên tương quan mạnh, nên so hai khoảng "
      "tin cậy độc lập là quá bảo thủ. Kiểm định McNemar chính xác (McNemar, 1947) chỉ xét các câu hai bên bất "
      "đồng: b là số câu chỉ B đúng (sửa đúng) và c là số câu chỉ A đúng (làm sai). Dưới giả thuyết hai phương pháp "
      "như nhau, b tuân theo phân phối nhị thức Binomial(b + c; 0,5), và giá trị p hai phía là:", keep_next=True)
    EQ(mr("p=") + t("min") + mdelim(mr("1; 2")  + mnary("∑", mr("i=0"), t("min") + mr("(b,c)"),
                                                              mbinom(mr("b+c"), mr("i"))
                                                              + msup(mr("0,5"), mr("b+c")))))
    P("Báo cáo dùng ngưỡng p < 0,05 và luôn ghi kèm cặp (b, c), để người đọc thấy cả độ lớn thực tế lẫn mức tin cậy "
      "thống kê của mỗi khác biệt.")
    return c
