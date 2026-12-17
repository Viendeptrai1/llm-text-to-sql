"""Chapter 2 (background); formulas are written in LaTeX and become Word equations through pandoc."""

from pathlib import Path

from doc import Chapter

HINH = Path(__file__).resolve().parents[1] / "hinh"


def build(media):
    c = Chapter(2, [f"_Toc{i}" for i in (*range(14, 21), *range(130, 150))], media)
    H, P, B, T, F = c.H, c.P, c.B, c.T, c.F

    H(1, "CHƯƠNG 2: CƠ SỞ LÝ THUYẾT")
    H(2, "2.1. MÔ HÌNH NGÔN NGỮ LỚN")
    H(3, "2.1.1. Khái niệm mô hình ngôn ngữ lớn")
    P("Mô hình ngôn ngữ lớn (Large Language Model, LLM) là mô hình học sâu có nhiều tham số, được huấn "
          "luyện trên một lượng lớn văn bản. Trong quá trình tiền huấn luyện (*pre-training*), mô hình học các "
          "quy luật ngôn ngữ và mối quan hệ giữa các từ trong ngữ cảnh.")
    P("Nhiều mô hình ngôn ngữ lớn hiện nay dựa trên kiến trúc Transformer do Vaswani và cộng sự (2017) đề "
          "xuất. Cơ chế tự chú ý (*self-attention*) cho phép mô hình kết hợp thông tin từ các vị trí khác nhau "
          "trong chuỗi khi biểu diễn từng đơn vị văn bản.")
    P("Tinh chỉnh theo chỉ dẫn (*instruction tuning*) giúp mô hình học cách thực hiện các yêu cầu diễn đạt "
          "bằng ngôn ngữ tự nhiên. Trong quá trình này, mô hình được huấn luyện tiếp trên các ví dụ gồm chỉ "
          "dẫn và câu trả lời tương ứng (Wei et al., 2022).")
    H(3, "2.1.2. Token và cơ chế sinh văn bản")
    P("Trước khi xử lý văn bản, bộ tách token (tokenizer) chia văn bản thành các đơn vị gọi là *token* và "
          "ánh xạ mỗi đơn vị sang một mã số. Một token có thể biểu diễn một từ, một phần của từ hoặc một ký "
          "hiệu. Cùng một tên cột có thể được tách thành số token khác nhau tùy theo bộ tách của từng mô hình.")
    P(r"Trong kiến trúc Transformer chỉ gồm bộ giải mã (*decoder-only*), mô hình sinh văn bản lần lượt từng "
          r"token. Sau mỗi bước, token vừa chọn được thêm vào ngữ cảnh để dự đoán token tiếp theo. Gọi $x_t$ là "
          r"token tại vị trí $t$, $x_{<t}$ là chuỗi token đứng trước vị trí đó và $\theta$ là các tham số của "
          r"mô hình. Xác suất của chuỗi gồm $T$ token được phân tích thành tích các xác suất có điều kiện")
    c.EQL(r"""
P_\theta(x_1,\ldots,x_T)=\prod_{t=1}^{T}P_\theta(x_t\mid x_{<t}).
""")
    P("Trong Text-to-SQL, ngữ cảnh ban đầu là lời nhắc (prompt) chứa yêu cầu của người dùng và thông tin "
          "cần thiết để viết truy vấn. Khi mô hình sinh đến mệnh đề `WHERE`, ngữ cảnh còn bao gồm cả phần SQL "
          "đã sinh trước đó.")
    H(3, "2.1.3. Phương pháp giải mã")
    P("Ở mỗi bước sinh, mô hình ước lượng phân phối xác suất của token tiếp theo trên bộ từ vựng $V$. "
          "Phương pháp giải mã quy định cách chọn token tiếp theo từ phân phối này. Với phương pháp lấy mẫu, "
          "xác suất của mỗi token ảnh hưởng đến khả năng token đó được chọn. Với giải mã tham lam (greedy "
          "decoding), mô hình chọn token có xác suất cao nhất ở từng bước")
    c.EQL(r"""
\hat{x}_t=\operatorname*{arg\,max}_{v\in V}P_\theta(v\mid x_{<t}).
""")
    P("Ví dụ, nếu `COUNT` có xác suất cao nhất sau `SELECT`, bộ giải mã tham lam sẽ chọn `COUNT` rồi tiếp "
          "tục sinh truy vấn dựa trên lựa chọn đó. Lựa chọn có xác suất cao nhất ở từng bước vẫn có thể dẫn "
          "đến một truy vấn sai nghĩa.")
    H(2, "2.2. KỸ THUẬT PROMPT TRONG TEXT-TO-SQL")
    H(3, "2.2.1. Các thành phần của prompt")
    P("Prompt cung cấp thông tin để mô hình diễn giải yêu cầu của người dùng và xác định cách biểu diễn "
          "yêu cầu đó bằng SQL. Mỗi thành phần của prompt có một vai trò riêng.")
    B("**Chỉ dẫn và câu hỏi** xác định nhiệm vụ, thông tin cần truy vấn và định dạng đầu ra.",
      "**Lược đồ cơ sở dữ liệu** cho biết tên bảng, tên cột, kiểu dữ liệu và quan hệ giữa các bảng. Các "
          "câu lệnh `CREATE TABLE` trong ngôn ngữ định nghĩa dữ liệu (DDL) có thể biểu diễn cả khóa chính và "
          "khóa ngoại.",
      "**Mô tả cột** giải thích ý nghĩa, đơn vị hoặc cách mã hóa của từng trường dữ liệu. Ví dụ, tên cột "
          "`A2` khó diễn giải nếu thiếu mô tả cho biết cột này lưu tên quận.",
      "**Kiến thức ngoài** giải thích quy ước hoặc công thức liên quan đến một câu hỏi cụ thể. Trong Bảng "
          "1.1, điều kiện trường chỉ dạy trực tuyến tương ứng với `Virtual = 'F'`.")
    H(3, "2.2.2. Zero-shot và Few-shot Prompting")
    P("Với zero-shot, mô hình nhận yêu cầu cần giải quyết cùng thông tin về cơ sở dữ liệu. Với few-shot, "
          "prompt còn chứa một số câu hỏi mẫu kèm truy vấn SQL tương ứng. Chẳng hạn, một ví dụ về cách đếm số "
          "trường có thể minh họa cách sử dụng `COUNT(DISTINCT ...)`.")
    T("prompting", "So sánh hai cách xây dựng prompt",
          ["Đặc điểm", "Zero-shot", "Few-shot"],
          [["Ví dụ câu hỏi và SQL", "Không có", "Có"],
           ["Độ dài khi cùng đầu vào gốc", "Ngắn hơn", "Dài hơn"],
           ["Lựa chọn ví dụ", "Không cần", "Cần"],
           ["Cập nhật trọng số khi suy luận", "Không", "Không"]],
          [3600, 2735, 2736], "lll")
    P("Hiệu quả của few-shot phụ thuộc vào mức độ phù hợp của ví dụ với câu hỏi cần giải quyết. Khi ví dụ "
          "thuộc một cơ sở dữ liệu khác, mô hình cần vận dụng cấu trúc truy vấn của ví dụ với tên bảng và tên "
          "cột của lược đồ đang xét.")
    H(2, "2.3. PHẢN HỒI THỰC THI TRONG TEXT-TO-SQL")
    P("Phản hồi thực thi (*execution feedback*) là thông tin thu được khi chạy thử một truy vấn SQL trên "
          "cơ sở dữ liệu. Dựa vào thông báo lỗi hoặc kết quả trả về, mô hình có thể xem xét và sửa truy vấn đã "
          "sinh (Chen et al., 2024).")
    P("Chẳng hạn, với câu hỏi “Trường nào có nhiều học sinh nhất?”, nếu mô hình dùng tên cột không tồn "
          "tại, hệ quản trị cơ sở dữ liệu sẽ báo lỗi. Dựa vào thông báo này, mô hình có thể đối chiếu với lược "
          "đồ cơ sở dữ liệu để sửa tên cột.")
    P("Nếu mô hình xếp hạng các trường theo số giáo viên thay vì số học sinh, truy vấn vẫn có thể trả về "
          "tên một trường. Đây là một ví dụ về *lỗi im lặng*, tức là truy vấn cho kết quả sai nhưng hệ thống "
          "không phát hiện dấu hiệu nào để yêu cầu sửa.")
    H(2, "2.4. TINH CHỈNH CÓ GIÁM SÁT MÔ HÌNH NGÔN NGỮ LỚN")
    H(3, "2.4.1. Supervised Fine-Tuning (SFT)")
    P("Tinh chỉnh có giám sát (*Supervised Fine-Tuning*, SFT) là quá trình huấn luyện tiếp một mô hình "
          "trên các cặp đầu vào và đầu ra mẫu. Trong nghiên cứu về InstructGPT, Ouyang và cộng sự (2022) sử "
          "dụng SFT để huấn luyện mô hình sinh câu trả lời theo các ví dụ do con người biên soạn.")
    P("Trong Text-to-SQL, mỗi mẫu huấn luyện gồm một prompt chứa câu hỏi và thông tin về cơ sở dữ liệu, "
          "kèm theo truy vấn SQL chuẩn. Khi dự đoán từng token của truy vấn, mô hình nhận prompt và các token "
          "đứng trước trong đáp án chuẩn. Cách huấn luyện này gọi là *teacher forcing*.")
    P("Khi suy luận, mô hình dựa vào các token do chính nó sinh ra. Một lựa chọn sai ở đầu truy vấn vì thế "
          "có thể ảnh hưởng đến những bước tiếp theo.")
    H(3, "2.4.2. Hàm mất mát Cross-Entropy")
    P("Ở mỗi bước dự đoán, mô hình gán một xác suất cho từng token trong bộ từ vựng $V$. Hàm mất mát "
          "cross-entropy đo mức độ sai lệch giữa phân phối xác suất dự đoán và phân phối đích tại bước đó.")
    P(r"Gọi $x_i$ là prompt của mẫu thứ $i$, $y_{i,t}$ là token chuẩn tại vị trí $t$ và $y_{i,<t}$ là các "
          r"token chuẩn đứng trước vị trí này. Với mỗi token $v \in V$, xác suất dự đoán của mô hình có tham số "
          r"$\theta$ là")
    c.EQL(r"""
p_{i,t}(v)=P_\theta(v\mid x_i,y_{i,<t}).
""")
    P("Trong truy vấn chuẩn, mỗi vị trí có một token đích. Phân phối đích $q_{i,t}$ nhận giá trị 1 tại "
          "token đó và 0 tại các token còn lại. Vì vậy, trong tổng tính cross-entropy, các số hạng ứng với "
          "token khác đều bằng 0. Mất mát tại vị trí $t$ do đó bằng giá trị âm của logarit xác suất gán cho "
          "token đích.")
    c.EQL(r"""
\ell_{i,t}
=-\sum_{v\in V}q_{i,t}(v)\log p_{i,t}(v)
=-\log p_{i,t}(y_{i,t}).
""")
    P("Mô hình gán xác suất càng thấp cho token chuẩn thì mất mát tại vị trí đó càng lớn. Chẳng hạn, nếu "
          "token cần dự đoán sau `SELECT` là `COUNT`, giá trị mất mát tại bước này phụ thuộc vào xác suất mà "
          "mô hình gán cho `COUNT`.")
    P(r"Khi chỉ tính mất mát trên phần trả lời, các token của prompt cung cấp ngữ cảnh cho dự đoán. Gọi "
          r"$T_i$ là tập vị trí có nhãn trong phần trả lời của mẫu $i$, gồm các token của truy vấn chuẩn và "
          r"token kết thúc lượt. Với một lô mẫu $\mathcal{B}$, hàm mất mát trung bình trên các token có nhãn là")
    c.EQL(r"""
\mathcal{L}(\theta)
=-\frac{1}{\sum_{i\in\mathcal{B}} |T_i|}
\sum_{i\in\mathcal{B}}\sum_{t\in T_i}
\log P_\theta(y_{i,t}\mid x_i,y_{i,<t}).
""")
    P(r"Mẫu số là tổng số token có nhãn trong cả lô. Cách lấy trung bình này cho mỗi token cùng một trọng "
          r"số, nên truy vấn dài đóng góp nhiều số hạng hơn truy vấn ngắn. Bộ tối ưu sử dụng gradient của "
          r"$\mathcal{L}$ để cập nhật các tham số được phép thay đổi.")
    H(3, "2.4.3. Tinh chỉnh hiệu quả tham số bằng LoRA")
    P("Khi tinh chỉnh toàn bộ mô hình, việc lưu gradient và trạng thái của bộ tối ưu cho tất cả các tham "
          "số có thể chiếm nhiều bộ nhớ. Các phương pháp tinh chỉnh hiệu quả tham số (*Parameter-Efficient "
          "Fine-Tuning*, PEFT) giảm nhu cầu bộ nhớ bằng cách giới hạn số tham số cần cập nhật. LoRA (*Low-Rank "
          "Adaptation*) do Hu và cộng sự (2022) đề xuất là một trong những phương pháp này.")
    P(r"Xét một lớp tuyến tính có ma trận trọng số gốc $W_0 \in \mathbb{R}^{d\times k}$, với $k$ là số "
          r"chiều đầu vào và $d$ là số chiều đầu ra. LoRA giữ cố định $W_0$ và học phần điều chỉnh thông qua "
          r"hai ma trận $A \in \mathbb{R}^{r\times k}$ và $B \in \mathbb{R}^{d\times r}$. Ma trận trọng số sau "
          r"khi điều chỉnh có dạng")
    c.EQL(r"""
W=W_0+\frac{\alpha}{r}BA.
""")
    P(r"Tích $BA$ có cùng kích thước với $W_0$ và có hạng tối đa là $r$. Khi $r$ nhỏ hơn nhiều so với $d$ "
          r"và $k$, số tham số cần huấn luyện giảm từ $dk$ xuống $rk+dr=r(d+k)$. Hệ số $\alpha/r$ quy định mức "
          r"đóng góp của phần điều chỉnh vào đầu ra.")
    P("Với đầu vào $x$, nhánh gốc tính $W_0x$, còn nhánh LoRA lần lượt biến đổi $x$ qua $A$ và $B$. Đầu ra "
          "của lớp là")
    c.EQL(r"""
h=W_0x+\frac{\alpha}{r}B(Ax).
""")
    P("Hình {F:lora} minh họa trường hợp $k=d$. Khối màu xanh biểu diễn trọng số gốc $W_0$ (ký hiệu $W$ trong "
          "hình). Hai khối màu cam biểu diễn các ma trận $A$ và $B$. Khi khởi tạo $B$ bằng ma trận không, đầu "
          "ra ban đầu của lớp vẫn là $W_0x$.")
    F("lora", HINH / "hinh-2-1-lora.png", "Hai nhánh tính toán của một lớp tuyến tính sử dụng LoRA", width_cm=7.2)
    c.NOTE("Nguồn: [Hu và cộng sự (2022), Hình 1](https://arxiv.org/pdf/2106.09685#page=1).")
    H(2, "2.5. CÁC THƯỚC ĐO ĐÁNH GIÁ")
    H(3, "2.5.1. Độ chính xác thực thi (EX)")
    P("Nhiều truy vấn SQL có thể biểu diễn cùng một yêu cầu bằng các cách viết khác nhau. Độ chính xác "
          "thực thi (Execution Accuracy, EX) đánh giá sự trùng khớp giữa kết quả của truy vấn dự đoán và truy "
          "vấn chuẩn khi chạy trên cùng cơ sở dữ liệu.")
    P("Theo cách chấm của BIRD (Li et al., 2023), $EX_i$ bằng 1 nếu cả hai truy vấn của câu hỏi thứ $i$ "
          "chạy thành công và trả về cùng tập dòng. Các trường hợp còn lại nhận điểm 0. Phép so sánh bỏ qua "
          "thứ tự dòng và các dòng trùng lặp nhưng giữ thứ tự cột.")
    P("Với $N$ câu hỏi, độ chính xác thực thi là tỷ lệ câu hỏi có kết quả dự đoán trùng với kết quả chuẩn.")
    c.EQL(r"""
\mathrm{EX}=\frac{1}{N}\sum_{i=1}^{N}EX_i.
""")
    P("Mẫu số bao gồm cả những câu hỏi thiếu dự đoán hoặc có truy vấn gặp lỗi hay quá thời gian cho phép. "
          "Vì phép so sánh dựa trên dữ liệu hiện có, hai truy vấn khác nghĩa vẫn có thể tình cờ trả về cùng "
          "kết quả.")
    H(3, "2.5.2. Soft F1")
    P("Một truy vấn trả về đúng tên trường nhưng sai số học sinh vẫn nhận điểm EX bằng 0. Soft F1 cho phép "
          "đánh giá phần kết quả trùng khớp với đáp án.")
    P("Theo cách tính của BIRD Mini-Dev, các dòng trùng lặp trong mỗi kết quả được loại bỏ, chỉ giữ lại "
          "lần xuất hiện đầu tiên. Các dòng dự đoán và dòng chuẩn được ghép theo thứ tự xuất hiện. Trong từng "
          "cặp dòng, các giá trị được đối chiếu mà không xét thứ tự cột.")
    P("Gọi $TP$, $FP$ và $FN$ lần lượt là tổng số giá trị khớp, thừa và thiếu sau khi chuẩn hóa. Với mỗi "
          "cặp dòng, từng số đếm được chia cho số cột của dòng chuẩn trước khi cộng vào tổng tương ứng. Mỗi "
          "dòng dự đoán thừa làm tăng $FP$ thêm 1, còn mỗi dòng chuẩn bị bỏ sót làm tăng $FN$ thêm 1.")
    P("Độ chính xác (*precision*, $P$) phản ánh mức độ đúng của các giá trị dự đoán. Độ bao phủ (*recall*, "
          "$R$) phản ánh mức độ đầy đủ của kết quả so với đáp án. Soft F1 là trung bình điều hòa của hai đại "
          "lượng này.")
    c.EQL(r"""
P=\frac{TP}{TP+FP},\qquad
R=\frac{TP}{TP+FN},\qquad
\mathrm{Soft\ F1}=\frac{2PR}{P+R}.
""")
    P("Trong ví dụ trên, giả sử mỗi kết quả chỉ có một dòng gồm tên trường và số học sinh. Vì chỉ tên "
          "trường trùng khớp nên mỗi dòng có một giá trị khớp trong hai giá trị. Khi đó $TP=FP=FN=0{,}5$, nên "
          "$P$, $R$ và Soft F1 đều bằng $0{,}5$.")
    P("Nếu hai truy vấn chạy thành công và cùng trả về kết quả rỗng, Soft F1 bằng 1. Nếu một truy vấn gặp "
          "lỗi hoặc quá hạn, điểm bằng 0. Trong các trường hợp còn lại, phân số có mẫu số bằng 0 được quy ước "
          "bằng 0. Điểm Soft F1 trên toàn tập là trung bình cộng điểm của từng câu hỏi.")
    H(3, "2.5.3. Tỷ lệ truy vấn thực thi thành công")
    P("Một truy vấn được xem là thực thi thành công khi hệ quản trị cơ sở dữ liệu hoàn tất việc chạy câu "
          "lệnh và trả về kết quả trong thời gian cho phép mà không phát sinh lỗi. Tiêu chí này chỉ xét khả "
          "năng thực thi của truy vấn. Việc kết quả có trả lời đúng câu hỏi hay không được đánh giá bằng cách "
          "đối chiếu với kết quả chuẩn.")
    P("Với câu hỏi thứ $i$, gọi $S_i$ là biến chỉ báo trạng thái thực thi của truy vấn dự đoán cuối cùng.")
    c.EQL(r"""
S_i=
\begin{cases}
1 & \text{nếu truy vấn thực thi thành công},\\
0 & \text{nếu thiếu truy vấn, xảy ra lỗi hoặc quá thời gian}.
\end{cases}
""")
    P("Chẳng hạn, nếu truy vấn tham chiếu đến một cột không tồn tại, hệ quản trị báo lỗi và $S_i=0$. Nếu "
          "truy vấn chạy xong nhưng không có dòng nào thỏa mãn điều kiện lọc, $S_i$ vẫn bằng 1. Quy tắc này "
          "cũng áp dụng khi kết quả chỉ chứa giá trị `NULL`.")
    P(r"Gọi $N$ là tổng số câu hỏi được đánh giá và $N_{\text{thành công}}$ là số câu hỏi có truy vấn thực "
          r"thi thành công. Tỷ lệ thực thi thành công $S$ được tính bằng")
    c.EQL(r"""
S=\frac{1}{N}\sum_{i=1}^{N}S_i
=\frac{N_{\text{thành công}}}{N}.
""")
    P(r"Mỗi câu hỏi được tính một lần, kể cả khi mô hình đã sửa truy vấn nhiều lần hoặc không sinh được câu "
          r"lệnh SQL. Khi biểu diễn theo phần trăm, tỷ lệ này bằng $S\times 100\%$.")
    P(r"Ví dụ, nếu người dùng hỏi trường có nhiều học sinh nhất nhưng truy vấn lại xếp hạng theo số giáo "
          r"viên, truy vấn vẫn có thể chạy thành công. Nếu tên trường trả về khác đáp án chuẩn thì $S_i=1$ và "
          r"$EX_i=0$. Trên cùng tập câu hỏi, hiệu $S-\mathrm{EX}$ cho biết tỷ lệ câu hỏi có truy vấn chạy thành "
          r"công nhưng không đạt tiêu chí EX.")
    H(3, "2.5.4. Chi phí tính toán")
    P("Thời gian huấn luyện và dung lượng bộ nhớ cần thiết phản ánh chi phí tinh chỉnh mô hình. Khi suy "
          "luận, có thể ước lượng khối lượng xử lý qua số lần gọi mô hình và số token trên mỗi câu hỏi.")
    P(r"Gọi $c_i$ là số lần gọi mô hình để xử lý câu hỏi thứ $i$, tính cả lần sinh truy vấn đầu tiên và các "
          r"lần sửa. Gọi $u_{ij}$ là tổng số token đầu vào và đầu ra của lần gọi thứ $j$ cho câu hỏi đó. Trên "
          r"$N$ câu hỏi, số lần gọi trung bình $\bar{c}$ và số token trung bình $\bar{u}$ được tính như sau.")
    c.EQL(r"""
\bar{c}=\frac{1}{N}\sum_{i=1}^{N}c_i,\qquad
\bar{u}=\frac{1}{N}\sum_{i=1}^{N}\sum_{j=1}^{c_i}u_{ij}.
""")
    P("Few-shot làm tăng số token đầu vào ngay từ lần gọi đầu tiên. Phản hồi thực thi có thể làm tăng số "
          "lần gọi khi truy vấn cần sửa. Vì các bộ tách token có thể chia cùng một văn bản theo những cách "
          "khác nhau, số token phù hợp nhất để so sánh các phương pháp trên cùng một mô hình.")
    H(2, "2.6. PHƯƠNG PHÁP THỐNG KÊ")
    H(3, "2.6.1. Khoảng tin cậy Wilson")
    P(r"Khoảng tin cậy Wilson (Wilson, 1927) biểu thị độ bất định khi ước lượng một tỷ lệ từ mẫu. Chẳng "
          r"hạn, nếu có $k$ truy vấn đúng trong $n$ câu hỏi thì tỷ lệ quan sát được là $\hat{p}=k/n$.")
    P("Gọi $z$ là giá trị tới hạn của phân phối chuẩn tắc ứng với mức tin cậy đã chọn. Cận dưới và cận "
          "trên của khoảng Wilson được tính bằng")
    c.EQL(r"""
\frac{\hat{p}+\frac{z^2}{2n}
\ \pm\ z\sqrt{\frac{\hat{p}(1-\hat{p})}{n}+\frac{z^2}{4n^2}}}
{1+\frac{z^2}{n}}.
""")
    P("Dấu trừ cho cận dưới, dấu cộng cho cận trên. Cả hai cận đều nằm trong khoảng từ 0 đến 1. Với cùng "
          "tỷ lệ quan sát và mức tin cậy, số câu hỏi càng ít thì khoảng tin cậy càng rộng.")
    H(3, "2.6.2. Kiểm định McNemar")
    P("Khi hai cấu hình A và B cùng trả lời một tập câu hỏi, mỗi câu hỏi cung cấp một cặp kết quả đúng "
          "hoặc sai. Kiểm định McNemar (McNemar, 1947) sử dụng các cặp có kết quả khác nhau để đánh giá chênh "
          "lệch giữa hai tỷ lệ trả lời đúng.")
    T("mcnemar", "Kết quả theo cặp của hai cấu hình A và B",
          ["Kết quả", "B đúng", "B sai"],
          [["A đúng", "a", "c"],
           ["A sai", "b", "d"]],
          [3000, 3035, 3036], "lcc")
    P(r"Nếu A là cấu hình ban đầu, $b$ là số câu chuyển từ sai sang đúng và $c$ là số câu chuyển từ đúng "
          r"sang sai khi chuyển sang B. Hai nhóm còn lại có cùng kết quả ở cả hai cấu hình. Với $N=a+b+c+d$, "
          r"chênh lệch $\mathrm{EX}_B-\mathrm{EX}_A$ bằng $(b-c)/N$.")
    P("Giả thuyết $H_0$ phát biểu rằng xác suất chuyển từ sai sang đúng bằng xác suất chuyển từ đúng sang "
          "sai. Khi cố định tổng số cặp bất đồng $m=b+c$, dưới giả thuyết $H_0$, số cặp chuyển từ sai sang "
          "đúng tuân theo phân phối nhị thức với $m$ phép thử và xác suất thành công $1/2$.")
    P("Kiểm định McNemar chính xác hai phía tính giá trị $p$ bằng cách cộng xác suất ở phía có ít cặp hơn "
          "rồi nhân đôi, với giới hạn trên là 1.")
    c.EQL(r"""
p=\min\left(1,\ 2\sum_{j=0}^{\min(b,c)}
\binom{m}{j}\left(\frac{1}{2}\right)^m\right).
""")
    P("Giá trị $p$ càng nhỏ thì mức chênh lệch quan sát được giữa $b$ và $c$ càng khó giải thích theo giả "
          "thuyết $H_0$. Độ lớn và chiều thay đổi của EX được thể hiện qua $(b-c)/N$. Hai cấu hình có thể đạt "
          "cùng EX khi $b=c$ dù trả lời đúng những câu hỏi khác nhau.")

    return c
