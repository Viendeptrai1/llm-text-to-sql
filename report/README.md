# Báo cáo tiểu luận

**Đề tài:** Cải thiện khả năng suy luận của LLM trong bài toán Text-to-SQL tiếng Việt bằng phản hồi thực thi.

Thư mục này chứa bộ báo cáo hoàn chỉnh trên bộ dữ liệu **ViBIRD** (`hoadm/vibird`), bao gồm các chương rời viết bằng Markdown, các hình vẽ 300 DPI, bản Markdown tổng hợp và bản Microsoft Word `.docx`.

**Bản chính là `bao-cao-hoan-chinh.docx`.** Ngày 28/11/2026, bản Word được rút gọn và sửa trực tiếp (khoảng 36.000 → 19.500 từ, 62 trang); các tệp Markdown trong thư mục này là bản nháp cũ dài hơn và không còn khớp với bản Word.

## Danh mục tệp

| Tệp / Thư mục | Nội dung |
|---|---|
| [bao-cao-hoan-chinh.md](bao-cao-hoan-chinh.md) | Bản báo cáo tổng hợp hoàn chỉnh (từ Mở đầu đến hết Phụ lục D) |
| [bao-cao-hoan-chinh.docx](bao-cao-hoan-chinh.docx) | Bản xuất Word hoàn chỉnh chuẩn Mẫu 5 Khoa CNTT HCMUTE (bìa chính/phụ kèm logo, phiếu nhận xét GVHD/GVPB, Lời cảm ơn, Tóm tắt, mục lục tự động, Times New Roman 13 pt giãn dòng 1,5, lề 2–2–3–2 cm, 23 bảng và 14 hình vẽ) |
| [chuong/00a-phan-dau.md](chuong/00a-phan-dau.md) | Lời cảm ơn, Tóm tắt và Danh mục ký hiệu – chữ viết tắt (A–Z) |
| [muc-luc.md](muc-luc.md) | Mục lục chi tiết toàn bộ báo cáo |
| [thuat-ngu.md](thuat-ngu.md) | Bảng thuật ngữ và từ viết tắt thống nhất |
| [tai-lieu-tham-khao.md](tai-lieu-tham-khao.md) | Danh mục 22 tài liệu tham khảo đã đối chiếu |
| [chuong/](chuong/) | Từng chương rời (`00-mo-dau.md` đến `06-ket-luan.md` và `phu-luc.md`) |
| [hinh/](hinh/) | Sơ đồ chương 3 (vẽ bằng `ve_so_do.py`) và ảnh chụp ViSQL chương 5 (`hinh-5-*`). Biểu đồ chương 4 lấy từ `notebooks/benchmark/figures/report/` (notebook 14, mục "Hình cho báo cáo"); các tệp `hinh-4-*` là hình của bản cũ, không còn dùng |

## Quy ước phương pháp và số liệu

- Mọi con số thực nghiệm được trích xuất trực tiếp từ các tệp kết quả JSON/JSONL đã khóa trong `outputs/`, `splits/vibird_train.json`, và các kết quả SFT trên nhánh `research/huy-final-v01`.
- Phân tách rạch ròi vai trò các tập dữ liệu trên ViBIRD:
  - tập `tune` (551 câu / 7 cơ sở dữ liệu) chỉ dùng cho chọn mô hình, thí nghiệm ablation và chọn checkpoint SFT;
  - tập `fit` (8.270 câu / 62 cơ sở dữ liệu, sàng lọc còn 8.162 mẫu cho SFT) dùng cho đối chứng few-shot và huấn luyện QLoRA;
  - tập `dev` (1.534 câu / 11 cơ sở dữ liệu) giữ nguyên vẹn 100%, chỉ chạy đúng một lần cho mỗi cấu hình báo cáo chính.
- Tách biệt rõ hai điều kiện thực nghiệm trong toàn báo cáo:
  - **Điều kiện A:** vLLM 0.34.0 (bf16) trên 1 × NVIDIA L4 24 GB, không chèn mô tả cột, giới hạn thực thi SQL 30 giây.
  - **Điều kiện B:** Transformers + PEFT (NF4/fp16 trên Kaggle T4 khi đánh giá; A100-SXM4-80GB khi huấn luyện), prompt có đầy đủ mô tả cột từ `metadata.jsonl`, không giới hạn thời gian SQL.
- Thống nhất thuật ngữ theo [thuat-ngu.md](thuat-ngu.md).
