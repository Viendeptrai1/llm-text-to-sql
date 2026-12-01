# Kế hoạch SFT Qwen2.5-Coder-7B cho Text-to-SQL tiếng Việt

Tài liệu giữ thiết kế và các quyết định theo thời điểm ngày 24/11/2026.
SFT tiếng Việt trên ViBIRD đã hoàn tất; benchmark matched base/SFT trên dev cũng
đã hoàn tất ngày 25/11/2026. Trạng thái và số liệu hiện tại nằm ở
[kết quả SFT](../../docs/ket-qua.md); quy trình vận hành ở [hướng dẫn huấn luyện](../../docs/van-hanh.md).

Các ghi chú “chưa đo”, “dự kiến” hoặc “chưa chạy” bên dưới là nhật ký thiết kế,
không phải trạng thái hiện tại. Không dùng kế hoạch này để tự khởi chạy lại
train/dev. SFT trực tiếp được giữ cùng nhánh phản hồi thực thi lúc suy luận.

## 1. Kết luận và cấu hình được khuyến nghị

- **Model:** `Qwen/Qwen2.5-Coder-7B-Instruct`, revision
  `c03e6d358207e414f1eca0bb1891e29f1db0e242`.
- **Dữ liệu:** gói `data/processed/vibird_sft_vi/`, **8.162 train, 551 tune**.
- **Bài toán:** schema + toàn bộ mô tả cột có sẵn của database + evidence tiếng
  Việt + câu hỏi tiếng Việt → gold SQL. Mô tả cột tiếng Anh không làm thí nghiệm
  này trở thành huấn luyện bằng câu hỏi tiếng Anh.
- **Kỹ thuật:** SFT trực tiếp với QLoRA NF4 4-bit, compute bf16, dự kiến một
  **Modal A100 80 GB** theo ưu tiên người dùng, thay L4 dự kiến. Không đổi hyperparameter
  hoặc tạo trajectory SQL sai → feedback → SQL sửa.
- **Đánh giá:** base và SFT trên tune tiếng Việt để chọn cấu hình/checkpoint;
  dev tiếng Việt chỉ dùng báo cáo sau khi chốt. `exec_feedback` nếu nghiên cứu
  tiếp là một thí nghiệm inference riêng, không thuộc pipeline train này.

Gói Việt đã được đóng gói với toàn bộ mô tả cột, xác minh sâu trên CPU cloud và
đồng bộ provenance về máy cá nhân. ID, hội thoại và SQL đáp án không đổi sau
khi thống nhất mặc định tiếng Việt. Audit token khớp manifest và code hash hiện
tại đã được đối chiếu. Không cần xây bộ train ngôn ngữ khác để tiếp tục.

Đã có `vits-prepare-run`, `vits-train`, recipe và encoder/mask/padding.
Inspection đã audit đủ 8.162/551 mẫu; trainer đã qua CPU train/save/reload/
resume bằng tiny Qwen + LoRA thật. Việc tiếp theo là preflight bằng stack đã
pin trên dữ liệu chuẩn, commit/publish và smoke QLoRA trên GPU trước full run.
CPU không chứng minh 7B/NF4/bf16 vừa VRAM.

Nơi chạy đã chuyển sang Modal, không mở server vLLM. Profile/workspace
`huynghiem`, env `main` đã xác minh và tạo bốn Volume v2 cho data/outputs/backup/
HF cache. Đã có release riêng sạch `D:/vits-envs/vits-sft-release`, commit
`d49e0c9093a2bc5a5ed1560945b6af2d143bb09c`, nhánh `sft-modal-a100-runtime-v2`;
app `vits-sft-vi` đã redeploy bản sửa mount/receipt v2. Data root chính đã đủ
QA v4; snapshot 88 file đã upload và qua CPU preflight remote, receipt v2
completed đúng commit/source/lock/data, 0 lỗi mask/EOS/context/truncate.
Smoke A100 hoàn tất 160 mẫu/20 update, 0 OOM/NaN/skip; đã kiểm tra fresh-process
resume và SQL reload. Chưa chạy full. Không sửa train/tune hoặc manifest.

Thứ tự: source/data đúng → deploy commit sạch → CPU preflight/receipt → smoke
A100 160 mẫu + recovery → full/Qwen2.5-Coder-7B/tune. Receipt sai bị chặn trước spawn
GPU, runtime vẫn kiểm lại bytes. Chi tiết lệnh và các gate ở
[README](../../README.md) và [checklist](checklist.md).

Mount Volume v2 là symlink do nền tảng tạo. Bootstrap chỉ canonicalize các
mount anchor cố định data/outputs/backup, sau đó áp dụng lại guard strict trên
đường dẫn thật và toàn bộ descendants. SSH publisher mặc định không cho
symlink; Modal truyền shared target đã xác minh và recheck trước publish.
Receipt v2 lưu vị trí audit tương đối với output Volume, không chứa đường dẫn
vật lý để dispatcher đoán mount. Bản sửa đã qua 177 test Linux CPU; đây chưa
phải nghiệm thu CUDA/NF4/bf16 hoặc chất lượng SQL.


### 1.1. So sánh kỹ thuật

| Kỹ thuật | Cập nhật gì? | Đánh đổi | Quyết định |
|---|---|---|---|
| Full fine-tuning | Toàn bộ trọng số | Gradient/optimizer state lớn; ngoài phạm vi SFT adapter đã chốt | Không chọn lần này chỉ vì GPU lớn hơn |
| LoRA | Adapter; base thường bf16 | Giảm tham số học nhưng base bf16 và activation vẫn chiếm VRAM | Chỉ cân nhắc khi có số đo/tài nguyên phù hợp |
| QLoRA | Adapter; base đóng băng, 4-bit | Giảm bộ nhớ trọng số; activation/logits dài vẫn có thể OOM | Phương án chính |

Baseline đề xuất: rank 16/alpha 32/dropout 0,05, LR `1e-4`, cosine và warmup 3%,
batch 1 × accumulation 16, tối đa 2 epoch, context **16.384**, không packing.
Đây là điểm khởi đầu để đo, không phải cấu hình tối ưu đã chứng minh.

Audit của đúng gói Việt cho thấy mẫu dài nhất **13.435 token**, vừa context
16.384. Smoke đã backward trên mẫu này (**13.440 sau pad**), peak allocated
20,83 GiB/reserved 30,04 GiB trên A100-SXM4-80GB, không OOM hoặc truncate.
Đây không phải số đo full run hoặc bằng chứng tốc độ/chi phí tối ưu.

## 2. Bằng chứng từ hệ thống và gói dữ liệu Việt

### 2.1. Nguồn chính và đường dẫn

| Nguồn | Vai trò |
|---|---|
| [Manifest gói Việt](../../data/processed/vibird_sft_vi/manifest.json) | Ngôn ngữ `vi`, counts, hash nguồn/code/SQLite/đầu ra |
| [Train](../../data/processed/vibird_sft_vi/train.jsonl), [train index](../../data/processed/vibird_sft_vi/train_index.jsonl) | Hội thoại và ID/DB/provenance theo cùng thứ tự |
| [Tune](../../data/processed/vibird_sft_vi/tune.jsonl), [tune index](../../data/processed/vibird_sft_vi/tune_index.jsonl) | Đủ ID tune chính thức, không dùng cập nhật trọng số |
| [Metadata](../../data/processed/vibird_sft_vi/metadata.jsonl) | Mô tả cột và ghi chú nguồn đã kiểm tra; dùng chung với inference |
| [Audit token](../../data/processed/vibird_sft_vi/token_audit_qwen.json) và `*_token_lengths_qwen.jsonl` | Tokenizer, template, độ dài từng ID; không truncation |
| [Hướng dẫn gói](../../data/processed/vibird_sft_vi/README.md) | Cách dùng và giới hạn xác minh |
| [Fit exclusions](../../data/processed/vibird_sft_vi/fit_exclusions.jsonl), [summary](../../data/processed/vibird_sft_vi/fit_exclusions_summary.json) | Lý do các ID fit không vào train |
| [Split](../../splits/vibird_train.json) | Ranh giới ID/database fit và tune, seed 123 |
| [Producer](../../src/vitext2sql/preparation/vietnamese_sft.py), [notebook 05](../EDA/02_xu_ly/05_chuan_bi_sft_tieng_viet.ipynb) | Tạo và xác minh hội thoại tiếng Việt |
| [prompts.py](../../src/vitext2sql/prompts.py), [data.py](../../src/vitext2sql/data.py), [run.py](../../src/vitext2sql/run.py) | Prompt, ngôn ngữ và runner dùng khi đánh giá |
| [evaluation.py](../../src/vitext2sql/evaluation.py), [evaluate.py](../../src/vitext2sql/evaluate.py) | EX và mẫu số authoritative |
| [Model registry](../../notebooks/sft/configs/model_registry.yaml), [pyproject.toml](../../pyproject.toml) | Revision/context phục vụ và dependencies hiện có |

