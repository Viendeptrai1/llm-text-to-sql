# SFT Qwen và Gemma trên ViBIRD

Kế hoạch cập nhật ngày 02/12/2026 trên nhánh `SFT-qwen-gemma`. Mục tiêu là đo mức cải thiện EX của từng mô hình sau SFT với cùng dữ liệu, siêu tham số và cách đánh giá.

## Workspace và notebook vận hành

Gemma chạy trên profile/workspace `ayaka-cursor4`, Qwen trên `huynghiem`, cùng environment `main`. Đã xác minh account thực tế; routing trong `model_workspaces` chỉ thay profile/workspace/environment. Các volume cùng tên thuộc hai account độc lập.

Hai mô hình đã được gửi chạy song song bằng script/CMD. [Notebook Gemma](gemma/finetune_gemma.ipynb) và [notebook Qwen](qwen/finetune_qwen.ipynb) vẫn chưa thực thi, cùng code và recipe; mỗi cell thao tác có `execute=False` để xem trước. Xem [plan Gemma](gemma/PLAN.md), [plan Qwen](qwen/PLAN.md).

Mốc kiểm tra **15:08 ngày 02/12/2026 (UTC+7)**: Gemma 937/1.022, Qwen 904/1.022; hai run đang ở epoch 2. Mỗi run có 19 checkpoint backup tới step 900. Tune loss đã được tính trong train; EX tune chưa chạy, chưa chọn checkpoint. [CHECKLIST.md](CHECKLIST.md) là nơi ghi bằng chứng và trạng thái còn chờ.

### Phạm vi lần chạy hiện tại

Chạy cả Gemma và Qwen full SFT rồi chọn checkpoint theo EX trên tune. Bỏ qua GPU smoke, thử adapter trước train và các lượt test GPU trước train. **Không chạy dev trong đợt này.** Chỉ mở giai đoạn dev khi có yêu cầu sau; lệnh `full` không yêu cầu kết quả smoke.

Các bước trong [RUN_TRAIN_AND_SELECT.md](RUN_TRAIN_AND_SELECT.md). Script giữ session, call ID, run ID và checkpoint được chọn riêng theo mô hình. Job cloud gửi bằng `.spawn()` tiếp tục khi laptop tắt. Bộ điều phối/chấm EX tune đang ở local, cần được khởi động lại khi mở laptop; không gửi lại `train` cho job đã có call ID.

Trước train vẫn cần bộ audit token trên đĩa, snapshot dữ liệu và source đã commit. Pipeline hiện kiểm tra receipt CPU preflight để gắn đúng source, recipe và dữ liệu vào run. Lượt train dùng A100-80GB. Sau train, chấm EX tune để chọn checkpoint dùng L40S, có chi phí inference riêng.

## Mô hình và dữ liệu

| Mô hình | Hugging Face ID | Revision cố định |
|---|---|---|
| Qwen2.5-Coder-7B | `Qwen/Qwen2.5-Coder-7B-Instruct` | `c03e6d358207e414f1eca0bb1891e29f1db0e242` |
| Gemma 4 E4B | `google/gemma-4-E4B-it` | `4ecc2ba63bcac23ba4a767fc87025b1450f84c9c` |

Dùng cùng 8.162 record train, 551 record tune và 1.534 record dev. Train cập nhật trọng số adapter. Tune theo dõi loss và chọn checkpoint. Dev đánh giá checkpoint đã chọn. Các tập được giữ theo ID và không chia lại.

Mỗi record SFT có ba message `system`, `user`, `assistant`. User chứa schema SQLite, mô tả cột, thông tin bổ sung và câu hỏi tiếng Việt. Assistant chứa SQL chuẩn trong khối mã. Mỗi mô hình áp dụng tokenizer và chat template riêng lên cùng record. Các file index giữ ID và cơ sở dữ liệu tương ứng.

Gói train/tune và gói dev được công bố riêng trên Kaggle. SQLite để chấm EX lấy từ nguồn BIRD tương ứng. Thông tin đường dẫn được ghi trong [README](README.md).

## Tham số chung

Recipe duy nhất là [shared_sft_lora_bf16.yaml](configs/shared_sft_lora_bf16.yaml). Chọn mô hình bằng `--model`. Đổi mô hình không thay đổi siêu tham số.

