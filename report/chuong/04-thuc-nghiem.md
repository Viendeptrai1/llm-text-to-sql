# Chương 4. Thực nghiệm và đánh giá

## 4.1. Dữ liệu

Đề tài dùng hai bộ dữ liệu Text-to-SQL tiếng Việt là ViSpider và ViBIRD. Mục này mô tả hai bộ dữ liệu, cách chia tập train thành phần phát triển và phần huấn luyện, các câu bị loại khỏi train, và bước kiểm tra bộ chấm trước khi chạy mô hình.

### 4.1.1. ViSpider, ViBIRD và database gốc

ViSpider và ViBIRD là bản dịch tiếng Việt của hai bộ dữ liệu Text-to-SQL tiếng Anh phổ biến là Spider và BIRD, được công bố trên Hugging Face (`hoadm/vispider`, `hoadm/vibird`). Mỗi câu gồm câu hỏi tiếng Việt, câu hỏi tiếng Anh gốc, câu SQL chuẩn, tên database mà câu hỏi nhắm tới, nhãn loại câu SQL và cách dịch câu hỏi. Có ba cách dịch: người dịch, GPT và mô hình mã nguồn mở.

Hai bộ dữ liệu trên Hugging Face chỉ chứa câu hỏi và SQL chuẩn. Các file database SQLite dùng để chạy SQL được lấy từ bản phát hành gốc của Spider và BIRD. Vì vậy, chỉ câu hỏi (và kiến thức ngoài của ViBIRD) là tiếng Việt; tên bảng, tên cột và giá trị lưu trong database vẫn là tiếng Anh. Mô hình phải tự nối câu hỏi tiếng Việt với schema tiếng Anh, và đây là một khó khăn riêng của bài toán so với Text-to-SQL tiếng Anh.

**Bảng 4.1.** Thống kê hai bộ dữ liệu.

| Bộ | Tập | Số câu | Số database | Kiến thức ngoài | Nhãn độ khó | Cách dịch câu hỏi |
|---|---|---:|---:|---|---|---|
| ViSpider | train | 8.659 | 146 | không | không | người 15%, GPT 25%, mô hình mở 60% |
| ViSpider | dev | 1.034 | 20 | không | không | mô hình mở 100% |
| ViSpider | test | 2.147 | 40 | không | không | mô hình mở 100% |
| ViBIRD | train | 9.428 | 69 | 8.769 câu | không | người 15%, GPT 25%, mô hình mở 60% |
| ViBIRD | dev | 1.534 | 11 | 1.386 câu | có | mô hình mở 100% |

<!-- Nguồn: data/vispider/*.json, data/vibird/*.json (đếm trực tiếp); README.md mục "Dữ liệu". -->

Hai bộ khác nhau ở mấy điểm sau:

- **ViSpider** có nhiều database nhỏ, mỗi database thuộc một lĩnh vực. Các database của train, dev và test không trùng nhau (đã kiểm tra trên dữ liệu), nên mô hình luôn được đánh giá trên database chưa gặp. ViBIRD cũng vậy giữa train và dev. Câu SQL đa dạng về cấu trúc: có GROUP BY, câu lồng, phép toán tập hợp.
- **ViBIRD** có ít database hơn nhưng mỗi database lớn và gần với dữ liệu thực tế hơn: giá trị không chuẩn hóa, tên cột có khoảng trắng, bảng nhiều dòng đến mức một số câu SQL chạy hàng chục giây. Mỗi câu hỏi có thể kèm một đoạn **kiến thức ngoài** (evidence), ví dụ "Chỉ là trường học trực tuyến ám chỉ Virtual = 'F'", cho biết cách hiểu một khái niệm theo cột trong database. Tập dev có nhãn độ khó: 925 câu dễ, 464 câu trung bình, 145 câu khó. Hơn một nửa số câu SQL của ViBIRD train là câu JOIN (55,7%), so với 24,8% ở ViSpider train.

**Bảng 4.2.** Ví dụ một câu trong mỗi bộ dữ liệu (tập dev).

| | ViSpider (`spider-dev-00023`) | ViBIRD (`bird-dev-00006`) |
|---|---|---|
| Câu hỏi | Hiển thị tên sân vận động và số lượng buổi concert tại mỗi sân vận động. | Có bao nhiêu trường có điểm trung bình môn Toán lớn hơn 400 trong kỳ SAT và chỉ là trường học trực tuyến? |
| Kiến thức ngoài | (không có) | Chỉ là trường học trực tuyến ám chỉ Virtual = 'F' |
| SQL chuẩn | `SELECT T2.name, count(*) FROM concert AS T1 JOIN stadium AS T2 ON T1.stadium_id = T2.stadium_id GROUP BY T1.stadium_id` | `SELECT COUNT(DISTINCT T2.School) FROM satscores AS T1 INNER JOIN schools AS T2 ON T1.cds = T2.CDSCode WHERE T2.Virtual = 'F' AND T1.AvgScrMath > 400` |

BIRD không công bố tập test (đáp án test được giữ kín để chấm bảng xếp hạng), nên ViBIRD chỉ có train và dev. Đề tài dùng ViBIRD dev làm tập kiểm tra và không tách thêm một phần test từ train. Lý do:

- dev chỉ được chạy một lần cho mỗi cấu hình cuối cùng, không dùng để chọn bất cứ thứ gì, nên vẫn đóng đúng vai trò của tập kiểm tra;
- giữ nguyên dev giúp so sánh được với các công trình khác báo cáo trên BIRD dev.

Vai trò của từng tập trong đề tài được tóm tắt ở Bảng 4.3. Nguyên tắc chung: mọi quyết định (chọn mô hình, thiết kế phương pháp, chọn siêu tham số) chỉ dựa trên dữ liệu train, còn dev và test chỉ dùng để báo cáo.

**Bảng 4.3.** Vai trò của các tập dữ liệu.

| Tập | Dùng để | Số lần chạy |
|---|---|---|
| `tune` (một phần train) | chọn mô hình, thiết kế và thí nghiệm loại bỏ thành phần của phản hồi thực thi, chọn checkpoint khi fine-tune | nhiều lần |
| `fit` (phần còn lại của train) | dữ liệu fine-tune, kho ví dụ cho few-shot | không chấm điểm |
| ViSpider dev, ViSpider test, ViBIRD dev | báo cáo kết quả | một lần cho mỗi cấu hình cuối cùng |

### 4.1.2. Chia train thành `tune` và `fit`

Để phát triển phương pháp mà không đụng tới dev/test, tập train của mỗi bộ được chia thành hai phần:

- **`tune`**: khoảng 500 câu, dùng như một tập dev nội bộ;
- **`fit`**: toàn bộ phần còn lại, dùng làm dữ liệu huấn luyện.

**Chia theo database, không chia theo câu.** Mọi câu hỏi của một database đều nằm trọn trong `tune` hoặc trọn trong `fit`. Có hai lý do:

- Dev và test của Spider/BIRD dùng database mà train không có. Chia theo database thì `tune` cũng gồm database mô hình chưa gặp khi fine-tune trên `fit`, giống điều kiện của dev/test.
- Nếu chia theo câu, mô hình fine-tune trên `fit` sẽ đã thấy schema và giá trị của chính các database trong `tune`, làm kết quả trên `tune` cao hơn thực tế.

**Cách chọn database cho `tune`.** Các database được xếp theo một thứ tự ngẫu nhiên có seed, rồi lần lượt thêm vào `tune` cho tới khi đủ khoảng 500 câu. Database quá lớn bị bỏ qua (giới hạn 100 câu cho ViSpider, 120 câu cho ViBIRD), để `tune` gồm nhiều database chứ không bị một database chi phối.

Với chỉ khoảng 10 database, một lần rút ngẫu nhiên có thể bị lệch, ví dụ có ít câu JOIN hơn hẳn phần còn lại của train. Vì vậy đề tài thử 200 seed (0 đến 199) và giữ seed cho phân bố loại câu SQL trong `tune` gần nhất với toàn bộ train. Độ gần được đo bằng khoảng cách biến phân toàn phần (total variation distance):

$$d_{TV}(P, Q) = \frac{1}{2} \sum_{c} \lvert P(c) - Q(c) \rvert$$

trong đó $c$ chạy qua các loại câu SQL (nhãn `sql_class` có sẵn trong bộ dữ liệu, như JOIN, GROUP_BY, NESTED, SET_OP). Seed được chọn là 5 cho ViSpider ($d_{TV}$ = 5,65%) và 123 cho ViBIRD ($d_{TV}$ = 2,19%). Việc chọn chỉ dùng nhãn của train; dev và test không tham gia.

**Bảng 4.4.** Kết quả chia tập train.

| Bộ | `tune` | `fit` | Bị loại (mục 4.1.3) | Tổng |
|---|---|---|---:|---:|
| ViSpider | 545 câu, 9 database | 6.603 câu, 137 database | 1.511 | 8.659 |
| ViBIRD | 551 câu, 7 database | 8.270 câu, 62 database | 607 | 9.428 |

Các database trong `tune`:

- ViSpider: `chinook_1`, `cre_Drama_Workshop_Groups`, `customers_and_addresses`, `department_store`, `party_people`, `soccer_1`, `store_product`, `student_assessment`, `tracking_software_problems`.
- ViBIRD: `college_completion`, `craftbeer`, `disney`, `food_inspection`, `human_resources`, `law_episode`, `menu`.

**Bảng 4.5.** Phân bố loại câu SQL (%) trong train, `tune` và `fit`, sau khi đã loại các câu ở mục 4.1.3 (riêng cột train tính trên toàn bộ train).

| Loại câu SQL | ViSpider train | ViSpider `tune` | ViSpider `fit` | ViBIRD train | ViBIRD `tune` | ViBIRD `fit` |
|---|---:|---:|---:|---:|---:|---:|
| JOIN | 24,8 | 24,8 | 20,6 | 55,7 | 56,4 | 55,6 |
| GROUP_BY | 17,0 | 16,9 | 18,2 | 7,4 | 8,2 | 7,4 |
| SELECT_WHERE | 12,4 | 11,7 | 11,6 | 7,3 | 7,3 | 7,2 |
| AGG_ONLY | 11,2 | 8,4 | 13,8 | 9,2 | 8,7 | 9,6 |
| NESTED | 9,5 | 7,3 | 7,0 | 7,6 | 6,4 | 7,3 |
| ORDER_LIMIT | 7,6 | 8,4 | 9,3 | 2,7 | 2,9 | 2,8 |
| SET_OP | 6,1 | 9,2 | 7,0 | 0,3 | 0,0 | 0,3 |
| GROUP_HAVING | 4,7 | 4,8 | 5,4 | 0,9 | 0,9 | 1,0 |
| SIMPLE | 3,9 | 5,1 | 4,4 | 0,1 | 0,0 | 0,1 |
| JOIN_ORDER | 2,8 | 3,3 | 2,8 | 8,8 | 9,3 | 8,8 |

<!-- Nguồn: splits/vispider_train.json, splits/vibird_train.json, data/*/..._train.json (đếm lại theo id trong splits). Hình minh họa: ../hinh/data-split.html. -->

Phân bố của `tune` bám sát train ở cả hai bộ. `fit` của ViSpider có ít câu JOIN hơn train (20,6% so với 24,8%) vì nhiều câu bị loại ở mục 4.1.3 là câu JOIN (647 trong 1.511 câu), chủ yếu trên các database gần như rỗng.

Cách dịch câu hỏi không được cân bằng. Mỗi database trong train có một số câu gần cố định do người dịch và do GPT dịch (ViSpider khoảng 9 và 20 câu, ViBIRD khoảng 21 và 39 câu), còn lại do mô hình mở dịch. Vì vậy tỉ lệ cách dịch phụ thuộc kích thước database, và một vài database nhỏ không thể có cùng tỉ lệ với cả train. Ở ViBIRD, `tune` có 37,6% câu do mô hình mở dịch, so với 60,4% ở `fit`. Toàn bộ dev và test đều do mô hình mở dịch; khi cần so sánh sát hơn, có thể chỉ xét các câu `tune` do mô hình mở dịch.

### 4.1.3. Loại câu có SQL chuẩn lỗi

Một câu trong train chỉ dùng được cho phát triển và huấn luyện khi SQL chuẩn của nó cho ra đáp án đúng. Trước khi chia, toàn bộ SQL chuẩn của train được chạy trên database tương ứng, và câu bị loại khi rơi vào một trong bốn trường hợp sau (Bảng 4.6).

**Bảng 4.6.** Số câu bị loại khỏi train theo lý do.

| Lý do | ViSpider | ViBIRD |
|---|---:|---:|
| SQL chuẩn báo lỗi khi chạy | 3 | 350 |
| SQL chuẩn quá 30 giây, hoặc lúc chạy kịp lúc quá thời gian | 0 | 129 |
| SQL chuẩn đọc bảng không có dòng nào | 1.495 | 25 |
| SQL chuẩn lọc theo giá trị mà database lưu ở dạng khác | 13 | 103 |
| **Tổng** | **1.511** | **607** |