Máy cá nhân:

```text
D:\llm-text-to-sql\data\processed\vibird_sft_vi\
```

Cloud đã lưu gói:

```text
/data/huynq/data/vibird-prep.TW5eQvNT/data/processed/vibird_sft_vi/
```

`train.jsonl` là file đưa vào trainer; `tune.jsonl` chỉ dùng validation/chọn
checkpoint. Gói không chứa toàn bộ SQLite nguồn; chấm EX vẫn cần database đúng.
`data/` không được Git theo dõi; phải có bản sao ngoài runtime train.

### 2.2. Số mẫu theo đúng gói được chọn

| Thành phần | Số mẫu | Ý nghĩa |
|---|---:|---|
| Train tiếng Việt | **8.162** | Đã sàng lọc, thuộc fit chính thức |
| Tune tiếng Việt | **551** | 7 database riêng, giữ đủ ID |
| Dev | 1.534 | Giữ riêng để báo cáo; không nằm trong train/tune |
| Fit chính thức | 8.270 | Biên ID được phép xem xét để train |
| Fit chưa vào train | 108 | Đã có lý do trong exclusions; không tự thêm lại |
| Review riêng của bước đóng gói Việt | 4 | Nằm trong các ID chưa vào train, không phải cộng thêm vào 108 |
| Mẫu qua QA nhưng ngoài fit | 106 | Đã giữ riêng, không thuộc train hiện tại |

Bốn record review thuộc hai nhóm đầu vào Việt giống nhau nhưng SQL được ghi
khác nhau; khác văn bản SQL không tự chứng minh đáp án khác. Không tự khôi phục
chúng trong baseline chỉ để tăng số mẫu. Không dùng số lượng của một gói nguồn
QA làm mẫu số huấn luyện Việt.

Các artifact xử lý dữ liệu nguồn ngôn ngữ gốc vẫn là dependency kiểm tra của
producer Việt. Giữ chúng để kiểm tra SQL, CSV và provenance; không dùng chúng
làm một kế hoạch train song song. `review`/`rejected` của bước QA nguồn không
được trình bày như tập train hoặc validation của lần SFT Việt này.

### 2.3. Một record thật

Record `bird-train-00002`, database `movie_platform`, có `messages` theo thứ tự
`system`, `user`, `assistant`. ID/database nằm trong index, không tự chèn vào
prompt. User chứa DDL toàn database, toàn bộ mô tả cột có sẵn, external knowledge
và câu hỏi Việt. Các trích đoạn dưới đây lấy từ record thật, không phải mẫu giả:

- Question: `Cho biết bộ phim phổ biến nhất? Nó được phát hành khi nào và đạo diễn là ai?`
- Evidence: `bộ phim nổi tiếng nhất ám chỉ MAX(movie_popularity);được phát hành khi nào ám chỉ movie_release_year; đạo diễn là ai ám chỉ director_name;`
- Assistant:

````text
```sql
SELECT movie_title, movie_release_year, director_name FROM movies ORDER BY movie_popularity DESC LIMIT 1
```
````

System instruction và tên heading có thể bằng tiếng Anh; ngôn ngữ bài toán được
xác định bởi question/evidence Việt. Schema, identifiers, values và mô tả cột
nguồn giữ nguyên, không dịch tên cột rồi tạo SQL không chạy được. JSON chưa chứa
EOS literal; chat template thêm token kết thúc khi tokenize.

### 2.4. Evidence và mô tả còn thiếu

| Nguồn evidence | Train | Tune |
|---|---:|---:|
| Bản Việt có sẵn | 7.629 | 518 |
| Dịch có đối chiếu từ evidence gốc | 4 | 1 |
| Thiếu evidence gốc dùng được | 529 | 32 |
| Tổng | 8.162 | 551 |

Mẫu thiếu evidence ghi `Không có thông tin.`; không tự bổ sung facts CSV vào
phần evidence Việt. Mô tả cột là ngữ cảnh riêng, không phải evidence được bịa ra.

Theo thống kê schema nguồn đã đối chiếu: 62 database train có 3.272 cột SQLite,
3.052 có `column_description`, 220 thiếu mô tả gốc. Một số ghi chú
`value_description` đã kiểm chứng được gắn nhãn riêng, không gọi là đã lấp mọi
ô mô tả còn trống. Mọi record train/tune hiện có phần mô tả; đã kiểm tra không bỏ
sót mô tả nguồn có sẵn theo database. Có record nhận tới 420 dòng mô tả.

Thiếu evidence/mô tả không tự động là sai, nhưng `clean` cũng không chứng nhận
mọi câu hỏi, bản dịch và SQL đúng nghĩa. Không dùng gold SQL để chọn đúng cột cho
mỗi prompt. Nêu các hạn chế này trong báo cáo thay vì tự tạo thông tin cho đủ.

### 2.5. Token của đúng gói Việt

Nguồn: `train_token_lengths_qwen.jsonl`, `tune_token_lengths_qwen.jsonl` và audit
khớp manifest. Tokenizer Qwen đúng revision; Transformers 4.57.6, tokenizers
0.22.2. Quantile là **nearest rank**, vị trí `ceil(p*N)` trong dãy tăng dần.
Completion gồm assistant formatting/kết thúc theo template, không chỉ SQL thuần.

| Tập/phần | Min | Median | P90 | P95 | P99 | Max | Tổng token |
|---|---:|---:|---:|---:|---:|---:|---:|
| Train prompt | 299 | 1.274 | 4.723 | 13.230 | 13.275 | 13.345 | 18.328.253 |
| Train completion | 12 | 56 | 88 | 100 | 132 | 300 | 474.957 |
| Train toàn hội thoại | 341 | 1.344 | 4.772 | 13.267 | 13.343 | 13.435 | 18.803.210 |
| Tune prompt | 341 | 1.038 | 3.096 | 3.127 | 3.170 | 3.259 | 666.828 |
| Tune completion | 15 | 58 | 92 | 106 | 145 | 196 | 33.130 |
| Tune toàn hội thoại | 402 | 1.075 | 3.170 | 3.207 | 3.275 | 3.388 | 699.958 |

| Tập | Vượt 4.096 | Vượt 8.192 | Vượt 16.384 |
|---|---:|---:|---:|
| Train | 901 | 456 | 0 |
| Tune | 0 | 0 | 0 |

Vì 456 mẫu train vượt 8k, không chọn sequence length 8.192 rồi truncate âm thầm.
Giới hạn 16.384 chứa được toàn bộ mẫu hiện có theo audit. Mask/EOS/padding đã
qua CPU audit toàn gói và GPU smoke 160 mẫu có mẫu dài nhất; chưa chạy full.

Khi mã loader/prompt được thay đổi, deep validator so cả code hash. Phải chạy
lại producer/validator và cập nhật token/exclusion provenance bằng công cụ hiện
có nếu cần; không sửa hash thủ công để che mismatch. Giữ nguyên IDs và SQL đích
trong việc đồng bộ provenance. Nếu prompt thay thật thì audit token lại.

QA nguồn local từng lệch ba file so với manifest Việt và bị guard từ chối đúng.
Ngày 24/11/2026 đã lấy đầy đủ 14 file QA v4 từ SSH có host-key pin, kiểm tra
report/output SHA-256 và thay cả thư mục; không trộn ba file vào QA v3.
Bản cũ giữ ở `data/archives/vibird_sft_en-before-v4-20261124T023436Z/`.
Data plan chính `READY`, 88 file, 32.526.510.122 byte; train/tune/manifest Việt
không đổi bytes. Đây là provenance đầu vào, không phải nhánh train tiếng Anh.

### 2.6. Dependencies và baseline hiện chưa có