| Tham số | Giá trị |
|---|---|
| Train | Modal A100-80GB, một GPU, trọng số nền BF16 |
| LoRA | Rank 16, alpha 32, dropout 0,05, bias none |
| Module đích | q/k/v/o_proj và gate/up/down_proj trong decoder văn bản |
| Optimizer | AdamW, LR 0,0001, betas 0,9/0,999, epsilon 1e-8 |
| Regularization | Weight decay 0,01, gradient clipping 1,0 |
| Scheduler | Cosine, 0,5 cycle, warmup 3% = 31 bước |
| Epoch | 2 |
| Batch | Microbatch 1, tích lũy 16, một tiến trình |
| Số bước | 511 cập nhật/epoch, tổng 1.022. Nhóm cuối mỗi epoch có 2 record |
| Thứ tự mẫu | Xáo toàn bộ train mỗi epoch, data seed 42. Cùng thứ tự ID cho hai mô hình |
| Chuỗi | Tối đa 16.384 token, padding động bên phải, bội số 8, tắt packing |
| Bộ nhớ | Gradient checkpointing non-reentrant, SDPA cho decoder văn bản |
| Loss | NLL token đáp án, teacher forcing, label ignore -100, smoothing 0 |
| Log | Train mỗi bước, TensorBoard mỗi 10 bước, tune loss mỗi 100 bước và cuối epoch |
| Checkpoint | Lưu mỗi 50 bước, giữ riêng checkpoint 511 và 1.022, lưu optimizer/scheduler/RNG để resume |

Trong một nhóm cập nhật, loss bằng tổng NLL của các token đáp án chia cho tổng số token đáp án thực tế trong nhóm. Prompt và padding có nhãn -100. Dấu khối mã và token kết thúc lượt assistant được tính loss. Token sau kết thúc lượt được loại khỏi loss.

## Những điểm phụ thuộc kiến trúc

Các nhóm thư viện train được khóa trong `uv.lock`. Mỗi model có môi trường và app riêng, chạy qua cùng mã điều phối và phép tính loss.

| Thành phần train | Qwen | Gemma |
|---|---|---|
| Nhóm dependency | `train` | `train-gemma` |
| Python image Modal | 3.11 | 3.11 |
| Torch | 2.9.1 | 2.9.1 |
| Transformers | 4.57.6 | 5.24.1 |
| Tokenizers | 0.22.2 | 0.23.3 |
| PEFT | 0.17.1 | 0.22.0 |
| Accelerate | 1.11.0 | 1.16.0 |

Sự khác nhau về phiên bản thư viện cần được ghi trong báo cáo cùng siêu tham số chung. Khi có artifact GPU, ghi cả dtype của trọng số nền và adapter, số tham số trainable và lượng token đáp án thực tế.

Gemma dùng token kết thúc lượt `<turn|>` và chỉ gắn LoRA vào decoder văn bản. Các tháp ảnh/âm thanh được giữ cố định. Bộ tokenizer làm số token và số tham số adapter có thể khác giữa hai kiến trúc. Cần báo cáo số token được chấm và số tham số LoRA quan sát thực tế từ artifact của từng run.

Audit Qwen và ba file Gemma (`token_audit_gemma.json`, `train_token_lengths_gemma.jsonl`, `tune_token_lengths_gemma.jsonl`) đã được tạo/kiểm tra trên local với revision, template đã chốt. Snapshot `ayaka-cursor4` có cả hai audit; snapshot cũ `huynghiem` có audit Qwen, đã được CPU preflight xác minh cho run Qwen.

Đã tokenize đủ 8.162 train và 551 tune cho từng mô hình, kiểm tra mask, giải mã SQL và padding, không phát hiện lỗi. Độ dài lớn nhất sau padding: Qwen 13.440 train / 3.392 tune; Gemma 14.592 train / 3.856 tune, đều dưới context 16.384. Bộ audit Gemma chính thức đã được prepare xuất và kiểm chứng.

## Chọn checkpoint và đánh giá

Sau khi train, dùng cùng môi trường inference cho base và adapter của cả hai mô hình.

| Thành phần inference | Giá trị đã chốt |
|---|---|
| Nền tảng và GPU | Modal L40S |
| Image khai báo | Image chính thức `vllm/vllm-openai:v0.34.0`, cố định theo digest linux/amd64 |
| Engine | vLLM 0.34.0, BF16 |
| Chế độ so sánh | `SFT_COMPARISON=1`, context 16.384 |
| Request | Temperature 0, tối đa 1.024 token sinh, repetition penalty 1.0 |
| Prompt | Cùng nội dung câu hỏi/schema/mô tả cột, sample_rows 0 |
| Gemma thinking | `enable_thinking=false` |
| Chấm thực thi | Cùng SQLite, timeout SQL 30 giây |

Script chọn checkpoint đã in lệnh có `SFT_COMPARISON=1`. Nếu deploy thủ công thiếu cờ này, Gemma lấy context 8.192 từ registry. Kiểm tra lệnh server thực tế trước khi chấm tune/dev để xác nhận context 16.384 và BF16 cho cả hai.

