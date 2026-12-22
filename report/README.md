# Báo cáo tiểu luận

**Đề tài:** Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi.

Báo cáo có hai bản cùng nội dung. Từ bản 6 chương (18/12/2026), hai bản được sửa riêng, nên khi sửa một bản cần sửa cả bản kia:

- **[bao-cao-hoan-chinh.docx](bao-cao-hoan-chinh.docx)**: bản chính, theo Mẫu 5 Khoa CNTT HCMUTE (khoảng 25.000 từ, 31 bảng, 15 hình, 24 tài liệu tham khảo). Khi mở bằng Word, chọn **Yes** để cập nhật mục lục và số trang.
- **Các tệp Markdown** trong thư mục này: bản đọc nhanh của cùng nội dung.

Lịch sử: ngày 28/11/2026 bản Word được rút gọn từ khoảng 36.000 xuống khoảng 19.500 từ; ngày 29/11/2026 thêm mục 4.6 Thảo luận và sửa câu hỏi nghiên cứu, Tóm tắt, Mở đầu, Kết luận, phần tổng quan và tài liệu tham khảo theo góp ý phản biện.

## Danh mục tệp

| Tệp / Thư mục | Nội dung |
|---|---|
| [bao-cao-hoan-chinh.docx](bao-cao-hoan-chinh.docx) | Bản Word hoàn chỉnh: bìa, phiếu nhận xét, Lời cảm ơn, Tóm tắt, mục lục tự động, Times New Roman 13 pt, giãn dòng 1,5, lề 2–2–3–2 cm |
| [bao-cao-hoan-chinh.md](bao-cao-hoan-chinh.md) | Bản Markdown ghép đủ, từ Lời cảm ơn đến hết Phụ lục D |
| [muc-luc.md](muc-luc.md) | Mục lục, danh mục bảng và danh mục hình |
| [chuong/](chuong/) | Từng phần rời: `00a-phan-dau.md` (Lời cảm ơn, Tóm tắt, Danh mục ký hiệu), `00-mo-dau.md` đến `07-ket-luan.md`, `phu-luc.md`. Sửa Markdown ở đây rồi chạy, từ gốc repo, `python3 report/scripts/ghep_markdown.py` để ghép lại `bao-cao-hoan-chinh.md` |
| [tai-lieu-tham-khao.md](tai-lieu-tham-khao.md) | 24 tài liệu tham khảo |
| [thuat-ngu.md](thuat-ngu.md) | Quy ước dịch thuật ngữ dùng khi viết |
| [hinh/](hinh/) | Hình của báo cáo (xem dưới) |
| [scripts/](scripts/) | `ghep_markdown.py` ghép các tệp con thành `bao-cao-hoan-chinh.md`. `ve_bieu_do_chuong_3.py` và `ve_bieu_do_chuong_5.py` vẽ biểu đồ. `*_content.py`, `build_docx.py` và `build_markdown.py` thuộc bản 5 chương cũ: **không chạy hai script build này**, vì chúng ghi đè bản 6 chương |

## Hình

- `hinh-3-*`: sơ đồ Chương 3, vẽ bằng [hinh/ve_so_do.py](hinh/ve_so_do.py).
- `hinh-4-*`: biểu đồ đã lưu của Chương 4, được dùng khi dựng lại báo cáo này. Biểu đồ của lượt SFT Qwen và Gemma mới nằm trong [notebook kết quả SFT](../notebooks/11_ket_qua_sft/11_bao_cao_sft.ipynb).
- `hinh-5-*`: ảnh chụp ứng dụng ViSQL ở Chương 5.

## Quy ước phương pháp và số liệu

- Mọi con số thực nghiệm lấy từ các tệp kết quả trong `outputs/`, `splits/vibird_train.json` và nhật ký huấn luyện SFT trong `notebooks/11_ket_qua_sft/` (xem [docs/ket-qua.md](../docs/ket-qua.md)).
- Tên các tập trong báo cáo (theo vai trò) và trong mã nguồn:
  - **tập kiểm định** (`tune`, 551 câu, 7 cơ sở dữ liệu): chọn mô hình, thiết kế phản hồi, chọn few-shot, checkpoint và hệ số α của SFT;
  - **tập huấn luyện** (`fit`, 8.270 câu, 62 cơ sở dữ liệu): kho ví dụ few-shot; **dữ liệu SFT** (8.162 mẫu) lấy từ tập này;
  - **tập kiểm tra** (`dev`, phần dev của ViBIRD, 1.534 câu, 11 cơ sở dữ liệu): chỉ dùng để báo cáo, mỗi cấu hình chốt chạy một lần, không lọc câu nào;
  - hai tập đầu tách từ phần train của ViBIRD (`train`, 9.428 câu). Ba tên này được định nghĩa một lần ở mục 3.2; bảng đối chiếu ở Phụ lục D, thuật ngữ đầy đủ ở [thuat-ngu.md](thuat-ngu.md).
- Hai thiết lập đo, chỉ so sánh trong cùng một thiết lập:
  - **Điều kiện A** (sàng lọc): vLLM 0.34.0 (bf16) trên 1 × NVIDIA L4 24 GB, prompt không có mô tả cột.
  - **Đầu vào D** (mọi kết quả chính, kể cả hai mô hình SFT): vLLM 0.34.0 (bf16) trên NVIDIA L40S, prompt có toàn bộ mô tả cột; adapter LoRA nạp cạnh mô hình gốc. Huấn luyện LoRA chạy trên A100 80 GB.
  - Lúc chạy, SQL giới hạn 30 giây; khi chấm tập kiểm tra, SQL của mô hình được 300 giây và SQL chuẩn không giới hạn (`scripts/rescore_timeouts.py`).