`pyproject.toml` có nhóm `train` và entrypoint `vits-train`. Stack trực tiếp đã
lock: PyTorch 2.9.1, Transformers 4.57.6/tokenizers 0.22.2, PEFT 0.17.1,
Accelerate 1.11.0, bitsandbytes 0.48.2 (Linux), TensorBoard 2.20.0, cùng Jinja2/
psutil từ nhóm preflight. Môi trường CPU Windows riêng đã cài và chạy thật;
stack PyTorch 2.9.1+cu128/CUDA 12.8/NF4/bf16 đã chạy trên A100-SXM4-80GB.

Vòng lặp PyTorch + PEFT được chọn thay TRL Trainer để kiểm soát NLL/count trên
toàn accumulation window, remainder và sampler cursor. Không cài TRL/Datasets
khi không dùng. API loss của Transformers không bị gọi thêm: engine tự tính CE
ở các vị trí target và chỉ shift một lần. Tham số ở mục 3 giữ nguyên baseline.

Đã có JSONL/TensorBoard, finite guards, checkpoint đầy đủ và backup kèm run
identity/logs. CPU fixture 66 update ngắt ở 7 rồi resume bằng process mới:
adapter/optimizer/scheduler khớp bit với run liên tục, eval loss từ 2,585287
xuống 1,969079; sinh và chấm đúng SQL trên fixture SQLite. Không dùng các số
này để báo chất lượng hoặc throughput Qwen 7B/ViBIRD.
Kết quả 59,46% trên tune Việt lịch sử dùng 560 câu và prompt cũ không phải
baseline matched hiện tại. Cần chạy base Việt trên đủ 551 tune cùng
prompt/metadata/quantization của SFT; không chạy dev để chọn cấu hình.

## 3. Hyperparameter baseline và cách điều chỉnh

Các giá trị dưới đây là **đề xuất cần smoke**, chưa phải kết quả chạy thành công.
`training.max_length` được encoder/padding và engine kiểm tra, không có default truncate.

| Tham số | Giá trị đề xuất | Lý do | Khi điều chỉnh; dấu hiệu cần xem |
|---|---|---|---|
| Quantization | 4-bit NF4 | Giảm bộ nhớ base đóng băng | Kernel/numeric lỗi cần kiểm tra stack; không đổi quantization âm thầm trong cùng run |
| Double quantization | True | Giảm bộ nhớ quantization scales | Chỉ tắt để điều tra lỗi có bằng chứng, ghi thành cấu hình khác |
| Compute/mixed precision | bf16, fp16=False | Phù hợp hướng A100, dải số rộng hơn fp16 | Kiểm tra hỗ trợ runtime; NaN phải tìm mask/LR/denominator trước |
| LoRA rank | 16 | Khởi đầu vừa phải cho attention và MLP | Tăng 32 chỉ khi train/tune đều underfit; giảm 8 nếu adapter state là nút thắt; không chữa mọi activation OOM |
| LoRA alpha | 32; alpha/r=2 | Scaling adapter có kiểm soát | Khi đổi rank xem lại scaling; norm tăng mạnh cần giảm LR/scaling |
| LoRA dropout | 0.05 | Regularization nhẹ | Tăng 0.1 khi overfit có bằng chứng; giảm 0 nếu underfit, giữ biến khác |
| Target modules | q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj; bias none; CAUSAL_LM | Học attention và MLP, không train embedding/lm_head | Assert names/count/trainable parameters; gradient=0 là lỗi trước khi tăng LR |
| Optimizer | adamw_torch; betas (0.9,0.999), epsilon 1e-8 | Chỉ adapter, dễ đo và phục hồi state | Chỉ chuyển paged/8-bit khi đo optimizer state thực sự gây thiếu bộ nhớ |
| Peak learning rate | 1e-4 | Điểm khởi đầu adapter | Thử 5e-5 khi norm/loss bất ổn; 2e-4 chỉ sau khi chứng minh underfit, không tăng nhiều biến cùng lúc |
| Scheduler | Cosine nửa chu kỳ, không restart, về 0 | Warmup rồi giảm dần trong run ngắn | LR thực phải khớp lịch; resume không reset warmup |
| Warmup | 3%, làm tròn lên: dự kiến 31 update | Tránh update mạnh ngay đầu | Tăng 5% khi chỉ đầu run bất ổn; warmup quá dài nếu chưa học mà gần hết run |
| Weight decay | 0.01 trên adapter phù hợp; không decay bias/norm | Regularization nhẹ | Tăng khi overfit đã xác nhận; giảm 0 nếu bị kìm học cả train/tune |
| Gradient clipping | L2 max_grad_norm=1.0 | Hạn chế update bất thường | Log norm trước clip; clip liên tục cần kiểm tra LR/loss scaling, không chỉ nâng ngưỡng |
| Epoch | Tối đa 2 | So epoch 1 và 2, tránh train dài ngay lần đầu | Chọn epoch sớm khi EX tốt hơn; không tăng epoch để chữa overfit |
| Per-device train batch | 1 | Giữ baseline ổn định khi chuyển A100; đo mẫu 13k trước tối ưu throughput | Chỉ tăng 2 khi mẫu dài nhất có headroom; batch 1 vẫn OOM thì không thể giảm batch nữa |
| Per-device eval-loss batch | 1, chỉ loss | Không giữ logits cả tập trong VRAM | OOM eval phải kiểm tra caching/length, không bỏ mẫu dài |
| Gradient accumulation | 16 | Nominal effective batch 16 trên một GPU | Tăng khi update nhiễu sau kiểm tra normalization; không giảm peak của một forward/backward |
| Effective batch | 1 × 16 × 1 = 16 mẫu/update; batch cuối nhỏ hơn | Phân biệt optimizer update và microstep | Ghi actual sample/token count, tính lại schedule khi đổi GPU/batch |
| Maximum sequence length | 16.384 toàn hội thoại | Audit gói Việt dài nhất 13.435 | Vượt context hoặc OOM: dừng và quyết định lại, không cắt ngầm schema/descriptions/SQL |
| Dynamic padding | True; right padding khi train, pad_to_multiple_of=8 | Không pad mọi mẫu lên 16k | Theo dõi padding ratio; khi generate batch decoder dùng left padding hoặc batch 1 |
| Group by length | False, shuffle mỗi epoch có seed | Batch 1 không tiết kiệm padding khi group; tránh curriculum vô ý | Nếu tăng microbatch mới cân nhắc bật; spike theo length chưa chắc là lỗi gradient |
| Packing/padding-free | False/False | Dễ audit ranh giới mẫu, mask và EOS | Chỉ tối ưu riêng khi kiểm tra attention isolation; không nối database tùy tiện |
| Gradient checkpointing | True, ưu tiên non-reentrant; use_cache=False khi train | Giảm activation bằng recompute | Chỉ tắt khi đo đủ VRAM; gradient mất phải kiểm tra k-bit preparation |
| Attention backend | PyTorch SDPA | Tránh thêm build dependency ngay baseline | Nếu vẫn OOM, xem backend/activation/logits thực đo; không giả định FlashAttention tự giải quyết |
| Loss | Token CE/NLL, chỉ assistant SQL/fence/EOS | Không học chép system/schema/question | Supervised count=0 hoặc label decode chứa DDL là lỗi, không phải loss đẹp |
| Seed | seed=42, data_seed=42 | Tái lập initialization và sampler | Seed khác chỉ sau khi pipeline ổn; một seed không chứng minh mọi run ổn định |
| Logging | JSONL mỗi update; TensorBoard mỗi 10 update, có step đầu | Đủ raw evidence và theo dõi nhanh | Đo overhead trước khi giảm lịch; không bỏ log OOM/NaN |
| Eval loss | Tune đầy đủ trước train, mỗi 100 update và cuối epoch | Theo dõi generalization, rẻ hơn generation/SQLite | Nếu overhead cao, điều chỉnh lịch trước full run có ghi config; không dùng dev |
| Checkpoint | Resume mỗi 50 update; pin cuối mỗi epoch | Chống mất container/preemption, so checkpoint thật | Đo save/volume-commit time; đủ optimizer/scheduler/RNG và backup bền vững |

### 3.1. Số update tính từ dữ liệu Việt

Với N=**8.162**, một GPU, batch 1, accumulation 16, không packing, không drop
batch cuối và flush gradient dư cuối mỗi epoch:

- Microstep/epoch: 8.162.
- Update/epoch: `ceil(8.162/16) = 511`.
- Mỗi epoch: 510 update đủ 16 mẫu và một update cuối **2 mẫu**, không phải 6.
- Tối đa hai epoch: **1.022 optimizer update**.
- Warmup: `ceil(0,03 × 1.022) = 31 update`.
- SQL EX checkpoints chính: SFT ở cuối step **511** và **1.022**; Qwen2.5-Coder-7B chạy sau khi toàn bộ full training hoàn tất.

Đây là lịch dự kiến, không phải log full training đã chạy. Engine tính số
microbatch/update từ N, batch và accumulation; flush remainder từng epoch.
Không drop 2 mẫu cuối hoặc báo số dự kiến như số thực đã chạy.

Hai lượt đi qua nguyên gói tương ứng **37.606.420 token toàn hội thoại** trước
padding; completion audit tổng **949.914 token**. Encoder CPU hiện đã đo
**466.795 supervised token/epoch train**, tức **933.590** cho hai lượt nếu giữ
nguyên mask. Tune có **32.579** target token. Khác completion vì newline sau EOS
bị mask; số target được đếm ở `labels[1:] != -100`. Padding batch 1 lên bội 8
là 28.118 token/epoch train, không phải padding đã quan sát trong trainer.
Trainer phải dùng lại chính sách này và xác minh counters/loss reduction thực.

### 3.2. Learning rate

Với số update hoàn thành s, tổng T=1.022, warmup W=31: LR tăng tuyến tính từ 0
đến `1e-4`, rồi giảm theo nửa cosine về 0. Sau warmup:

`lr(s) = 0,5 × 1e-4 × [1 + cos(pi × (s-W)/(T-W))]`.

Log cả LR dùng cho update và LR scheduler chuẩn bị cho update sau để tránh nhầm
lệch một step. Resume phải nạp scheduler state, không warmup lại.

| Quan sát | Kiểm tra trước | Hành động |
|---|---|---|
| Loss không giảm | Mask đúng SQL? Adapter có update? Đã qua warmup? | Sửa mask/freeze trước; chỉ thử LR/rank cao hơn nếu cả train/tune underfit |
| Loss dao động mạnh | Length, số supervised token, class/outlier, norm từng update | Không chẩn đoán từ raw noise; nếu bất ổn thật thử LR 5e-5, giữ biến khác |
| Gradient norm spike | Finite check, norm trước clip, loss denominator và batch dư | Dừng khi NaN/Inf; nếu hữu hạn nhưng thường xuyên clip thì giảm LR/cân nhắc warmup dài hơn |
| Train loss giảm, tune loss tăng | Cùng mask/token-weighted loss? Eval mode đúng? | Không tăng epoch; chọn checkpoint sớm theo EX; thử regularization ở run khác nếu cần |
| Loss giảm nhưng EX không tăng | Teacher forcing khác generation; sai nghĩa, truncation hoặc format | Xem paired errors/SQL classes, raw response; không chọn chỉ bằng loss, không thêm feedback trajectories ngoài phạm vi |

Sau baseline chỉ làm tối đa **một vòng điều chỉnh có kiểm soát** nếu có lý do từ
logs/tune. Đổi một biến chính, bắt đầu lại từ cùng base/seed, giữ dữ liệu/prompt/
evaluator; nếu không có bằng chứng thì không chạy thêm. Không dùng dev quyết định
hướng điều chỉnh và không hứa SFT chắc chắn cải thiện EX.

### 3.3. Label masking và EOS

Tokenizer revision đã ghim: EOS `<|im_end|>` ID 151645, pad `<|endoftext|>` ID
151643; template không tự thêm BOS và không có Jinja generation blocks. Vì vậy
không bật `assistant_only_loss=True` rồi mặc định cho rằng mask đã đúng.

Mask chỉ loại token khỏi loss; **model vẫn đọc toàn bộ ngữ cảnh** để sinh SQL.
Hợp đồng baseline:

1. Tokenize system/user với template và add_generation_prompt=True, không truncate.
2. Tokenize cả ba messages bằng cùng template, add_generation_prompt=False.
3. Assert prompt IDs là prefix của full IDs với **mọi mẫu**.
4. Label prompt, assistant role header và padding là `-100`; chỉ giữ assistant
   SQL fence/content và một EOS thật. Nếu mask newline sau EOS, ghi rõ và kiểm tra.
5. Labels lưu cùng vị trí input, chưa shift. `causal_loss_sum` chọn logits ở t-1
   để so với label t đúng một lần, không truyền labels vào model để shift lần nữa.
   Tổng NLL chia tổng target của cả accumulation window, không mean từng microbatch.
6. Không thêm EOS lặp nếu template đã có. Mask pad theo vị trí/attention mask,
   không xóa EOS thật chỉ vì một cấu hình dùng chung ID pad/EOS.
7. Kiểm tra length sau template/padding multiple. Có mẫu vượt context thì fail
   preflight và xuất ID/length; không để default trainer truncate phía phải.

Đã chọn prefix mask/padding của `sft_audit`; engine dùng lại trực tiếp.
Không đổi chat template hoặc thêm generation blocks để né kiểm tra mask.

Smoke decode ít nhất 20 mẫu, gồm ngắn, dài nhất, thiếu evidence và identifiers
đặc biệt. In ID, prompt/full/supervised length; decode riêng token có label khác
`-100` với special tokens còn nguyên. Kết quả phải là SQL/fence/EOS, không có
DDL/descriptions/evidence/question/header. Bỏ fence/EOS phải khớp target SQL, không
chỉ kiểm tra chứa từ SELECT. Audit CPU và smoke GPU đã đạt; chưa chạy full.

## 4. Logging, metadata và checkpoint

### 4.1. Artifact đề xuất

Mỗi run ở `outputs/training/vibird-vi/qwen2.5-coder-7b/<run_id>/`.
Phần đã triển khai:

- `run.json`: binding code/data/config/model khai báo và schedule dự kiến,
  bất biến; trạng thái `inspection` hoặc `prepared`, không phải training completed.
- `mask_examples.json`: 20 ID và target decode, gồm các ranh giới dài/ngắn/
  thiếu evidence/identifier có quote.
- `attempts/<attempt_id>/attempt.json`: UTC, môi trường/packages/paths,
  nguồn resume; thông tin model thực để null khi chưa load.

Lệnh CPU: `uv run --group preflight vits-prepare-run --inspect`.
`--data-dir` phải trỏ data root đủ nguồn đúng hash; root chính nay đã đồng bộ
QA v4 như mục 2.5. Strict mode bỏ `--inspect` yêu cầu code sạch/release hợp lệ
và hash SQLite. Không tải weights, train, chạy SQL hoặc chấm dev.

Inspection đã tạo artifact thực trong run
`20261123T163111278582Z-2a52b6ef95554c469f5c2dad8a3209fd`; xem
[checklist](checklist.md) để mở file.
0 lỗi prefix/EOS/mask rỗng/context/truncate trên toàn bộ gói, max padded
13.440 token. Chưa regenerate prompt/hash SQLite trong lượt inspection này.
Code chưa commit, không coi đây là run chính thức hoặc resume nó để train.

Trainer đã ghi `steps.jsonl`, `events.jsonl`, `eval_loss.jsonl` và TensorBoard
theo attempt; `inventory/checkpoints.jsonl` và predictions/results/metrics theo
checkpoint. Backup giữ cả run identity, raw logs, evaluation và checkpoint,
đối chiếu hash trước retention; giữ hai resume gần nhất và pin cuối epoch.
`selection.json` chỉ tạo khi chốt checkpoint ở giai đoạn 6, chưa có kết quả
thật để lựa chọn. Các artifact không đưa vào Git.

### 4.2. Schema log theo optimizer update

Đây là schema đề xuất, không phải log đã có số đo. Timestamp UTC ISO-8601, thời
gian giây, bộ nhớ byte; giá trị chưa đo là null có lý do, không điền 0 giả.

