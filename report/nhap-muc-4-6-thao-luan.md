# Nháp mục 4.6. THẢO LUẬN

> Nháp để duyệt trước khi đưa vào DOCX. Mục 4.6 hiện tại (So sánh với các công trình đã công bố) sẽ thành 4.7.
> Số liệu tính lại từ `outputs/` bằng [scripts/discussion_stats.py](scripts/discussion_stats.py) (chỉ đọc, không chạy mô hình; chạy `python3 report/scripts/discussion_stats.py` từ gốc repo).
> Trừ khi ghi khác, "lần thử đầu" là câu SQL đầu tiên trong chính lượt chạy L4, nên có thể lệch 1–2 câu so với lượt zero-shot riêng ở Bảng 4.5.
> Chỗ đánh dấu **[CẦN SỐ LIỆU]** cần kết quả từng câu của mô hình gốc ở Điều kiện B, đang nằm trong ổ ngoài.

Mục 4.4 và 4.5 cho biết mỗi phương pháp tăng bao nhiêu điểm. Mục này đặt các kết quả cạnh nhau để trả lời ba câu hỏi: hai hướng cải thiện đang sửa loại lỗi nào, phần chênh lệch giữa tiếng Việt và tiếng Anh nằm ở đâu, và các quyết định đưa ra trên tập tune đáng tin đến mức nào.

## 4.6.1. Hai hướng cải thiện sửa cùng một loại lỗi

Bảng 4.10 chia 1.534 câu dev theo trạng thái lần thử đầu.

**Bảng 4.10. Trạng thái lần thử đầu và số câu L4 sửa đúng trên ViBIRD dev**

