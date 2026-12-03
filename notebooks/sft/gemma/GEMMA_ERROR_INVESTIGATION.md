# Điều tra lỗi Gemma sau SFT — 02/12/2026

## Điều đã xác minh và điều chưa kết luận được

Nguyên nhân trực tiếp ở các câu đã chạy kiểm chứng là **SQL sai ngữ nghĩa**: nối nhầm quan hệ, chọn nhầm cột, đổi tập dùng làm mẫu số, đảo chiều sắp xếp, dùng công thức sai hoặc đổi literal. Có câu vẫn chạy bình thường nhưng trả kết quả khác yêu cầu. Chưa có bằng chứng rằng toàn bộ vấn đề do GPU, adapter không được nạp, loss tính sai, hay chỉ do dấu cách trong prompt.

Chưa xác định được một nguyên nhân huấn luyện duy nhất gây ra các lỗi này. Log có dấu hiệu khớp train quá mức; sai khác định dạng prompt đã được tái hiện và sửa. Hai điểm đó là những giả thuyết cần thí nghiệm đối chứng, không phải kết luận nhân quả đã được chứng minh.

Đợt này chỉ phân tích dữ liệu, chạy một số SELECT nhỏ trên SQLite ở chế độ chỉ đọc, và kiểm tra bộ nạp adapter trên CPU. Không khởi chạy GPU, retrain, đổi recipe hoặc chọn lại checkpoint.

## Phạm vi và tình trạng kết quả

Gemma run `20261202T001935085687Z-1abe9041a64a42a787c13f63c2837c8c`, checkpoint đã chọn bằng tune là 1.022. Đối chiếu đủ 1.534 ID dev của base và SFT; prompt, dữ liệu và bộ chấm của hai lượt này giống nhau.

