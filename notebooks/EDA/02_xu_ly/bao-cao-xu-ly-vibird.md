# Kiểm tra nguồn BIRD và gói SFT ViBIRD tiếng Việt

Hướng huấn luyện hiện tại là SFT trực tiếp câu hỏi/evidence tiếng Việt → gold SQL
với `Qwen/Qwen2.5-Coder-7B-Instruct`. Gói `data/processed/vibird_sft_vi/` đã có
**8.162 train và 551 tune**, schema và toàn bộ mô tả cột có sẵn giữ tiếng Anh.
Thiếu evidence ghi `Không có thông tin.`; không tự thêm facts CSV vào evidence.
Full SFT đã chạy trên Modal A100 80 GB và benchmark dev đã hoàn tất.
Xem [kết quả hiện tại](../../../docs/ket-qua.md), [kế hoạch lịch sử](../../training/ke-hoach-fine-tuning.md)
và [checklist triển khai](../../training/checklist.md).

Các thống kê tiếng Anh dưới đây thuộc **snapshot kiểm tra nguồn** ở
`data/processed/vibird_sft_en/`, được giữ để truy nguồn và phục vụ đóng gói tiếng
Việt. Chúng không phải số mẫu train hay độ dài token của gói tiếng Việt hiện tại.
Không dùng snapshot này làm recipe huấn luyện tiếng Anh.

## 1. Phân biệt nguồn và tập huấn luyện hiện tại

ViBIRD Train có 9.428 câu; Dev có 1.534 câu. Các database ngoài tune có 8.867
câu được kiểm tra nguồn. Split chính thức sau kiểm tra gold có 8.270 fit và
551 tune. Train tiếng Việt chỉ lấy mẫu đã sàng lọc thuộc fit, còn 8.162 mẫu;
tune giữ đủ 551 ID. Dev không bị lọc và không dùng chọn mẫu hay checkpoint.

`fit_exclusions.jsonl` ghi 108 ID fit không vào train;
`clean_outside_fit.jsonl` ghi 106 mẫu clean ngoài fit, không đưa vào train.
Đây là provenance đã được lưu trong gói tiếng Việt, không phải lý do phải dựng
lại train. Bản gốc ViBIRD, SQLite, CSV và danh sách split không bị ghi đè.

## 2. Kiểm tra 545 câu thiếu evidence trong nguồn

