# CHƯƠNG 2: CƠ SỞ LÝ THUYẾT

## 2.1. MÔ HÌNH NGÔN NGỮ LỚN

### 2.1.1. Khái niệm mô hình ngôn ngữ lớn

Mô hình ngôn ngữ lớn (Large Language Model, LLM) là mô hình học sâu có nhiều tham số. Khi tiền huấn luyện (*pre-training*) trên lượng lớn văn bản, mô hình học cách các từ xuất hiện và liên hệ với nhau trong ngữ cảnh. Nhiều LLM dựa trên kiến trúc Transformer (Vaswani và cộng sự, 2017), trong đó cơ chế tự chú ý (*self-attention*) kết hợp thông tin từ các vị trí khác nhau trong chuỗi.

Sau tiền huấn luyện, có thể dùng các cặp chỉ dẫn và câu trả lời để mô hình học cách đáp ứng yêu cầu bằng ngôn ngữ tự nhiên. Wei et al. (2022) gọi cách làm này là tinh chỉnh theo chỉ dẫn (*instruction tuning*).

### 2.1.2. Token và cơ chế sinh văn bản

Bộ tách token (*tokenizer*) chia văn bản thành các token rồi ánh xạ mỗi token sang một mã số. Token có thể là một từ, một phần của từ hoặc một ký hiệu. Hai mô hình có thể tách cùng một tên cột thành số token khác nhau.

Transformer chỉ có bộ giải mã (*decoder-only*) sinh từng token và đưa token vừa chọn vào ngữ cảnh cho bước kế tiếp. Gọi $x_t$ là token ở vị trí $t$, $x_{<t}$ là các token trước đó và $\theta$ là tham số của mô hình. Xác suất của chuỗi $T$ token là tích các xác suất dự đoán ở từng bước.

$$
P_\theta(x_1,\ldots,x_T)=\prod_{t=1}^{T}P_\theta(x_t\mid x_{<t}).
$$

Khi sinh SQL, mô hình bắt đầu từ prompt chứa yêu cầu và thông tin về cơ sở dữ liệu. Đến lúc sinh mệnh đề `WHERE`, phần truy vấn đã viết cũng nằm trong ngữ cảnh.

### 2.1.3. Phương pháp giải mã

Ở mỗi bước, mô hình ước lượng xác suất của các token trong bộ từ vựng $V$. Bộ giải mã có thể lấy mẫu dựa trên phân phối này. Giải mã tham lam (*greedy decoding*) chọn token có xác suất cao nhất tại từng bước.

$$
\hat{x}_t=\operatorname*{arg\,max}_{v\in V}P_\theta(v\mid x_{<t}).
$$

Nếu `COUNT` có xác suất cao nhất sau `SELECT`, bộ giải mã tham lam chọn `COUNT` rồi dùng nó làm ngữ cảnh cho bước sau. Một chuỗi gồm các lựa chọn có xác suất cao nhất ở từng bước vẫn có thể biểu diễn sai yêu cầu của người dùng.

## 2.2. KỸ THUẬT PROMPT TRONG TEXT-TO-SQL

### 2.2.1. Các thành phần của prompt

Một prompt Text-to-SQL có các thành phần sau.

- Chỉ dẫn nêu nhiệm vụ và định dạng đầu ra. Câu hỏi cho biết thông tin người dùng muốn truy vấn.
- Lược đồ mô tả bảng, cột, kiểu dữ liệu và quan hệ giữa các bảng. Các câu lệnh `CREATE TABLE` trong ngôn ngữ định nghĩa dữ liệu (DDL) có thể biểu diễn cả khóa chính và khóa ngoại.
- Mô tả cột giúp diễn giải tên, đơn vị hoặc cách mã hóa. Chẳng hạn, mô tả của `A2` có thể cho biết cột này lưu tên quận.
- Kiến thức ngoài giải thích quy ước hoặc công thức riêng của câu hỏi. Trong Bảng 1.1, trường chỉ dạy trực tuyến được biểu diễn bằng `Virtual = 'F'`.

