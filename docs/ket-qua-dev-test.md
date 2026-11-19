# Kết quả trên dev/test (chưa fine-tune)

Chạy ngày 19/11/2026, một lần duy nhất trên các tập báo cáo, sau khi đã chốt mô hình ([chon-mo-hinh.md](chon-mo-hinh.md)) và thiết kế phản hồi thực thi phiên bản 2 ([phan-hoi-thuc-thi.md](phan-hoi-thuc-thi.md)). Không có quyết định nào được chọn trên các tập này.

- **Tập:** ViSpider dev (1.034 câu, 20 database), ViSpider test (2.147 câu, 40 database), ViBIRD dev (1.534 câu, 11 database; BIRD không công bố test nên dev đóng vai tập kiểm tra). Không lọc câu nào.
- **Mô hình:** Qwen2.5-Coder-7B-Instruct và Gemma 4 E4B-it (revision cố định trong `configs/models.yaml`), 1 × L4, vLLM 0.34.0, bf16, greedy, tắt chế độ suy nghĩ.
- **Phương pháp:** zero-shot; phản hồi thực thi v2 (`exec_feedback`, kích hoạt khi lỗi hoặc rỗng, gợi ý giá trị + gợi ý schema, tối đa 2 vòng).
- **Ngôn ngữ:** câu hỏi tiếng Việt (kết quả chính) và câu hỏi tiếng Anh gốc (đối chứng, cùng database và gold).
- **Code:** commit `e7d08fc` (ghi trong `run_config.json` của từng lần chạy).
- **Kiểm tra bộ chấm:** chạy SQL gold đạt 100% (ViSpider dev), 100% (ViSpider test), 99,87% (ViBIRD dev, 2 câu gold quá 30 giây).

Số liệu gốc: `outputs/{vispider-dev,vispider-test,vibird-dev}-{vi,en}/<mô hình>/<phương pháp>/`; tổng hợp: `outputs/final/report.json` (dựng lại bằng `uv run python scripts/report_final.py`).

## 1. Kết quả chính (câu hỏi tiếng Việt)

EX (%) và khoảng tin cậy 95% (Wilson).

| Mô hình | Phương pháp | ViSpider dev | ViSpider test | ViBIRD dev |
|---|---|---|---|---|
| Qwen2.5-Coder-7B | Zero-shot | 70,60 [67,8–73,3] | 72,05 [70,1–73,9] | 47,59 [45,1–50,1] |
| | + Phản hồi thực thi | 72,53 [69,7–75,2] | 74,85 [73,0–76,6] | 51,56 [49,1–54,1] |
| Gemma 4 E4B | Zero-shot | 72,82 [70,0–75,5] | 76,80 [75,0–78,5] | 51,37 [48,9–53,9] |
| | + Phản hồi thực thi | **74,47** [71,7–77,0] | **79,46** [77,7–81,1] | **56,58** [54,1–59,0] |

### Phản hồi so với zero-shot (McNemar chính xác, từng câu)

| Mô hình | Tập | Sửa đúng | Sửa hỏng | Tăng EX | p |
|---|---|---|---|---|---|
| Qwen2.5-Coder | ViSpider dev | 33 | 13 | +1,93 | 0,005 |
| Qwen2.5-Coder | ViSpider test | 69 | 9 | +2,79 | < 0,001 |
| Qwen2.5-Coder | ViBIRD dev | 66 | 5 | +3,98 | < 0,001 |
| Gemma 4 | ViSpider dev | 40 | 23 | +1,64 | 0,043 |
| Gemma 4 | ViSpider test | 68 | 11 | +2,65 | < 0,001 |
| Gemma 4 | ViBIRD dev | 83 | 3 | +5,22 | < 0,001 |

Phản hồi thực thi tăng EX có ý nghĩa thống kê ở cả 6 tổ hợp, nhiều nhất trên ViBIRD.

### Hai mô hình

Gemma 4 E4B hơn Qwen2.5-Coder-7B ở mọi tập; khác biệt có ý nghĩa trên ViSpider test (zero-shot +4,75, p < 0,001) và ViBIRD dev (zero-shot +3,78, p = 0,003; có phản hồi +5,02, p < 0,001), chưa có ý nghĩa trên ViSpider dev (p ≈ 0,09–0,13). Trên `tune`, Qwen2.5-Coder hơn Gemma 4 trên ViBIRD (p = 0,02), nên thứ hạng chọn trên `tune` không giữ nguyên khi sang dev. Vì cả hai mô hình được chạy đầy đủ, kết luận về phương pháp không phụ thuộc vào việc chọn mô hình nào làm chính.

## 2. Chi phí

