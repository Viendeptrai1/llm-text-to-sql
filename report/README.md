# Báo cáo tiểu luận

**Đề tài:** Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi.

Báo cáo có hai bản, cùng sinh từ các module nội dung trong [scripts/](scripts/) nên chữ và số liệu khớp nhau:

- **[bao-cao-hoan-chinh.docx](bao-cao-hoan-chinh.docx)**: bản chính, theo Mẫu 5 Khoa CNTT HCMUTE (khoảng 22.000 từ, 69 trang, 25 bảng, 14 hình, 24 tài liệu tham khảo). Khi mở bằng Word, chọn **Yes** để cập nhật mục lục và số trang.
- **Các tệp Markdown** trong thư mục này: bản đọc nhanh của cùng nội dung.

Lịch sử: ngày 28/11/2026 bản Word được rút gọn từ khoảng 36.000 xuống khoảng 19.500 từ; ngày 29/11/2026 thêm mục 4.6 Thảo luận và sửa câu hỏi nghiên cứu, Tóm tắt, Mở đầu, Kết luận, phần tổng quan và tài liệu tham khảo theo góp ý phản biện.

## Danh mục tệp

| Tệp / Thư mục | Nội dung |
|---|---|
| [bao-cao-hoan-chinh.docx](bao-cao-hoan-chinh.docx) | Bản Word hoàn chỉnh: bìa, phiếu nhận xét, Lời cảm ơn, Tóm tắt, mục lục tự động, Times New Roman 13 pt, giãn dòng 1,5, lề 2–2–3–2 cm |
| [bao-cao-hoan-chinh.md](bao-cao-hoan-chinh.md) | Bản Markdown ghép đủ, từ Lời cảm ơn đến hết Phụ lục D |
| [muc-luc.md](muc-luc.md) | Mục lục, danh mục bảng và danh mục hình |
| [chuong/](chuong/) | Từng phần rời: `00a-phan-dau.md` (Lời cảm ơn, Tóm tắt, Danh mục ký hiệu), `00-mo-dau.md` đến `06-ket-luan.md`, `phu-luc.md` |
| [tai-lieu-tham-khao.md](tai-lieu-tham-khao.md) | 24 tài liệu tham khảo |
| [thuat-ngu.md](thuat-ngu.md) | Quy ước dịch thuật ngữ dùng khi viết |
| [hinh/](hinh/) | Hình của báo cáo (xem dưới) |
| [scripts/](scripts/) | Nguồn của báo cáo: nội dung từng chương (`*_content.py`), danh mục tham khảo (`references_content.py`), `build_docx.py` dựng bản Word, `build_markdown.py` sinh Markdown (cần pandoc) và `discussion_stats.py` tính số liệu cho mục 4.6. Sửa nội dung trong các module rồi chạy, từ gốc repo, `python3 report/scripts/build_docx.py && python3 report/scripts/build_markdown.py` |

## Hình

- `hinh-3-*`: sơ đồ Chương 3, vẽ bằng [hinh/ve_so_do.py](hinh/ve_so_do.py).
- `hinh-4-*`: biểu đồ Chương 4. Hình 4.1–4.4 và 4.6–4.9 do notebook [14_tong_hop_benchmark](../notebooks/benchmark/14_tong_hop_benchmark.ipynb) vẽ (mục "Hình cho báo cáo", xuất vào `notebooks/benchmark/figures/report/`, thư mục không đưa vào git) rồi chép sang đây. Hình 4.5 (loss SFT) lấy từ notebook [11_ket_qua_fine_tuning](../notebooks/results/11_ket_qua_fine_tuning.ipynb).
- `hinh-5-*`: ảnh chụp ứng dụng ViSQL ở Chương 5.

## Quy ước phương pháp và số liệu

- Mọi con số thực nghiệm lấy từ các tệp kết quả trong `outputs/`, `splits/vibird_train.json` và kết quả SFT ở `D:/vits-training-archive/` (xem [docs/ket-qua.md](../docs/ket-qua.md)).
- Tên các tập trong báo cáo (theo vai trò) và trong mã nguồn:
  - **tập kiểm định** (`tune`, 551 câu, 7 cơ sở dữ liệu): chọn mô hình, thiết kế phản hồi, chọn few-shot và checkpoint SFT;
  - **tập huấn luyện** (`fit`, 8.270 câu, 62 cơ sở dữ liệu): kho ví dụ few-shot; **dữ liệu SFT** (8.162 mẫu) lấy từ tập này;
  - **tập kiểm tra** (`dev`, tập dev của ViBIRD, 1.534 câu, 11 cơ sở dữ liệu): chỉ dùng để báo cáo, mỗi cấu hình chốt chạy một lần, không lọc câu nào;
  - hai tập đầu tách từ **tập nguồn ViBIRD-train** (`train`, 9.428 câu). Bảng thuật ngữ đầy đủ ở [thuat-ngu.md](thuat-ngu.md).
- Hai điều kiện đo, chỉ so sánh trong cùng một điều kiện:
  - **Điều kiện A:** vLLM 0.34.0 (bf16) trên 1 × NVIDIA L4 24 GB, prompt không có mô tả cột, giới hạn chạy SQL 30 giây.
  - **Điều kiện B:** Transformers + PEFT (NF4/fp16) trên NVIDIA T4, prompt có toàn bộ mô tả cột, không giới hạn thời gian chạy SQL. Huấn luyện chạy trên A100 80 GB.