Đã đặt rõ `extra_body.repetition_penalty=1.0` trong request Qwen và Gemma. Trước lần rà soát này, request chưa truyền giá trị đó, trong khi generation config nguồn Qwen đặt 1.1. Baseline của lần thí nghiệm mới được chấm lại với cấu hình request đã thống nhất. [Generation config tại revision Qwen đã chốt](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct/blob/c03e6d358207e414f1eca0bb1891e29f1db0e242/generation_config.json)

App inference dùng image chính thức v0.34.0 với digest `sha256:cf5b2fdd087eb4f6d261736967cc5cde974bd22ff4df50365f8fa419b6b4c484`. Metadata image phát hành ghi CUDA 13.0.2. Việc cố định digest giữ cùng bộ dependency cho các lượt chấm base/adapter của cả hai mô hình. Image train vẫn dùng dependency đã khóa riêng trong `uv.lock`. [Metadata image phát hành](https://hub.docker.com/v2/repositories/vllm/vllm-openai/tags/v0.34.0)

Đã đối chiếu tài liệu Modal hiện hành về host driver và tương thích CUDA 12.x/13.x. CUDA 13.0.2 của image inference nằm trong dải được hỗ trợ. Driver/GPU quan sát thực tế vẫn được ghi khi container chạy. [Tài liệu CUDA của Modal](https://modal.com/docs/guide/cuda)

Khi container inference khởi động, app ghi phiên bản vLLM/Torch/Transformers/Tokenizers cùng lệnh server vào log và `/adapters/.runtime/<app_name>.json`. Thu artifact này và GPU/driver thực tế khi đánh giá để bổ sung báo cáo. Cache Hugging Face dùng lại volume `vits-sft-hf-cache` từ bước train. Seed inference được đặt rõ 42, mode so sánh chặn các override có thể làm lệch flag registry hoặc rank LoRA.

Trên tune, chấm checkpoint 511/1.022. EX base trên tune là tùy chọn để đối chiếu. Chọn checkpoint sau SFT có EX cao nhất, hòa thì chọn bước sớm hơn. Train BF16 theo dõi tune loss và lưu checkpoint. EX dùng luồng vLLM sau train.

Dev chỉ là kế hoạch cho đợt sau, hiện không chạy. Khi có yêu cầu mở giai đoạn đó, cần kiểm tra context và chấm đủ 1.534 ID cho base/adapter, ghi số câu đúng và mức tăng EX. Mốc 45,89% và 54,11% là kết quả lịch sử, không được gán thành kết quả của các run mới.

Script `scripts/select_sft_checkpoint.py` in lệnh theo model/run ID và tổng hợp kết quả tune. Tổng hợp yêu cầu đủ hai checkpoint, mỗi lượt đủ 551 ID, cùng prompt và timeout. Tag chứa run ID để tránh trộn kết quả giữa các lần train. Thêm `--selected-step` vào lệnh `plan` để in lệnh chấm base và checkpoint đã chọn trên dev.

## Trình tự triển khai

1. Hoàn tất code, config, kiểm tra local và rà soát thay đổi.
2. Tạo audit Gemma, xác minh cùng ID train/tune và giới hạn token của cả hai tokenizer. Chuẩn bị snapshot dữ liệu có SQLite và đủ audit.
3. Khi bắt đầu giai đoạn Modal, hoàn tất CPU preflight. GPU smoke và kiểm tra adapter trước full là tùy chọn, đã bỏ qua trong lần chạy sắp tới.
4. Chuẩn bị inference L40S cho lượt chọn checkpoint sau train.
5. Chạy đủ hai epoch cho từng mô hình, chấm tune và chọn checkpoint theo quy tắc chung.
6. Ghi bảng EX tune, artifact, config và phiên bản thư viện; sao lưu selection local. Dev không nằm trong chuỗi thực thi đợt này.

Tiến trình và bằng chứng xác nhận nằm trong [CHECKLIST](CHECKLIST.md).

## Kết quả rà soát trước SFT ngày 02/12/2026

Siêu tham số train của hai mô hình khớp nhau sau khi resolve cùng recipe. Lịch tính được là 511 bước/epoch, 1.022 bước tổng, warmup 31. Request inference đã khớp temperature, ngân sách token và repetition penalty. Lượt test liên quan gần nhất đạt 75 test, Ruff đạt.

Các mục rà soát đã hoàn tất và phần còn chờ được tách như sau; bằng chứng chi tiết trong CHECKLIST.

- Đã tạo/kiểm tra audit Gemma, cùng ID train/tune, đúng revision/template; prompt được mask, turn-end được tính loss, không cắt chuỗi.
- Đã kiểm tra độ dài train/tune và ngân sách prompt cộng 1.024 token sinh. Audit Qwen ghi max train 13.435 token trước padding. Prompt dev chỉ cần kiểm tra khi mở giai đoạn dev ở đợt sau.
- GPU smoke và thử adapter trước full đã được bỏ qua theo yêu cầu. Run thật đã có log VRAM, loss và backup checkpoint; chưa thử resume GPU.
- Khi chấm tune sau train, kiểm tra model revision, adapter hash, context, dtype và request trên vLLM L40S.
- Image inference đã cố định theo digest. Khi chạy thật, thu artifact phiên bản runtime để đối chiếu các lượt base/adapter.

## Rà soát script trước lần chạy thực tế

Đã sửa và kiểm chứng local các điểm sau.

- Loại mục `sqlglot` bị lặp trong dependency. Lock vẫn hợp lệ.
- `prepare` chuẩn bị đủ audit của cả Qwen/Gemma cho snapshot dùng chung, kiểm tra revision, phiên bản tokenizer và hash file độ dài trước upload.
- Session gắn với profile, environment, snapshot, commit và nguồn recipe. `train` từ chối cấu hình/source thay đổi sau prepare. Khóa session và cờ gửi job ngăn submit trùng khi terminal bị ngắt. Có thể khôi phục bằng `result --call-id`.
- Hash recipe/registry/lock lấy từ blob Git sẽ được deploy, tránh lệch LF/CRLF trên Windows. `.gitattributes` giữ nguyên byte của split/review JSON đã được manifest đóng băng, để source archive trên Linux khớp đầu vào dữ liệu.
- Publisher xuất archive với EOL xác định. Deploy xây image từ bản archive giải nén vào thư mục tạm, nên hash của lock/config/bootstrap khớp source được gửi tới Modal, kể cả khi checkout local là CRLF.
- Kết quả hoàn tất phải thuộc đúng model/run và có 1.022 cập nhật. Trước inference, kiểm tra adapter đúng base revision, rank/alpha/dropout và phạm vi module, ghi hash adapter vào session.
- Trước chấm tune, đọc model cards để xác nhận đúng base, context 16.384 và đường dẫn checkpoint của run hiện tại. Đọc model cards là kiểm tra metadata phục vụ, không sinh SQL smoke.
- Sau chọn checkpoint thành công, dừng app inference với `--yes`. Action `stop` hoạt động cả khi dữ liệu local hoặc session không còn.

Dataset plan local đạt READY, snapshot `867e5303a18397c9a3eb239a111e48f2d0e59eb4dfbe711ffcb6329167e5fda2`, khoảng 32,53 GB. Audit Qwen/Gemma đã có trên local. Toàn bộ 8.713 prompt train/tune dựng lại khớp nguyên nội dung đã đóng băng. CPU preflight cho các commit đã gửi của cả hai run đều đạt.

Đã kiểm tra mô phỏng pipeline và CMD preview, rồi deploy/preflight/full train thật trên hai account. Trường hợp lỗi checkpoint đầu tiên của Gemma đã sửa và có run mới; không trộn run lỗi với run đang chạy. Bộ điều phối đã được bật lại sau khi laptop mở, chờ đúng call ID cũ để chấm EX tune sau train.

Đã có log GPU và backup checkpoint thật. Chưa hoàn tất hai epoch/chấm EX tune/chọn checkpoint ở mốc ghi nhận trên. GPU smoke cố ý bỏ qua, dev không chạy. Đánh dấu hoàn tất từng mục theo artifact trong CHECKLIST, không suy ra kết quả EX từ tune loss.

## Lưu số liệu quá trình SFT

Hai mô hình dùng cùng cơ chế logging: JSONL mỗi optimizer update, tune loss trước train/mỗi 100 update/cuối epoch, TensorBoard, cấu hình và môi trường thực tế, checkpoint đầy đủ trạng thái resume cùng backup riêng. Mỗi attempt được xuất thêm CSV và summary theo token khi đóng. `result` lưu bản trả về training local; `select` lưu EX tune và checkpoint được chọn riêng. Danh mục file, tần suất commit và lệnh tải được chốt trong [LOGGING.md](LOGGING.md).

## Rà soát inference sau train

Xem [INFERENCE_REVIEW.md](INFERENCE_REVIEW.md) (02/12/2026): điều kiện so sánh EX, ảnh hưởng của GPU/batching, lỗi selector đã sửa và kiểm tra endpoint còn chờ.

Đã hoàn tất train và EX tune: [EX_TUNE_RESULTS.md](EX_TUNE_RESULTS.md). Qwen chọn checkpoint 511 (64,25%), Gemma chọn 1.022 (58,98%). Hai app inference đã dừng, dev chưa chạy. Các lượt mới tách `--workers 16` cho sinh SQL và `--eval-workers 1` cho SQLite; khi chạy hai model đồng thời cần tránh chồng các lượt chấm CPU nặng.