| Field | Định nghĩa |
|---|---|
| run_id, attempt_id, utc | Phiên chạy/resume và timestamp UTC; thứ tự raw theo dòng từng file |
| global_step, optimizer_updates_completed, epoch, microsteps_completed, samples | Update thành công, microbatch tích lũy và số mẫu thật trong update, gồm remainder |
| event, phase | Chỉ có trong events.jsonl khi chuyển phase/sự cố, không giả là scalar train |
| train_loss, loss_sum, supervised_tokens | Mean CE, tổng NLL chưa chia và số target sau causal shift có label khác -100; chuẩn hóa theo token qua accumulation |
| learning_rate_used, learning_rate_next | LR dùng cho update và LR sau scheduler |
| grad_norm_pre_clip, clip_threshold, clipped | Norm trên tham số trainable trước clip và ngưỡng; post-clip norm chỉ đo thêm khi smoke/chẩn đoán |
| input_tokens, padding_tokens, padding_ratio, max_sequence_length | Non-pad theo attention mask, số vị trí padding, tỷ lệ padding và độ dài lớn nhất |
| total_input_tokens, total_supervised_tokens | Counter tiến độ theo checkpoint; work bị mất/làm lại qua các attempt phải thống kê riêng |
| step_time_s, tokens_per_s, supervised_tokens_per_s | Thời gian cả accumulation/update; không gộp eval/save/SQLite |
| gpu_allocated_bytes, gpu_reserved_bytes | PyTorch allocator hiện tại |
| gpu_peak_allocated_bytes, gpu_peak_reserved_bytes | Peak theo update, reset ở ranh giới rõ ràng |
| resources.gpus | NVML snapshot có index/memory_used_mib/utilization_percent/power_watts; không phải PyTorch allocated hoặc trung bình update |
| status, oom, skipped_update, nan_or_inf | Baseline gặp lỗi phải dừng, không âm thầm skip mẫu |
| batch_ids hoặc batch_manifest_ref | Tra mẫu gây spike, không lặp toàn schema vào log |

Giữ raw log không smooth; đo CUDA timing có đồng bộ phù hợp và ghi overhead.
OOM trước update vẫn phải có event kèm last_completed_step, batch IDs và lỗi đã
lọc secrets. Resume không ghi đè log; phục hồi counters theo checkpoint và ghi
`resume_from` và quan hệ checkpoint nguồn của từng attempt. Các step làm lại sau
mất runtime có thể trùng global_step giữa hai attempt: giữ cả hai bản raw, không
cộng đôi vào tiến độ checkpoint cuối hoặc xóa khỏi thống kê compute thực đã tốn.

`metrics_overhead_s` trên step đo resource snapshot trước khi ghi log; counter
tích lũy trong trainer state tính cả thời gian ghi/backup log. Step time không
gồm eval/generation/checkpoint/backup. GPU đồng bộ tại ranh giới tính thời gian;
peak train ghi trước khi reset peak riêng cho tune-loss. Host/NVML lấy step đầu,
mỗi 10 update; GPU bytes trên step nào cũng có nếu CUDA, CPU để null có lý do.

### 4.3. Metadata của run

- Model/tokenizer ID và revision; template hash, EOS/pad, attention backend,
  quantization config, base/adapter provenance.
- Full Git commit của release đã publish và manifest/code digest; preflight
  phải xác nhận local và release SSH sạch. Run chính thức không dùng working tree
  chưa commit. Nếu có sửa tay trên SSH thì dừng, lưu diff chẩn đoán riêng.
- SHA-256 của gói train/tune/index/metadata/manifest/split/nguồn; SQLite
  provenance; prompt digest; lang=vi và descriptions policy=all.
- N train/tune, length distribution và tổng non-pad/supervised token sau mask,
  mọi ID bị loại có lý do, context/truncation policy.
- Toàn bộ hyperparameters đã resolve, trainable names/count/ratio, seeds,
  sampler/shuffle/remainder policy và world size.
- Python/OS, CUDA/driver, PyTorch, Transformers, tokenizers, PEFT, bitsandbytes,
  Accelerate, TensorBoard và lock; TRL/Datasets ghi không cài vì không được dùng.
- GPU name/VRAM thật, CPU/RAM/disk free, runtime type; start/end timestamp,
  elapsed từng phase, CU trước/sau và giá chỉ khi thực sự quan sát được.
- Effective generation config của base/checkpoint: backend/version, dtype,
  quantization, adapter digest, greedy/sampling, repetition penalty, EOS/stop,
  max_new_tokens và serving context. YAML không thể hiện hết server defaults.
- Execution policy: `sql_timeout_s: null` cho SFT mới; cùng SQLite/evaluator,
  tập expected IDs và chính sách EX cho base/SFT. `timeout_rate` là `null` khi
  không bật guard; nếu chấm cấu hình hữu hạn khác, rate trong JSON là fraction.
- Checkpoint đã chọn, hash, step/epoch, metrics tune, lý do/tie-break; run kết
  thúc/thất bại/hủy và mọi phiên resume.

Không log `.env`, SSH password, API keys hoặc access tokens. TensorBoard chỉ để
xem nhanh scalar mỗi 10 update; **JSON/JSONL và per-example results** là nguồn
bắt buộc để tái tạo báo cáo. Ảnh dashboard không thay dữ liệu gốc.

Collector hiện nằm ở `vitext2sql.training.metadata`; nhật ký bước này ghi metadata CPU/driver inventory,
chỉ đọc runtime Torch nếu đã được load, không tự import Torch/khởi tạo CUDA.
Trainable count/base-frozen vẫn null (`model_not_loaded`) trong inspection.
`record_model_metadata` đã đo trên tiny model thật; quan sát 7B còn chờ GPU.
`write_checkpoint_manifest` vẫn chỉ là primitive kiểm tra inventory/binding.
`vits-prepare-run` không reload; `vits-train` mới nạp adapter/optimizer/scheduler/
RNG/cursor. CPU đã kiểm tra process mới và khôi phục cả run sau xóa runtime
fixture; không chuyển bằng chứng CPU thành nghiệm thu QLoRA/GPU.

### 4.4. Checkpoint và phục hồi

Checkpoint resume gồm adapter weights/config, tokenizer/template, optimizer,
scheduler, trainer state, RNG, data/sampler progress và AMP scaler nếu stack có
dùng. Baseline bf16 không mặc định có GradScaler; ghi không áp dụng khi không có.
`save_only_model=False`; không merge adapter vào base 4-bit để tiếp tục train.
Adapter-only đủ inference khi có đúng base, không đủ resume chính xác.

Giữ 2 checkpoint resume gần nhất, pin checkpoint cuối mỗi epoch và checkpoint
được chọn. Không để save_total_limit xóa epoch 1 trước khi so EX. Có hash inventory
và complete marker sau khi save xong; kiểm hash backup, commit backup Volume
trước output Volume rồi mới retention. Không chỉ fsync vào ổ container tạm.
Hook commit đồng bộ đã có; lỗi persistence dừng job, không xóa checkpoint để
che lỗi. Backup giữ cả run identity/logs/evaluation, không chỉ adapter weights.

Trước full run phải save → thoát process → reload base+adapter/state → resume,
LR/global step không reset. Không hứa bit-identical trên mọi CUDA kernel khi
chưa kiểm chứng. Dispatcher Modal dùng deployed function `spawn`; mất terminal
không mặc định job đã chết. Tra call ID trước resume, không nạp folder ghi dở.

Một function Modal tối đa 24 giờ; không auto retry. Platform timeout/preemption
có thể buộc resume, nhưng SQL vẫn không deadline (`timeout=None`). Volume còn
tồn tại và có phí storage sau khi GPU dừng; chưa có số chi phí/throughput đo thật.

### 4.5. Quy tắc thu thập để không đọc sai log

- Đặt `logging_nan_inf_filter=False` và kiểm tra finite loss/norm trước update.
  Tắt bộ lọc chỉ tránh che lỗi trong log, không tự ngăn gradient hỏng. NaN/Inf
  phải tạo event rồi dừng; JSON chuẩn dùng `null` cùng cờ lỗi/loại giá trị, không
  ghi NaN numeric hoặc thay bằng loss trung bình của cửa sổ trước.
- `loss_sum` là NLL chưa chia, không phải loss đã scale để backward. Tổng hợp
  cửa sổ train/tune bằng tổng NLL / tổng supervised tokens, không trung bình đều
  các microbatch khác độ dài. Chỉ callback `on_log` nhận loss trung bình có thể
  không đủ khôi phục numerator; phải kiểm tra hook ở stack đã pin.
- Không suy số SQL tokens từ `num_tokens`/`num_input_tokens_seen` của thư viện.
  Đếm input bằng attention mask, supervised target bằng shifted labels khác
  `-100`; ghi token accounting/reduction đã kiểm chứng. API đếm tokens của
  Transformers thay đổi theo phiên bản, không sao chép cấu hình docs main.
