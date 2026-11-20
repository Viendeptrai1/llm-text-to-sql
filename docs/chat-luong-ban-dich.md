# Chất lượng bản dịch của các tập báo cáo (20/11/2026)

ViSpider và ViBIRD là bản dịch tiếng Việt của Spider và BIRD, do nhóm khác thực hiện. Phân tích lỗi ([phan-tich-loi.md](phan-tich-loi.md)) cho thấy một số câu bị dịch sai. Mục này ước lượng tỉ lệ đó trên các tập báo cáo, và xem lỗi dịch giải thích được bao nhiêu phần khoảng cách giữa câu hỏi tiếng Việt và tiếng Anh (mục 4.6.4 của báo cáo).

Số liệu dưới đây là từ **nhãn lượt đầu do Claude gán**, chưa được tác giả rà. Tác giả rà trên tab **Rà nhãn → Chất lượng bản dịch** của web demo (`uv run --frozen python -m demo --review-only`), trong đó có 30 câu gán mù để đo độ đồng thuận. Khi có nhãn rà, chạy lại `uv run python scripts/report_translation.py` để cập nhật số.

## Mẫu

`scripts/translation_sample.py` rút từ ViSpider dev, ViSpider test và ViBIRD dev, tổng 397 câu:

| Nguồn | Mỗi tập | Ý nghĩa |
|---|---:|---|
| `random` | 100 | rút đều trong tập: ước lượng tỉ lệ dịch lỗi |
| `en_wins` | tối đa 25 | cả hai mô hình đúng với câu tiếng Anh, sai với câu tiếng Việt (zero-shot) |
| `vi_wins` | tối đa 10 | ngược lại: đúng với tiếng Việt, sai với tiếng Anh; nhóm đối chứng của `en_wins` |

Kích thước nhóm `en_wins` trong toàn tập: 31 (ViSpider dev), 36 (ViSpider test), 37 (ViBIRD dev). Nhóm `vi_wins`: 5, 38, 11. Trên ViSpider test hai nhóm gần bằng nhau.

Lúc gán nhãn, người gán chỉ thấy câu tiếng Việt, bản gốc tiếng Anh, kiến thức ngoài hai ngôn ngữ và SQL chuẩn. Câu được trình bày theo thứ tự xáo trộn. Người gán không biết câu thuộc nguồn nào, cũng không biết mô hình làm đúng hay sai.

## Nhãn

| Nhãn | Ý nghĩa |
|---|---|
| `ok` | đúng nghĩa với bản gốc |
| `minor` | vụng hoặc dùng từ lỏng, nhưng SQL đúng không đổi |
| `meaning` | mất, thêm hoặc đổi một ràng buộc: SQL đúng sẽ khác |
| `broken` | không dùng được: không phải câu hỏi, lẫn ngôn ngữ khác |

"Nghiêm trọng" = `meaning` + `broken`. Hai cờ: `term` (một thuật ngữ gắn với tên cột hoặc giá trị bị dịch lệch) và `evidence` (lỗi nằm ở kiến thức ngoài).

## Kết quả (nhãn lượt đầu)

**Tỉ lệ trên mẫu ngẫu nhiên** (khoảng tin cậy Wilson 95%):

| Tập | ok | minor | Nghiêm trọng |
|---|---:|---:|---|
| ViSpider dev | 95 | 3 | 2 (2,0%; 0,6–7,0%) |
| ViSpider test | 93 | 7 | 0 (0%; 0–3,7%) |
| ViBIRD dev | 96 | 4 | 0 (0%; 0–3,7%) |
| **Cả ba** | 284 | 14 | **2/300 (0,7%; 0,2–2,4%)** |

**Theo nguồn:**

| Nguồn | Số câu | ok | minor | Nghiêm trọng |
|---|---:|---:|---:|---|
| `random` | 300 | 284 | 14 | 2 (0,7%) |
| `en_wins` | 75 | 54 | 13 | **8 (10,7%; 5,5–19,7%)** |
| `vi_wins` | 25 | 25 | 0 | 0 (0%; 0–13,3%) |

**EX zero-shot trên mẫu ngẫu nhiên, theo chất lượng bản dịch:**

| | Số câu | Qwen vi | Qwen en | Gemma vi | Gemma en |
|---|---:|---:|---:|---:|---:|
| `ok` | 284 | 65,5 | 68,0 | 70,4 | 71,8 |
| không `ok` | 16 | 50,0 | 81,2 | 56,2 | 75,0 |

## Nhận xét

1. **Lỗi dịch nghiêm trọng hiếm:** khoảng 0,7% số câu, cận trên 2,4%. Lỗi nhẹ khoảng 5%.
2. **Lỗi dịch không giải thích được phần lớn khoảng cách Việt–Anh.**
   - Khoảng cách đo được trên toàn tập là 2,1–6,9 điểm EX (mục 4.6.4).
   - Giả sử mọi câu dịch sai nghĩa đều khiến mô hình trả lời sai, chúng cũng chỉ chiếm khoảng 0,7 điểm, nhiều nhất 2,4 điểm.
   - Trong nhóm `en_wins`, 72% câu được dịch đúng nghĩa. Phần lớn khoảng cách vì vậy đến từ việc mô hình xử lý câu hỏi tiếng Việt kém hơn, nhất là việc nối từ tiếng Việt với tên cột tiếng Anh, chứ không phải từ bản dịch.
3. **Nhưng lỗi dịch có thật và tập trung đúng chỗ.** Câu có vấn đề chiếm 28% nhóm `en_wins`, 5% mẫu ngẫu nhiên và 0% nhóm `vi_wins`. Trên mẫu ngẫu nhiên, câu dịch tốt có khoảng cách Việt–Anh 1,4–2,5 điểm; 16 câu dịch có vấn đề có khoảng cách 19–31 điểm (mẫu nhỏ).
4. **Các kiểu lỗi gặp lại nhiều lần:**
   - **thuật ngữ gắn với tên cột bị dịch lệch:** "detention" thành "kỷ luật", "biographical information" (`bio_data`) thành "thông tin sinh viên", "badge" thành "thẻ";
   - **đảo nghĩa:** "shortest life" thành "sống lâu nhất", "lowest grade" thành "độ cao nhất", "Mars" thành "Mộc Tinh";
   - **mất ràng buộc:** "time and content" bị bỏ, "youngest" thành "nhỏ nhất";
   - **lẫn chữ Hán:** 3 câu, dấu hiệu của dịch máy;
   - **kiến thức ngoài ViBIRD làm rơi giá trị cần lọc:** `'CZE'` bị bỏ, đúng câu đã gặp trong phân tích lỗi.
5. **Hệ quả cho các kết luận:** mọi phương pháp được so trên cùng các câu tiếng Việt, nên lỗi dịch hạ EX tuyệt đối của tất cả mà không làm lệch so sánh giữa các phương pháp. Theo quy ước của đề tài, dev/test không bị lọc.

## Giới hạn

- Nhãn lượt đầu do một LLM gán. Ranh giới `minor` / `meaning` có phần chủ quan.
- 100 câu mỗi tập chỉ cho khoảng tin cậy rộng: cận trên 3,7% khi không gặp lỗi nào.
- `en_wins` và `vi_wins` dựa trên kết quả zero-shot của hai mô hình, nên còn lẫn nhiễu do vLLM không hoàn toàn tất định.
