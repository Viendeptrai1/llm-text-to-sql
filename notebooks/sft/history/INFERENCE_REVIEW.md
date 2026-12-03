# Rà soát inference và chấm EX — 02/12/2026

**Audit input bổ sung:** đã tìm được sai khác một dấu cách cuối system do vLLM tự chuyển Gemma content thành danh sách khối văn bản. Đã cố định `--chat-template-content-format string` cho chế độ so sánh SFT và xác minh 551/551 prompt khớp token ID bằng CPU trong image thật. Xem [GEMMA_SFT_AUDIT.md](../gemma/GEMMA_SFT_AUDIT.md). Chưa sinh lại SQL trên GPU sau sửa; không coi đây là nguyên nhân EX đã được chứng minh.

**Cập nhật sau thực thi:** đã hoàn tất bốn lượt EX tune và chọn checkpoint; runtime đã nạp/sinh SQL thành công. Xem [EX_TUNE_RESULTS.md](EX_TUNE_RESULTS.md). Trạng thái 16:08 dưới đây là lịch sử. SFT mới đặt `--eval-workers 1` cho SQLite, giữ 16 workers cho request inference; lượt hiện tại đã chấm lại toàn bộ prediction tuần tự để xử lý một gold SQL timeout.

Rà soát code/config local; chưa xác nhận runtime inference đã nạp và sinh SQL thành công. Lần đọc trạng thái điều phối lúc khoảng 16:08 (UTC+7), cả hai model báo `failed` ở giai đoạn chuẩn bị inference. Không xem đây là kết quả EX hoặc lỗi trọng số SFT. Dev không được chạy trong đợt này.

## Cấu hình đã đối chiếu

| Thành phần | Qwen2.5-Coder-7B và Gemma 4 E4B |
|---|---|
| GPU train / inference | A100-80GB / L40S |
| Dtype inference | BF16, không INT4/INT8 |
| Base weights | HF revision cố định theo `configs/model_registry.yaml` |
| Adapter | Checkpoint 511 và 1.022 của đúng model/run; kiểm tra config và lưu hash hai file adapter khi chuẩn bị |
| Context ở chế độ so sánh | 16.384; phải có `SFT_COMPARISON=1` |
| Sinh SQL | Temperature 0, max_tokens 1.024, repetition_penalty 1.0; seed server 42 |
| Thinking Gemma | `enable_thinking=false` |
| Inference engine | Image vLLM 0.34.0 cố định digest trong `modal_apps/serve_inference.py` |
| Prompt | Câu hỏi tiếng Việt, schema, mô tả cột; `sample_rows=0`; lưu hash prompt |
| Song song phía client | 16 workers |
| Chấm | Toàn bộ 551 ID tune; cùng SQLite và timeout SQL 30 giây |
| Chọn checkpoint | Số câu đúng cao nhất; hòa chọn checkpoint sớm hơn |

Gemma có context mặc định 8.192 trong registry, nhưng chế độ so sánh SFT ghi đè thành 16.384. Không deploy thủ công thiếu cờ so sánh. Các tham số phục vụ như KV cache/batching của hai kiến trúc khác nhau; cùng ngân sách token không có nghĩa kernel hoặc cách batching giống nhau.

## Khác GPU có làm sai điểm không?

Train trên A100 rồi inference trên L40S không tự làm mất hiệu lực checkpoint. Cần nạp đúng base revision và adapter, giữ BF16 cùng cấu hình sinh. GPU dùng để sinh SQL; bộ chấm thực thi SQL trên SQLite ở CPU. Với cùng SQL và cùng dữ liệu, việc dùng GPU nào để sinh trước đó không phải đầu vào của bộ so sánh kết quả thực thi.

Tuy nhiên, sai số số thực, kernel và cách ghép request thành batch có thể làm logits khác nhau. Token có xác suất gần nhau có thể đổi lựa chọn, kéo theo SQL và EX khác nhau. Temperature 0 và seed 42 không bảo đảm SQL giống tuyệt đối giữa các GPU, phiên bản engine hoặc lịch batching. Cấu hình hiện tại chưa bật batch invariance. [Tài liệu tái lập vLLM](https://docs.vllm.ai/en/stable/usage/reproducibility/), [batch invariance](https://docs.vllm.ai/en/stable/features/batch_invariance/).

Để so sánh base với SFT, dùng cùng loại GPU L40S, image/dtype, revision, tokenizer/template, prompt, ngân sách sinh, dữ liệu và bộ chấm. Các số dev lịch sử 45,89% và 54,11% vẫn là kết quả người dùng cung cấp; chỉ kết luận mức tăng do SFT khi đã đối chiếu điều kiện đánh giá. Chuyển account không tự thay đổi phép tính, nhưng cần chuyển đủ artifact và giữ môi trường tương ứng.

## Kiểm tra khi endpoint thực sự chạy

- [ ] Thu artifact `/adapters/.runtime/<app_name>.json`, GPU/driver và log lệnh server; đối chiếu image, dtype, context, revision, phiên bản thư viện thực tế.
- [ ] Xác minh adapter ứng với đúng model/run/checkpoint và file hash đã lưu. Model card endpoint chỉ xác nhận metadata phục vụ, không chứng thực byte trọng số đã nạp.
- [ ] Đối chiếu tokenizer/chat template thực tế với audit SFT, đặc biệt turn-end và chế độ không thinking của Gemma. Kiểm tra prompt cùng nội dung không thay thế kiểm tra token/template trên runtime.
- [ ] Kiểm tra `finish_reason=length`, SQL rỗng, lỗi API, request timeout và prompt vượt context. Không xem lỗi hạ tầng như bằng chứng model kém; lưu bằng chứng và xử lý theo cùng quy tắc cho hai checkpoint.
- [ ] Chỉ công bố EX cuối khi đủ đúng 551 ID, không thiếu/trùng dự đoán và không có lỗi chạy SQL chuẩn. Giữ nguyên mẫu lỗi SQL do model sinh trong mẫu số.
- [ ] Giữ predictions, results từng câu, metrics, run_config, cấu hình runtime và `selection.json`; sao lưu kết quả local. Không gộp kết quả từ endpoint/cấu hình khác nhau vào cùng một lượt chấm.

Mỗi câu đúng trên 551 câu tương ứng khoảng 0,1815 điểm phần trăm EX. Không suy ra mức nhiễu giữa GPU khi chưa có phép đo lặp cùng checkpoint.

## Sửa lỗi phát hiện trong lượt rà soát

`scripts/select_sft_checkpoint.py` đã được sửa để đọc trường `correct` do evaluator thực tế ghi, chấp nhận EX làm tròn hai chữ số, chọn theo số câu đúng nguyên, từ chối lỗi SQL chuẩn và định tuyến lệnh Qwen sang workspace `huynghiem` thay vì profile mặc định của Gemma. Trường `ex` kiểu boolean cũ vẫn được hỗ trợ khi nhất quán.

Kiểm tra local: 32 test selector/inference setup/pipeline đạt; Ruff đạt. Các sửa đổi này không thay loss, trọng số, GPU hay cấu hình sinh, và không khởi chạy thêm job Modal trong lượt rà soát này. Kiểm tra local không xác nhận tính tương đương số học của runtime GPU.
