# Kết quả

Mọi con số trong file này là EX (%) trên **ViBIRD dev, câu hỏi tiếng Việt, đủ 1.534 câu**. Dev chỉ được chạy sau khi đã chốt cấu hình; không dùng dev để chọn mô hình, prompt, checkpoint hay hệ số LoRA.

**Cách chấm.** Các lượt chạy sinh SQL với giới hạn 30 giây (giới hạn của vòng phản hồi). Số báo cáo được chấm lại bằng `scripts/rescore_timeouts.py`: SQL của mô hình tối đa 300 giây, SQL chuẩn không giới hạn, chỉ chạy lại những câu từng chạm giới hạn. Việc này chỉ đổi kết quả của `bird-dev-00702` (SQL chuẩn chạy 456 giây; +0,07 điểm ở lượt trả lời đúng câu này) và một câu ở lượt few-shot của Gemma (SQL của mô hình từng bị tính quá hạn, nay chạy xong trong 13 giây). `metrics.json`/`analysis.json` giữ chính sách và EX cũ trong khóa `rescored`.

## Bảng chính (đầu vào D)

Prompt có toàn bộ mô tả cột, vLLM 0.34 bf16 trên L40S. SFT là adapter LoRA trên trọng số gốc bf16, chọn trên tune: Qwen checkpoint 511, α = 32; Gemma checkpoint 1022, α = 16. Zero-shot và SFT là lần thử đầu của lượt PHTT và lượt SFT + PHTT. EX / Soft F1.

| Cấu hình | Qwen2.5-Coder-7B | Gemma 4 E4B | Lần gọi / câu |
|---|---:|---:|---:|
| Zero-shot | 46,28 / 49,38 | 54,24 / 56,88 | 1,00 |
| PHTT | 52,28 / 56,20 | 61,54 / 65,08 | 1,27–1,36 |
| SFT | 53,46 / 56,12 | 57,56 / 59,85 | 1,00 |
| **SFT + PHTT** | **58,02 / 61,28** | **63,89 / 66,77** | 1,22–1,25 |

So sánh cặp trên cùng câu hỏi (sửa đúng / làm sai, McNemar chính xác):

| So sánh | Qwen | Gemma |
|---|---:|---:|
| PHTT so với zero-shot | +6,00 (92 / 0) | +7,30 (112 / 0) |
| SFT so với zero-shot | +7,18 (219 / 109) | +3,32 (126 / 75), p = 0,0004 |
| SFT + PHTT so với SFT | +4,56 (70 / 0) | +6,32 (97 / 0) |
| SFT + PHTT so với PHTT | +5,74 (206 / 118) | +2,35 (106 / 70), p = 0,008 |

## Thang phản hồi (mô hình gốc, đầu vào D)

Trong ngoặc là số câu sửa đúng / làm sai so với lần thử đầu của cùng lượt chạy.

| Cấu hình | Qwen2.5-Coder-7B | Gemma 4 E4B | Lần gọi / câu |
|---|---:|---:|---:|
| Zero-shot (lần thử đầu của lượt PHTT) | 46,28 / 49,38 | 54,24 / 56,88 | 1,00 |
| + Báo lỗi/rỗng | 48,70 / 52,24 (34/0) | 57,89 / 61,00 (56/0) | 1,23–1,29 |
| + Gợi ý giá trị | 49,87 / 53,73 (57/0) | 59,32 / 62,67 (79/0) | 1,21–1,30 |
| + Gợi ý lược đồ (PHTT cơ bản) | 50,59 / 54,57 (71/0) | 58,93 / 62,32 (73/0) | 1,21–1,30 |
| + Kết quả đáng ngờ | 52,15 / 56,09 (89/0) | 61,34 / 64,82 (104/0) | 1,26–1,36 |
| **PHTT** (+ Chẩn đoán) | **52,28 / 56,20 (92/0)** | **61,54 / 65,08 (112/0)** | 1,27–1,36 |
| Tự xem lại | 45,37 / 48,41 (16/29) | 55,80 / 58,38 (45/21) | 2,22–2,25 |