- Loop hiện không cung cấp token accuracy/entropy; không thêm forward hoặc giữ
  full logits để lấy chỉ số phụ. NLL và EX là hai nhóm cần theo dõi; nếu bổ sung
  chẩn đoán sau này phải ghi rõ teacher forcing, scope và reduction.
- Mỗi update ghi PyTorch allocated/reserved/peak; reset peak ở ranh giới phase
  đã định, tránh tracker eval lồng nhau ghi đè peak train. CUDA bất đồng bộ:
  ghi cách đồng bộ/CUDA events và overhead khi đo timing. Reserved lớn hơn
  allocated không tự chứng minh rò bộ nhớ.
- Mỗi 10 update và khi chuyển phase, ghi resource event: process RSS, RAM còn
  dùng được, disk free, GPU utilization/device memory nếu công cụ có. Ghi
  timestamp/phạm vi đo, không gọi snapshot utilization là trung bình cả update.
  Eval, generation/SQLite, save và backup có duration/status riêng; không trộn
  thời gian đó vào throughput train.
- Train/eval loss so được xu hướng khi cùng định nghĩa mask/NLL; train có
  dropout còn eval phải `eval()`/no-grad. Không đặt mục tiêu mọi step đều giảm
  hoặc bắt buộc train loss nhỏ hơn tune loss. Perplexity có thể suy từ
  `exp(eval_loss)` đúng NLL/tokenizer/mask, không cần là metric độc lập bắt buộc.


## 5. Metrics và chọn checkpoint

### 5.1. Metric và lịch đo

Tune luôn **551 expected IDs**, không thu mẫu số theo số prediction thành công.
Gold SQL/database lấy từ dataset theo ID, không tin gold trong predictions.
Dùng evaluator và executor read-only của repo. **Đánh giá SFT mới không giới hạn
thời gian SQL**, cho cả gold lẫn prediction: `sql_timeout_s: null` và CLI
`--timeout none`. Mặc định 30 giây chỉ còn phục vụ cấu hình/lịch sử chưa chọn
chính sách này; không dùng kết quả cũ làm đối chứng cùng protocol.

| Metric | Định nghĩa | Lịch |
|---|---|---|
| Train CE, LR, norm, token/s, time, memory | Theo step log, CE assistant-only | Mỗi update; TB 10 update |
| Eval loss | Eval-mode/no-grad trên đủ tune; cộng NLL/chia tổng supervised token | Trước train, mỗi 100 update và cuối epoch |
| Mean token accuracy, entropy | Chẩn đoán teacher-forced trên target không bị mask; không phải accuracy của câu SQL | Nếu stack có sẵn; theo cửa sổ log, không thêm full-logit cache |
| Execution Accuracy | Prediction/gold đều chạy được và cùng tập hợp dòng; bỏ row order/duplicate, giữ column order | SFT cuối mỗi epoch; base sau full training, ghép paired theo ID sau khi có cả hai |
| Executable rate | pred_executable / 551; SQL trả 0 dòng vẫn chạy được | Mỗi lần EX |
| SQL error rate | Nonempty SQL lỗi SQLite khác timeout; tách syntax/no-such-column/table/other | Cùng EX; thiếu DB là lỗi hạ tầng cần dừng |
| SQL timeout rate | N/A (`null`) vì đánh giá SFT không bật SQL deadline; không báo 0% như bằng chứng truy vấn nhanh | Ghi policy mỗi lần chấm |
| Empty prediction rate | Missing prediction hoặc SQL sau extract rỗng / 551; phân biệt hai loại | Cùng EX |
| Truncation rate | finish_reason=length / 551; thêm tỷ lệ trên responses và missing finish_reason | Cùng generation |
| Base sai → SFT đúng; base đúng → SFT sai | Join trên toàn bộ expected IDs, thiếu tính sai; giữ cả hai đúng/cả hai sai | Mỗi checkpoint đã chấm |
| EX theo SQL class | Nhãn nguồn, báo n và EX mỗi nhóm | Cùng results cuối epoch |
| EX theo database | 7 database tune; micro EX chính, macro-DB chỉ phụ | Cùng results |
| EX theo prompt length | Bin cố định: <=1024, 1025–2048, 2049–4096, 4097–8192, 8193–16384; ghi n | Cùng results; nhóm trống là N/A |
| EX theo difficulty | Tune không có nhãn difficulty chính thức: N/A, không đoán từ SQL class/schema | Chỉ dev sau chốt mới dùng nhãn có sẵn |

Lưu `pred_elapsed_s`/`gold_elapsed_s` để phân tích tốc độ, không dùng thời gian làm
điều kiện ngắt hay loại câu. Gold có cache trong một process: elapsed gold là số
đo lần thực thi đã cache, không phải thời gian cache-hit. Nếu phải dừng process
đánh giá thủ công thì ghi interrupted/incomplete, không gán câu đang chạy là
timeout hay báo lượt chấm đã hoàn tất. Giới hạn HTTP của LLM và budget output
tokens là cơ chế riêng, không được gọi là SQL timeout. Không thay split, khôi phục
ID đã lọc hoặc sửa SQL train chỉ vì chính sách chấm checkpoint đổi.


Empty result/all-NULL không tự sai: so EX với gold. Generation bị cắt vẫn được
bộ chấm hiện tại đánh giá SQL extract, không tự đổi luật bằng cách loại câu đó;
báo truncation riêng. Không dùng exact string match làm metric chính vì SQL khác
văn bản có thể cùng kết quả.

Zero-shot logs hiện có raw response, SQL extract, tokens, finish reason và
latency; results có correct/executable/pred_error/gold_error. Repo chưa có đầy
đủ reporting tổng quát theo SFT checkpoint, DB/length và paired rates; đây là phần
cần triển khai sau, không gọi là metrics tự sinh sẵn.

### 5.2. Đối chứng công bằng

- Base/SFT cùng question/evidence Việt, system/schema/descriptions, metadata,
  template/tokenizer revision, sample_rows=0, context và execution settings.
- Đối chứng chính để cô lập adapter: **cùng base NF4/backend**, adapter tắt so
  với bật. Nếu có bf16 baseline, ghi riêng; không quy chênh lệch lượng tử hóa cho SFT.
- Greedy do_sample=False, beams=1, max_new_tokens=1024, repetition penalty=1.0
  cho cả hai; API endpoint dùng temperature=0. Lưu toàn bộ effective config,
  không âm thầm kế thừa upstream repetition penalty/sampling.
- Kiểm tra prompt tokens + output budget <= serving context trên mọi tune ID.
  Dùng gold chỉ cho loss/chấm, không đưa gold vào prompt generation.
- Chạy tuần tự base và adapter checkpoint; không giữ vLLM và training model
  đồng thời trên một A100. Reload từ checkpoint thật trước generation.
- Folder checkpoint bất biến; guard bind config/dataset manifest, prompts,
  tokenizer/stops, gold/DB identity và checkpoint inventory. Strict preflight
  hash SQLite; không resume prediction IDs từ checkpoint hoặc protocol khác.

Chọn checkpoint **tune EX cao nhất**; bằng số câu đúng thì ưu tiên eval loss
thấp hơn, sau đó step sớm hơn. Không dùng load_best_model_at_end theo loss rồi
gọi đó là lựa chọn theo EX. Run có lỗi data/mask/OOM chưa xử lý không hợp lệ.
Báo Wilson CI, delta điểm phần trăm và exact paired McNemar nếu đủ results.
Một seed và 7 DB tune giới hạn khả năng khái quát; không khẳng định chắc SFT sẽ tốt.

Checkpoint mỗi 50 update phục vụ phục hồi, không generation/SQLite mỗi lần.
Đánh giá EX hai checkpoint cuối epoch là đủ cho baseline đầu tiên.

## 6. Chart vận hành và báo cáo

Chỉ lập kế hoạch, chưa tạo chart. Dùng raw JSONL/results, không lấy số từ ảnh.
Không dual-axis khi có thể tách panel.