| Mô hình | Tập | Phương pháp | Lần gọi/câu | Token vào/câu | Token ra/câu | Thời gian mô hình/câu (s) |
|---|---|---|---|---|---|---|
| Qwen2.5-Coder | ViSpider test | zero-shot | 1,00 | 395 | 36 | 3,7 |
| | | phản hồi | 1,11 | 470 | 42 | 4,5 |
| | ViBIRD dev | zero-shot | 1,00 | 961 | 56 | 6,6 |
| | | phản hồi | 1,30 | 1.319 | 79 | 9,2 |
| Gemma 4 | ViSpider test | zero-shot | 1,00 | 457 | 53 | 3,5 |
| | | phản hồi | 1,10 | 534 | 62 | 4,2 |
| | ViBIRD dev | zero-shot | 1,00 | 1.094 | 77 | 5,3 |
| | | phản hồi | 1,24 | 1.423 | 99 | 7,2 |

Thời gian mỗi câu là độ trễ tính cả thời gian chờ trong hàng đợi khi chạy 64 yêu cầu song song. Phản hồi tốn thêm 10–30% lời gọi; cả lần chạy 24 cấu hình (kể cả tiếng Anh) dùng khoảng 2 compute unit Colab.

## 3. Phân tích bộ phản hồi (câu hỏi tiếng Việt)

Các cấu hình yếu hơn được suy ra từ cùng lần chạy (`vits-analyze`).

| Mô hình | Tập | Lần thử đầu | Chỉ khi lỗi (2 vòng) | Lỗi + rỗng, 1 vòng | Lỗi + rỗng, 2 vòng | Oracle |
|---|---|---|---|---|---|---|
| Qwen2.5-Coder | ViSpider dev | 70,89 | 72,05 (12/0) | 72,53 | 72,53 (30/13) | 73,79 |
| | ViSpider test | 71,91 | 73,54 (35/0) | 74,52 | 74,85 (70/7) | 75,17 |
| | ViBIRD dev | 47,72 | 50,07 (36/0) | 51,30 | 51,56 (59/0) | 51,56 |
| Gemma 4 | ViSpider dev | 73,02 | 73,79 (8/0) | 74,56 | 74,47 (33/18) | 76,31 |
| | ViSpider test | 76,71 | 77,46 (16/0) | 79,13 | 79,46 (66/7) | 79,79 |
| | ViBIRD dev | 51,11 | 53,19 (32/0) | 56,06 | 56,58 (84/0) | 56,58 |

Trong ngoặc: sửa đúng / sửa hỏng so với lần thử đầu. Oracle: tỉ lệ câu có ít nhất một lần thử đúng. Lần thử đầu lệch tới 0,3 điểm so với lần chạy zero-shot riêng vì vLLM không hoàn toàn tất định khi gom batch.

- **Phản hồi khi lỗi không bao giờ làm hỏng câu đúng** (0 câu ở cả 6 tổ hợp) và đã cho khoảng một nửa mức tăng.
- **Phản hồi khi kết quả rỗng (kèm gợi ý giá trị)** cho phần còn lại; trên ViBIRD dev không làm hỏng câu nào.
- **Vòng thứ hai** thêm 0–0,5 điểm.
- **Gợi ý schema** được dùng ở 46–201 bước, gợi ý giá trị ở 51–126 bước mỗi lần chạy.

### "Sửa hỏng" trên ViSpider chủ yếu là lỗi của gold

ViSpider dev có 31 câu và test có 17 câu mà gold lọc theo giá trị database lưu ở dạng khác (`scripts/check_gold.py`; ViBIRD dev: 0 câu). Phần lớn câu bị "sửa hỏng" rơi vào nhóm này: gợi ý đưa mô hình tới giá trị thật nên câu trả lời có kết quả, còn EX thưởng cho kết quả rỗng của gold.

| Mô hình | Tập | Sửa hỏng | Trong đó gold có vấn đề |
|---|---|---|---|
| Qwen2.5-Coder | ViSpider dev | 13 | 13 |
| Qwen2.5-Coder | ViSpider test | 9 | 6 |
| Gemma 4 | ViSpider dev | 23 | 17 |
| Gemma 4 | ViSpider test | 11 | 7 |

EX khi bỏ các câu gold có vấn đề (chỉ để phân tích; số chính thức là bảng ở mục 1):

| Mô hình | Tập | Zero-shot | Phản hồi |
|---|---|---|---|
| Qwen2.5-Coder | ViSpider dev (1.003 câu) | 70,99 | 74,08 |
| Gemma 4 | ViSpider dev | 72,68 | 76,07 |
| Qwen2.5-Coder | ViSpider test (2.130 câu) | 72,25 | 75,35 |
| Gemma 4 | ViSpider test | 77,04 | 80,05 |

## 4. Loại lỗi của câu SQL được nộp

