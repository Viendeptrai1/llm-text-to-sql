# Chạy lại Gemma base trên dev — 03/12/2026

Đã sinh mới đủ 1.534 SQL bằng `google/gemma-4-E4B-it`, revision
`4ecc2ba63bcac23ba4a767fc87025b1450f84c9c`. Không nạp hay áp dụng adapter,
không gắn volume adapter. GPU đã dừng, app `ap-ezRvWAShfddTBl9zfkpA0x`,
0 task. Account `ayaka-cursor4` chạm spend limit nên dùng `huynghiem/main`
theo phương án dự phòng đã được cho phép.

**Đã chốt: 834/1.534 câu đúng, EX 54,37%.**
1.533 câu được chấm bằng thực thi mới. Câu `bird-dev-00524` được dừng và tính
sai theo yêu cầu rõ ràng của người dùng sau nhiều giờ chạy; không loại khỏi
mẫu số. Đây là quyết định thủ công, không phải lỗi SQL đã được SQLite xác nhận.
Các câu khác không đặt deadline SQL. Không còn tác vụ CPU/GPU đang chấm lượt này.
Quyết định và nguồn kiểm chứng gold nằm trong `user_cancellation.json` và dòng
kết quả tương ứng; không tạo giả thời gian chạy hoặc trạng thái thực thi SQL.

Gemma SFT alpha 32 đạt 838/1.534 (54,63%); SFT alpha 16 đạt 877/1.534 (57,17%)
với cùng prompt/batch. Base chạy lại đạt 834/1.534 (54,37%).

Kiểm tra đã qua: đủ 1.534 ID/11 database, không trùng ID/database với train/tune,
toàn bộ prompt khớp token với phép chạy SFT mới, không cắt prompt, thay gold
bằng sentinel không làm thay đổi prompt. Chỉ một SQL zero-shot mỗi câu;
không few-shot, không phản hồi thực thi. 64 test core/SQL timeout policy đều qua.
Đây là kiểm tra luồng dữ liệu của dự án; không chứng minh được dữ liệu tiền
huấn luyện của nhà cung cấp không chứa benchmark.

BF16/L40S, vLLM 0.34.0 pinned image, batch 32, seed 42, greedy,
repetition penalty 1, context 16.384, output tối đa 1.024 token.
“Base” là bản instruct gốc `-it`, chưa SFT bằng gói ViBIRD của dự án.

Chứng cứ: `outputs/training/gemma_base_dev_recheck/`.
`inference.jsonl` đã đầy đủ; `scores.jsonl` được nối thêm sau mỗi câu chấm xong.
Lượt này đã chốt theo quyết định thủ công; không chạy lại `score.py` hoặc
`finalize.py` cũ. Chứng cứ cuối được backup riêng cùng quyết định của người dùng.