| Chart vận hành | X/Y và nguồn | Cập nhật/làm mượt | Dấu hiệu cần xem | Báo cáo cuối? |
|---|---|---|---|---|
| Train loss và tune eval loss | Update / token CE; step/eval logs | Train raw mỗi step, EMA beta 0.9 để nhìn; eval raw theo lịch | Train giảm, tune tăng; đứt đoạn sau resume | Có nếu cần giải thích checkpoint |
| Learning rate | Update / LR thực dùng | Raw, TB mỗi 10 update, không smooth | Warmup reset, LR về 0 sớm | Vận hành; không lặp bảng config vô ích |
| Gradient norm | Update / L2 trước clip; vạch 1.0 | Raw + median cửa sổ 10 | Spike, clip liên tục, NaN/Inf | Vận hành/phụ lục nếu cần |
| Throughput và step time | Hai panel update / token/s, update / giây; step logs | Raw + median 10; tách eval/save pauses | Stall, I/O, mẫu dài, save overhead | Vận hành; báo cáo dùng bảng tài nguyên |
| GPU memory | Update / GiB allocated/reserved/peak, cùng đơn vị | Raw mỗi step; không smooth peak | Gần trần, fragmentation, tăng sau eval | Vận hành/phụ lục |
| EX và executable theo checkpoint | Step/epoch / %; metrics/inventory | Điểm base và hai epoch, không smooth | EX không tăng dù executable tăng; regression | Chọn checkpoint; không lặp nếu đã có hình base/SFT |

Giữ raw, không dùng EMA để chọn checkpoint hoặc che lỗi. Train có dropout/noise,
eval loss phải eval-mode và cùng mask. Không nối smooth qua sự cố/resume như
không có gián đoạn.

Báo cáo cuối tối thiểu:
1. **Base so với SFT**: grouped bars EX/executable trên cùng split tiếng Việt;
   trục tỷ lệ bắt đầu 0; ghi n, quantization/backend.
2. **EX theo difficulty**: chỉ sau dev cuối; n từng mức. Tune không có nhãn thì
   không dựng hình giả hoặc gọi SQL class là difficulty.
3. **Chuyển đúng/sai**: ma trận 2×2 base đúng/sai × SFT đúng/sai, màu và annotation
   là số câu; gồm cả sửa đúng và sửa hỏng. Không vẽ thêm hình lặp bốn số đó.
4. Tùy chọn **một** hình theo length hoặc database nếu có câu hỏi cần giải thích;
   báo nhóm n=0 là không có dữ liệu, không vẽ 0% như kết quả thực.

Bảng cuối giữ config, N, tổng token, thời gian/VRAM/CU, checkpoint và CI. Không
lặp đúng cùng nội dung bằng bảng và chart chỉ để tăng số hình.