<!-- Nguồn: splits/*_train.json trường "excluded" (id → lý do); scripts/make_splits.py, scripts/check_gold.py; outputs/gold_check/*_train.jsonl. -->

1. **SQL chuẩn báo lỗi.** Ở ViBIRD, 330 trong 350 câu thuộc database `retail_world`: SQL chuẩn gọi các bảng và cột không có trong file database được phát hành (ví dụ bảng `Order Details`, cột `CompanyName`).
2. **Quá thời gian.** Giới hạn là 30 giây mỗi câu, giống lúc chấm. 4 trong 129 câu chạy kịp ở lần đầu nhưng quá thời gian ở lần chạy lại; các câu này cũng bị loại vì điểm của chúng sẽ phụ thuộc vào tải của máy.
3. **Đọc bảng rỗng.** Spider phát hành kèm một số database cũ (`geo`, `scholar`, `academic`, `restaurants`, `imdb`, `yelp`, ...) mà phần lớn bảng không có dòng nào. Với các câu này, SQL chuẩn trả về kết quả rỗng, nên **mọi** câu SQL trả về rỗng đều được tính là đúng, kể cả câu sai hoàn toàn. Đây là nguyên nhân của gần hết số câu bị loại ở ViSpider; riêng `geo` và `scholar` chiếm 986 câu.
4. **Giá trị lưu ở dạng khác.** SQL chuẩn lọc theo một chuỗi mà database không lưu đúng như vậy, nhưng lưu một dạng rất gần: khác hoa/thường (`'Russell'` và `'RUSSELL'`), khác khoảng trắng (`'C Programming'` và `'C  Programming'`), khác dấu câu hoặc dấu thanh (`'CAFÉ'` và `'CAFE'`), hoặc là một phần của giá trị dài hơn (`'Little Mermaid'` và `'The Little Mermaid'`). SQL chuẩn vì thế trả về rỗng, trong khi đáp án đúng theo câu hỏi là có dữ liệu. Đây là lỗi gán nhãn. Một mô hình tìm ra đúng giá trị trong database sẽ bị chấm sai. Ngược lại, nếu chuỗi trong câu hỏi hoàn toàn không có trong database (hỏi về một đối tượng database không có), câu được giữ lại, vì khi đó đáp án rỗng là đúng.

Trường hợp 3 và 4 được phát hiện tự động bằng `scripts/check_gold.py`. Script này chạy lại các câu SQL chuẩn cho ra kết quả rỗng, rồi so từng chuỗi trong câu SQL với các giá trị thật của cột tương ứng sau khi chuẩn hóa: bỏ dấu, bỏ ký tự không phải chữ hoặc số, đưa về chữ thường.

**Dev và test không bị lọc.** Kết quả báo cáo được tính trên toàn bộ câu của dev/test, để so sánh được với các công trình khác. Chạy cùng script trên dev/test cho thấy ViSpider dev có 31 câu và ViSpider test có 17 câu thuộc trường hợp 4; ViBIRD dev không có câu nào. Ảnh hưởng của các câu này lên kết quả được phân tích riêng ở mục 4.6.1.

### 4.1.4. Kiểm tra bộ chấm bằng SQL chuẩn

Trước khi chạy mô hình, toàn bộ quy trình (đọc dữ liệu, tìm đúng file database, chạy SQL, chấm EX) được kiểm tra bằng cách dùng chính SQL chuẩn làm câu trả lời của một "mô hình". Nếu bộ chấm và dữ liệu đúng, kết quả phải là 100%.

**Bảng 4.7.** EX khi nộp chính SQL chuẩn.

| Tập | EX |
|---|---:|
| ViSpider dev | 100,00% |
| ViSpider test | 100,00% |
| ViBIRD dev | 99,87% |

ViBIRD dev thiếu 0,13% vì 2 câu SQL chuẩn chạy quá giới hạn 30 giây. Hai câu này vẫn được giữ trong mẫu số khi chấm mô hình. Đây cũng là mức trần của EX trên ViBIRD dev với giới hạn thời gian đã chọn.

<!-- Nguồn: docs/ket-qua-dev-test.md (đầu file); lệnh: uv run vits-run --dataset <d> --split <s> --method gold. -->

## 4.2. Thiết lập thực nghiệm

### 4.2.1. Phần cứng và phần mềm

Mọi thí nghiệm chạy trên một GPU NVIDIA L4 24 GB thuê theo giờ trên Google Colab. Mô hình được phục vụ bằng vLLM qua giao diện tương thích OpenAI. Chương trình thực nghiệm gửi câu hỏi tới máy chủ đó và chạy SQL trên đĩa của chính máy Colab.

**Bảng 4.8.** Phần cứng và phần mềm.

| Thành phần | Cấu hình |
|---|---|
| GPU | 1 × NVIDIA L4, 24 GB VRAM (Google Colab) |
| CPU, RAM | 12 vCPU, 52 GB RAM |
| Driver, CUDA, PyTorch | NVIDIA driver 580.82.07, CUDA 13.0, PyTorch 2.14.0 |
| Phục vụ mô hình | vLLM 0.34.0 (Python 3.12) |
| Chương trình thực nghiệm | Python 3.11, SQLite 3.53.1 |
| Kiểu số | bf16 (đúng kiểu của checkpoint), không lượng tử hóa |
| Song song | 1 GPU, không chia mô hình |
| Số câu hỏi gửi đồng thời | 64 |
| Chạy SQL | SQLite 3, mở database chỉ đọc, giới hạn 30 giây mỗi câu |

<!-- Nguồn: scripts/vllm_cmd.py (cờ --dtype auto, --tensor-parallel-size 1), scripts/colab_setup.sh (VLLM_VERSION=0.34.0, Python 3.12), run_config.json (workers 64, timeout 30).
CPU, RAM, driver, CUDA, PyTorch, SQLite: đo trên máy Colab L4 ngày 19/11/2026 (nproc, free, nvidia-smi, torch.version.cuda; outputs/model_selection/logs/controls-driver.log). -->

Với cấu hình này, một mô hình 7–8B sinh SQL cho toàn bộ ViSpider dev (1.034 câu) trong 1–2 phút, ViBIRD dev (1.534 câu) trong 2–5 phút tùy phương pháp (chi tiết ở mục 4.6.5). Thời gian khởi động máy chủ (tải trọng số, biên dịch) khoảng 2–4 phút mỗi mô hình.

### 4.2.2. Cấu hình mô hình

Mọi mô hình dùng chung một cấu hình sinh, để khác biệt giữa các mô hình không đến từ tham số sinh:

**Bảng 4.9.** Cấu hình sinh chung.

| Tham số | Giá trị | Lý do |
|---|---|---|
| Giải mã | tham lam (`temperature = 0`) | kết quả tái lập được |
| Độ dài trả lời tối đa | 1.024 token | đủ cho câu SQL dài nhất; chỉ 2 câu trả lời của Gemma 4 trên ViBIRD dev chạm giới hạn |
| Chế độ suy nghĩ (thinking) | tắt | so sánh công bằng giữa mô hình có và không có chế độ này; suy nghĩ làm tăng thời gian nhiều lần |
| Số mẫu mỗi lần gọi | 1 | |
| Độ dài ngữ cảnh | 16.384 token | lớn nhất mà mô hình 9–10B bf16 còn giữ được trên 24 GB |
| Phiên bản trọng số | cố định theo mã commit trên Hugging Face | tránh trọng số bị cập nhật giữa các lần chạy |

Một số mô hình cần điều chỉnh riêng để chạy được trên 24 GB. Các điều chỉnh này chỉ ảnh hưởng tốc độ hoặc bộ nhớ, không đổi câu trả lời, trừ độ dài ngữ cảnh. Với hai mô hình được chọn ở mục 4.3:

- **Qwen2.5-Coder-7B-Instruct** chạy với cấu hình chung, không cần điều chỉnh gì.
- **Gemma 4 E4B-it** cần ba điều chỉnh:
  - **Độ dài ngữ cảnh 8.192 token.** Lý do: bộ cấp phát của vLLM giữ trước khoảng 5,2 GB cho bộ nhớ tạm của mô hình này, nên không còn chỗ cho bộ nhớ đệm KV (KV cache); phải cấp cố định 3 GiB cho KV cache. Giới hạn 8.192 không cắt câu nào: prompt dài nhất trên các tập báo cáo là 3.622 token, cộng 1.024 token trả lời vẫn dưới giới hạn.
  - **Giới hạn batch.** Tối đa 64 chuỗi chạy đồng thời và 2.048 token mỗi bước.
  - **Chỉ nạp phần ngôn ngữ.** Mô hình đa phương thức, nên bỏ phần xử lý ảnh và âm thanh (`--language-model-only`).

Cấu hình riêng của cả 12 mô hình ứng viên ở Phụ lục B.

<!-- Nguồn: configs/models.yaml (defaults, gemma-4-e4b); prompt dài nhất: outputs/model_selection/final.jsonl trường max_prompt_tokens. -->

### 4.2.3. Prompt và cấu hình phương pháp

Mọi phương pháp dùng chung một prompt cơ sở (mục 3.3): lời dặn hệ thống, schema dưới dạng các câu `CREATE TABLE` gốc của database, kiến thức ngoài (chỉ ViBIRD) và câu hỏi. Prompt không kèm dòng dữ liệu mẫu và không có ví dụ, trừ baseline few-shot (mục 3.5.2).

Phương pháp phản hồi thực thi dùng cấu hình đã chốt trên tập `tune` (mục 4.4), cố định trước khi chạy dev/test:

**Bảng 4.10.** Cấu hình phản hồi thực thi dùng cho dev/test.

| Trục thiết kế | Giá trị |
|---|---|
| Điều kiện kích hoạt | câu SQL báo lỗi, quá thời gian, hoặc trả về rỗng |
| Gợi ý giá trị | bật |
| Gợi ý schema | bật |
| Số dòng kết quả cho mô hình xem | 0 |
| Số vòng sửa tối đa | 2 |

### 4.2.4. Cách đánh giá

- **Độ đo chính:** EX như định nghĩa ở mục 2.5. Câu SQL dự đoán đúng khi chạy được và trả về cùng tập dòng với SQL chuẩn; không xét thứ tự dòng và dòng trùng.
- **Mẫu số:** toàn bộ câu của tập. Câu không có dự đoán (ví dụ do lỗi mạng) tính là sai, nên một lần chạy dở dang không thể cho kết quả cao hơn thực tế. Trong các lần chạy báo cáo, không câu nào thiếu dự đoán.
- **Khoảng tin cậy:** khoảng Wilson 95% cho mỗi giá trị EX.
- **So sánh hai cấu hình** trên cùng tập câu: kiểm định McNemar chính xác hai phía (mục 2.6). Kiểm định chỉ dựa vào các câu mà đúng một trong hai cấu hình làm đúng, nên nhạy hơn so sánh hai khoảng tin cậy.
- **Câu hỏi tiếng Anh gốc:** mỗi cấu hình được chạy thêm với câu hỏi (và kiến thức ngoài) tiếng Anh gốc, cùng database và cùng SQL chuẩn. Đây là đối chứng để đo khoảng cách do tiếng Việt gây ra (mục 4.6.4). Kết quả chính là kết quả với câu hỏi tiếng Việt.

### 4.2.5. Khả năng tái lập

Mỗi lần chạy lưu lại:

- **Cấu hình chạy:** mô hình, mã commit của trọng số, tham số sinh, cấu hình phương pháp, mã commit của chương trình (trong `run_config.json`).
- **Từng lần gọi mô hình:** prompt, câu trả lời thô, số token, thời gian.
- **Kết quả chấm từng câu.**

Nhờ vậy có thể chấm lại hoặc phân tích lại mà không cần chạy lại mô hình. Ví dụ, khi phát hiện lỗi tách SQL ở mục 4.3, chỉ cần tách lại từ câu trả lời thô đã lưu.

Dù giải mã tham lam, vLLM không hoàn toàn tất định, vì kết quả tính toán phụ thuộc nhẹ vào cách các câu hỏi được gom batch. Lần thử đầu tiên của phương pháp phản hồi thực thi chính là một lần chạy zero-shot. Lần thử này lệch tối đa 0,3 điểm EX so với lần chạy zero-shot riêng, nên các khác biệt nhỏ hơn mức đó không có ý nghĩa.

<!-- Nguồn: docs/ket-qua-dev-test.md mục 3 (ghi chú dưới bảng). -->

## 4.3. Chọn mô hình

### 4.3.1. Mô hình ứng viên

Đề tài chọn mô hình mở trọng số, tối đa khoảng 10 tỉ tham số, để chạy được trên một GPU 24 GB. Mỗi hãng lấy bản nhỏ chủ lực của từng năm 2024, 2025, 2026, trải trên 10 hãng, được 12 mô hình (Bảng 4.11). Meta Llama 3.1 8B nằm trong kế hoạch nhưng không tải được (kho trọng số yêu cầu xin quyền truy cập), nên được thay bằng Olmo 3 của AI2.

Cả 12 mô hình được chạy zero-shot với cùng prompt và cùng cấu hình sinh (mục 4.2.2) trên tập `tune` của hai bộ dữ liệu. Dev và test không được dùng ở bước này.

### 4.3.2. Kết quả

**Bảng 4.11.** EX zero-shot của 12 mô hình trên tập `tune` (câu hỏi tiếng Việt), xếp theo trung bình hai bộ.

| # | Mô hình | Hãng | Năm | Số tham số | ViSpider `tune` | ViBIRD `tune` | Trung bình | SQL chạy được, % (ViSpider / ViBIRD) |
|---:|---|---|---|---|---:|---:|---:|---|
| 1 | Qwen2.5-Coder-7B-Instruct | Alibaba | 2024 | 7,6B | 75,96 | **58,80** | **67,38** | 95,0 / 92,2 |
| 2 | Gemma 4 E4B-it | Google | 2026 | 8,0B (4,5B hiệu dụng) | **77,80** | 54,08 | 65,94 | 99,6 / 96,2 |
| 3 | Qwen3.5-9B | Alibaba | 2026 | 9,7B | 73,21 | 52,81 | 63,01 | 98,0 / 93,3 |
| 4 | Qwen3-8B | Alibaba | 2025 | 8,2B | 65,32 | 45,01 | 55,16 | 96,2 / 89,7 |
| 5 | Seed-Coder-8B-Instruct | ByteDance | 2025 | 8,2B | 63,49 | 41,20 | 52,34 | 95,8 / 90,6 |
| 6 | Gemma 2 9B-it | Google | 2024 | 9,2B | 61,65 | 39,56 | 50,61 | 91,6 / 77,7 |
| 7 | Granite 4.2 8B | IBM | 2026 | 8,8B | 59,82 | 37,39 | 48,60 | 93,9 / 89,7 |
| 7 | Nemotron Nano 9B v2 | NVIDIA | 2025 | 8,9B | 59,82 | 37,39 | 48,60 | 94,5 / 80,0 |
| 9 | Ministral 3 8B Instruct | Mistral AI | 2025 | 8,9B | 56,70 | 38,11 | 47,41 | 93,2 / 83,8 |
| 10 | EXAONE 3.5 7.8B | LG AI Research | 2024 | 7,8B | 54,68 | 31,22 | 42,95 | 89,4 / 77,0 |
| 11 | Phi-4-mini-instruct | Microsoft | 2025 | 3,8B | 45,87 | 22,87 | 34,37 | 88,6 / 70,2 |
| 12 | Olmo 3 7B Instruct | AI2 | 2025 | 7,3B | 35,23 | 24,14 | 29,68 | 72,3 / 67,0 |

<!-- Nguồn: outputs/{vispider,vibird}-train.tune-vi/<model>/zero_shot/results.jsonl, lọc theo splits/vibird_train.json (551 câu).
Lúc chọn mô hình (17/11/2026), tune của ViBIRD còn 560 câu: 9 câu SQL chuẩn lọc theo giá trị lưu ở dạng khác chỉ bị loại sau đó (mục 4.1.3).
Số trên 560 câu ở docs/chon-mo-hinh.md; tính lại trên 551 câu, EX mọi mô hình giảm 0,4–0,9 điểm và thứ hạng không đổi. ViSpider tune không đổi (545 câu). -->

Tập `tune` của ViSpider có 545 câu, của ViBIRD có 551 câu. Khoảng tin cậy 95% của mỗi giá trị EX rộng khoảng ±3,5 đến ±4 điểm.

Lúc chọn mô hình, tập `tune` của ViBIRD còn 9 câu mà sau đó mới bị loại vì SQL chuẩn lọc theo giá trị lưu ở dạng khác (mục 4.1.3). Bảng 4.11 tính lại trên 551 câu còn lại. EX của mọi mô hình giảm 0,4–0,9 điểm và thứ hạng không đổi.

**Bảng 4.12.** So sánh từng cặp trong ba mô hình đầu (McNemar chính xác).

| Bộ | Mô hình A | Mô hình B | Chỉ A đúng | Chỉ B đúng | p |
|---|---|---|---:|---:|---:|
| ViSpider | Gemma 4 | Qwen2.5-Coder | 48 | 38 | 0,33 |
| ViSpider | Gemma 4 | Qwen3.5 | 56 | 31 | **0,010** |
| ViSpider | Qwen2.5-Coder | Qwen3.5 | 55 | 40 | 0,15 |
| ViBIRD | Gemma 4 | Qwen2.5-Coder | 46 | 72 | **0,021** |
| ViBIRD | Gemma 4 | Qwen3.5 | 50 | 43 | 0,53 |
| ViBIRD | Qwen2.5-Coder | Qwen3.5 | 77 | 44 | **0,003** |

<!-- Nguồn: ViSpider: docs/chon-mo-hinh.md; ViBIRD: tính lại trên 551 câu từ results.jsonl. -->

Một số nhận xét:

- **Ba mô hình đầu tách hẳn khỏi phần còn lại.** Mô hình thứ tư (Qwen3-8B) kém mô hình thứ ba 8 điểm trung bình.
- **Trên ViSpider, Qwen2.5-Coder và Gemma 4 ngang nhau** (p = 0,33). **Trên ViBIRD, Qwen2.5-Coder hơn có ý nghĩa thống kê** cả Gemma 4 (p = 0,021) lẫn Qwen3.5 (p = 0,003).
- **Ba mô hình đầu sai ở những câu khá khác nhau.** Nếu tính một câu là đúng khi ít nhất một trong ba mô hình làm đúng, EX lên 86,8% trên ViSpider và 69,7% trên ViBIRD, cao hơn mô hình tốt nhất khoảng 9 và 11 điểm.
- **Mô hình mới hơn chưa chắc tốt hơn.** Qwen3-8B (2025) thua Qwen2.5-Coder-7B (2024) hơn 10 điểm trên cả hai bộ.
- **Mô hình chuyên về mã chưa chắc tốt hơn.** Seed-Coder-8B chỉ đứng thứ năm.
- **Tỉ lệ SQL chạy được không quyết định EX.** Gemma 4 có tỉ lệ cao nhất (99,6% và 96,2%) nhưng trên ViBIRD vẫn kém Qwen2.5-Coder. Câu SQL chạy được vẫn có thể trả lời sai câu hỏi.

**Lỗi tách SQL được phát hiện ở bước này.** Gemma 4 thường bọc câu trả lời trong khối ` ```sqlite ` thay vì ` ```sql `. Hàm tách SQL ban đầu khớp nhãn `sql` trước, nên phần `ite` bị dính vào đầu câu SQL và câu đó báo lỗi. Sau khi sửa và tách lại từ câu trả lời thô đã lưu, EX của Gemma 4 tăng từ 56,70 lên 77,80 trên ViSpider, và từ 36,61 lên 54,82 trên ViBIRD (tính trên 560 câu lúc đó). 11 mô hình còn lại không dùng nhãn này nên không bị ảnh hưởng. Bảng 4.11 dùng số sau khi sửa.

### 4.3.3. Lựa chọn

- **Mô hình chính: Qwen2.5-Coder-7B-Instruct.** Có EX trung bình cao nhất. Tốt nhất trên ViBIRD, với khác biệt có ý nghĩa thống kê so với hai mô hình kế tiếp. Ngang Gemma 4 trên ViSpider. Nhanh nhất trong nhóm đầu.
- **Mô hình thứ hai: Gemma 4 E4B-it.** Khác hãng và khác thế hệ với mô hình chính, tốt nhất trên ViSpider. Mục đích của mô hình thứ hai là kiểm chứng rằng tác dụng của các phương pháp không chỉ đúng với một mô hình.

Việc chọn chỉ dựa trên tập `tune`. Kết quả trên dev/test (mục 4.5) cho thấy Gemma 4 lại tốt hơn Qwen2.5-Coder trên cả ba tập báo cáo. Đây là lý do cả hai mô hình đều được giữ trong mọi thí nghiệm, thay vì chỉ dùng mô hình chính.

## 4.4. Thiết kế phản hồi thực thi trên `tune` (ablation)

Phương pháp phản hồi thực thi (mục 3.4) có năm trục thiết kế: điều kiện kích hoạt, gợi ý giá trị, gợi ý schema, số dòng kết quả cho mô hình xem, và số vòng sửa. Cấu hình dùng cho dev/test (Bảng 4.10) được chọn qua hai vòng thí nghiệm trên tập `tune`, với cả hai mô hình. Dev và test không được dùng ở bước này.

**Suy ra nhiều cấu hình từ một lần chạy.** Ba mức kích hoạt lồng nhau (`error` ⊂ `empty` ⊂ `always`), và với một câu SQL thất bại, thông điệp phản hồi không phụ thuộc vào mức kích hoạt hay số vòng. Vì giải mã tham lam, một cấu hình yếu hơn (mức kích hoạt thấp hơn, ít vòng hơn) đi đúng con đường của cấu hình mạnh nhất cho tới lần thử đầu tiên mà nó không kích hoạt, rồi dừng ở đó. Do đó, với mỗi mô hình và mỗi bộ dữ liệu, chỉ cần chạy cấu hình mạnh nhất (`always`, 5 dòng kết quả, tối đa 4 vòng) hai lần, có và không có gợi ý giá trị. Mọi tổ hợp mức kích hoạt và số vòng nhỏ hơn được suy ra bằng cách chấm lại từng lần thử đã lưu, không cần gọi lại mô hình. Vì vLLM không hoàn toàn tất định (mục 4.2.5), cấu hình được chọn cuối cùng được chạy thật lại một lần ở vòng 2.

<!-- Nguồn: docs/phan-hoi-thuc-thi.md mục "Một lần chạy cho nhiều cấu hình"; src/vitext2sql/analyze.py (derive, variant_row). -->

### 4.4.1. Vòng 1: điều kiện kích hoạt và gợi ý giá trị

**Bảng 4.13.** EX trên `tune` theo điều kiện kích hoạt và gợi ý giá trị (tối đa 2 vòng sửa). Trong ngoặc: số câu sửa đúng / sửa hỏng so với lần thử đầu.

| Cấu hình | Qwen2.5-Coder ViSpider | Qwen2.5-Coder ViBIRD | Gemma 4 ViSpider | Gemma 4 ViBIRD | Số lần gọi / câu |
|---|---|---|---|---|---|
| Không phản hồi (lần thử đầu) | 76,15 | 58,44 | 77,80 | 53,90 | 1,00 |
| `error` | 78,35 (12/0) | 60,44 (11/0) | 77,98 (1/0) | 55,54 (9/0) | 1,00–1,10 |
| `empty`, không gợi ý giá trị | 78,35 (12/0) | 60,62 (11/0) | 78,90 (8/2) | 56,99 (16/0) | 1,09–1,21 |
| `empty`, có gợi ý giá trị | **80,00** (24/3) | **60,98** (15/1) | 79,82 (16/5) | **57,89** (22/0) | 1,09–1,20 |
| `always`, không gợi ý giá trị | 75,96 (13/14) | 58,98 (15/13) | 80,00 (15/3) | 56,08 (23/12) | 2,13–2,41 |
| `always`, có gợi ý giá trị | 78,17 (25/14) | 59,17 (18/14) | **80,92** (25/8) | 57,53 (31/11) | 2,15–2,43 |

<!-- Nguồn: outputs/{vispider,vibird}-train.tune-vi/<model>/exec_feedback-always-{hints,nohints}-rows5-r4/ (predictions.jsonl, attempts.jsonl).
Tính lại trên tune hiện tại (ViBIRD 551 câu) bằng analyze.variant_row từ attempts.jsonl; script: scripts/tune_ablation.py.
Lần chạy không gợi ý có lần thử đầu khác một chút trên ViBIRD (Qwen 58,62; Gemma 54,08) do vLLM không tất định; số sửa đúng/sửa hỏng tính so với lần thử đầu của chính lần chạy đó. -->

`always` cho mô hình xem 5 dòng đầu của kết quả và hỏi kết quả có trả lời đúng câu hỏi không, kể cả khi câu SQL chạy bình thường. Hai mức thấp hơn chỉ phản hồi khi câu SQL thất bại, và với các mức đó số dòng kết quả không có tác dụng (thông điệp cho câu thất bại không kèm dòng nào).

Nhận xét:

- **`error` luôn có lợi và không làm hỏng câu nào.** Ở Qwen2.5-Coder, mức này tăng 2,2 điểm trên ViSpider và 2,0 điểm trên ViBIRD (p ≤ 0,001 ở cả hai bộ). Gemma 4 gần như không viết SQL lỗi trên ViSpider, nên ở đó không có gì để sửa.
- **Phản hồi cả kết quả rỗng (`empty`) có lợi hơn `error`.** Với gợi ý giá trị, mức này cho kết quả tốt nhất ở 3/4 cột. Mọi mức tăng so với lần thử đầu đều có ý nghĩa thống kê:

  | | Qwen2.5-Coder ViSpider | Qwen2.5-Coder ViBIRD | Gemma 4 ViSpider | Gemma 4 ViBIRD |
  |---|---|---|---|---|
  | p | < 0,001 | < 0,001 | 0,027 | < 0,001 |

- **Gợi ý giá trị giúp ở cả bốn cột.** Mức tăng thêm so với `empty` không gợi ý là 0,4–1,7 điểm, lớn nhất ở Qwen2.5-Coder trên ViSpider (24 câu sửa đúng so với 12).
- **`always` phụ thuộc mô hình và tốn gấp đôi.**
  - Với Qwen2.5-Coder, mô hình sửa được bao nhiêu câu thì làm hỏng gần bấy nhiêu câu vốn đã đúng (25/14 và 18/14). Mức tăng không có ý nghĩa thống kê.
  - Với Gemma 4 trên ViSpider, `always` cho kết quả cao nhất (80,92; p = 0,005).
  - Ở cả hai mô hình, mỗi câu cần hơn 2 lần gọi, vì mọi câu đều được hỏi lại.

**Phát hiện SQL chuẩn lỗi.** Khi chạy vòng 1 trên tập `tune` cũ của ViBIRD (560 câu), gợi ý giá trị trông như làm hỏng nhiều câu: 9 câu ở Qwen2.5-Coder và 9 câu ở Gemma 4. Đọc lại từng câu cho thấy 17/18 câu "sửa hỏng" rơi vào 9 câu có SQL chuẩn lọc theo một giá trị mà database lưu ở dạng khác, ví dụ `'Little Mermaid'` trong khi database lưu `'The Little Mermaid'`.

Ở những câu này, gợi ý đưa mô hình tới giá trị thật nên câu trả lời có dữ liệu, còn EX lại thưởng cho kết quả rỗng của SQL chuẩn. Phát hiện này dẫn tới bước kiểm tra tự động ở mục 4.1.3 và việc loại các câu như vậy khỏi train. Bảng 4.13 đã tính lại trên tập `tune` sau khi loại (551 câu). Trên dev/test, các câu này được giữ lại và phân tích riêng ở mục 4.6.1.

<!-- Nguồn: docs/phan-hoi-thuc-thi.md mục "Vòng 1"; outputs/model_selection/gold_empty_tune.json. -->

### 4.4.2. Số vòng sửa

**Bảng 4.14.** EX trên `tune` theo số vòng sửa tối đa (kích hoạt `empty`, có gợi ý giá trị). 0 vòng là zero-shot.

| Số vòng | Qwen2.5-Coder ViSpider | Qwen2.5-Coder ViBIRD | Gemma 4 ViSpider | Gemma 4 ViBIRD |
|---:|---:|---:|---:|---:|
| 0 | 76,15 | 58,44 | 77,80 | 53,90 |
| 1 | 79,82 | 60,62 | 79,27 | 57,17 |
| 2 | 80,00 | 60,98 | 79,82 | 57,89 |
| 3 | 80,00 | 61,16 | 79,82 | 57,89 |
| 4 | 80,00 | 61,16 | 79,63 | 57,89 |
| Số lần gọi / câu ở 2 vòng → 4 vòng | 1,13 → 1,15 | 1,20 → 1,22 | 1,09 → 1,11 | 1,19 → 1,22 |

<!-- Nguồn: như Bảng 4.13 (cùng lần chạy always-hints-rows5-r4, suy ra mức empty). Script: scripts/tune_ablation.py. -->

Phần lớn mức tăng đến từ vòng sửa đầu tiên. Vòng thứ hai thêm 0,2–0,7 điểm. Vòng 3 và 4 thêm nhiều nhất 0,2 điểm, có trường hợp còn giảm. Chi phí cũng tăng chậm, vì chỉ các câu vẫn thất bại mới đi tiếp vòng sau. Cấu hình chính dùng tối đa 2 vòng.

### 4.4.3. Vòng 2: gợi ý schema

Sau vòng 1, nhóm lỗi còn sót nhiều nhất ở Qwen2.5-Coder là lỗi tên cột: còn 15 câu `no such column` trên ViSpider và 28 câu trên ViBIRD. Thông báo lỗi của SQLite chỉ nói tên cột không tồn tại. Mô hình thường gắn cột vào nhầm bảng, ví dụ viết `T2.stars` trong khi `stars` thuộc bảng khác, rồi đoán tên khác qua từng vòng, hoặc xóa luôn điều kiện chứa cột đó.

Gợi ý schema (mục 3.4.2) bổ sung thông tin lấy từ database: bảng nào thực sự có cột đó, các cột của bảng đang được tham chiếu, và các tên gần giống. Ví dụ, với lỗi `no such column: e.SupportRepId`, mô hình nhận được: "Table Employee (alias e) has no column SupportRepId. Tables that have it: Customer.", kèm danh sách cột của bảng `Employee`.

Trong lúc cài đặt gợi ý schema, một lỗi của phiên bản 1 được phát hiện và sửa. Biểu thức nhận diện bảng đọc nhầm từ khóa `JOIN` thành bí danh, nên với câu dạng `FROM a JOIN b` (không có bí danh), bảng `b` bị bỏ sót và gợi ý giá trị bị thiếu. Bản đã sửa gọi là phiên bản 1.1.

Để tách riêng tác dụng của gợi ý schema, phiên bản 1.1 (không có gợi ý schema) và phiên bản 2 (có) được chạy thật, không suy ra, trong cùng một phiên máy. Cả hai dùng cấu hình `empty`, có gợi ý giá trị, tối đa 2 vòng.

**Bảng 4.15.** Tác dụng của gợi ý schema trên `tune`. So sánh từng câu giữa phiên bản 1.1 và 2 bằng McNemar chính xác.

| Mô hình, bộ | Lần thử đầu | Phiên bản 1.1 | Phiên bản 2 | Chỉ bản 2 đúng / chỉ bản 1.1 đúng | p |
|---|---:|---:|---:|---|---:|
| Qwen2.5-Coder, ViSpider | 75,96 | 79,82 | **80,92** | 6 / 0 | **0,031** |
| Qwen2.5-Coder, ViBIRD | 58,62 | 60,80 | **62,43** | 9 / 0 | **0,004** |
| Gemma 4, ViSpider | 77,25 | 79,27 | 79,27 | 1 / 1 | 1,0 |
| Gemma 4, ViBIRD | 53,90 | 57,89 | 57,71 | 1 / 2 | 1,0 |

<!-- Nguồn: docs/phan-hoi-thuc-thi.md mục "Vòng 2"; outputs/*-train.tune-vi/<model>/exec_feedback-empty-hints-rows0-r2 (bản 1.1) và exec_feedback-empty-hints-schema-rows0-r2 (bản 2), metrics.json. -->

Với Qwen2.5-Coder, phiên bản 2 làm đúng thêm 6 câu trên ViSpider và 9 câu trên ViBIRD mà phiên bản 1.1 làm sai, và không có câu nào theo chiều ngược lại. Xét riêng các câu có lần thử đầu báo lỗi, số câu sửa được trên ViBIRD tăng từ 10 lên 19. Gemma 4 gần như không viết sai tên cột, nên gợi ý schema không có gì để sửa và kết quả không đổi trong phạm vi sai số. Số lần gọi mô hình mỗi câu không đổi (1,08–1,19), vì gợi ý chỉ làm thông điệp dài hơn, không thêm vòng nào.

Lần thử đầu lệch tới 0,6 điểm giữa các lần chạy (ví dụ Gemma 4 trên ViSpider: 77,80 ở vòng 1, 77,25 ở vòng 2), do vLLM không hoàn toàn tất định. Vì vậy so sánh giữa hai phiên bản được làm trên cùng một phiên máy và bằng kiểm định từng câu, không so với số của vòng 1.

### 4.4.4. Cấu hình được chọn và giới hạn

Phiên bản 2 với cấu hình ở Bảng 4.10 được chốt làm phương pháp phản hồi thực thi chính:

- kích hoạt khi SQL lỗi, quá thời gian hoặc trả về rỗng;
- có gợi ý giá trị và gợi ý schema;
- không cho xem dòng kết quả;
- tối đa 2 vòng sửa.

So với lần thử đầu trong cùng lần chạy, cấu hình này tăng EX trên `tune` như sau, với khoảng 1,1–1,2 lần gọi mô hình mỗi câu:

| | ViSpider | ViBIRD |
|---|---:|---:|
| Qwen2.5-Coder | +5,0 điểm | +3,8 điểm |
| Gemma 4 | +2,0 điểm | +3,8 điểm |

`always` không được chọn: tác dụng phụ thuộc mô hình, và chi phí gấp đôi.

Sau phiên bản 2, 70–85% số câu còn sai là câu chạy được, có kết quả, nhưng trả lời sai câu hỏi. Cấu hình chính không phản hồi những câu này, vì kết quả trông bình thường. Muốn chạm tới nhóm này phải cho mô hình tự kiểm tra kết quả (`always`, lợi ít và tùy mô hình như vòng 1 cho thấy) hoặc cải thiện chính mô hình. Đây là động lực cho phần fine-tune (mục 3.6, 4.5.3).

### 4.4.5. Đối chứng trên `tune`

Sau khi chốt cấu hình, phương pháp được so với các đối chứng của thang thông tin (mục 3.5.1) trên `tune`. Các đối chứng được thiết kế trước và không chỉnh theo kết quả, nên dev/test được chạy cùng phiên máy (mục 4.5.2). Để loại ảnh hưởng của việc vLLM không tất định giữa các phiên, L4 trên `tune` được chạy lại trong cùng phiên với các đối chứng; số của L4 trong Bảng 4.16a lấy từ lần chạy lại này, lệch tới 0,74 điểm so với Bảng 4.15 (Qwen2.5-Coder trên ViSpider: 80,18 so với 80,92).

**Bảng 4.16a.** Thang thông tin trên `tune`: EX (%) và số lần gọi mô hình mỗi câu (in nhỏ). Trong ngoặc: số câu chỉ nấc đó đúng / chỉ zero-shot đúng; * là p < 0,05 (McNemar so với L0).

| Mô hình, bộ | L0 zero-shot | L1 tự xem lại mọi câu | L2 tự xem lại câu thất bại | L3 tín hiệu sai | L4 phản hồi đầy đủ |
|---|---|---|---|---|---|
| Qwen2.5-Coder, ViSpider | 75,96 | 76,33 (14/12) · 2,13 | 77,61 (10/1)* · 1,14 | 77,43 (8/0)* · 1,14 | **80,18** (29/6)* · 1,13 |
| Qwen2.5-Coder, ViBIRD | 58,80 | 58,26 (11/14) · 2,20 | 59,53 (6/2) · 1,19 | 58,62 (3/4) · 1,19 | **62,43** (23/3)* · 1,19 |
| Gemma 4, ViSpider | 77,80 | 79,08 (10/3) · 2,20 | 77,43 (3/5) · 1,08 | 78,35 (8/5) · 1,09 | **79,63** (16/6) · 1,08 |
| Gemma 4, ViBIRD | 54,08 | 55,35 (15/8) · 2,26 | 55,54 (9/1)* · 1,18 | 56,62 (15/1)* · 1,22 | **57,89** (23/2)* · 1,19 |

<!-- Nguồn: outputs/controls/report.json (scripts/report_controls.py); thư mục outputs/*-train.tune-vi/<model>/exec_feedback-{always-review-r2,empty-signal-r2,empty-hints-schema-rows0-r2-rerun}/. L0 là lần chạy zero-shot riêng lúc chọn mô hình. -->

Trên `tune`, L4 cao nhất ở cả bốn cột. So từng câu, L4 hơn mọi đối chứng có ý nghĩa thống kê ở Qwen2.5-Coder (p ≤ 0,024 ở cả hai bộ). Ở Gemma 4, L4 hơn L2 có ý nghĩa ở cả hai bộ (p ≤ 0,017), hơn L1 có ý nghĩa trên ViBIRD (p = 0,029), nhưng chưa có ý nghĩa so với L1 trên ViSpider và so với L3 ở cả hai bộ. Tập `tune` nhỏ (khoảng 550 câu), nên kết luận chính dựa trên các tập báo cáo lớn hơn (mục 4.5.2).

Tự xem lại mọi câu (L1) tốn khoảng gấp đôi số lần gọi và có tác dụng trái ngược ở hai mô hình: Qwen2.5-Coder không tăng (sửa đúng và sửa hỏng gần bằng nhau), Gemma 4 tăng khoảng 1,3 điểm. Kết quả này khớp với `always` ở vòng 1 (mục 4.4.1), cũng có lợi với Gemma 4 nhưng không với Qwen2.5-Coder.

### 4.4.6. Chọn cấu hình few-shot trên `tune`

Ba cấu hình few-shot (mục 3.5.2) được chạy với cả hai mô hình trên hai bộ `tune`, code ở commit `bc3eb4c`. Cấu hình được chọn theo quy tắc đã định trước: EX trung bình cao nhất trên bốn ô.

**Bảng 4.16b.** Few-shot trên `tune`: EX (%). Trong ngoặc: số câu chỉ few-shot đúng / chỉ zero-shot đúng; * là p < 0,05 (McNemar so với zero-shot).

| Mô hình, bộ | Zero-shot | Ngẫu nhiên, 3 ví dụ | Gần nhất, 3 ví dụ | Gần nhất, 5 ví dụ |
|---|---|---|---|---|
| Qwen2.5-Coder, ViSpider | 75,96 | **77,06** (30/24) | 74,68 (37/44) | 73,03 (40/56) |
| Qwen2.5-Coder, ViBIRD | **58,80** | 57,71 (29/35) | 54,08 (28/54)* | 54,45 (30/54)* |
| Gemma 4, ViSpider | 77,80 | 77,80 (23/23) | **80,55** (33/18)* | 80,18 (28/15) |
| Gemma 4, ViBIRD | 54,08 | 51,91 (20/32) | 53,18 (30/35) | **54,26** (35/34) |
| Trung bình 4 ô | **66,66** | 66,12 | 65,62 | 65,48 |

<!-- Nguồn: outputs/fewshot/report.json, trường "grid" (scripts/report_fewshot.py); thư mục outputs/*-train.tune-vi/<model>/few_shot-{random-k3,similar-k3,similar-k5}/; p-value tính bằng compare() của scripts/report_controls.py trên các thư mục này. -->

Quy tắc chọn **ngẫu nhiên với 3 ví dụ**, hơn hai cấu hình còn lại 0,5–0,6 điểm trung bình. Bảng cho thấy ba điều:

- **Không cấu hình nào hơn zero-shot về trung bình.** Few-shot chỉ hơn zero-shot có ý nghĩa ở một ô (Gemma 4 trên ViSpider, gần nhất với 3 ví dụ, p = 0,049), và kém có ý nghĩa ở hai ô (Qwen2.5-Coder trên ViBIRD, cả hai cấu hình gần nhất).
- **Hai mô hình phản ứng ngược nhau với cách chọn ví dụ.** Qwen2.5-Coder hợp với ví dụ ngẫu nhiên, Gemma 4 hợp với ví dụ gần nhất.
- **Thêm ví dụ không giúp:** 5 ví dụ không hơn 3 ví dụ ở ô nào một cách rõ rệt.

Cấu hình được chọn vì vậy là cấu hình "ít hại nhất" chứ không phải cấu hình có lợi rõ. Vẫn chạy nó trên các tập báo cáo vì đó là cách duy nhất để so sánh few-shot với phản hồi thực thi trên cùng các tập.

**Một lần chạy bị bỏ.** Bản đầu tiên của prompt few-shot đặt các ví dụ **trước** schema. Vì phần đầu prompt khác nhau giữa các câu hỏi, vLLM gần như không dùng lại được phần prompt đã tính (tỉ lệ dùng lại 8%, so với khoảng 72% khi schema đứng đầu), và lần chạy chậm khoảng 4 lần. Lần chạy đó bị dừng giữa chừng và bỏ đi. Thứ tự được đổi thành schema → ví dụ → câu hỏi (commit `bc3eb4c`) chỉ vì tốc độ; quyết định dựa vào tỉ lệ dùng lại prefix cache, không dựa vào EX. Mọi số liệu few-shot trong báo cáo đến từ commit `bc3eb4c`. Pha chọn cấu hình chạy qua hai phiên máy (phiên đầu bị dừng); phiên sau tiếp tục từ các câu chưa có kết quả, cùng phiên bản vLLM, cùng trọng số và cùng cách giải mã.

## 4.5. Kết quả trên dev/test

### 4.5.1. Zero-shot và phản hồi thực thi

Sau khi chốt mô hình (mục 4.3) và cấu hình phản hồi thực thi (mục 4.4), bốn cấu hình (2 mô hình × zero-shot / phản hồi thực thi) được chạy đúng một lần trên ba tập báo cáo, ngày 19/11/2026, với cùng một phiên bản chương trình (commit `e7d08fc`). Không câu nào bị lọc. Không lần chạy nào thiếu dự đoán.

**Bảng 4.16.** EX (%) trên các tập báo cáo, câu hỏi tiếng Việt. Trong ngoặc vuông: khoảng tin cậy Wilson 95%.

| Mô hình | Phương pháp | ViSpider dev (1.034 câu) | ViSpider test (2.147 câu) | ViBIRD dev (1.534 câu) |
|---|---|---|---|---|
| Qwen2.5-Coder-7B | Zero-shot | 70,60 [67,8–73,3] | 72,05 [70,1–73,9] | 47,59 [45,1–50,1] |
| | + Phản hồi thực thi | 72,53 [69,7–75,2] | 74,85 [73,0–76,6] | 51,56 [49,1–54,1] |
| Gemma 4 E4B | Zero-shot | 72,82 [70,0–75,5] | 76,80 [75,0–78,5] | 51,37 [48,9–53,9] |
| | + Phản hồi thực thi | **74,47** [71,7–77,0] | **79,46** [77,7–81,1] | **56,58** [54,1–59,0] |

<!-- Nguồn: outputs/final/report.json mục "main" (dựng bằng scripts/report_final.py); docs/ket-qua-dev-test.md mục 1.
Thư mục kết quả: outputs/{vispider-dev,vispider-test,vibird-dev}-vi/<model>/{zero_shot,exec_feedback-empty-hints-schema-rows0-r2}/. -->

**Phản hồi thực thi so với zero-shot.** Khoảng tin cậy của zero-shot và của phản hồi thực thi chồng lên nhau ở mọi cột. Tuy vậy, hai phương pháp được chạy trên cùng một tập câu, nên phép so sánh đúng là so từng câu (kiểm định McNemar, mục 2.6). Phép này chỉ xét các câu mà hai phương pháp cho kết quả khác nhau, và loại bỏ được độ biến thiên do độ khó khác nhau giữa các câu.

**Bảng 4.17.** Phản hồi thực thi so với zero-shot, so từng câu (McNemar chính xác).

| Mô hình | Tập | Sửa đúng | Sửa hỏng | Tăng EX (điểm) | p |
|---|---|---:|---:|---:|---:|
| Qwen2.5-Coder | ViSpider dev | 33 | 13 | +1,93 | 0,005 |
| Qwen2.5-Coder | ViSpider test | 69 | 9 | +2,79 | < 0,001 |
| Qwen2.5-Coder | ViBIRD dev | 66 | 5 | +3,98 | < 0,001 |
| Gemma 4 | ViSpider dev | 40 | 23 | +1,64 | 0,043 |
| Gemma 4 | ViSpider test | 68 | 11 | +2,65 | < 0,001 |
| Gemma 4 | ViBIRD dev | 83 | 3 | +5,22 | < 0,001 |

"Sửa đúng" là câu zero-shot sai nhưng phản hồi thực thi đúng; "sửa hỏng" là ngược lại.

<!-- Nguồn: outputs/final/report.json mục "paired" (what = "feedback vs zero_shot", lang = vi). -->

Phản hồi thực thi tăng EX có ý nghĩa thống kê ở cả 6 tổ hợp mô hình × tập, với 1,1–1,3 lần gọi mô hình mỗi câu (chi phí ở mục 4.6.5).

Mức tăng lớn nhất ở ViBIRD dev: +4,0 điểm với Qwen2.5-Coder, +5,2 điểm với Gemma 4. Trên tập này, số câu sửa hỏng rất ít (5 và 3), nên gần như toàn bộ phần sửa được là phần tăng thật.

Trên ViSpider, số câu sửa hỏng nhiều hơn, nhất là ở dev (13 và 23 câu). Mục 4.6.1 cho thấy phần lớn các câu này là câu có SQL chuẩn lọc theo giá trị lưu ở dạng khác. Ở những câu đó, phản hồi đưa mô hình tới giá trị thật trong database, nên câu trả lời có dữ liệu, trong khi SQL chuẩn trả về rỗng.

**Tỉ lệ câu SQL chạy được.** Phản hồi thực thi nâng tỉ lệ câu SQL nộp vào chạy được lên 98,6–100% ở mọi tổ hợp (Bảng 4.18), tăng nhiều nhất ở Qwen2.5-Coder trên ViBIRD dev (88,8% lên 98,6%). Tuy vậy, chạy được không có nghĩa là đúng. Mức tăng EX (+4,0 điểm) nhỏ hơn nhiều so với mức tăng tỉ lệ chạy được (+9,8 điểm), vì nhiều câu sau khi sửa vẫn trả lời sai câu hỏi. Phân tích lỗi ở mục 4.6.3.

**Bảng 4.18.** Tỉ lệ câu SQL nộp vào chạy được (%).

| Mô hình | Phương pháp | ViSpider dev | ViSpider test | ViBIRD dev |
|---|---|---:|---:|---:|
| Qwen2.5-Coder | Zero-shot | 96,23 | 97,07 | 88,79 |
| | + Phản hồi thực thi | 99,61 | 99,81 | 98,57 |
| Gemma 4 | Zero-shot | 98,74 | 98,79 | 93,48 |
| | + Phản hồi thực thi | 99,81 | 100,00 | 99,15 |

<!-- Nguồn: outputs/final/report.json mục "main", trường executable. -->

**So với kết quả trên tập `tune`.** Mức tăng trên các tập báo cáo cùng chiều với mức tăng trên `tune` (mục 4.4.4), nhưng độ lớn khác nhau:

| | ViSpider `tune` | ViSpider dev / test | ViBIRD `tune` | ViBIRD dev |
|---|---:|---:|---:|---:|
| Qwen2.5-Coder | +5,0 | +1,9 / +2,8 | +3,8 | +4,0 |
| Gemma 4 | +2,0 | +1,6 / +2,7 | +3,8 | +5,2 |

- **Trên ViBIRD**, mức tăng giữ nguyên hoặc lớn hơn.
- **Trên ViSpider**, mức tăng của Qwen2.5-Coder nhỏ hơn rõ so với `tune`. Một phần nguyên nhân là `tune` đã được loại các câu có SQL chuẩn lỗi, còn dev/test thì không. Bỏ các câu đó ra (chỉ để phân tích), mức tăng của Qwen2.5-Coder trên ViSpider dev là +3,1 điểm thay vì +1,9 (mục 4.6.1). Phần chênh lệch còn lại có thể do cấu hình được chọn trên `tune` hơi khớp với chính tập đó, điều khó tránh khi `tune` chỉ có khoảng 500 câu.

**Hai mô hình.** Trên `tune`, Qwen2.5-Coder hơn Gemma 4 trên ViBIRD (mục 4.3). Trên các tập báo cáo thì ngược lại: Gemma 4 hơn Qwen2.5-Coder ở cả ba tập, với cả hai phương pháp (Bảng 4.19).

**Bảng 4.19.** Gemma 4 so với Qwen2.5-Coder, so từng câu (McNemar chính xác).

| Tập | Phương pháp | Chỉ Gemma 4 đúng | Chỉ Qwen2.5-Coder đúng | Chênh lệch EX (điểm) | p |
|---|---|---:|---:|---:|---:|
| ViSpider dev | Zero-shot | 96 | 73 | +2,22 | 0,090 |
| ViSpider dev | + Phản hồi | 87 | 67 | +1,93 | 0,126 |
| ViSpider test | Zero-shot | 215 | 113 | +4,75 | < 0,001 |
| ViSpider test | + Phản hồi | 191 | 92 | +4,61 | < 0,001 |
| ViBIRD dev | Zero-shot | 213 | 155 | +3,78 | 0,003 |
| ViBIRD dev | + Phản hồi | 210 | 133 | +5,02 | < 0,001 |

<!-- Nguồn: outputs/final/report.json mục "paired" (what = "qwen2.5-coder-7b vs gemma-4-e4b", lang = vi). -->

Khác biệt có ý nghĩa trên ViSpider test và ViBIRD dev, chưa có ý nghĩa trên ViSpider dev. Như vậy, thứ hạng chọn trên `tune` không giữ nguyên khi sang tập báo cáo. Có hai nguyên nhân có thể:

- `tune` nhỏ: ViBIRD `tune` chỉ có 7 database;
- `tune` lấy từ train, nơi tỉ lệ cách dịch câu hỏi khác dev/test (mục 4.1.2).

Kết quả này cho thấy việc chạy cả hai mô hình là cần thiết. Nếu chỉ dùng mô hình chính chọn trên `tune`, báo cáo sẽ bỏ qua mô hình tốt hơn trên dev/test. Mặt khác, kết luận về phương pháp không phụ thuộc vào việc chọn mô hình nào: phản hồi thực thi có lợi ở cả hai.

Thứ hạng hai mô hình trên dev/test không được dùng để chọn lại mô hình hay chỉnh phương pháp, vì như vậy là dùng tập báo cáo để ra quyết định. Các thí nghiệm tiếp theo (đối chứng, fine-tune) giữ cả hai mô hình.

### 4.5.2. So với các phương pháp đối chứng

**Thang thông tin.** Các đối chứng ở mục 3.5.1 được chạy một lần trên các tập báo cáo, trong cùng phiên máy với phần chạy trên `tune` (mục 4.4.5). Code ở commit `b56536f`. L0 và L4 lấy từ các lần chạy ở mục 4.5.1.

**Bảng 4.20a.** Thang thông tin trên các tập báo cáo: EX (%), câu hỏi tiếng Việt. Trong ngoặc: số câu chỉ nấc đó đúng / chỉ zero-shot đúng; * là p < 0,05 (McNemar so với L0).

| Mô hình | Tập | L0 zero-shot | L1 tự xem lại mọi câu | L2 tự xem lại câu thất bại | L3 tín hiệu sai | L4 phản hồi đầy đủ |
|---|---|---|---|---|---|---|
| Qwen2.5-Coder | ViSpider dev | 70,60 | 70,60 (14/14) | 71,28 (9/2) | 70,41 (3/5) | **72,53** (33/13)* |
| | ViSpider test | 72,05 | 72,52 (30/20) | 72,52 (14/4)* | 72,71 (25/11)* | **74,85** (69/9)* |
| | ViBIRD dev | 47,59 | 46,61 (23/38) | 48,50 (18/4)* | 49,15 (29/5)* | **51,56** (66/5)* |
| Gemma 4 | ViSpider dev | 72,82 | 74,66 (34/15)* | 74,18 (15/1)* | **74,76** (24/4)* | 74,47 (40/23)* |
| | ViSpider test | 76,80 | 78,06 (51/24)* | 77,88 (24/1)* | 77,97 (30/5)* | **79,46** (68/11)* |
| | ViBIRD dev | 51,37 | 53,46 (57/25)* | 53,26 (33/4)* | 54,63 (52/2)* | **56,58** (83/3)* |
| Lần gọi / câu | | 1,00 | 2,12–2,28 | 1,09–1,29 | 1,11–1,30 | 1,10–1,30 |

**Bảng 4.20b.** L4 so với từng đối chứng, so từng câu: số câu chỉ L4 đúng / chỉ đối chứng đúng, và p (McNemar chính xác).

| Mô hình | Tập | L4 so với L1 | L4 so với L2 | L4 so với L3 |
|---|---|---|---|---|
| Qwen2.5-Coder | ViSpider dev | 44 / 24, p = 0,021 | 32 / 19, p = 0,092 | 36 / 14, p = 0,003 |
| | ViSpider test | 80 / 30, p < 0,001 | 62 / 12, p < 0,001 | 55 / 9, p < 0,001 |
| | ViBIRD dev | 90 / 14, p < 0,001 | 58 / 11, p < 0,001 | 48 / 11, p < 0,001 |
| Gemma 4 | ViSpider dev | 43 / 45, p = 0,92 | 27 / 24, p = 0,78 | 21 / 24, p = 0,77 |
| | ViSpider test | 71 / 41, p = 0,006 | 46 / 12, p < 0,001 | 44 / 12, p < 0,001 |
| | ViBIRD dev | 87 / 39, p < 0,001 | 61 / 10, p < 0,001 | 47 / 17, p < 0,001 |

<!-- Nguồn: outputs/controls/report.json (scripts/report_controls.py), trường vs_L0 và vs_L4; thư mục outputs/{vispider-dev,vispider-test,vibird-dev}-vi/<model>/exec_feedback-{always-review-r2,empty-signal-r2}/. -->

**Phản hồi thực thi đầy đủ hơn mọi đối chứng ở 4/6 tổ hợp.** Trên ViSpider test và ViBIRD dev, với cả hai mô hình, L4 cao hơn L1, L2 và L3 với p ≤ 0,006. Trên ViSpider dev, kết quả kém rõ ràng hơn:

- Qwen2.5-Coder: L4 hơn L1 (p = 0,021) và L3 (p = 0,003), nhưng chưa hơn L2 có ý nghĩa (p = 0,092).
- Gemma 4: cả ba đối chứng ngang L4, khoảng 74,2–74,8, không có khác biệt có ý nghĩa.

ViSpider dev là tập nhỏ nhất trong ba tập, và có 31 câu mà SQL chuẩn lọc theo giá trị lưu ở dạng khác (mục 4.6.1). Ở những câu này, gợi ý giá trị của L4 đưa mô hình tới đáp án đúng theo câu hỏi nhưng bị chấm sai, còn các đối chứng không có gợi ý nên không gặp vấn đề này. Trên ViSpider dev, Gemma 4 có 23 câu bị L4 sửa hỏng, trong đó 17 câu thuộc nhóm này (Bảng 4.22).

**Tự xem lại (L1) không phải là cách thay thế ổn định.**

- Với Qwen2.5-Coder, L1 không tăng có ý nghĩa ở tập nào (nhiều nhất +0,5 điểm trên ViSpider test, p = 0,20), và trên ViBIRD dev còn giảm 1 điểm (sửa đúng 23 câu, sửa hỏng 38 câu).
- Với Gemma 4, L1 tăng 1,3–2,1 điểm, có ý nghĩa ở cả ba tập, nhưng vẫn thấp hơn L4 ở ViSpider test và ViBIRD dev.
- L1 tốn khoảng gấp đôi số lần gọi so với L4, vì mọi câu đều được xem lại.

Phân tích nhật ký của Qwen2.5-Coder cho thấy lý do. Khi tự xem lại, mô hình trả lại nguyên câu cũ ở khoảng 90% số câu. Ở 10% còn lại, mô hình đổi câu SQL nhưng số câu sửa đúng và sửa hỏng xấp xỉ nhau. Mô hình cũng không tự sửa được lỗi tên cột, vì không biết cột đó không tồn tại: trên ViSpider dev, số câu báo lỗi là 41 trước khi tự xem lại và 43 sau đó, trong khi L4 giảm từ 39 xuống 4.

**Phần tăng chia theo từng bước của thang.** Trên ViBIRD dev, tập có nhiều câu thất bại nhất:

| Bước | Ý nghĩa | Qwen2.5-Coder | Gemma 4 |
|---|---|---:|---:|
| L0 → L2 | Biết câu nào cần xem lại | +0,9 | +1,9 |
| L2 → L3 | Được báo là câu có vấn đề | +0,7 | +1,4 |
| L3 → L4 | Được biết vấn đề cụ thể: lỗi, gợi ý giá trị, gợi ý schema | **+2,4** | **+2,0** |
| L0 → L4 | Tổng | +4,0 | +5,2 |

Cả ba bước đều đóng góp. Bước cuối, phần nội dung của phản hồi và cũng là phần đóng góp riêng của phương pháp, lớn nhất ở Qwen2.5-Coder và ngang hai bước còn lại ở Gemma 4. Hai bước đầu cho thấy riêng việc dùng kết quả thực thi để chọn câu cần sửa đã có giá trị. Bước cuối cho thấy giá trị đó tăng thêm khi mô hình được biết cụ thể chỗ sai. Bước cuối gộp ba thành phần: thông báo lỗi, gợi ý giá trị và gợi ý schema. Mục 4.6.1 tách riêng từng thành phần.

**Kết luận của mục này.**

- Phần lớn mức tăng của phản hồi thực thi đến từ thông tin thực thi, không phải từ việc mô hình được gọi thêm một lần.
- Phản hồi đầy đủ tốt hơn tự xem lại ở 5/6 tổ hợp (trừ Gemma 4 trên ViSpider dev), với khoảng một nửa số lần gọi mô hình.
- Phản hồi đầy đủ tốt hơn tín hiệu sai đơn thuần ở 5/6 tổ hợp (cũng trừ Gemma 4 trên ViSpider dev).

**Few-shot.** Cấu hình chọn ở mục 4.4.6 (ngẫu nhiên, 3 ví dụ) được chạy một lần trên các tập báo cáo, một mình (FS) và làm lần sinh đầu của phản hồi thực thi (FS + phản hồi). Code ở commit `bc3eb4c`. Zero-shot và phản hồi thực thi lấy từ các lần chạy ở mục 4.5.1.

**Bảng 4.20c.** Few-shot trên các tập báo cáo: EX (%), câu hỏi tiếng Việt.

| Mô hình | Tập | Zero-shot | Few-shot | Phản hồi thực thi | Few-shot + phản hồi |
|---|---|---|---|---|---|
| Qwen2.5-Coder | ViSpider dev | 70,60 | 71,57 | 72,53 | **73,21** |
| | ViSpider test | 72,05 | 72,24 | 74,85 | **75,64** |
| | ViBIRD dev | 47,59 | 44,78 | **51,56** | 50,72 |
| Gemma 4 | ViSpider dev | 72,82 | 73,50 | **74,47** | **74,47** |
| | ViSpider test | 76,80 | 76,76 | **79,46** | 79,41 |
| | ViBIRD dev | 51,37 | 48,57 | **56,58** | 55,80 |
| Lần gọi / câu | | 1,00 | 1,00 | 1,10–1,30 | 1,10–1,34 |

**Bảng 4.20d.** So từng câu: số câu chỉ vế đầu đúng / chỉ vế sau đúng, và p (McNemar chính xác).

| Mô hình | Tập | Few-shot so với zero-shot | Phản hồi so với few-shot | Few-shot + phản hồi so với phản hồi |
|---|---|---|---|---|
| Qwen2.5-Coder | ViSpider dev | 51 / 41, p = 0,35 | 64 / 54, p = 0,41 | 48 / 41, p = 0,53 |
| | ViSpider test | 86 / 82, p = 0,82 | 135 / 79, p < 0,001 | 86 / 69, p = 0,20 |
| | ViBIRD dev | 89 / 132, **p = 0,005** | 172 / 68, p < 0,001 | 89 / 102, p = 0,39 |
| Gemma 4 | ViSpider dev | 46 / 39, p = 0,52 | 63 / 53, p = 0,40 | 37 / 37, p = 1 |
| | ViSpider test | 76 / 77, p = 1 | 120 / 62, p < 0,001 | 64 / 65, p = 1 |
| | ViBIRD dev | 88 / 131, **p = 0,004** | 194 / 71, p < 0,001 | 91 / 103, p = 0,43 |

<!-- Nguồn: outputs/fewshot/report.json, trường "final" (scripts/report_fewshot.py); thư mục outputs/{vispider-dev,vispider-test,vibird-dev}-vi/<model>/{few_shot-random-k3,exec_feedback-empty-hints-schema-rows0-r2-fs-random-k3}/; docs/few-shot.md. -->

**Few-shot một mình không giúp, và có hại trên ViBIRD.** Trên ViSpider, few-shot ngang zero-shot (chênh lệch −0,04 đến +1,0 điểm, không có ý nghĩa). Trên ViBIRD dev, few-shot kém zero-shot 2,8 điểm ở cả hai mô hình, có ý nghĩa thống kê (p ≤ 0,005).

Phần kém trên ViBIRD đi kèm với nhiều câu báo lỗi hơn: số câu báo lỗi tăng từ 172 lên 246 (Qwen2.5-Coder) và từ 100 lên 129 (Gemma 4), chủ yếu là lỗi "không có cột" và "không có bảng". Có thể nghĩ mô hình chép tên cột từ ví dụ sang, nhưng nhật ký cho thấy điều đó hiếm khi xảy ra. Trong các câu few-shot báo lỗi tên mà zero-shot chạy được, tên sai xuất hiện trong SQL của ví dụ ở 12/119 câu (Qwen2.5-Coder) và 1/57 câu (Gemma 4). Phần lớn tên sai do mô hình tự đặt ra. Ví dụ: viết `NSLP_Provision_Status` thay cho cột có khoảng trắng `` `NSLP Provision Status` ``, hoặc nối tới một bảng `staff` không có trong database. Có vẻ các ví dụ từ database khác làm mô hình bám schema đang hỏi kém đi. Đây là giải thích từ quan sát, chưa được kiểm chứng bằng thí nghiệm riêng.

**Phản hồi thực thi hơn few-shot** có ý nghĩa ở 4/6 tổ hợp (ViSpider test và ViBIRD dev, p < 0,001). Trên ViSpider dev, phản hồi cao hơn khoảng 1 điểm nhưng chưa có ý nghĩa (p ≥ 0,40). Phản hồi chỉ tốn thêm 0,1–0,3 lần gọi mô hình mỗi câu, còn few-shot làm prompt dài thêm 35–46% ở mọi câu (mục 4.6.5).

**Ghép few-shot với phản hồi không cộng dồn.** Few-shot + phản hồi không khác phản hồi một mình có ý nghĩa ở tổ hợp nào (p ≥ 0,20; chênh lệch −0,8 đến +0,8 điểm). Phản hồi kéo few-shot lên gần mức của phản hồi một mình: trên ViBIRD dev, few-shot + phản hồi hơn few-shot 93 câu và chỉ kém 2 câu (Qwen2.5-Coder; Gemma 4: 118 / 7). Trong 93 câu sửa được của Qwen2.5-Coder, 66 câu là câu few-shot báo lỗi, đúng loại câu mà phản hồi chỉ có lợi (mục 4.6.1); ở Gemma 4 tỉ lệ này là 47/118. Ngược lại, trong các câu chỉ phản hồi một mình làm đúng, 62–83% (tùy mô hình và tập) là câu mà few-shot + phản hồi không gọi lại mô hình lần nào: lần sinh đầu bằng prompt few-shot chạy ra kết quả trông bình thường nhưng sai, nên phản hồi không được kích hoạt.

**Kết luận của phần few-shot.**

- Với hai mô hình nhỏ và cách đưa ví dụ không kèm schema, few-shot không phải baseline mạnh: không hơn zero-shot, và kém zero-shot trên ViBIRD.
- Phản hồi thực thi hơn few-shot ở các tập lớn, với chi phí thấp hơn về token vào.
- Cấu hình cuối cùng vẫn là phản hồi thực thi với prompt zero-shot; thêm ví dụ không đem lại gì.

Kết luận này chỉ áp dụng cho cách làm few-shot ở đây. Ví dụ kèm schema, hoặc chọn ví dụ theo cấu trúc SQL thay vì theo câu hỏi, có thể cho kết quả khác; đây là việc chưa làm.

### 4.5.3. Fine-tune và kết hợp với phản hồi thực thi

<!-- CẦN CHẠY: bảng 2×2 cho mỗi mô hình. -->

## 4.6. Phân tích

Mọi phân tích trong mục này dùng câu hỏi tiếng Việt, trừ mục 4.6.4. Các phân tích về vòng sửa dùng nhật ký từng lần thử của lần chạy phản hồi thực thi. Lần thử đầu trong nhật ký đó chính là một câu trả lời zero-shot, nhưng có thể lệch tối đa 0,3 điểm so với lần chạy zero-shot riêng ở Bảng 4.16 (mục 4.2.5). Vì vậy, số câu sửa đúng / sửa hỏng ở đây có thể khác Bảng 4.17 vài câu.

### 4.6.1. Phản hồi thực thi giúp ở đâu

**Theo trạng thái của lần thử đầu.** Bảng 4.20 chia các câu theo kết quả chạy câu SQL zero-shot (mục 3.4.1):

- **lỗi:** SQL báo lỗi hoặc quá thời gian;
- **rỗng:** chạy được nhưng không có dòng nào, hoặc mọi ô đều NULL;
- **có dữ liệu:** chạy được và có dữ liệu.

Phản hồi thực thi chỉ can thiệp vào hai nhóm đầu.

**Bảng 4.20.** Số câu sửa đúng / sửa hỏng / tổng số câu, theo trạng thái lần thử đầu.

| Mô hình | Tập | Lỗi | Rỗng | Có dữ liệu (không phản hồi) |
|---|---|---|---|---:|
| Qwen2.5-Coder | ViSpider dev | 12 / 0 / 37 | 18 / 13 / 75 | 922 |
| Qwen2.5-Coder | ViSpider test | 36 / 0 / 64 | 34 / 7 / 139 | 1.944 |
| Qwen2.5-Coder | ViBIRD dev | 36 / 0 / 172 | 23 / 0 / 181 | 1.181 |
| Gemma 4 | ViSpider dev | 7 / 0 / 14 | 26 / 18 / 85 | 935 |
| Gemma 4 | ViSpider test | 16 / 0 / 26 | 50 / 7 / 130 | 1.991 |
| Gemma 4 | ViBIRD dev | 33 / 0 / 98 | 51 / 0 / 174 | 1.262 |

<!-- Nguồn: outputs/final/report.json mục "feedback", trường transitions (gộp error + timeout thành "lỗi", empty + null thành "rỗng"). -->

- **Câu báo lỗi: chỉ có lợi.** Sửa được 21–62% số câu, tùy mô hình và tập, và không làm hỏng câu nào ở cả 6 tổ hợp. Câu lỗi thì chắc chắn sai, nên mọi lần sửa đều chỉ có thể làm tốt hơn.
- **Câu rỗng: có thể sửa hỏng.** Sửa được 13–38% số câu. Đây là nhóm duy nhất có câu sửa hỏng, vì kết quả rỗng đôi khi chính là đáp án đúng. Trên ViBIRD dev, không câu nào bị sửa hỏng. Trên ViSpider, phần lớn các câu sửa hỏng do SQL chuẩn có lỗi (xem phần dưới).
- **Câu có dữ liệu chiếm 77–93% mỗi tập và không bao giờ được phản hồi.** Đây là giới hạn chính của cấu hình đã chọn (mục 4.6.3).

**Đóng góp của từng mức kích hoạt và từng vòng.** Như ở mục 4.4, các cấu hình yếu hơn được suy ra từ cùng lần chạy.

**Bảng 4.21.** EX khi dừng ở từng mức (suy ra từ lần chạy phản hồi thực thi). Trong ngoặc: sửa đúng / sửa hỏng so với lần thử đầu.

| Mô hình | Tập | Lần thử đầu | Chỉ khi lỗi, 2 vòng | Lỗi + rỗng, 1 vòng | Lỗi + rỗng, 2 vòng | Trần (oracle) |
|---|---|---:|---|---:|---|---:|
| Qwen2.5-Coder | ViSpider dev | 70,89 | 72,05 (12/0) | 72,53 | 72,53 (30/13) | 73,79 |
| | ViSpider test | 71,91 | 73,54 (35/0) | 74,52 | 74,85 (70/7) | 75,17 |
| | ViBIRD dev | 47,72 | 50,07 (36/0) | 51,30 | 51,56 (59/0) | 51,56 |
| Gemma 4 | ViSpider dev | 73,02 | 73,79 (8/0) | 74,56 | 74,47 (33/18) | 76,31 |
| | ViSpider test | 76,71 | 77,46 (16/0) | 79,13 | 79,46 (66/7) | 79,79 |
| | ViBIRD dev | 51,11 | 53,19 (32/0) | 56,06 | 56,58 (84/0) | 56,58 |

"Trần" là tỉ lệ câu có ít nhất một lần thử đúng: EX đạt được nếu luôn chọn đúng lần thử tốt nhất.

<!-- Nguồn: outputs/final/report.json mục "feedback", trường grid và oracle_ex; docs/ket-qua-dev-test.md mục 3. -->

- **Riêng phản hồi khi lỗi đã cho 27–71% tổng mức tăng**, không làm hỏng câu nào.
- **Phản hồi khi rỗng, kèm gợi ý giá trị, cho phần còn lại.** Phần này lớn nhất ở Gemma 4 trên ViBIRD dev: thêm 3,4 điểm so với chỉ phản hồi khi lỗi.
- **Vòng thứ hai thêm 0–0,5 điểm**, giống kết quả trên `tune` (mục 4.4.2).
- **Khoảng cách tới trần nhỏ.** Trên ViBIRD dev, EX bằng đúng trần. Trên ViSpider, khoảng cách là 0,3–1,8 điểm. Như vậy, quy tắc chọn câu nộp (mục 3.4.3) gần như không bỏ lỡ lần thử đúng nào. Muốn tăng thêm phải tạo ra lần thử đúng mới, chứ không phải chọn tốt hơn giữa các lần thử đã có.

**Ảnh hưởng của SQL chuẩn lỗi trên ViSpider.** Như mục 4.1.3, dev/test được giữ nguyên, không lọc. Chạy cùng bước kiểm tra tự động trên dev/test cho thấy ViSpider dev có 31 câu và ViSpider test có 17 câu có SQL chuẩn lọc theo một giá trị mà database lưu ở dạng khác; ViBIRD dev không có câu nào. Với các câu này, SQL chuẩn trả về rỗng. Gợi ý giá trị đưa mô hình tới giá trị thật, nên câu trả lời có dữ liệu và bị chấm sai.

**Bảng 4.22.** Số câu sửa hỏng trên ViSpider, và số câu trong đó có SQL chuẩn lỗi.

| Mô hình | Tập | Sửa hỏng | Trong đó SQL chuẩn lỗi |
|---|---|---:|---:|
| Qwen2.5-Coder | ViSpider dev | 13 | 13 |
| Qwen2.5-Coder | ViSpider test | 9 | 6 |
| Gemma 4 | ViSpider dev | 23 | 17 |
| Gemma 4 | ViSpider test | 11 | 7 |

<!-- Nguồn: docs/ket-qua-dev-test.md mục 3; outputs/gold_check/vispider_{dev,test}.jsonl; outputs/final/report.json mục "noisy_gold". Số sửa hỏng so với lần chạy zero-shot riêng (như Bảng 4.17). -->

Bỏ các câu có SQL chuẩn lỗi ra thì mức tăng trên ViSpider lớn hơn rõ (Bảng 4.23). Bảng này chỉ để phân tích; kết quả chính thức vẫn là Bảng 4.16, tính trên toàn bộ câu.

**Bảng 4.23.** EX trên ViSpider khi bỏ các câu có SQL chuẩn lỗi.

| Mô hình | Tập | Zero-shot | + Phản hồi thực thi | Tăng (điểm) | Tăng trên toàn bộ tập (Bảng 4.17) |
|---|---|---:|---:|---:|---:|
| Qwen2.5-Coder | ViSpider dev (1.003 câu) | 70,99 | 74,08 | +3,09 | +1,93 |
| Gemma 4 | ViSpider dev (1.003 câu) | 72,68 | 76,07 | +3,39 | +1,64 |
| Qwen2.5-Coder | ViSpider test (2.130 câu) | 72,25 | 75,35 | +3,10 | +2,79 |
| Gemma 4 | ViSpider test (2.130 câu) | 77,04 | 80,05 | +3,01 | +2,65 |

<!-- Nguồn: outputs/final/report.json mục "noisy_gold" (ex_without_unscorable). -->

Sau khi bỏ các câu này, mức tăng trên ViSpider (+3,0 đến +3,4 điểm) gần với ViBIRD dev (+4,0 và +5,2). Một phần đáng kể khoảng cách giữa hai bộ dữ liệu ở Bảng 4.17 do lỗi gán nhãn, không phải do phương pháp kém hiệu quả trên ViSpider.

**Đóng góp của từng phần thông điệp.** Thông điệp phản hồi có ba thành phần: thông báo kết quả (lỗi của SQLite, hoặc "trả về 0 dòng"), gợi ý giá trị và gợi ý schema. Để tách đóng góp của từng phần, bốn biến thể của phương pháp được chạy trên các tập báo cáo. Bốn biến thể giống hệt nhau ở điều kiện kích hoạt, số vòng và quy tắc chọn câu nộp, chỉ khác ở thông điệp:

- **không gợi ý:** chỉ có thông báo kết quả;
- **+ giá trị:** thêm gợi ý giá trị;
- **+ schema:** thêm gợi ý schema;
- **cả hai:** phương pháp chính.

Để loại ảnh hưởng của việc vLLM không tất định giữa các phiên (mục 4.2.5), bốn biến thể của mỗi mô hình chạy trong cùng một phiên máy, và phương pháp chính cũng được chạy lại trong phiên đó. Cấu hình chính đã chốt từ trước (mục 4.4), nên các lần chạy này chỉ để phân tích, không dùng để chọn gì trên dev/test. Code ở commit `cdca6d8`.

**Bảng 4.23a.** EX (%) theo nội dung thông điệp phản hồi.

| Mô hình | Tập | Zero-shot | Không gợi ý | + giá trị | + schema | Cả hai |
|---|---|---:|---:|---:|---:|---:|
| Qwen2.5-Coder | ViSpider dev | 70,60 | 72,24 | **72,63** | 71,86 | 72,44 |
| | ViSpider test | 72,05 | 73,31 | 74,62 | 73,50 | **74,90** |
| | ViBIRD dev | 47,59 | 50,33 | 51,37 | 50,78 | **51,89** |
| Gemma 4 | ViSpider dev | 72,82 | 74,66 | 74,66 | **74,85** | 74,66 |
| | ViSpider test | 76,80 | 78,57 | **79,51** | 78,67 | 79,41 |
| | ViBIRD dev | 51,37 | 55,22 | 56,39 | 55,67 | **56,91** |

**Bảng 4.23b.** So từng câu: số câu chỉ biến thể sau đúng / chỉ biến thể trước đúng, và p (McNemar chính xác). Tác dụng của mỗi loại gợi ý được đo hai lần: thêm vào bản không gợi ý, và thêm vào bản đã có loại gợi ý kia.

| Mô hình | Tập | Không gợi ý so với zero-shot | + giá trị so với không gợi ý | Cả hai so với + schema | + schema so với không gợi ý | Cả hai so với + giá trị |
|---|---|---|---|---|---|---|
| Qwen2.5-Coder | ViSpider dev | 20 / 3, p = 0,001 | 19 / 15, p = 0,61 | 20 / 14, p = 0,39 | 3 / 7, p = 0,34 | 4 / 6, p = 0,75 |
| | ViSpider test | 31 / 4, p < 0,001 | 36 / 8, p < 0,001 | 37 / 7, p < 0,001 | 8 / 4, p = 0,39 | 10 / 4, p = 0,18 |
| | ViBIRD dev | 47 / 5, p < 0,001 | 20 / 4, p = 0,002 | 20 / 3, p = 0,001 | 13 / 6, p = 0,17 | 12 / 4, p = 0,077 |
| Gemma 4 | ViSpider dev | 24 / 5, p = 0,001 | 21 / 21, p = 1 | 18 / 20, p = 0,87 | 6 / 4, p = 0,75 | 2 / 2, p = 1 |
| | ViSpider test | 44 / 6, p < 0,001 | 33 / 13, p = 0,004 | 31 / 15, p = 0,026 | 4 / 2, p = 0,69 | 1 / 3, p = 0,63 |
| | ViBIRD dev | 62 / 3, p < 0,001 | 26 / 8, p = 0,003 | 25 / 6, p = 0,001 | 10 / 3, p = 0,092 | 11 / 3, p = 0,057 |

<!-- Nguồn: outputs/hint_ablation/report.json (scripts/report_hint_ablation.py); thư mục outputs/{vispider-dev,vispider-test,vibird-dev}-vi/<model>/exec_feedback-empty-{nohints,hints,nohints-schema}-rows0-r2/ và exec_feedback-empty-hints-schema-rows0-r2-rerun/; docs/phan-hoi-thuc-thi.md mục "Ablation nội dung phản hồi". -->

- **Thông báo kết quả, dù không kèm gợi ý, đã cho phần lớn mức tăng.** Bản không gợi ý hơn zero-shot có ý nghĩa ở cả 6 tổ hợp (p ≤ 0,001), và chiếm 44–100% mức tăng của phương pháp chính. Với câu báo lỗi, mô hình đọc được thông báo của SQLite. Với câu rỗng, mô hình chỉ biết câu SQL trả về 0 dòng.
- **Gợi ý giá trị là thành phần thêm vào có ích nhất.** Nó thêm khoảng 1 điểm (0,9–1,4), có ý nghĩa trên ViSpider test và ViBIRD dev ở cả hai mô hình, dù thêm vào bản không gợi ý hay bản đã có gợi ý schema. Trên ViSpider dev, số câu nó sửa đúng xấp xỉ số câu nó làm hỏng (19 / 15 và 21 / 21). Đây là ảnh hưởng của các câu có SQL chuẩn lọc theo giá trị lưu ở dạng khác (Bảng 4.22).
- **Gợi ý schema đóng góp nhỏ và chưa có ý nghĩa thống kê.** Dùng một mình, nó không có ý nghĩa ở tổ hợp nào. Thêm vào sau gợi ý giá trị, nó cho khoảng +0,5 điểm trên ViBIRD dev ở cả hai mô hình, luôn theo chiều có lợi (12 / 4 và 11 / 3), với p = 0,06–0,08. Điều này khớp với kết quả trên `tune` (mục 4.4.3): lợi ích tập trung ở câu lỗi tên cột, vốn chỉ chiếm một phần nhỏ các tập báo cáo.
- **Độ lệch giữa các phiên.** Phương pháp chính chạy lại lệch tối đa 0,4 điểm so với lần chạy ở mục 4.5.1 (ví dụ Qwen2.5-Coder trên ViBIRD dev: 51,89 so với 51,56). Các so sánh trong Bảng 4.23b đều nằm trong cùng một phiên.

Ghép với thang thông tin ở mục 4.5.2, phần tăng trên ViBIRD dev chia được như sau (Qwen2.5-Coder / Gemma 4):

| Bước | Qwen2.5-Coder | Gemma 4 |
|---|---:|---:|
| Biết câu nào cần sửa và được báo là có vấn đề (L0 → L3) | +1,6 | +3,3 |
| Thông báo lỗi cụ thể (L3 → không gợi ý) | +1,2 | +0,6 |
| Gợi ý giá trị (không gợi ý → + giá trị) | +1,0 | +1,2 |
| Gợi ý schema (+ giá trị → cả hai) | +0,5 | +0,5 |

Bước thứ hai so sánh hai lần chạy ở hai phiên máy khác nhau, nên có thể lệch vài phần mười điểm. Tổng của bảng là mức tăng của lần chạy lại, không phải của Bảng 4.16.

**Loại gợi ý mà các câu sửa được đã nhận.** Bảng 4.23c đếm, trong lần chạy phương pháp chính, những câu được phản hồi theo trạng thái lần thử đầu và loại gợi ý có trong thông điệp. Bảng này chỉ cho thấy tương quan, vì các nhóm khác nhau về độ khó. Ví dụ, gợi ý giá trị chỉ xuất hiện khi câu SQL có chuỗi để dò.

**Bảng 4.23c.** Câu được phản hồi, gộp 6 tổ hợp mô hình × tập.

| Lần thử đầu | Thông điệp có | Số câu | Sửa đúng | Sửa hỏng |
|---|---|---:|---:|---:|
| lỗi | gợi ý schema | 345 | 111 (32%) | 0 |
| lỗi | chỉ thông báo lỗi | 49 | 26 (53%) | 0 |
| lỗi | cả hai loại gợi ý | 17 | 3 (18%) | 0 |
| rỗng | gợi ý giá trị | 459 | 173 (38%) | 44 |
| rỗng | không có gợi ý | 317 | 29 (9%) | 1 |
| rỗng | gợi ý schema | 8 | 0 | 0 |

<!-- Nguồn: outputs/hint_attribution/report.json (scripts/report_hint_attribution.py), đọc trường trace của predictions.jsonl. -->

Với câu rỗng, mô hình gần như không tự sửa được nếu không có gợi ý (9%), nhưng sửa được 38% khi được cho các giá trị thật trong database. Kết quả này khớp với Bảng 4.23b. Gần như mọi câu sửa hỏng (44/45) cũng nằm ở nhóm có gợi ý giá trị, và tập trung ở ViSpider, nơi có SQL chuẩn lỗi.

### 4.6.2. Theo độ khó

ViBIRD dev có nhãn độ khó chính thức của BIRD. ViSpider không có sẵn nhãn độ khó, nên độ khó được tính xấp xỉ từ SQL chuẩn theo các quy tắc của Spider: đếm số thành phần như JOIN, GROUP BY, câu lồng, phép toán tập hợp. Cách tính dùng biểu thức chính quy thay cho bộ phân tích SQL chính thức của Spider, nên số câu mỗi nhóm có thể lệch so với nhãn gốc.

**Bảng 4.24.** EX theo độ khó trên ViBIRD dev.

| Mô hình | Phương pháp | Dễ (925) | Trung bình (464) | Khó (145) |
|---|---|---:|---:|---:|
| Qwen2.5-Coder | Zero-shot | 55,14 | 37,28 | 32,41 |
| | + Phản hồi | 59,03 | 40,52 | 39,31 |
| | Tăng | +3,89 | +3,24 | **+6,90** |
| Gemma 4 | Zero-shot | 57,30 | 44,61 | 35,17 |
| | + Phản hồi | 62,05 | 49,78 | 43,45 |
| | Tăng | +4,75 | +5,17 | **+8,28** |

**Bảng 4.25.** EX theo độ khó (xấp xỉ) trên ViSpider.

| Tập | Mô hình | Phương pháp | Dễ | Trung bình | Khó | Rất khó |
|---|---|---|---:|---:|---:|---:|
| dev (244 / 477 / 109 / 204 câu) | Qwen2.5-Coder | Zero-shot | 86,07 | 72,54 | 70,64 | 47,55 |
| | | + Phản hồi | 85,25 | 74,21 | 77,06 | 50,98 |
| | Gemma 4 | Zero-shot | 86,48 | 73,38 | 76,15 | 53,43 |
| | | + Phản hồi | 86,89 | 74,42 | 81,65 | 55,88 |
| test (461 / 988 / 297 / 401 câu) | Qwen2.5-Coder | Zero-shot | 88,72 | 71,96 | 64,65 | 58,60 |
| | | + Phản hồi | 89,37 | 75,10 | 68,35 | 62,34 |
| | Gemma 4 | Zero-shot | 88,29 | 76,52 | 73,06 | 67,08 |
| | | + Phản hồi | 89,80 | 79,05 | 77,10 | 70,32 |

<!-- Nguồn: outputs/final/report.json mục "breakdowns" (difficulty cho ViBIRD, hardness_approx cho ViSpider); docs/ket-qua-dev-test.md mục 5. Quy tắc xấp xỉ: scripts/report_final.py, hàm hardness. -->

Phản hồi thực thi giúp nhiều nhất ở các câu khó:

- **ViBIRD dev:** nhóm khó tăng 6,9 và 8,3 điểm, gần gấp đôi nhóm dễ (3,9 và 4,8 điểm).
- **ViSpider:** nhóm khó và rất khó tăng 2,4–6,4 điểm. Nhóm dễ gần như không đổi (−0,8 đến +1,5 điểm), vì mô hình đã đúng khoảng 86–90%, và câu dễ hiếm khi báo lỗi hay trả về rỗng.

Câu khó có câu SQL dài, nhiều bảng, nhiều điều kiện, nên dễ viết sai tên cột hoặc sai giá trị lọc. Đây đúng là những lỗi mà gợi ý schema và gợi ý giá trị nhắm tới.

### 4.6.3. Loại lỗi

**Lỗi khiến câu SQL không chạy được.** Bảng 4.26 đếm các câu SQL nộp vào không chạy được, theo loại lỗi SQLite.

**Bảng 4.26.** Số câu SQL nộp vào không chạy được.

| Mô hình | Tập | Zero-shot | + Phản hồi thực thi |
|---|---|---|---|
| Qwen2.5-Coder | ViSpider dev | 39 (33 `no such column`) | 4 |
| Qwen2.5-Coder | ViSpider test | 63 (46 `no such column`, 13 lỗi cú pháp) | 4 |
| Qwen2.5-Coder | ViBIRD dev | 172 (146 `no such column`) | 22 (18 `no such column`) |
| Gemma 4 | ViSpider dev | 13 (9 `no such column`) | 2 |
| Gemma 4 | ViSpider test | 26 (17 `no such column`) | 0 |
| Gemma 4 | ViBIRD dev | 100 (78 `no such column`) | 13 (9 `no such column`) |

<!-- Nguồn: outputs/final/report.json mục "errors" (trường submitted); docs/ket-qua-dev-test.md mục 4. -->

Lỗi tên cột (`no such column`) chiếm 65–85% số câu không chạy được ở zero-shot. Đó là lý do có gợi ý schema (mục 4.4.3). Sau phản hồi thực thi, số câu không chạy được giảm 85–100%. Qwen2.5-Coder viết SQL lỗi nhiều gấp 1,7–3 lần Gemma 4, và đây là một phần lý do Gemma 4 tốt hơn trên dev/test (mục 4.5.1).

**Lỗi còn lại sau phản hồi.** Phần lớn câu còn sai sau phản hồi thực thi là câu chạy được và có dữ liệu ngay từ lần thử đầu, tức là không bao giờ được phản hồi:

| | ViSpider dev | ViSpider test | ViBIRD dev |
|---|---:|---:|---:|
| Qwen2.5-Coder | 224 / 284 (79%) | 435 / 540 (81%) | 450 / 743 (61%) |
| Gemma 4 | 222 / 264 (84%) | 382 / 441 (87%) | 479 / 666 (72%) |

(Số câu còn sai có lần thử đầu chạy ra dữ liệu / tổng số câu còn sai.)

<!-- Nguồn: outputs/final/report.json mục "feedback", transitions["ok"]["wrong>wrong"] chia cho tổng số câu sai sau phản hồi. -->

Đây là các lỗi về nghĩa: chọn sai cột, sai điều kiện, sai cách gộp nhóm, hiểu sai câu hỏi. Kết quả chạy trông bình thường nên không có tín hiệu nào từ việc thực thi. Nhóm lỗi này chiếm 61–87% số câu sai còn lại, và là giới hạn chính của phản hồi thực thi lúc suy luận. Muốn giảm nhóm này phải cải thiện chính mô hình. Đây là động lực cho phần fine-tune.

**Phân tích từng câu của nhóm còn sai.** Để biết nhóm lỗi về nghĩa gồm những gì, 100 câu thuộc nhóm này được đọc và gán nhãn từng câu.

- **Mẫu:** câu mà câu SQL nộp cuối (phản hồi thực thi) chạy ra dữ liệu nhưng bị chấm sai. Rút ngẫu nhiên 25 câu cho mỗi tổ hợp mô hình × tập, từ ViSpider test và ViBIRD dev.
- **Bỏ ViSpider dev**, vì đã biết tập này có nhiều SQL chuẩn lỗi (Bảng 4.22).
- **Người gán nhãn** đọc câu hỏi tiếng Việt và bản gốc tiếng Anh, kiến thức ngoài, SQL chuẩn, SQL dự đoán và năm dòng kết quả đầu của cả hai. Mỗi câu nhận một nhãn chính (Bảng 4.26a) và ba cờ.

**[CHỜ RÀ]** Nhãn dưới đây là nhãn lượt đầu do Claude (LLM) gán. Tác giả rà lại toàn bộ trên tab Rà nhãn của ứng dụng minh họa (chương 5), trong đó 30 câu được gán mù để đo độ đồng thuận giữa tác giả và LLM. Số liệu và độ đồng thuận sẽ được cập nhật sau khi rà xong.

**Bảng 4.26a.** Nhãn chính của 100 câu chạy ra dữ liệu nhưng bị chấm sai.

| Nhãn | Ý nghĩa | Tổng | ViSpider test | ViBIRD dev |
|---|---|---:|---:|---:|
| Cột trả về | thừa, thiếu, khác thứ tự hoặc khác định dạng | 21 | 13 | 8 |
| SQL chuẩn | SQL chuẩn sai, quá khắt khe hoặc câu hỏi mơ hồ | 19 | 11 | 8 |
| Schema | chọn sai cột hoặc bảng | 15 | 7 | 8 |
| Gộp nhóm | sai hàm gộp, thiếu `GROUP BY` hoặc `DISTINCT` | 11 | 3 | 8 |
| Cấu trúc | giao (cả A và B), phủ định, lượng từ, tự nối | 11 | 10 | 1 |
| Điều kiện lọc | thiếu, thừa, sai, hoặc giá trị khác dạng lưu | 9 | 2 | 7 |
| Kiến thức ngoài | không theo hoặc hiểu sai evidence | 5 | 0 | 5 |
| Câu hỏi | câu hỏi tiếng Việt dịch sai hoặc mất ý | 4 | 1 | 3 |
| JOIN | nối sai hoặc thiếu điều kiện nối | 3 | 2 | 1 |
| Sắp xếp | sai sắp xếp hoặc cực trị | 2 | 1 | 1 |
| *Cờ: câu trả lời chấp nhận được* | | *38* | *23* | *15* |
| *Cờ: dính tới tiếng Việt* | | *12* | *6* | *6* |
| *Cờ: `COUNT` trả về 0* | | *7* | *2* | *5* |

<!-- Nguồn: outputs/error_analysis/{sample,labels,report}.json(l) (scripts/error_sample.py, scripts/report_error_analysis.py); docs/phan-tich-loi.md. Sau khi tác giả rà: review.jsonl, chạy lại report_error_analysis.py. -->

Nhận xét:

1. **Khoảng một phần ba nhóm này không phải lỗi thật của mô hình.** 38/100 câu là câu trả lời chấp nhận được:
   - 19 câu do SQL chuẩn sai hoặc quá khắt khe, ví dụ so sánh với chuỗi `'null'` thay vì `IS NULL`, nối sai khóa, hoặc mâu thuẫn với chính kiến thức ngoài đi kèm câu hỏi;
   - 18 câu chỉ khác thứ tự cột hoặc định dạng, ví dụ phần trăm thay cho tỉ lệ, cả ngày sinh thay cho năm sinh.

   Vì EX so tập dòng và giữ thứ tự cột (mục 2.5), những câu này bị tính sai. Con số này không làm đổi kết luận về các phương pháp, vì mọi phương pháp được chấm cùng một cách.
2. **Lỗi thật hay gặp nhất là chọn sai cột/bảng, gộp nhóm và cấu trúc logic.**
   - Trên ViSpider, gần như mọi lỗi cấu trúc là câu hỏi "cả A và B" bị viết thành `IN (A, B)`, tức là "A hoặc B", thay vì phép giao.
   - Trên ViBIRD, lỗi tập trung ở gộp nhóm (thiếu `DISTINCT` khi một thực thể có nhiều dòng), điều kiện lọc và kiến thức ngoài.
3. **Có một điểm mù của điều kiện kích hoạt.** 7 câu là phép đếm trả về 0 vì giá trị viết khác dạng lưu, ví dụ `'Canada'` thay cho `'CANADA'`, hay `'Czech Republic'` thay cho `'CZE'`. Gợi ý giá trị sửa được đúng loại lỗi này, nhưng phản hồi không được kích hoạt, vì `COUNT` luôn trả về một dòng. Coi "đếm được 0" như kết quả rỗng là hướng cải tiến trực tiếp. Hướng này cần được thiết kế và đánh giá trên `tune`, không dựa vào mẫu dev/test này.
4. **12 câu có lỗi dính tới tiếng Việt**, trong đó 4 câu do bản dịch sai hẳn. Mục 4.6.4 ước lượng tỉ lệ dịch sai trên toàn bộ các tập báo cáo.

### 4.6.4. Khoảng cách tiếng Việt – tiếng Anh

Mỗi cấu hình được chạy thêm với câu hỏi và kiến thức ngoài bằng tiếng Anh gốc, cùng database và cùng SQL chuẩn (mục 4.2.4). Khác biệt giữa hai lần chạy chỉ do ngôn ngữ của câu hỏi.

**Bảng 4.27.** EX với câu hỏi tiếng Việt và tiếng Anh. Khoảng cách = tiếng Anh − tiếng Việt; p theo McNemar chính xác.

| Mô hình | Tập | Zero-shot vi | Zero-shot en | Khoảng cách (p) | Phản hồi vi | Phản hồi en | Khoảng cách (p) |
|---|---|---:|---:|---|---:|---:|---|
| Qwen2.5-Coder | ViSpider dev | 70,60 | 77,47 | 6,87 (< 0,001) | 72,53 | 79,01 | 6,48 (< 0,001) |
| | ViSpider test | 72,05 | 74,76 | 2,70 (< 0,001) | 74,85 | 78,30 | 3,45 (< 0,001) |
| | ViBIRD dev | 47,59 | 52,80 | 5,22 (< 0,001) | 51,56 | 57,30 | 5,74 (< 0,001) |
| Gemma 4 | ViSpider dev | 72,82 | 78,14 | 5,32 (< 0,001) | 74,47 | 79,11 | 4,64 (< 0,001) |
| | ViSpider test | 76,80 | 78,90 | 2,10 (0,002) | 79,46 | 82,25 | 2,79 (< 0,001) |
| | ViBIRD dev | 51,37 | 54,56 | 3,19 (0,001) | 56,58 | 59,52 | 2,93 (0,003) |

<!-- Nguồn: outputs/final/report.json mục "main" (lang = en) và "paired" (what = "en vs vi"); docs/ket-qua-dev-test.md mục 6. -->

- **Câu hỏi tiếng Việt kém tiếng Anh 2,1–6,9 điểm EX**, có ý nghĩa thống kê ở cả 12 tổ hợp (2 mô hình × 3 tập × 2 phương pháp). Khoảng cách lớn nhất ở ViSpider dev.
- **Phản hồi thực thi không làm hẹp khoảng cách một cách hệ thống.** Phương pháp tăng điểm cho cả hai ngôn ngữ ở mức tương đương:
  - tiếng Việt: +1,6 đến +5,2 điểm;
  - tiếng Anh: +1,0 đến +5,0 điểm.

  Khoảng cách hẹp lại ở 3 tổ hợp và rộng ra ở 3 tổ hợp, mỗi lần thay đổi không quá 0,8 điểm. Điều này hợp lý: phản hồi thực thi sửa lỗi tên cột và lỗi giá trị, là những lỗi xảy ra như nhau ở cả hai ngôn ngữ. Còn phần khó riêng của tiếng Việt, là hiểu câu hỏi và nối từ tiếng Việt với tên cột tiếng Anh, phần lớn nằm ở nhóm lỗi về nghĩa mà phản hồi không chạm tới (mục 4.6.3).
- **Một phần khoảng cách được bù lại.** Với phản hồi thực thi, câu hỏi tiếng Việt đạt hoặc vượt mức zero-shot của tiếng Anh ở ViSpider test (cả hai mô hình) và ViBIRD dev (Gemma 4: 56,58 so với 54,56). Ở ViSpider dev và ở Qwen2.5-Coder trên ViBIRD dev thì chưa đạt.

**Khoảng cách có phải do bản dịch?** ViSpider và ViBIRD được nhóm khác dịch từ tiếng Anh. Phân tích lỗi ở mục 4.6.3 gặp vài câu bị dịch sai, nên cần biết lỗi dịch giải thích được bao nhiêu phần khoảng cách. Một mẫu 397 câu được rút từ ba tập báo cáo và gán nhãn chất lượng bản dịch. Mẫu gồm ba nhóm:

- **ngẫu nhiên:** 100 câu mỗi tập, để ước lượng tỉ lệ dịch lỗi;
- **chỉ đúng với tiếng Anh:** tối đa 25 câu mỗi tập, gồm các câu mà cả hai mô hình làm đúng với câu tiếng Anh và sai với câu tiếng Việt (zero-shot);
- **chỉ đúng với tiếng Việt:** tối đa 10 câu mỗi tập, nhóm ngược lại, dùng làm đối chứng.

Người gán nhãn đọc câu tiếng Việt, bản gốc tiếng Anh, kiến thức ngoài hai ngôn ngữ và SQL chuẩn, theo thứ tự xáo trộn. Người gán không biết câu thuộc nhóm nào, cũng không biết mô hình làm đúng hay sai. Mỗi câu được xếp vào một trong bốn mức:

- **đúng nghĩa**;
- **sai nhẹ:** diễn đạt vụng hoặc dùng từ lỏng, nhưng SQL đúng không đổi;
- **sai nghĩa:** một ràng buộc bị mất, thêm hoặc đổi, nên SQL đúng sẽ khác;
- **hỏng:** không còn là câu hỏi dùng được.

"Nghiêm trọng" gồm sai nghĩa và hỏng. Cũng như mục 4.6.3, đây là **[CHỜ RÀ]** nhãn lượt đầu do Claude gán, chờ tác giả rà lại, có 30 câu gán mù.

**Bảng 4.27a.** Chất lượng bản dịch theo nhóm. Trong ngoặc: khoảng tin cậy Wilson 95%.

| Nhóm | Số câu | Đúng nghĩa | Sai nhẹ | Nghiêm trọng |
|---|---:|---:|---:|---|
| Ngẫu nhiên, ViSpider dev | 100 | 95 | 3 | 2 (0,6–7,0%) |
| Ngẫu nhiên, ViSpider test | 100 | 93 | 7 | 0 (0–3,7%) |
| Ngẫu nhiên, ViBIRD dev | 100 | 96 | 4 | 0 (0–3,7%) |
| **Ngẫu nhiên, cả ba tập** | 300 | 284 | 14 | **2 = 0,7% (0,2–2,4%)** |
| Chỉ đúng với tiếng Anh | 75 | 54 | 13 | **8 = 10,7% (5,5–19,7%)** |
| Chỉ đúng với tiếng Việt | 25 | 25 | 0 | 0 (0–13,3%) |

**Bảng 4.27b.** EX zero-shot (%) trên mẫu ngẫu nhiên, theo chất lượng bản dịch.

| Bản dịch | Số câu | Qwen2.5-Coder vi | Qwen2.5-Coder en | Gemma 4 vi | Gemma 4 en |
|---|---:|---:|---:|---:|---:|
| Đúng nghĩa | 284 | 65,5 | 68,0 | 70,4 | 71,8 |
| Có vấn đề | 16 | 50,0 | 81,2 | 56,2 | 75,0 |

<!-- Nguồn: outputs/translation_check/{sample,labels,report}.json(l) (scripts/translation_sample.py, scripts/report_translation.py); docs/chat-luong-ban-dich.md. -->

- **Lỗi dịch nghiêm trọng hiếm**, khoảng 0,7% số câu, cận trên 2,4%. Lỗi nhẹ khoảng 5%.
- **Lỗi dịch chỉ giải thích một phần nhỏ khoảng cách.**
  - Giả sử mọi câu dịch sai nghĩa đều khiến mô hình trả lời sai, chúng cũng chỉ chiếm khoảng 0,7 điểm, nhiều nhất 2,4 điểm, trong khoảng cách 2,1–6,9 điểm ở Bảng 4.27.
  - Trong nhóm "chỉ đúng với tiếng Anh", 72% câu được dịch đúng nghĩa.
  - Phần lớn khoảng cách vì vậy đến từ việc mô hình xử lý câu hỏi tiếng Việt kém hơn, nhất là việc nối từ tiếng Việt với tên bảng, tên cột tiếng Anh, chứ không phải từ chất lượng bộ dữ liệu.
- **Nhưng lỗi dịch có thật, và rơi đúng chỗ mô hình thua.** Câu có vấn đề về bản dịch chiếm 28% nhóm "chỉ đúng với tiếng Anh", 5% mẫu ngẫu nhiên và 0% nhóm đối chứng. Trên 16 câu có vấn đề của mẫu ngẫu nhiên, khoảng cách Việt–Anh lên tới 19–31 điểm. Con số này tính trên mẫu nhỏ nên chỉ là chỉ báo.
- **Các kiểu lỗi gặp lại nhiều lần:**
  - đảo nghĩa: "shortest life" thành "sống lâu nhất", "lowest grade" thành "độ cao nhất", "Mars" thành "Mộc Tinh";
  - mất ràng buộc: "youngest" thành "nhỏ nhất", phần "time and content" bị bỏ;
  - thuật ngữ gắn với tên cột bị dịch lệch: "detention" thành "kỷ luật", "biographical information" thành "thông tin sinh viên";
  - lẫn chữ Hán, cho thấy bộ dữ liệu được dịch bằng máy;
  - kiến thức ngoài của ViBIRD làm rơi giá trị cần lọc (`'CZE'`).

Lỗi dịch hạ EX tuyệt đối của mọi phương pháp như nhau, vì các phương pháp được so trên cùng các câu tiếng Việt. Theo quy ước của đề tài (mục 4.1), các tập báo cáo không bị lọc; tỉ lệ ở Bảng 4.27a được báo cáo như một đặc điểm của bộ dữ liệu.

### 4.6.5. Chi phí

**Bảng 4.28.** Chi phí mỗi câu hỏi.

| Mô hình | Tập | Phương pháp | Lần gọi / câu | Token vào / câu | Token ra / câu | Độ trễ / câu (giây) |
|---|---|---|---:|---:|---:|---:|
| Qwen2.5-Coder | ViSpider test | Zero-shot | 1,00 | 395 | 36 | 3,7 |
| | | + Phản hồi | 1,11 | 470 | 42 | 4,5 |
| | ViBIRD dev | Zero-shot | 1,00 | 961 | 56 | 6,6 |
| | | + Phản hồi | 1,30 | 1.319 | 79 | 9,2 |
| Gemma 4 | ViSpider test | Zero-shot | 1,00 | 457 | 53 | 3,5 |
| | | + Phản hồi | 1,10 | 534 | 62 | 4,2 |
| | ViBIRD dev | Zero-shot | 1,00 | 1.094 | 77 | 5,3 |
| | | + Phản hồi | 1,24 | 1.423 | 99 | 7,2 |

<!-- Nguồn: docs/ket-qua-dev-test.md mục 2; outputs/final/report.json mục "main" (calls_per_example, prompt_tokens_per_example, completion_tokens_per_example, llm_seconds_per_example). -->

Độ trễ mỗi câu tính cả thời gian chờ trong hàng đợi khi gửi 64 câu hỏi cùng lúc, nên cao hơn độ trễ khi chỉ hỏi một câu.

Phản hồi thực thi tốn thêm 10–30% số lần gọi mô hình và 17–37% token vào. Chi phí tăng ít vì chỉ các câu thất bại (7–23% mỗi tập, Bảng 4.20) mới được gọi thêm, và đa số chỉ cần một vòng. Phản hồi tốn nhiều nhất ở ViBIRD, nơi tỉ lệ câu thất bại cao nhất, và đó cũng là nơi mức tăng EX lớn nhất.

Để so sánh: cấu hình `always` (mục 4.4.1) tốn hơn 2 lần gọi mỗi câu trên `tune`. Few-shot với 3 ví dụ (mục 4.5.2) giữ 1 lần gọi mỗi câu nhưng làm token vào tăng ở mọi câu: thêm 178–194 token trên ViSpider và 362–384 token trên ViBIRD dev, tức tăng 35–46%, nhiều hơn mức tăng của phản hồi thực thi.

<!-- Nguồn token few-shot: trung bình prompt_tokens của lần gọi đầu trong outputs/{vispider-dev,vispider-test,vibird-dev}-vi/<model>/{zero_shot,few_shot-random-k3}/predictions.jsonl. -->

Toàn bộ 24 lần chạy trên các tập báo cáo (2 mô hình × 2 phương pháp × 3 tập × 2 ngôn ngữ) mất khoảng 2 compute unit Colab, tương đương khoảng 1 giờ GPU L4.

## 4.7. So sánh với các công trình đã công bố

<!-- CẦN TÀI LIỆU. Ghi rõ khác biệt về cách chấm EX, mô hình, tập dữ liệu. -->