Few-shot (3 ví dụ ngẫu nhiên): Qwen 46,61, Gemma 51,43; few-shot + PHTT cơ bản: Qwen 52,35, Gemma 56,98 (thấp hơn PHTT cơ bản 1,95 điểm, p = 0,021). Câu hỏi tiếng Anh với PHTT cơ bản: Qwen 57,76, Gemma 61,21 (zero-shot 52,41 và 56,78). Số liệu gốc ở `outputs/vibird-dev-{vi,en}/*/…-with-descriptions/`.

## Bốn nhóm câu: SFT không giảm lỗi im lặng

Lỗi im lặng = lần thử đầu sai mà không kích hoạt vòng sửa (chạy ra dữ liệu, không có dấu hiệu đáng ngờ). Trần = EX nếu mọi câu được kích hoạt đều được sửa đúng.

| Mô hình | Đúng ngay | PHTT sửa đúng | Kích hoạt, sửa trượt | Lỗi im lặng | Trần |
|---|---:|---:|---:|---:|---:|
| Qwen2.5-Coder-7B | 46,28 | 6,00 | 21,25 | 26,47 | 73,53 |
| Qwen-SFT | 53,46 | 4,56 | 15,65 | 26,34 | 73,66 |
| Gemma 4 E4B | 54,24 | 7,30 | 12,71 | 25,75 | 74,25 |
| Gemma-SFT | 57,56 | 6,32 | 11,08 | 25,03 | 74,97 |

SFT sửa được một phần lỗi im lặng (Qwen 112/406, Gemma 68/395 câu đúng ngay sau SFT) nhưng cũng tạo lỗi im lặng mới: 71 và 44 câu vốn đúng ngay, 73 và 35 câu trước đây kích hoạt nhưng sửa trượt. Tỷ lệ sửa đúng trong nhóm được kích hoạt gần như không đổi sau SFT (Qwen 22,0% → 22,6%, Gemma 36,5% → 36,3%). Bảng chuyển nhóm đầy đủ ở notebook 14.

## Điều kiện A (thang L0–L4, trước khi có mô tả cột)

Prompt không có mô tả cột, vLLM 0.34 bf16 trên L4 (19/11/2026), chấm lại như trên.

| Mô hình | L0 zero-shot | L1 tự xem lại mọi câu | L2 tự xem lại có chọn lọc | L3 chỉ tín hiệu | L4 phản hồi đầy đủ |
|---|---:|---:|---:|---:|---:|
| Qwen2.5-Coder-7B | 47,59 | 46,61 | 48,50 | 49,15 | 51,63 |
| Gemma 4 E4B | 51,43 | 53,52 | 53,32 | 54,69 | **56,65** |

## SFT

Hai lượt huấn luyện ngày 02/12/2026, cùng công thức `notebooks/sft/configs/shared_sft_lora_bf16.yaml` (LoRA r16, α32, 2 epoch = 1.022 update, A100 80 GB): Qwen `20261202T032616747452Z-99b5e385…` (4,92 giờ), Gemma `20261202T001935085687Z-1abe9041…` (8,04 giờ). EX trên tune: Qwen checkpoint 511 64,25 / 1022 64,07, α32 64,43 so với α16 64,07; Gemma checkpoint 511 56,62 / 1022 58,98, α16 60,44 so với α32 59,17. Chi tiết huấn luyện ở `notebooks/11_ket_qua_sft/`.

Adapter QLoRA cũ (checkpoint 1022, Transformers NF4 trên T4) không còn dùng trong báo cáo; lượt chạy của nó vẫn ở `outputs/vibird-dev-vi/qwen2.5-coder-7b/*-sft1022-*` và [nhật ký lịch sử](ket-qua-dev-test.md).

## Nhận xét chung

PHTT không làm sai câu nào trên cả mô hình gốc lẫn mô hình SFT, nhưng chỉ chạm tới câu có dấu hiệu lỗi. SFT tăng EX nhiều hơn ở Qwen nhưng không chọn lọc: vừa sửa vừa làm sai câu vốn đúng, và không giảm tỷ lệ lỗi im lặng. Hai hướng cộng được với nhau: SFT + PHTT cao nhất ở cả hai mô hình. Khoảng 25–26% câu là lỗi im lặng ở mọi cấu hình; đây là giới hạn chính còn lại.