**Các thống kê dưới đây lấy từ score đang lưu.** Lượt chạy lại ba prediction từng timeout của Gemma base với SQL không deadline vẫn đang chạy riêng. Không lấy số cũ làm bảng EX cuối theo chính sách mới; xem [DEV_RESULTS.md](../history/DEV_RESULTS.md#lịch-sử-chính-sách-chấm). Không sửa SQL hoặc loại ID trong cuộc điều tra này.

## Sai ở đâu?

| Nhóm kết quả | Base | Sau SFT |
|---|---:|---:|
| Đúng EX | 835 | 845 |
| SQL chạy được nhưng kết quả khác gold | 616 | 626 |
| Cột không tồn tại hoặc alias trỏ nhầm bảng | 54 | 56 |
| Lỗi cú pháp | 19 | 7 |
| Lỗi thực thi khác | 6 | 0 |
| Bảng không tồn tại | 1 | 0 |
| Prediction timeout, đang chờ chạy không deadline | 3 | 0 |
| Tổng | 1.534 | 1.534 |

626/689 câu sai sau SFT, khoảng **90,9%**, vẫn thực thi được. Vì vậy, việc chỉ bảo đảm SQL hợp lệ chưa giải quyết phần lớn lỗi EX. Tỷ lệ đúng trong số các SQL chạy được gần như không đổi: 835/1.451 = 57,55% ở base và 845/1.471 = 57,44% sau SFT. Đây là thống kê mô tả, không phải một chỉ số thay thế EX.

Trong 138 câu base đúng nhưng SFT sai, 120 câu sai kết quả, 17 câu lỗi cột/alias và một câu lỗi cú pháp. SFT đồng thời sửa được 148 câu sai của base; mức tăng ròng đang quan sát là 10 câu.

Cả 1.534 call của mỗi cấu hình Gemma đều kết thúc `stop`, không có `length`. Chưa có dấu hiệu lỗi do cắt output ở các call này. Các nhóm độ dài prompt không cho thấy suy giảm tăng đều theo độ dài: chênh số câu đúng ở bốn nhóm tăng dần độ dài lần lượt +4, −10, +7, +9. Phân nhóm có thể bị ảnh hưởng bởi database, nên không diễn giải thành tác động nhân quả của độ dài.

## Bảy trường hợp chạy lại trên SQLite thật

Đã thực thi nguyên SQL gold, base và SFT của bảy ID dưới đây bằng SQLite chỉ đọc, không timeout và không viết lại SQL. Base đều khớp gold; SFT đều không khớp.

| ID dev | Yêu cầu / lỗi trực tiếp | Gold và base | Sau SFT |
|---|---|---|---|
| 00141 | Đếm tài khoản tại Pisek. SFT đi qua `disp → client` và lọc quận của khách hàng thay vì quận của tài khoản | 46 | 60 |
| 00124 | ID tài khoản, quận và vùng cho khoản vay > 300.000. SFT nối `loan.account_id = district.district_id`, bỏ bảng `account` | 82 dòng | 1 dòng, sai cả địa danh |
| 00156 | Tỷ lệ thẻ Gold phát hành trước 1998. Evidence yêu cầu chia cho **tất cả thẻ**; SFT đưa điều kiện thời gian vào WHERE, làm mẫu số chỉ còn thẻ trước 1998 | 3,9238% | 7,9007% |
| 00190 | Khách hàng nữ lớn tuổi nhất. SFT đổi ngày sinh `ASC` thành `DESC` | account 1743 | account 2836 |
| 00195 | Tính tuổi. SFT dùng `365 - strftime('%J', birth_date)` | Ví dụ tuổi 91 | Ví dụ −2.427.726,5 |
| 00113 | Hỏi district, evidence ghi rõ `A2`. SFT chọn `A3`, tức region | Tachov | west Bohemia |
| 00607 | Lọc thời điểm nhận badge. SFT bỏ `.0` khỏi literal ngày giờ được lưu dạng text | 13 dòng | 0 dòng |

Các ví dụ có evidence rõ như 00113 và 00156 vẫn bị làm sai. Đây không phải trường hợp model chỉ viết SQL khác hình thức mà vẫn trả cùng kết quả. Riêng cách viết khác nhưng cùng kết quả được bộ chấm EX chấp nhận.

Đối chiếu AST trên toàn bộ 138 câu hồi quy: 71 câu thay đổi danh sách bảng, 51 câu thay đổi số JOIN, 31 câu thay đổi loại/số phép tổng hợp, 29 câu thay đổi literal chuỗi. **Các nhóm chồng lấp và chỉ là tín hiệu cấu trúc**; viết lại SQL tương đương cũng có thể thay những đặc điểm này. Không coi các con số AST là số lỗi nguyên nhân đã được gán nhãn thủ công.

## Có phải adapter hoặc kiểu số bị sai?

Đã dùng đúng image vLLM 0.34.0 đã phục vụ, trên CPU, lấy kiến trúc thực tế `Gemma4ForConditionalGeneration` và mapper của lớp đó để nạp cả hai adapter.

| Kiểm tra | Checkpoint 511 | Checkpoint 1.022 |
|---|---:|---:|
| Module LoRA mong đợi / nạp được | 258 / 258 | 258 / 258 |
| Thiếu / thừa module sau mapping | 0 / 0 | 0 / 0 |
| Mọi tensor hữu hạn và không toàn số 0 | Đạt | Đạt |
| Rank / alpha | 16 / 32 | 16 / 32 |
| Sai số L2 tương đối khi cast file F32 → BF16 | 0,1708% | 0,1703% |

Trong phép kiểm tra CPU, chỉ tắt `PIN_MEMORY` trong module loader vì máy CPU không có driver NVIDIA; không thay tensor, quy tắc ánh xạ tên hoặc code phục vụ. Lần thử đầu thất bại ở bước pin CUDA host memory là hạn chế của phép kiểm tra CPU, không phải lỗi của run train hoặc endpoint đã chạy.

Đây là bằng chứng mạnh hơn việc chỉ nhìn tên model trên endpoint, nhưng vẫn **không chứng minh toàn bộ phép forward của vLLM giống Transformers + PEFT**. Chưa so logits hoặc sinh SQL đối chứng giữa hai backend.

Các lỗi upstream đã đối chiếu:

- [Gemma4 module alias có thể reset LoRA](https://github.com/vllm-project/vllm/pull/39816): mã `model_manager.py` lấy trực tiếp từ image hiện tại có xử lý tái sử dụng wrapper theo `id(module)`, tránh đăng ký lại alias rồi reset. SFT và base cũng có SQL khác nhau ở 1.244/1.534 ID, không phù hợp với hiện tượng adapter hoàn toàn không tác dụng. Điều này không loại trừ mọi lỗi runtime khác.
- [LoRA K=V không được áp đúng](https://github.com/vllm-project/vllm/issues/66902): E4B revision đang dùng có `attention_k_eq_v=false`, nên điều kiện gây lỗi được mô tả không áp dụng. Model cũng có `enable_moe_block=false`; không lấy lỗi expert-LoRA của bản MoE để kết luận cho E4B.

Sai số cast nhỏ không tự chứng minh SQL phải giống nhau: quyết định greedy ở token có logits sát nhau vẫn có thể đổi. Không quy kết hay loại trừ tác động EX chỉ từ norm của trọng số.

## Có dấu hiệu train hỏng hoặc loss bất thường không?

Đã đọc đủ 1.022 dòng update của run Gemma thành công:

- 0 NaN/Inf ở gradient norm; 0 OOM; 0 update bị bỏ qua.
- Gradient norm trước clip: median 0,3479; p95 0,5480; lớn nhất 2,6376. Có 24 update được clip tại ngưỡng 1,0.
- Không thấy hiện tượng gradient nổ hàng trăm/hàng nghìn trong log này. Không gán hiện tượng từ một báo cáo về Gemma 31B cho E4B khi số liệu thực tế khác.
- Train NLL epoch 1 → 2 giảm 0,1531 → 0,0915. Tune NLL thấp nhất 0,1739 tại step 300, rồi 0,1753 tại 511 và 0,1917 tại 1.022.

Đây là **dấu hiệu có thể khớp train quá mức**. Cùng LR 1e-4 và hai epoch với Qwen giúp giữ recipe chung, nhưng không chứng minh đây là cấu hình tốt nhất cho Gemma. Chưa có thí nghiệm LR/epoch đối chứng để gọi LR hiện tại là nguyên nhân đã xác nhận.

**Đối chiếu Qwen sau phản biện của người dùng:** hiện tượng tune NLL tăng về cuối xuất hiện ở cả hai model, với mức tăng tương đối gần nhau. Vì vậy, không dùng riêng hiện tượng này để giải thích vì sao mức tăng EX của Gemma nhỏ hơn Qwen.

| Model | Tune NLL thấp nhất đã đo | Cuối epoch 1 | Cuối epoch 2 | Tăng từ mức thấp nhất đến cuối train |
|---|---:|---:|---:|---:|
| Qwen | 0,113434 tại step 100 | 0,115668 | 0,125613 | 10,74% |
| Gemma | 0,173936 tại step 300 | 0,175254 | 0,191720 | 10,22% |

Mỗi mức tăng trên được tính trong chính model đó. Không so trực tiếp trị tuyệt đối NLL giữa hai model để xếp hạng, vì tokenizer và đơn vị token khác nhau. Dấu hiệu này chỉ cảnh báo rằng train loss tốt hơn về cuối không đồng nghĩa tune NLL tốt hơn; nó không xác định nguyên nhân riêng của Gemma và cũng không tự dự đoán EX.

Tune EX checkpoint 1.022 vẫn cao hơn 511 (58,98% so với 56,62%), nên không suy từ tune NLL rằng phải đổi checkpoint về 511 hoặc 300. Chưa đo EX 300; không dùng dev để chọn lại checkpoint.

Loss SFT hiện tại chấm xác suất token SQL chuẩn dưới teacher forcing, lấy trung bình theo số token đáp án. Nó không chạy SQL tự sinh để thưởng/phạt ngay trong train. Một lựa chọn sai ở khóa JOIN, cột SELECT hoặc điều kiện mẫu số có thể làm cả câu trượt EX, dù nhiều token SQL khác có xác suất tốt. Vì vậy, loss giảm không bảo đảm EX tăng tương ứng; điều này không tự chứng minh cross-entropy bị cài sai hoặc cần chuyển ngay sang RL.

## Dữ liệu có khác phân phối không?

Fit SFT gồm 8.162 mẫu/62 database; tune 551 mẫu/7 database; dev 1.534 mẫu/11 database riêng. Đây là chủ đích đánh giá khả năng dùng schema mới.

Theo loại SQL được gán sẵn trong ViBIRD, TV giữa fit SFT và dev khoảng 3,42%, tune và dev khoảng 4,89%. Không có bằng chứng về một chênh lệch lớn của riêng tỷ lệ nhóm SQL giải thích toàn bộ mức tăng thấp.

Nguồn dịch khác nhau: fit có 4.934 OSS, 2.045 GPT, 1.183 human; tune có 207 OSS, 216 GPT, 128 human; dev toàn bộ 1.534 OSS. Đây là một khác biệt phân phối có thật nhưng chưa có thí nghiệm chứng minh nó gây lỗi Gemma. Trường difficulty của train/tune là `null` trong nguồn, nên không thể dùng trường này để khẳng định đã cân bằng độ khó với dev.

## Thứ tự kiểm chứng tiếp theo

1. Giữ nguyên checkpoint 1.022; so cùng token đầu vào trên Transformers + PEFT và vLLM để kiểm tra runtime. Dùng một danh sách tune cố định, greedy/BF16/cùng ngân sách token. Chỉ nhìn endpoint model card hoặc loader thành công chưa thay thế được bước này.
2. Trong cùng backend vLLM, đối chiếu token prompt cũ với prompt đã sửa để đo tác động dấu cách. Input phải được kiểm chứng bằng token ID. Nếu có thay đổi vài câu, chưa suy ra mức tăng EX của toàn bộ tune/dev.
3. Khi runtime đã được kiểm chứng, mới thử LR/epoch/checkpoint sớm hơn trên tune. Giữ dev cho báo cáo kết quả; không chọn cấu hình chỉ vì sửa được các ID dev đang xem.

Các bước đối chứng cần sinh mới chưa được chạy trong lượt này; không phát sinh GPU. Vì chưa có chúng, kết luận hiện tại là **lỗi ngữ nghĩa/grounding đã được xác nhận, có dấu hiệu overfit và có một sai khác prompt đã sửa; nguyên nhân huấn luyện hoặc runtime cuối cùng chưa được chốt**. Không nên retrain ngay chỉ dựa trên giả thuyết.

## Nơi lưu bằng chứng

`outputs/training/gemma_error_investigation/` chứa:

- `errors.json`: đủ 689 câu sai và 138 câu hồi quy, SQL gold/base/SFT, lỗi thực thi, tín hiệu AST.
- `verified_examples.json`: kết quả SQLite thật của bảy ví dụ; SQL giữ nguyên.
- `adapter_loader_cpu.json`: kiến trúc, mapper, module đã nạp và mã kích hoạt lấy từ image thực tế.
- `check_adapter_cpu.py`: mã chạy kiểm tra loader, không khai báo GPU và không tạo engine.
- `gradient_audit.json`, `data_distributions.json`, `prompt_length_bins.json`: thống kê log, phân phối và độ dài.

Đối chiếu prompt/token trước đó ở [GEMMA_SFT_AUDIT.md](GEMMA_SFT_AUDIT.md). Không sửa bất kỳ prediction hay metric gốc nào trong đợt điều tra này.
