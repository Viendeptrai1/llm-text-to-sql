# Chương 2. Cơ sở lý thuyết

Chương này trình bày ngắn gọn các khái niệm nền tảng được sử dụng xuyên suốt phần thiết kế phương pháp (Chương 3) và đánh giá thực nghiệm (Chương 4).

## 2.1. Mô hình ngôn ngữ lớn và mô hình chỉ dẫn

Các mô hình ngôn ngữ lớn hiện đại dùng cho sinh mã và SQL chủ yếu dựa trên kiến trúc **Transformer chỉ gồm bộ giải mã (decoder-only)**, dự đoán phân phối xác suất của token tiếp theo dựa trên toàn bộ ngữ cảnh trước đó:

$$P(x_1, x_2, \dots, x_T) = \prod_{t=1}^{T} P_{\theta}(x_t \mid x_{<t})$$

Một mô hình nền tảng được huấn luyện qua hai giai đoạn chính: tiền huấn luyện tự giám sát trên kho văn bản và mã nguồn quy mô lớn, sau đó **tinh chỉnh theo chỉ dẫn (instruction tuning)** và căn chỉnh để mô hình biết tuân theo yêu cầu định dạng đầu ra (như chỉ trả về khối mã SQL).

**Mẫu hội thoại (chat template).** Các mô hình chỉ dẫn nhận đầu vào dưới dạng danh sách tin nhắn gắn vai trò `system`, `user` và `assistant`, được chuyển thành chuỗi token qua chat template riêng của từng mô hình. Một số mô hình không hỗ trợ vai trò `system` (chẳng hạn `Gemma 2 9B-it`), đòi hỏi ghép nội dung hệ thống vào đầu tin nhắn `user`. Ngoài ra, token kết thúc lượt sinh (EOS, ví dụ `<|im_end|>` có mã `151645` ở Qwen2.5-Coder) đóng vai trò quyết định để dừng sinh đúng lúc khi tinh chỉnh và suy luận.

**Chế độ suy nghĩ (thinking mode).** Nhiều mô hình phát hành giai đoạn 2025–2026 (như Qwen3, Qwen3.5, Gemma 4, Granite 4.2, Nemotron Nano v2) tích hợp cơ chế sinh chuỗi lập luận nội bộ trước khi đưa ra câu trả lời cuối. Cơ chế này làm tăng mạnh số token đầu ra và thời gian suy luận, đồng thời tạo ra sự không tương đồng khi so sánh với các mô hình không có chế độ suy nghĩ như Qwen2.5-Coder. Trong đề tài, chế độ suy nghĩ được **tắt đồng bộ** ở mọi mô hình để bảo đảm so sánh công bằng ở cùng ngân sách sinh và cô lập tác dụng của phản hồi thực thi bên ngoài.

## 2.2. Giải mã tham lam và động cơ phục vụ vLLM

Tại mỗi bước sinh $t$, mô hình tạo ra phân phối xác suất $P_{\theta}(\cdot \mid x_{<t})$ trên tập từ vựng. **Giải mã tham lam (greedy decoding)** đặt nhiệt độ bằng 0 và luôn chọn token có xác suất cao nhất:

$$\hat{x}_t = \arg\max_{v \in V} P_{\theta}(v \mid x_{<t})$$

Giải mã tham lam loại bỏ nhiễu ngẫu nhiên của phép lấy mẫu, phù hợp để xây dựng mốc so sánh tái lập được và suy luận chính xác cấu hình con từ cùng một nhật ký thực thi (mục 3.4.4).

Để tăng thông lượng khi đánh giá hàng nghìn câu hỏi trên một GPU 24 GB, đề tài sử dụng **vLLM** (Kwon et al., 2023) với cơ chế **PagedAttention** quản lý bộ nhớ đệm khóa–giá trị (KV cache) theo từng trang không liên tục, kết hợp bộ nhớ đệm tiền tố (prefix caching) giúp tái sử dụng phép tính cho các câu hỏi cùng cơ sở dữ liệu. Một lưu ý kỹ thuật quan trọng là khi vLLM gom nhiều yêu cầu chạy đồng thời thành các batch động trên GPU, thứ tự phép cộng dấu phẩy động thay đổi nhẹ giữa các lần chạy nên ngay cả giải mã tham lam cũng không hoàn toàn tất định ở mức bit; thực nghiệm đo được độ lệch giữa hai lần chạy độc lập ở mức tối đa 0,3–0,4 điểm EX.

## 2.3. Kỹ thuật prompt cho Text-to-SQL

Chất lượng câu SQL sinh ra ở chế độ suy luận phụ thuộc mạnh vào cách biểu diễn ngữ cảnh trong prompt:

- **Biểu diễn lược đồ (DDL):** Truyền trực tiếp các câu lệnh `CREATE TABLE` trích từ `sqlite_master` của cơ sở dữ liệu SQLite, giữ nguyên tên bảng, tên cột, kiểu dữ liệu, khóa chính và khóa ngoại. Cách biểu diễn này sát với mã nguồn SQL mà mô hình đã thấy khi tiền huấn luyện.
- **Mô tả cột (column descriptions):** Trên BIRD/ViBIRD, nhiều cột có tên viết tắt khó đoán nghĩa (ví dụ `A2` biểu thị tên quận, `GOT` là chỉ số men gan). Đưa thêm mô tả cột lấy từ file CSV chính thức của cơ sở dữ liệu vào prompt giúp giảm lỗi liên kết lược đồ, đổi lại độ dài prompt tăng đáng kể (trung bình từ ~961 token lên ~1.919 token trên ViBIRD dev).
- **Kiến thức ngoài (external knowledge / evidence):** Chuỗi chú thích nghiệp vụ đi kèm từng câu hỏi của ViBIRD, giải thích công thức hoặc quy ước giá trị đặc thù.
- **Zero-shot và Few-shot:** Zero-shot chỉ cung cấp chỉ dẫn, lược đồ, kiến thức ngoài và câu hỏi cần trả lời; few-shot bổ sung thêm $k$ cặp câu hỏi–SQL đã có lời giải lấy từ tập `fit` (thuộc các cơ sở dữ liệu khác) trước câu hỏi mục tiêu để hướng dẫn cấu trúc truy vấn.

## 2.4. Tinh chỉnh hiệu quả tham số: LoRA và QLoRA

Tinh chỉnh toàn bộ trọng số (full fine-tuning) một mô hình 7 tỉ tham số đòi hỏi lưu đồng thời trọng số, gradient và hai trạng thái của bộ tối ưu AdamW, vượt xa dung lượng bộ nhớ của GPU cỡ trung và dễ gây quên tri thức nền. **LoRA** (*Low-Rank Adaptation*, Hu et al., 2022) đóng băng ma trận trọng số gốc $W_0 \in \mathbb{R}^{d \times k}$ và chỉ huấn luyện phần cập nhật hạng thấp biểu diễn bằng tích hai ma trận $B \in \mathbb{R}^{d \times r}$ và $A \in \mathbb{R}^{r \times k}$ với $r \ll \min(d, k)$:

$$W = W_0 + \Delta W = W_0 + \frac{\alpha}{r} B A$$

trong đó $r$ là hạng (rank) và $\alpha$ là hệ số tỉ lệ (scaling factor). Ma trận $A$ thường được khởi tạo ngẫu nhiên và $B$ khởi tạo bằng 0 để tại bước đầu $\Delta W = 0$, giữ nguyên hành vi ban đầu của mô hình gốc.

**QLoRA** (Dettmers et al., 2023) kết hợp LoRA với ba kỹ thuật tiết kiệm bộ nhớ: (1) lượng tử hóa trọng số gốc đóng băng xuống kiểu số thực chuẩn hóa 4-bit **NF4** (NormalFloat4) tối ưu cho phân phối trọng số gần chuẩn; (2) **lượng tử hóa kép (double quantization)** lượng tử hóa cả các hằng số tỉ lệ để giảm thêm bộ nhớ phụ; và (3) tính toán lan truyền xuôi/ngược ở độ chính xác `bfloat16` trên các lớp adapter LoRA gắn vào toàn bộ các phép chiếu tuyến tính của tầng tự chú ý và mạng truyền thẳng (`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`).

Trong bài toán Text-to-SQL với ngữ cảnh dài (tới hơn 13.000 token khi gồm đủ lược đồ và mô tả cột), hàm mất mát chỉ nên tính trên phần lời giải SQL và token kết thúc (`assistant`-only loss masking), gán nhãn bỏ qua `-100` cho toàn bộ phần prompt đầu vào:

$$\mathcal{L}(\phi) = -\frac{1}{\sum_{i \in \mathcal{B}} |T_i|} \sum_{i \in \mathcal{B}} \sum_{t \in T_i} \log P_{\theta_0, \phi}(y_{i,t} \mid x_i, y_{i,<t})$$

với $\phi$ là tập tham số LoRA và $T_i$ là tập vị trí token thuộc phần SQL/EOS của mẫu $i$ trong một cửa sổ tích lũy gradient $\mathcal{B}$. Chuẩn hóa theo **tổng số token có nhãn trên toàn cửa sổ tích lũy** tránh làm lệch trọng số giữa câu SQL ngắn và câu SQL dài.

## 2.5. Độ đo Execution Accuracy (EX)

Một câu hỏi có thể được trả lời đúng bằng nhiều câu SQL khác nhau về mặt cú pháp (khác bí danh, thứ tự phép nối hoặc cách viết điều kiện). Do đó, so khớp chuỗi chính xác (Exact String Match) dễ chấm sai các câu SQL đúng về ngữ nghĩa.