### 2.2.2. Zero-shot và Few-shot Prompting

Ở chế độ zero-shot, prompt gồm câu hỏi cần xử lý và thông tin về cơ sở dữ liệu. Few-shot bổ sung một số câu hỏi mẫu kèm SQL. Một ví dụ đếm số trường có thể giúp mô hình nhận ra khi nào dùng `COUNT(DISTINCT ...)`.

**Bảng 2.1.** So sánh hai cách xây dựng prompt

| Đặc điểm | Zero-shot | Few-shot |
|:---|:---|:---|
| Ví dụ câu hỏi và SQL | Không có | Có |
| Độ dài khi cùng đầu vào gốc | Ngắn hơn | Dài hơn |
| Lựa chọn ví dụ | Không cần | Cần |
| Cập nhật trọng số khi suy luận | Không | Không |

Khi ví dụ lấy từ cơ sở dữ liệu khác, mô hình phải vận dụng cấu trúc truy vấn vào các bảng và cột của lược đồ hiện tại. Mức độ phù hợp của ví dụ ảnh hưởng đến hiệu quả của few-shot.

## 2.3. PHẢN HỒI THỰC THI TRONG TEXT-TO-SQL

Phản hồi thực thi (*execution feedback*) cung cấp cho mô hình thông báo lỗi hoặc dữ liệu từ lần chạy thử, để mô hình xem xét và sửa SQL đã sinh (Chen et al., 2024).

Xét câu hỏi “Trường nào có nhiều học sinh nhất?”. Nếu truy vấn dùng một cột không tồn tại, thông báo lỗi giúp mô hình tra lại tên cột trong lược đồ. Nếu truy vấn xếp hạng theo số giáo viên, cơ sở dữ liệu vẫn có thể trả về tên một trường. Trường hợp truy vấn sai mà hệ thống không phát hiện dấu hiệu để yêu cầu sửa được gọi là *lỗi im lặng*.

## 2.4. TINH CHỈNH CÓ GIÁM SÁT MÔ HÌNH NGÔN NGỮ LỚN

### 2.4.1. Supervised Fine-Tuning (SFT)

Tinh chỉnh có giám sát (*Supervised Fine-Tuning*, SFT) huấn luyện tiếp mô hình trên các cặp đầu vào và đầu ra mẫu. Với InstructGPT, Ouyang và cộng sự (2022) dùng các câu trả lời do con người biên soạn làm đầu ra mẫu.

Với Text-to-SQL, đầu vào gồm câu hỏi và thông tin cơ sở dữ liệu, còn đầu ra mẫu là truy vấn chuẩn. Khi học dự đoán một token SQL, mô hình nhận prompt và các token chuẩn đứng trước nó. Cách huấn luyện này gọi là *teacher forcing*. Lúc suy luận, mô hình phải dựa vào các token do chính nó sinh, nên một lỗi ở đầu truy vấn có thể ảnh hưởng đến các bước sau.

### 2.4.2. Hàm mất mát Cross-Entropy

Cross-entropy đo sai lệch giữa phân phối xác suất của mô hình và phân phối đích. Với mẫu $i$, gọi $x_i$ là prompt, $y_{i,t}$ là token chuẩn tại vị trí $t$ và $y_{i,<t}$ là các token chuẩn đứng trước. Mô hình có tham số $\theta$ dự đoán xác suất cho mỗi token $v \in V$ theo công thức sau.

$$
p_{i,t}(v)=P_\theta(v\mid x_i,y_{i,<t}).
$$

Tại mỗi vị trí, phân phối đích $q_{i,t}$ có giá trị 1 ở token chuẩn và 0 ở các token còn lại. Khi tính cross-entropy, chỉ số hạng của token chuẩn khác 0. Mất mát là âm logarit của xác suất mà mô hình gán cho token đó.

$$
\ell_{i,t}
=-\sum_{v\in V}q_{i,t}(v)\log p_{i,t}(v)
=-\log p_{i,t}(y_{i,t}).
$$