Tuân thủ [figures4papers](https://github.com/ChenLiu-1996/figures4papers): đọc
skill, design-theory, API và mẫu figure; xanh dương/xanh lá/đỏ/neutral, sans-serif
hỗ trợ tiếng Việt, bỏ spines trên/phải, count axes từ 0, label rõ. Xuất PNG 300
DPI và PDF vector, tên ổn định dưới `notebooks/results/figures/<run_id>/`, không
commit ảnh sinh ra. Notebook phải hiển thị ảnh inline và đóng figure. Chỉ claim
đã kiểm tra render sau khi thực sự tạo và xem nhãn/layout.

## 7. Kế hoạch chạy theo giai đoạn

Đã có `vits-train train|evaluate` và dispatcher `scripts/modal_train_job.py`;
lệnh ở README. Storage, app deploy và upload snapshot đã hoàn tất;
CPU preflight remote và GPU smoke vẫn phải đạt trước full training.

### Giai đoạn 1 — Preflight gói Việt và môi trường

Đầu vào là train/tune/index/metadata/manifest Việt hiện có, split chính thức,
SQLite nguồn, model/tokenizer revision. Không đóng gói lại từ gói nguồn QA để
đổi ngôn ngữ. Kiểm tra hash nguồn/code/DB và output; nếu code thay đổi thì dùng
producer/validator để đồng bộ, kiểm tra outputs không đổi ngoài dự kiến.

Kiểm tra đủ ID/roles/question/SQL/evidence provenance, exact system/user prompt
với inference Việt; 0 ID/DB giao train/tune, đủ tune. Dùng target để audit chứ
không chọn cột cho prompt. Kiểm tra prefix mask/EOS/length không truncate, dump
min/p50/p90/p95/p99/max và thresholds của đúng gói/stack đã pin. Chuẩn bị môi
trường train riêng, quyền đọc model, disk/RAM và nơi lưu checkpoint bền vững.

**Nghiệm thu:** 8.162 train, 551 tune đúng manifest hiện tại; 0 prompt mismatch,
0 target thiếu, 0 masked-all sample, 0 silent truncation; hash khớp. Nếu phải đổi
N/prompt vì lỗi thực, ghi lý do từng ID, xin chốt lại và tính lịch/token mới;
không dùng số của gói nguồn thay thế. Chưa đạt thì không full training.

### Giai đoạn 2 — Smoke 160 mẫu Việt

Sau khi được phép GPU: chọn 160 ID từ train, seed 42, phủ DB/class/length và bắt
buộc mẫu dài nhất. Lưu danh sách ID, không chọn toàn câu ngắn, không dùng dev.

- Decode mask 20 mẫu; in trainable names/count, base frozen; adapter gradient
  và update hữu hạn, weights thực sự thay đổi.
- Chạy tối đa 2 lượt trên 160 mẫu: dự kiến 20 update với effective batch 16,
  warmup smoke 2 update, save step 10/20; không dùng adapter smoke làm final.
- Đo fixed diagnostic batch eval-mode trước/sau; loss hữu hạn và có xu hướng
  học, không đòi mọi raw step đều giảm vì length/dropout noise.
- Forward/backward mẫu dài nhất; log peak VRAM/RAM và token/s theo length.
  OOM thì dừng, không bỏ mẫu gây OOM rồi coi smoke đạt.
- Save → process sạch reload → generate SQL với **câu hỏi Việt**, thực thi qua
  executor trên nhóm kiểm tra cố định train/tune; không dev, log cả lỗi.
- Thử resume checkpoint 10 để hoàn thành lịch 20 step; step/LR/data progress
  liên tục, không warmup lại; xác minh checksum bản lưu ngoài runtime.

**Nghiệm thu:** đúng mask/SQL/EOS, adapter có update, loss/norm hữu hạn và xu hướng
học trên fixed samples; 0 OOM/skip/truncation; checkpoint reload/resume được và
có SQL sau reload chạy được trên nhóm cố định. Smoke không chứng minh EX tốt hơn.

### Giai đoạn 3 — Base Việt và full baseline training

Chạy base NF4 chưa fine-tune trên đủ 551 tune Việt, matched prompt/metadata/
backend/generation. Lưu per-ID results và eval loss base; không dùng EX lịch sử
khác prompt làm đối chứng mới.

Khởi tạo adapter **mới** từ base, không tiếp tục smoke. Train tối đa 2 epoch theo
bảng; in schedule đã resolve, logs/eval/save theo lịch, đồng bộ ngoài runtime.
Không chạy đồng thời serving và train model trên một A100.

**Nghiệm thu:** đủ IDs qua từng epoch, log/save hoàn chỉnh, không skip/truncate
ngầm, không NaN/Inf/OOM chưa xử lý. Có thời gian/VRAM/throughput/CU thực đo. Chưa
hoàn tất không gọi là full completed; resume chỉ từ checkpoint hoàn chỉnh.

### Giai đoạn 4 — Chấm checkpoint trên tune Việt

Sau mỗi epoch: pause/free training resources nếu cần, reload checkpoint đã lưu,
sinh greedy đủ tune, chấm bằng evaluator chung. Giữ raw response, finish reason,
SQL/execution errors, paired comparisons và subgroup metrics.

**Nghiệm thu:** đủ 551 expected results, missing prediction tính sai; checkpoint
hash và effective config biết chắc; tune difficulty N/A. Chọn EX, không chọn
chỉ vì loss đẹp. Re-score để sửa lỗi hạ tầng không phải cớ sinh lại câu sai rồi
chọn đáp án tốt nhất.

### Giai đoạn 5 — Một vòng điều chỉnh nếu cần

Dùng logs/tune chọn một giả thuyết, một biến chính; run ID mới từ cùng base/seed,
giữ dữ liệu/prompt/evaluator. Ví dụ LR 1e-4 → 5e-5 nếu norm/EX regression cho thấy
update quá mạnh, không mặc định phải đổi.

**Nghiệm thu:** có giả thuyết, diff config và paired results; tối đa một run điều
chỉnh. Không có lý do thì bỏ qua. Thay dữ liệu/mục tiêu lớn cần kế hoạch mới,
không tự mở rộng hoặc chuyển ngôn ngữ để tìm điểm tốt hơn.

### Giai đoạn 6 — Chốt checkpoint

Chọn theo EX tune và tie-break đã định. Nếu SFT không tốt hơn base, báo kết quả
âm; không mở dev để tìm checkpoint.

**Nghiệm thu:** selection.json có ID/hash/step/EX/loss/lý do, reload từ bản sao
bền vững được, đóng băng dữ liệu/prompt/generation trước dev.

### Giai đoạn 7 — Dev tiếng Việt đúng một lần để báo cáo

Chỉ sau khi chốt và được phép: Qwen2.5-Coder-7B và SFT được chọn, mỗi cấu hình một
lần trên đủ 1.534 dev Việt, không lọc. Kiểm tra context hợp lệ trước nhưng không
xem EX để chỉnh cấu hình. Không lấy kết quả dev cũ khác prompt làm đối chứng.

**Nghiệm thu:** đủ mẫu số; báo EX tổng/difficulty/class/database, paired gains/
regressions, errors/truncation/gold errors và tài nguyên. Dù điểm thấp vẫn báo,
không quay lại chọn hyperparameter sau khi xem dev. exec_feedback về sau phải
được ghi là thí nghiệm inference riêng, không gộp vào SFT này.

## 8. Failure modes

| Triệu chứng | Nguyên nhân có thể | Bằng chứng cần xem | Hành động |
|---|---|---|---|
| OOM | Activation/logits mẫu dài, eval cache, server khác, fragmentation | Length/batch IDs, allocator/reserved/peak/NVML, phase | Dừng, giữ log, bỏ process thừa, kiểm tra SDPA/checkpointing/eval cache; batch 1 thì tăng accumulation không cứu peak. Nếu vẫn lỗi, chốt lại backend/tài nguyên; không tự cắt mẫu |
| NaN/Inf loss | Mask rỗng, dtype/kernel, LR cao, normalization sai | Label decode, supervised count, finite logits/norm, LR | Dừng ở checkpoint trước lỗi, sửa nguyên nhân; không lọc NaN khỏi log để che |
| Gradient explosion | LR/scaling cao, outlier, loss accumulation sai | Norm trước clip, loss sum/token count, length | Clip 1.0, kiểm tra scaling, thử LR thấp/warmup dài trong run có provenance |
| Label mask sai | Template thiếu generation markers, delimiter/substrings sai | Decode supervised tokens, counts theo ID | Chặn trước full run, dùng prefix boundary được assert, không train full prompt để né lỗi |
| Prompt train/inference khác | Sai lang, thiếu metadata, server template khác | Exact messages, template/code/source hashes | Luôn lang vi/metadata gói Việt; sửa và baseline lại matched, không gộp prompt khác |
| SQL bị cắt | Trainer default context 1024, sai EOS hoặc output budget hết | Length/EOS/labels, raw response/finish_reason | Fail preflight, chốt context; đổi generation budget phải đổi giống nhau cho base/SFT |
| Overfit | Quá nhiều epoch/capacity/LR, mẫu lặp | Train CE giảm, tune CE tăng, EX epoch 2 giảm | Chọn checkpoint sớm; điều chỉnh một biến nếu cần; không early-stop bằng dev |
| Loss giảm, EX không tăng | Teacher forcing không đo semantic correctness, lỗi JOIN/WHERE, format | Paired IDs/class/raw SQL/errors | Kiểm tra mask/config rồi phân tích lỗi; báo thật, không dùng string match thay EX |
| Executable rate giảm | Quên format/dialect, target bị cắt, LR cao | Syntax/schema errors, completion/EOS/labels | Reload/template smoke, chọn checkpoint hợp lệ trước; không dùng feedback trajectories để chữa ngoài phạm vi |
| Checkpoint không reload | Thiếu revision/tokenizer/state, lưu dở, quantization khác | Inventory/hash, adapter config, process sạch | Nạp checkpoint hoàn chỉnh; phân biệt adapter inference và state resume |
| Modal preemption/timeout/disconnect | Function 24 giờ, capacity hoặc terminal mất kết nối | Call ID, committed volumes, checkpoint/hash, persistence_failed | Tra job trước restart; resume state hoàn chỉnh, không auto retry hoặc tạo run mới khi checkpoint hỏng |
| Mẫu số giảm, EX tăng giả | Drop/filter ngầm, chỉ join successful IDs | Manifest expected vs seen IDs/results | Dừng publication; missing tính sai, không thu nhỏ denominator |
| Tự quay về ngôn ngữ khác | CLI default/caller còn sai, lấy nhầm source QA | lang/run_config, question field, data path/digest | Chặn preflight; lấy đúng gói Việt, không dùng số lượng/token của source QA làm số liệu train |

## 9. Những việc chưa đủ bằng chứng và giới hạn

1. **Throughput/cost full:** smoke đã đo peak allocated 20,83 GiB/reserved
   30,04 GiB, xử lý mẫu 13.440 token sau pad. Không ngoại suy thời gian/chi phí
   full từ 160 mẫu; CU/giờ Colab cũ không phải giá Modal hiện tại.
2. **Stack GPU:** NF4/bf16, adapter update và checkpoint đã smoke thật; recovery
   backup từ step 10 → 20 giữ LR/data cursor, 392 tensor LoRA thay đổi.
   Không khẳng định bit-identical trên mọi CUDA kernel.
3. **Chất lượng SFT:** chưa có EX Qwen2.5-Coder-7B/SFT full trên đủ 551 tune, chưa có
   adapter full hoặc kết quả dev. Tune loss smoke giảm và một SQL reload đúng
   không chứng minh EX toàn bộ tăng; không dùng kết quả lịch sử để thay thế.
4. **Chất lượng ngữ nghĩa:** thiếu 220 mô tả gốc, một số câu không có evidence;
   không chứng nhận mọi bản dịch/SQL đúng. Không bịa phần thiếu hoặc đổi dataset
   để che hạn chế.
5. **Difficulty:** chỉ dev có nhãn; tune N/A, không suy từ class/schema size.
6. **Độ ổn định thống kê:** một seed và một vòng điều chỉnh là khởi đầu có kiểm
   soát, không phải khảo sát tối ưu đầy đủ. Báo CI/paired results, không hứa tăng EX.
7. **Provenance sau sửa code:** package hash phải đi cùng code/template thực tế.
   Đồng bộ bằng producer/validator, không sửa hash bằng tay; bảng token này chỉ
   đúng khi messages/IDs không đổi hoặc đã audit lại đúng gói.
   QA v4 đã restore đủ thư mục và audit lại trên data root chính; không đổi
   ngôn ngữ training hoặc tự thêm 106 mẫu ngoài fit.

### Tài liệu kỹ thuật tham chiếu

- [PEFT 0.17.1: k-bit preparation/non-reentrant checkpointing](https://raw.githubusercontent.com/huggingface/peft/v0.17.1/src/peft/utils/other.py).
- [PEFT: quantization và k-bit preparation](https://huggingface.co/docs/peft/developer_guides/quantization).
- [Modal Volumes: commit/reload, v2 và phí storage](https://modal.com/docs/guide/volumes).
- [Modal long training: function timeout và detached/resumable work](https://modal.com/docs/examples/long-training).
- [Transformers bitsandbytes NF4/double quantization](https://huggingface.co/docs/transformers/v4.57.1/en/quantization/bitsandbytes).
- [Cosine/warmup scheduler](https://huggingface.co/docs/transformers/main_classes/optimizer_schedules).
- [PyTorch: serialization và weights_only](https://docs.pytorch.org/docs/main/notes/serialization).
- [Tokenizer Qwen đúng revision](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct/raw/c03e6d358207e414f1eca0bb1891e29f1db0e242/tokenizer_config.json).
- [Hugging Face: loss và gradient accumulation phải chuẩn hóa theo tokens](https://huggingface.co/blog/gradient_accumulation).
- [PyTorch CUDA: timing bất đồng bộ và allocated/reserved memory](https://docs.pytorch.org/docs/2.15/notes/cuda.html).
- [PEFT checkpoint format: adapter không chứa base weights](https://huggingface.co/docs/peft/developer_guides/checkpoint).
- [Accelerate: RNG/scaler và phục hồi DataLoader](https://huggingface.co/docs/accelerate/usage_guides/checkpoint).

[Checklist](checklist.md) ghi các bước thực sự đã hoàn tất. Không đánh dấu smoke,
train hay dev là xong chỉ vì đã có kế hoạch này.