Đề tài sử dụng **độ chính xác thực thi (Execution Accuracy — EX)** theo định nghĩa chính thức của BIRD (Li et al., 2023): một câu SQL dự đoán $\hat{y}$ được tính là đúng khi và chỉ khi cả $\hat{y}$ và SQL chuẩn $y$ đều thực thi thành công trên cơ sở dữ liệu $D$ và trả về **cùng tập hợp các dòng kết quả**:

$$\mathrm{EX}(\hat{y}, y, D) = \mathbb{I}\!\left[\mathrm{exec}(\hat{y}, D)\text{ thành công} \;\wedge\; \mathrm{set}(\mathrm{exec}(\hat{y}, D)) = \mathrm{set}(\mathrm{exec}(y, D))\right]$$

Định nghĩa này có các tính chất cần lưu ý khi diễn giải kết quả:

- **Bỏ qua thứ tự dòng và dòng trùng lặp**, nhưng **giữ nguyên thứ tự cột** trong mỗi dòng (trả về `(A, B)` thay vì `(B, A)` bị tính là sai).
- **Mẫu số cố định là toàn bộ tập đánh giá:** mọi câu không có dự đoán (do lỗi mạng, tách SQL rỗng) hoặc thực thi lỗi/quá thời gian đều tính là sai, không bao giờ bị loại khỏi mẫu số.
- **So với đánh giá bộ kiểm thử chưng cất (Test-Suite Evaluation, Zhong et al., 2020):** Bộ kiểm thử của Spider chạy SQL trên nhiều cơ sở dữ liệu tổng hợp nhỏ để giảm dương tính giả, còn BIRD và đề tài này chạy trên đúng một cơ sở dữ liệu quy mô lớn có sẵn của từng câu hỏi. Điểm EX báo cáo trong đề tài vì thế tương thích trực tiếp với chuẩn đánh giá của BIRD.

Ngoài EX, báo cáo sử dụng thêm hai chỉ số chẩn đoán: **tỷ lệ SQL chạy được (executable rate)** — tỷ lệ câu thực thi thành công không lỗi dù đúng hay sai nghĩa — và **tỷ lệ SQL lỗi (SQL error rate)** để phân biệt lỗi kỹ thuật (sai cú pháp, sai tên cột/bảng) với lỗi ngữ nghĩa (chạy ra dữ liệu nhưng sai đáp án).

## 2.6. Kiểm định thống kê

Vì các mức tăng EX giữa hai phương pháp trên một tập kiểm thử hữu hạn (551 câu ở `tune` hoặc 1.534 câu ở dev) có thể chịu ảnh hưởng của sai số chọn mẫu, báo cáo kết hợp hai công cụ thống kê cổ điển:

**Khoảng tin cậy Wilson 95% (Wilson, 1927).** Cho một tỷ lệ quan sát $\hat{p} = k / n$ trên $n$ câu hỏi độc lập, khoảng tin cậy Wilson với mức ý nghĩa $\alpha = 0{,}05$ ($z = 1{,}96$) được tính như sau:

$$\frac{\hat{p} + \frac{z^2}{2n} \pm z\sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}}$$

Khác với xấp xỉ chuẩn truyền thống, khoảng Wilson luôn nằm trong đoạn $[0, 1]$ và giữ độ phủ chính xác ngay cả khi cỡ mẫu nhỏ hoặc tỷ lệ gần 0% hay 100% (chẳng hạn ở các nhóm độ khó nhỏ hoặc nhóm loại SQL ít mẫu).

**Kiểm định McNemar chính xác hai phía (McNemar, 1947).** Khi so sánh hai phương pháp $A$ và $B$ trên **cùng một tập câu hỏi**, kết quả hai bên có tương quan mạnh vì cùng đánh giá trên những câu dễ và khó giống nhau. So sánh hai khoảng tin cậy độc lập sẽ quá bảo thủ. Thay vào đó, ta lập bảng ngẫu nhiên ghép cặp $2 \times 2$ chỉ xét hai ô bất đồng:

- $b$: số câu mà chỉ $B$ đúng ($A$ sai, $B$ đúng — "sửa đúng");
- $c$: số câu mà chỉ $A$ đúng ($A$ đúng, $B$ sai — "sửa hỏng").

Dưới giả thuyết không $H_0$ rằng hai phương pháp có hiệu năng như nhau ($P(A\text{ sai}, B\text{ đúng}) = P(A\text{ đúng}, B\text{ sai})$), số lần thành công $b$ tuân theo phân phối nhị thức $\mathrm{Binomial}(b + c,\; 0{,}5)$. Giá trị $p$ chính xác hai phía được tính trực tiếp từ đuôi phân phối nhị thức:

$$p = \min\!\left(1,\; 2 \sum_{i=0}^{\min(b, c)} \binom{b+c}{i} 0{,}5^{b+c}\right)$$

Báo cáo dùng ngưỡng ý nghĩa thống kê chuẩn $p < 0{,}05$ và luôn ghi rõ cặp $(b, c)$ bên cạnh $p$ để thấy đồng thời độ lớn thực tiễn và mức độ tin cậy thống kê của từng cải tiến.