| Mô hình (điều kiện) | Đúng ngay | Lỗi hoặc quá hạn | Rỗng hoặc toàn NULL | Chạy ra dữ liệu nhưng sai | L4 sửa đúng | EX sau L4 (%) | Trần (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen2.5-Coder-7B (A) | 732 | 172 | 180 | 450 | 59 | 51,56 | 70,66 |
| Gemma 4 E4B (A) | 784 | 98 | 173 | 479 | 84 | 56,58 | 68,77 |
| Qwen2.5-Coder-7B SFT (B) | 807 | 77 | 182 | 468 | 54 | 56,13 | 69,49 |

*Trần: EX đạt được nếu mọi câu lỗi, quá hạn, rỗng hoặc toàn NULL đều được sửa đúng. Đây là giới hạn trên của mọi phương pháp chỉ kích hoạt theo trạng thái thực thi.*

Bảng này cho ba nhận xét.

**Thứ nhất, các phương pháp chỉ kích hoạt theo trạng thái thực thi có trần khoảng 69–71%.** Khoảng 30% câu dev (450–479 câu) có lần thử đầu chạy ra dữ liệu nhưng sai. Với những câu này, cơ sở dữ liệu không phát ra tín hiệu nào để vòng sửa bám vào, nên dù thông điệp có tốt đến đâu, vòng sửa cũng không được gọi.

SFT cũng không làm nhóm này nhỏ đi:
- Trước SFT, tỷ lệ "chạy được nhưng sai" là 42,24%; sau SFT là 42,37% (Bảng 4.7).
- Ở mô hình SFT, nhóm này vẫn có 468 câu (Bảng 4.10).

SFT chuyển câu lỗi thành câu đúng, còn L4 chuyển câu lỗi hoặc rỗng thành câu đúng. Cả hai đều tác động lên cùng một nhóm: những câu có lỗi neo vào cơ sở dữ liệu (sai tên cột, sai dạng giá trị). Vì vậy kết hợp hai hướng vẫn có lợi: SFT giảm số câu lỗi từ 163 xuống 77 trước khi L4 bắt đầu, và L4 sửa tiếp phần còn lại.

Nhóm câu hiểu sai ý câu hỏi thì chưa hướng nào chạm tới.

**Thứ hai, L4 còn cách xa trần của chính nó.** L4 chỉ sửa được một phần nhỏ trong số câu nó được phép sửa:

| Mô hình | Câu được kích hoạt | L4 sửa đúng | Còn cách trần |
|---|---:|---:|---:|
| Qwen | 352 | 59 (16,8%) | 19,1 điểm |
| Gemma 4 | 271 | 84 (31,0%) | 12,2 điểm |
| Mô hình SFT | 259 | 54 (20,8%) | 13,4 điểm |

Thêm vòng sửa không thu hẹp khoảng này: trên tune, vòng thứ ba và thứ tư chỉ thêm tối đa 0,18 điểm (mục 4.3). Nút thắt vì vậy nằm ở khả năng của mô hình trong việc dùng thông tin phản hồi, không nằm ở khâu phát hiện câu sai.

**Thứ ba, khả năng dùng phản hồi khác nhau giữa các mô hình.** Gemma 4 sửa được 31,0% số câu được kích hoạt, gần gấp đôi Qwen (16,8%). Sự khác biệt này cũng xuất hiện ở L1, mức tự xem lại không có thông tin thực thi:

| | Qwen | Gemma 4 |
|---|---:|---:|
| Tỷ lệ câu đổi SQL | 18,1% (277 câu) | 23,3% (357 câu) |
| Trong 74 / 98 câu đúng bị đổi: số câu thành sai | 34 | 24 |
| Câu "chạy ra dữ liệu nhưng sai" được sửa đúng | 7 | 32 |

Gemma 4 sửa được 32 câu thuộc nhóm "chạy ra dữ liệu nhưng sai", đúng nhóm mà L4 không bao giờ chạm tới. Như vậy, nhận định của Huang et al. (2024) đúng với Qwen2.5-Coder-7B nhưng không hoàn toàn đúng với Gemma 4: khả năng tự sửa là thuộc tính của từng mô hình, không phải giới hạn chung của LLM cỡ nhỏ. Mô hình SFT đổi SQL ít nhất (9,0%, 138 câu), tức tinh chỉnh làm mô hình ít sẵn sàng sửa câu trả lời của mình hơn.

**Một lưu ý khi đọc kết quả "L4 không làm sai câu nào".** Kết quả này phần lớn đến từ thiết kế:
- Ở cả ba mô hình, chỉ có đúng 1 câu vừa đúng ngay ở lần thử đầu vừa bị kích hoạt, vì đáp án chuẩn của câu đó là rỗng. Câu này vẫn được giữ đúng.
- Mọi câu khác mà L4 động tới đều đã sai từ đầu.
- Quy tắc chọn câu nộp còn lùi về lần chạy được gần nhất.

Vì vậy, con số 0 câu bị làm sai cho thấy cách chọn câu cần sửa là an toàn, không cho thấy mô hình sửa giỏi. Muốn đánh giá mô hình sửa giỏi đến đâu, cần nhìn vào tỷ lệ sửa đúng trong nhóm được kích hoạt (16,8–31,0%).

## 4.6.2. Tinh chỉnh thay đổi hành vi của mô hình như thế nào

Ngoài việc giảm lỗi tên cột (mục 4.4.3), SFT để lại ba dấu vết rõ trong nhật ký.

- **Không còn viết chuỗi tiếng Việt vào SQL.**
  - Ở Điều kiện A, Qwen2.5-Coder-7B gốc viết chuỗi tiếng Việt vào câu SQL ở 29 câu dev (mục 4.6.3).
  - Mô hình SFT không còn câu nào như vậy.
  - Chưa tách được tác dụng của SFT khỏi tác dụng của khối mô tả cột trong prompt ở Điều kiện B. **[CẦN SỐ LIỆU: đếm cùng chỉ số trên mô hình gốc ở Điều kiện B.]**
- **Ít đổi câu trả lời hơn khi được yêu cầu xem lại.** Mô hình SFT đổi SQL ở 9,0% số câu khi ở L1, so với 18,1% của Qwen gốc ở Điều kiện A. Nhờ vậy, ở L2 và L3 mô hình SFT chỉ sửa được 3 câu: một lời nhắc chung chung không đủ để nó đổi ý, còn thông điệp cụ thể của L4 thì đủ (54 câu).
- **Đổi đúng và đổi sai cùng lúc.**
  - So với mô hình gốc trong cùng Điều kiện B, SFT sửa đúng 193 câu nhưng làm sai 109 câu vốn đúng.
  - Riêng 145 câu khó, EX giảm từ 37,93% xuống 28,97%.
  - **[CẦN SỐ LIỆU: trạng thái thực thi, loại câu SQL và cơ sở dữ liệu của 109 câu bị làm sai; so độ dài SQL dự đoán với SQL chuẩn ở nhóm câu khó.]** Giả thuyết cần kiểm tra: dữ liệu fit làm mô hình quen với câu SQL ngắn, nên nó rút gọn những câu cần nhiều bước.

Về mặt thực tế:
- Qwen SFT kèm L4 đạt 56,13% ở Điều kiện B.
- Gemma 4 gốc kèm L4 đạt 56,58% ở Điều kiện A, không cần huấn luyện.
- Hai con số này không so trực tiếp được vì khác điều kiện đo. Chính khoảng trống này cho thấy cần đo hai mô hình trên cùng một điều kiện (hướng phát triển thứ nhất) trước khi kết luận SFT có xứng với 8,67 giờ A100 hay không.

## 4.6.3. Phần chênh lệch tiếng Việt – tiếng Anh nằm ở đâu

Bảng 4.11 so lần thử đầu của cùng mô hình khi câu hỏi bằng tiếng Việt và khi câu hỏi bằng tiếng Anh gốc, trên cùng 1.534 câu dev.

**Bảng 4.11. Trạng thái lần thử đầu theo ngôn ngữ câu hỏi (ViBIRD dev, Điều kiện A)**

| Mô hình | Ngôn ngữ | Đúng | Lỗi hoặc quá hạn | Rỗng hoặc toàn NULL | Chạy ra dữ liệu nhưng sai | L4 sửa đúng / số câu được kích hoạt |
|---|---|---:|---:|---:|---:|---:|
| Qwen2.5-Coder-7B | Việt | 732 | 172 | 180 | 450 | 59 / 352 (16,8%) |
| | Anh | 810 | 144 | 142 | 438 | 69 / 286 (24,1%) |
| | Chênh lệch | −78 | +28 | +38 | +12 | |
| Gemma 4 E4B | Việt | 784 | 98 | 173 | 479 | 84 / 271 (31,0%) |
| | Anh | 834 | 76 | 161 | 463 | 79 / 237 (33,3%) |
| | Chênh lệch | −50 | +22 | +12 | +16 | |

Khi tính trên toàn tập, phần lớn số câu đúng bị mất khi chuyển sang tiếng Việt rơi vào nhóm lỗi hoặc rỗng: 66/78 câu (85%) ở Qwen và 34/50 câu (68%) ở Gemma 4. Nghĩa là câu hỏi tiếng Việt chủ yếu làm mô hình nối sai sang tên cột hoặc giá trị tiếng Anh. Mô hình vẫn hiểu ý câu hỏi gần như ngang bản tiếng Anh: nhóm "chạy ra dữ liệu nhưng sai" chỉ tăng 12–16 câu.

Tuy đúng loại lỗi mà L4 nhắm tới, khoảng cách vẫn không thu hẹp, vì hai lý do:
- Bản tiếng Anh cũng được L4 sửa với tỷ lệ tương đương.
- Với Qwen, phản hồi kém hiệu quả hơn khi câu hỏi bằng tiếng Việt: L4 sửa được 16,8% số câu được kích hoạt, so với 24,1% ở bản tiếng Anh. Vì thế khoảng cách của Qwen nới từ 5,21 lên 5,74 điểm, còn ở Gemma 4, nơi hai tỷ lệ gần nhau, khoảng cách hẹp lại chút ít (3,19 xuống 2,94 điểm).

Một nguyên nhân dễ thấy nhưng chiếm phần nhỏ là **chuỗi tiếng Việt lọt vào câu SQL**: 29 câu ở Qwen (1,9%) và 26 câu ở Gemma 4 (1,7%). Có hai dạng:
- **Nhãn đầu ra tiếng Việt.** Ví dụ `CASE WHEN label = '+' THEN 'Có' ELSE 'Không' END`, trong khi SQL chuẩn trả `'YES'`/`'NO'`. Dạng này chiếm 21/29 câu ở Qwen. Về nội dung, câu trả lời không sai; EX chấm sai vì so khớp chuỗi.
- **Giá trị lọc bị dịch.** Ví dụ `A3 = 'Đông Bohemia'` thay cho giá trị được lưu `'east Bohemia'`. Dạng này chiếm 15/26 câu ở Gemma 4.

Trong 26/29 và 23/26 trường hợp, chuỗi tiếng Việt được chép nguyên từ câu hỏi hoặc kiến thức ngoài đã dịch. Có chỗ chính bản dịch đã đổi nghĩa: câu bird-dev-00090 dịch "east Bohemia" thành "Đông Bắc Bohemia".

Phản hồi thực thi gần như không cứu được nhóm này. Chỉ 8/29 và 10/26 câu được kích hoạt, vì truy vấn đếm trả về 0 hoặc nhãn CASE vẫn là "có dữ liệu". Sau L4 vẫn còn 26 và 17 câu chứa chuỗi tiếng Việt. Cùng các câu đó, bản tiếng Anh đúng 10 câu ở cả hai mô hình, còn bản tiếng Việt chỉ đúng 3 câu (Qwen) và 6 câu (Gemma 4). Phần chênh này tương đương khoảng 0,3–0,5 điểm, tức chưa tới một phần mười khoảng cách Việt–Anh.

## 4.6.4. Tập tune đáng tin đến mức nào

Tập tune được dùng cho hai loại quyết định, và hai loại này chuyển sang dev với mức độ khác nhau.

**Các quyết định về phương pháp, so trên cùng một mô hình, chuyển sang dev tốt:**

| Quyết định | Trên tune | Trên dev |
|---|---|---|
| Mức tăng của L4 | +3,99 (Qwen), +3,81 (Gemma 4) | +3,97, +5,21 |
| Few-shot | Không vượt zero-shot | Giảm 2,80 điểm |
| Mức tăng của SFT | +7,44 | +5,48 |

Những so sánh này là so sánh cặp: cùng mô hình, cùng câu hỏi, chỉ khác phương pháp. Vì vậy chúng ít phụ thuộc vào việc tune có những cơ sở dữ liệu nào.

**Xếp hạng giữa hai mô hình thì không chuyển sang dev:**
- Trên tune, Qwen2.5-Coder-7B hơn Gemma 4 E4B 4,72 điểm.
- Lấy mẫu lại có hoàn lại theo cơ sở dữ liệu (bootstrap theo cụm, 10.000 lần), Qwen thắng trong 99,6% số lần. Thứ hạng trên tune là ổn định, không phải do nhiễu.
- Trên dev, Gemma 4 thắng ở 8/11 cơ sở dữ liệu, có chỗ cách xa: debit_card_specializing 57,8% so với 34,4%, thrombosis_prediction 47,9% so với 34,4%.
- Gemma 4 cũng thắng với câu hỏi tiếng Anh (54,56% so với 52,80%), nên sự đảo chiều không do ngôn ngữ.

Hai yếu tố dễ nghĩ tới đều không giải thích được sự đảo chiều:
- **Độ phức tạp SQL:** SQL chuẩn của tune còn dài hơn của dev (trung bình 176 so với 161 ký tự, cùng khoảng 0,9 phép JOIN mỗi câu).
- **Nguồn dịch:** trên tune, Qwen dẫn ở cả ba nhóm (dịch bởi người, GPT và mô hình mở).

Lời giải thích hợp lý nhất là độ mạnh yếu của mỗi mô hình phụ thuộc vào từng cơ sở dữ liệu. Tune chỉ có 7 cơ sở dữ liệu, trong đó một cơ sở dữ liệu chỉ có 6 câu, nên không đại diện được cho 11 cơ sở dữ liệu của dev.

Hệ quả cho cách đọc báo cáo:
- Việc chọn cấu hình phản hồi và chọn checkpoint trên tune là đáng tin.
- Việc chọn Qwen2.5-Coder-7B làm mô hình chính chỉ đúng với 7 cơ sở dữ liệu của tune. Giữ thêm Gemma 4 trong toàn bộ thực nghiệm là biện pháp phòng ngừa cần thiết, và trên dev nó đã phát huy tác dụng.
- Nếu làm lại, nên chọn mô hình trên một tập tune có nhiều cơ sở dữ liệu hơn, kể cả khi mỗi cơ sở dữ liệu có ít câu hơn.

---

## Ghi chú cho người duyệt (không đưa vào báo cáo)

- Tóm tắt hiện ghi "tự xem lại khi không có thông tin thực thi gần như không giúp". Câu này mâu thuẫn với 4.6.1 (Gemma 4 được +2,09 điểm ở L1), nên cần sửa khi làm lại phần khung.
- Hình 4.6 ghi tỷ lệ sửa câu rỗng là 14% / 31% / 22%, có vẻ chỉ tính trạng thái "empty". Bảng 4.10 gộp "empty" với "null", nên tỷ lệ khác đi (13% / 29% / 19%). Cần thống nhất một cách gộp.
- Có thể thêm một đoạn ở 4.6.1 về mức độ EX chấm sai các câu chấp nhận được, như ví dụ nhãn 'Có'/'Không'. Đoạn này cần bạn duyệt 50 câu ViBIRD trong `outputs/error_analysis/labels.jsonl` trước, vì nhãn hiện mới do Claude gắn và chưa có người duyệt.