Nếu token chuẩn sau `SELECT` là `COUNT`, mất mát tăng khi xác suất của `COUNT` giảm.

Khi chỉ tính mất mát trên câu trả lời, prompt vẫn cung cấp ngữ cảnh cho mô hình. Gọi $T_i$ là tập vị trí có nhãn trong phần trả lời của mẫu $i$, gồm các token của truy vấn chuẩn và token kết thúc lượt. Với lô $\mathcal{B}$, lấy tổng mất mát chia cho số token có nhãn.

$$
\mathcal{L}(\theta)
=-\frac{1}{\sum_{i\in\mathcal{B}} |T_i|}
\sum_{i\in\mathcal{B}}\sum_{t\in T_i}
\log P_\theta(y_{i,t}\mid x_i,y_{i,<t}).
$$

Mỗi token có nhãn nhận cùng trọng số. Truy vấn dài có nhiều token hơn và đóng góp nhiều số hạng hơn vào tổng. Bộ tối ưu dùng gradient của $\mathcal{L}$ để cập nhật các tham số được phép thay đổi.

### 2.4.3. Tinh chỉnh hiệu quả tham số bằng LoRA

Tinh chỉnh toàn bộ mô hình đòi hỏi bộ nhớ cho gradient và trạng thái bộ tối ưu của tất cả tham số. Các phương pháp PEFT (*Parameter-Efficient Fine-Tuning*) giới hạn số tham số cập nhật để giảm nhu cầu này. LoRA (*Low-Rank Adaptation*) là một phương pháp PEFT do Hu và cộng sự (2022) đề xuất.

Xét lớp tuyến tính có ma trận gốc $W_0 \in \mathbb{R}^{d\times k}$, với $k$ chiều đầu vào và $d$ chiều đầu ra. LoRA giữ cố định $W_0$ và học hai ma trận $A \in \mathbb{R}^{r\times k}$, $B \in \mathbb{R}^{d\times r}$. Trọng số sau điều chỉnh là

$$
W=W_0+\frac{\alpha}{r}BA.
$$

Tích $BA$ có cùng kích thước với $W_0$ và hạng tối đa là $r$. Khi $r$ nhỏ so với $d$ và $k$, số tham số cần huấn luyện giảm từ $dk$ xuống $rk+dr=r(d+k)$. Hệ số $\alpha/r$ điều chỉnh độ lớn của phần bổ sung.

Với đầu vào $x$, nhánh gốc tính $W_0x$. Nhánh LoRA chiếu $x$ lần lượt qua $A$ và $B$ rồi cộng phần điều chỉnh đã nhân hệ số vào đầu ra.

$$
h=W_0x+\frac{\alpha}{r}B(Ax).
$$

Hình 2.1 minh họa trường hợp $k=d$. Ma trận gốc $W_0$ được ký hiệu là $W$ ở khối xanh. Hai khối cam là $A$ và $B$. Khi khởi tạo $B$ bằng 0, phần điều chỉnh ban đầu bằng 0 và đầu ra của lớp bằng $W_0x$.

<p align="center">
  <img src="../hinh/hinh-2-1-lora.png" width="360" alt="Hình 2.1. Hai nhánh tính toán của một lớp tuyến tính sử dụng LoRA">
</p>

*Hình 2.1. Hai nhánh tính toán của một lớp tuyến tính sử dụng LoRA*