| Mô hình | Tập | Zero-shot: không chạy được | Phản hồi: không chạy được |
|---|---|---|---|
| Qwen2.5-Coder | ViSpider dev | 39 (33 `no such column`) | 4 |
| Qwen2.5-Coder | ViSpider test | 63 (46 `no such column`, 13 cú pháp) | 4 |
| Qwen2.5-Coder | ViBIRD dev | 172 (146 `no such column`) | 22 |
| Gemma 4 | ViSpider dev | 13 | 2 |
| Gemma 4 | ViSpider test | 26 | 0 |
| Gemma 4 | ViBIRD dev | 100 (78 `no such column`) | 13 |

Phản hồi đưa tỉ lệ câu chạy được lên 98,6–100%. Câu còn sai sau phản hồi gần như đều là câu chạy được nhưng sai nghĩa (ViBIRD dev: 450/743 câu sai của Qwen2.5-Coder có lần thử đầu đã chạy ra kết quả).

## 5. Theo độ khó

**ViBIRD dev** (nhãn độ khó của BIRD):

| Mô hình | Phương pháp | simple (925) | moderate (464) | challenging (145) |
|---|---|---|---|---|
| Qwen2.5-Coder | Zero-shot | 55,14 | 37,28 | 32,41 |
| | Phản hồi | 59,03 | 40,52 | 39,31 |
| Gemma 4 | Zero-shot | 57,30 | 44,61 | 35,17 |
| | Phản hồi | 62,05 | 49,78 | 43,45 |

**ViSpider** (độ khó xấp xỉ theo quy tắc của Spider, tính từ SQL gold bằng biểu thức chính quy; ViSpider test không có nhãn độ khó sẵn):

| Tập | Mô hình | Phương pháp | easy | medium | hard | extra |
|---|---|---|---|---|---|---|
| dev | Qwen2.5-Coder | Zero-shot | 86,07 | 72,54 | 70,64 | 47,55 |
| | | Phản hồi | 85,25 | 74,21 | 77,06 | 50,98 |
| | Gemma 4 | Zero-shot | 86,48 | 73,38 | 76,15 | 53,43 |
| | | Phản hồi | 86,89 | 74,42 | 81,65 | 55,88 |
| test | Qwen2.5-Coder | Zero-shot | 88,72 | 71,96 | 64,65 | 58,60 |
| | | Phản hồi | 89,37 | 75,10 | 68,35 | 62,34 |
| | Gemma 4 | Zero-shot | 88,29 | 76,52 | 73,06 | 67,08 |
| | | Phản hồi | 89,80 | 79,05 | 77,10 | 70,32 |

Số câu: dev 244 / 477 / 109 / 204; test 461 / 988 / 297 / 401. Phản hồi giúp nhiều nhất ở các câu khó hơn (hard, extra, challenging).

## 6. Khoảng cách tiếng Việt – tiếng Anh

| Mô hình | Tập | Zero-shot vi | Zero-shot en | Khoảng cách | Phản hồi vi | Phản hồi en |
|---|---|---|---|---|---|---|
| Qwen2.5-Coder | ViSpider dev | 70,60 | 77,47 | −6,87 | 72,53 | 79,01 |
| Qwen2.5-Coder | ViSpider test | 72,05 | 74,76 | −2,70 | 74,85 | 78,30 |
| Qwen2.5-Coder | ViBIRD dev | 47,59 | 52,80 | −5,22 | 51,56 | 57,30 |
| Gemma 4 | ViSpider dev | 72,82 | 78,14 | −5,32 | 74,47 | 79,11 |
| Gemma 4 | ViSpider test | 76,80 | 78,90 | −2,10 | 79,46 | 82,25 |
| Gemma 4 | ViBIRD dev | 51,37 | 54,56 | −3,19 | 56,58 | 59,52 |

- Câu hỏi tiếng Việt kém tiếng Anh 2,1–6,9 điểm EX, có ý nghĩa thống kê ở cả 6 tổ hợp (p ≤ 0,003).
- Phản hồi thực thi tăng điểm cho cả hai ngôn ngữ với mức tương đương (vi +1,6 đến +5,2; en +1,0 đến +5,0), nên không làm hẹp khoảng cách một cách hệ thống.
- Với phản hồi, câu hỏi tiếng Việt đạt hoặc vượt mức zero-shot của tiếng Anh trên ViSpider test (cả hai mô hình) và ViBIRD dev (chỉ Gemma 4: 56,58 so với 54,56; Qwen2.5-Coder 51,56 so với 52,80 chưa đạt).

## 7. Ghi chú khi viết báo cáo

- EX ở đây so tập dòng kết quả (định nghĩa của BIRD); số trên ViSpider có thể lệch nhẹ so với các bài báo dùng bộ chấm test-suite của Spider.
- Bảng chính dùng toàn bộ câu, không loại câu gold có vấn đề; mục 3 chỉ là phân tích.
- Độ khó của ViSpider là xấp xỉ, không phải bộ phân tích SQL chính thức của Spider.
- Gemma 4 có 2 câu trả lời bị cắt ở giới hạn 1.024 token trên ViBIRD dev (mỗi phương pháp); các lần chạy khác không có.