Đối chiếu với `train/train.json` trong [BIRD Train gốc](https://bird-bench.oss-cn-beijing.aliyuncs.com/train.zip)
theo database và câu hỏi, không nhìn SQL đáp án, tìm được đúng một nguồn cho
mỗi câu: 533 evidence trống và 12 dấu giữ chỗ; không có evidence tiếng Anh bị
thất lạc để lấy lại. Bản tiếng Việt của các câu này cũng chỉ trống hoặc có dấu
giữ chỗ, không có nội dung để dịch khôi phục.

Trong snapshot nguồn, 6 câu được bổ sung evidence có nguồn CSV, 12 câu đưa vào
review vì nghi vấn câu hỏi/SQL và 527 câu vẫn không có evidence. `Not provided.`
là dấu báo thiếu trong hội thoại tiếng Anh nguồn, không phải evidence thật.
Không thể kết luận mọi câu thiếu evidence đều đủ thông tin.

Sáu bổ sung từ CSV nói về `avg_revenue` (`bird-train-02286`), credit
(`bird-train-04244`), đảng phái (`bird-train-04895`), cân nặng/chiều cao
(`bird-train-05004`, `bird-train-05037`) và đơn vị lương (`bird-train-06222`).
Hai bổ sung trước đó là quy ước mã điểm của `bird-train-00934` và
`bird-train-00937`. Tổng cộng snapshot tiếng Anh có 8 bổ sung CSV có nguồn,
được kiểm tra tên cột/mã trong SQLite và chọn bằng câu hỏi, không bằng SQL.
Chính sách này không được tự chuyển sang evidence của gói tiếng Việt.

Quy tắc nằm trong [verified_evidence_rules.json](../../data_preparation/verified_evidence_rules.json).
Chi tiết 545 ID ở `vibird_sft_en/evidence_review.jsonl` và
`evidence_review_summary.json`; danh sách ban đầu ở
[evidence_review_snapshot.json](evidence_review_snapshot.json).

## 3. Kết quả sàng lọc snapshot tiếng Anh

| Quyết định nguồn | Số câu | Vai trò |
|---|---:|---|
| `clean` | 8.272 | Qua kiểm tra nguồn; không phải train tiếng Việt |
| `review` | 241 | Chưa đủ căn cứ, để riêng |
| `rejected` | 354 | Loại khỏi bản xử lý, không xóa dữ liệu gốc |
| Tổng | 8.867 | Các câu ngoài database tune |

Trong 354 rejected, 350 câu gọi bảng/cột không có trong SQLite và 4 câu trùng
đầu vào/SQL. Không xuất hiện trong BIRD Filtered không phải lý do loại.
241 review gồm: 76 giá trị cần xác minh, 66 nghi vấn câu hỏi/evidence/SQL,
25 đọc bảng rỗng, 20 kết quả quá lớn để so trọn vẹn, 18 chuỗi SQL không thấy
trong câu hỏi khi thiếu evidence, 15 timeout, 14 evidence không hợp lệ,
5 kết quả rỗng/toàn NULL khi chạy lại và 2 cùng đầu vào nhưng khác SQL.
Đây là lý do phân loại chính, không khẳng định tất cả review đều sai.

Ví dụ nghi vấn ngữ nghĩa: `bird-train-02257` đếm dòng đánh giá thay vì diễn viên;
`bird-train-08223` có khác biệt đơn vị phần trăm/phần nghìn;
`bird-train-08308` chỉ xét một phía biên giới;
`bird-train-08712` đếm loại mã thay vì số vụ. Lý do ở
[semantic_review.json](../../data_preparation/semantic_review.json); sửa có căn cứ ở
[curated_repairs.json](../../data_preparation/curated_repairs.json).

Giao của 8.272 clean nguồn với 8.270 fit là 8.166 ID, còn 106 ngoài fit.
Đây là số của snapshot nguồn, không phải train hiện tại. Gói tiếng Việt có thêm
quyết định review riêng và chốt ở 8.162 train / 108 fit exclusions.

## 4. Giới hạn kiểm tra thực thi và mô tả nguồn

Notebook 02 đã kiểm tra 8.272 hội thoại nguồn trên cloud, timeout 5 giây và
tối đa 256 dòng: 7.492 có dữ liệu và đọc hết, 139 rỗng, 38 toàn NULL,
441 còn dòng chưa đọc và 162 timeout. Lượt này không gặp lỗi bảng/cột,
cú pháp, lỗi khác hay lỗi mở database. Rỗng không tự động sai; timeout hoặc
chưa đọc hết cũng chưa chứng minh sai. SQL chạy được vẫn có thể sai nghĩa.

Snapshot nguồn có 7.745 câu có evidence tiếng Anh và 527 không có; Dev có
1.386/1.534 có evidence tiếng Anh, 148 không có. Trong 62 database nguồn,
3.052/3.272 cột có mô tả CSV, thiếu 220; Dev có 652/798, thiếu 146.
Cột thiếu mô tả vẫn có tên và kiểu trong schema; không tự bịa mô tả.

Chính sách snapshot v3 chọn mô tả theo câu hỏi/evidence, tối đa 12 dòng và
1.600 ký tự, không nhìn gold SQL. Có 52/8.272 prompt nguồn và 16 prompt Dev
không chọn thêm mô tả. Thống kê sau tạo dữ liệu bằng gold SQL ghi nhận
1.876 câu có cột thiếu mô tả trong bảng SQL gọi và 1.445 câu có bảng SQL gọi
nhưng prompt không chọn mô tả của bảng đó. Hai nhóm có thể trùng; kiểm tra mọi
cột của bảng không chứng minh cột thiếu được SQL sử dụng. Gói tiếng Việt hiện
đưa **toàn bộ mô tả có sẵn** vào prompt, không áp dụng giới hạn chọn cũ này.

Token audit tiếng Anh được lưu trong `token_lengths_qwen.jsonl` và
`token_audit_qwen.json`, chỉ mô tả snapshot v3 với tokenizer/template đã ghim.
Dùng token audit riêng trong `vibird_sft_vi/` cho kế hoạch hiện tại; không suy
ra context hoặc VRAM huấn luyện tiếng Việt từ số đo nguồn tiếng Anh.

## 5. Nguồn kiểm tra và những gì chưa được chứng nhận

Các notebook [01](../01_truoc_xu_ly/02_danh_gia_ban_dau.ipynb), [02](04_sang_loc_vibird.ipynb),
[03](../03_sau_xu_ly/06_danh_gia_sau_xu_ly.ipynb), [04](../03_sau_xu_ly/07_thong_ke_record_sft.ipynb) và
[EDA cuối](../03_sau_xu_ly/08_eda_sau_xu_ly.ipynb) ghi lại QA snapshot nguồn.
[Notebook 05](05_chuan_bi_sft_tieng_viet.ipynb) trình bày gói train/tune tiếng Việt.

Snapshot nguồn được tạo trên cloud bằng CPU. CSV được đối chiếu SHA-256 đầy đủ
với bản máy cá nhân; 80 SQLite chỉ được đối chiếu kích thước và ba đoạn byte
lấy mẫu, không phải băm toàn bộ. Notebook 03 đối chiếu SHA-256 JSON, split,
quy tắc sửa/review/evidence và đầu ra, không bao gồm SQLite/CSV. Khi thay nguồn,
cần cập nhật kiểm tra tương ứng; manifest gói tiếng Việt là nguồn nhận dạng
của gói hiện tại.

Gói không chứng nhận mọi gold SQL đúng nghĩa hoặc mọi evidence đầy đủ.
Mask/EOS, preflight, smoke/recovery và full training đã được kiểm tra trong run
được dẫn ở báo cáo SFT; không suy ra rằng QLoRA chắc chắn vừa mọi GPU/L4.
Thí nghiệm này không dùng trajectory phản hồi hoặc SQL tự sinh.