*Nguồn: [Hu và cộng sự (2022), Hình 1](https://arxiv.org/pdf/2106.09685#page=1).*

## 2.5. CÁC THƯỚC ĐO ĐÁNH GIÁ

### 2.5.1. Độ chính xác thực thi (EX)

Nhiều câu SQL có thể trả lời cùng một yêu cầu. Độ chính xác thực thi (Execution Accuracy, EX) so sánh kết quả khi chạy SQL dự đoán và SQL chuẩn trên cùng cơ sở dữ liệu.

Theo cách chấm của BIRD (Li et al., 2023), $EX_i=1$ khi cả hai truy vấn của câu thứ $i$ chạy thành công và trả về cùng tập dòng. Các trường hợp còn lại nhận 0. Phép so sánh bỏ qua dòng trùng và thứ tự dòng, đồng thời giữ thứ tự cột. Với $N$ câu hỏi, EX là trung bình của các điểm $EX_i$.

$$
\mathrm{EX}=\frac{1}{N}\sum_{i=1}^{N}EX_i.
$$

Mẫu số $N$ tính cả các câu thiếu dự đoán hoặc có truy vấn lỗi hay quá hạn. Hai truy vấn khác nghĩa vẫn có thể tình cờ khớp kết quả trên dữ liệu hiện có.

### 2.5.2. Soft F1

Một kết quả có thể đúng tên trường và sai số học sinh. EX chấm trường hợp này bằng 0, còn Soft F1 đo phần trùng khớp.

Theo cách tính của BIRD Mini-Dev, với mỗi kết quả, bộ đánh giá bỏ các dòng trùng sau lần xuất hiện đầu tiên. Sau đó, bộ đánh giá ghép dòng dự đoán với dòng chuẩn theo thứ tự xuất hiện và so sánh các giá trị trong từng cặp, bỏ qua thứ tự cột.

Gọi $TP$, $FP$ và $FN$ là tổng số giá trị khớp, thừa và thiếu sau khi chuẩn hóa. Trong từng cặp dòng, bộ đánh giá chia từng số đếm cho số cột của dòng chuẩn rồi cộng vào tổng. Một dòng dự đoán thừa cộng 1 vào $FP$, một dòng chuẩn bị bỏ sót cộng 1 vào $FN$. Precision $P$ đo mức độ chính xác của các giá trị dự đoán. Recall $R$ đo mức độ bao phủ các giá trị trong đáp án. Soft F1 là trung bình điều hòa của $P$ và $R$.

$$
P=\frac{TP}{TP+FP},\qquad
R=\frac{TP}{TP+FN},\qquad
\mathrm{Soft\ F1}=\frac{2PR}{P+R}.
$$

Giả sử kết quả dự đoán và kết quả chuẩn đều có một dòng gồm tên trường và số học sinh, chỉ khớp tên trường. Khi đó $TP=FP=FN=0{,}5$, và $P$, $R$, Soft F1 đều bằng $0{,}5$.

Hai truy vấn chạy thành công và cùng trả về kết quả rỗng được tính Soft F1 bằng 1. Nếu một truy vấn lỗi hoặc quá hạn, điểm bằng 0. Ở các trường hợp còn lại, phân số có mẫu số bằng 0 được quy ước bằng 0. Soft F1 của toàn tập là trung bình cộng theo câu hỏi.

### 2.5.3. Tỷ lệ truy vấn thực thi thành công

Truy vấn thực thi thành công khi hệ quản trị chạy xong trong thời gian cho phép, trả về kết quả và không báo lỗi. Kết quả rỗng hoặc toàn `NULL` vẫn thỏa điều kiện này. Để biết truy vấn có trả lời đúng câu hỏi hay không, bộ đánh giá đối chiếu với kết quả chuẩn.

Gọi $N$ là số câu được đánh giá và $N_{\text{thành công}}$ là số câu có truy vấn chạy thành công. Tỷ lệ $S$ được tính theo công thức sau.

$$
S=\frac{N_{\text{thành công}}}{N}.
$$

Mỗi câu hỏi được tính một lần, theo truy vấn cuối cùng. Câu không có SQL được tính là không thành công. Chẳng hạn, truy vấn xếp hạng các trường theo số giáo viên có thể chạy thành công dù câu hỏi yêu cầu xếp theo số học sinh. Trên cùng tập câu hỏi, $S-\mathrm{EX}$ là tỷ lệ truy vấn chạy được nhưng không khớp kết quả chuẩn.

### 2.5.4. Chi phí tính toán

Chi phí tinh chỉnh được đo qua thời gian huấn luyện và bộ nhớ cần dùng. Ở bước suy luận, số lần gọi mô hình và số token mỗi câu phản ánh lượng xử lý.

Gọi $c_i$ là số lần gọi ở câu $i$, tính cả lần sinh đầu tiên và các lần sửa. Gọi $u_{ij}$ là tổng token đầu vào và đầu ra ở lần gọi thứ $j$. Trên $N$ câu hỏi, số lần gọi trung bình $\bar{c}$ và số token trung bình $\bar{u}$ lần lượt là

$$
\bar{c}=\frac{1}{N}\sum_{i=1}^{N}c_i,\qquad
\bar{u}=\frac{1}{N}\sum_{i=1}^{N}\sum_{j=1}^{c_i}u_{ij}.
$$

Few-shot thêm token vào prompt ban đầu. PHTT có thể cần thêm lượt gọi nếu truy vấn cần sửa. Do các mô hình dùng tokenizer khác nhau, số token phù hợp nhất để so sánh các phương pháp chạy trên cùng một mô hình.

## 2.6. PHƯƠNG PHÁP THỐNG KÊ

### 2.6.1. Khoảng tin cậy Wilson

Khoảng tin cậy Wilson (Wilson, 1927) biểu thị độ bất định khi ước lượng một tỷ lệ. Nếu có $k$ truy vấn đúng trong $n$ câu, tỷ lệ quan sát là $\hat{p}=k/n$. Gọi $z$ là giá trị tới hạn của phân phối chuẩn tắc ở mức tin cậy đã chọn. Hai cận Wilson được tính theo công thức sau.

$$
\frac{\hat{p}+\frac{z^2}{2n}
\ \pm\ z\sqrt{\frac{\hat{p}(1-\hat{p})}{n}+\frac{z^2}{4n^2}}}
{1+\frac{z^2}{n}}.
$$

Dùng dấu trừ cho cận dưới và dấu cộng cho cận trên. Cả hai cận đều nằm trong khoảng từ 0 đến 1. Với cùng tỷ lệ quan sát và mức tin cậy, mẫu nhỏ hơn cho khoảng rộng hơn.

### 2.6.2. Kiểm định McNemar

Khi A và B trả lời cùng một tập câu hỏi, mỗi câu cho một cặp kết quả đúng hoặc sai. Kiểm định McNemar (McNemar, 1947) xét các câu mà hai cấu hình cho kết quả khác nhau.

**Bảng 2.2.** Kết quả theo cặp của hai cấu hình A và B

| Kết quả | B đúng | B sai |
|:---|:---:|:---:|
| A đúng | a | c |
| A sai | b | d |

Từ A sang B, $b$ đếm số câu từ sai thành đúng và $c$ đếm số câu từ đúng thành sai. Các câu thuộc $a$ và $d$ giữ nguyên kết quả. Với $N=a+b+c+d$, chênh lệch $\mathrm{EX}_B-\mathrm{EX}_A$ bằng $(b-c)/N$.

Giả thuyết $H_0$ cho rằng hai chiều thay đổi có cùng xác suất. Với $m=b+c$ cặp bất đồng cố định, số câu từ sai thành đúng có phân phối nhị thức với $m$ phép thử và xác suất $1/2$. Kiểm định chính xác hai phía cộng xác suất từ 0 đến số đếm nhỏ hơn trong hai chiều, nhân đôi rồi giới hạn kết quả ở 1.

$$
p=\min\left(1,\ 2\sum_{j=0}^{\min(b,c)}
\binom{m}{j}\left(\frac{1}{2}\right)^m\right).
$$

Giá trị $p$ nhỏ cho biết mức mất cân bằng giữa $b$ và $c$ khó xảy ra theo $H_0$. Hiệu $(b-c)/N$ cho biết EX thay đổi bao nhiêu và theo chiều nào. Khi $b=c$, hai cấu hình có cùng EX dù có thể sai ở những câu khác nhau.
