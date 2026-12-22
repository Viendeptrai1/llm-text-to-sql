# Báo cáo bản 2

Bản sắp xếp lại của [`report/`](../report/) theo gợi ý mục lục của khoa: 5 chương, bỏ chương Cơ sở lý thuyết riêng. Bản trong `report/` giữ nguyên.

- [bao-cao-hoan-chinh.docx](bao-cao-hoan-chinh.docx): bản Word, tạo từ bản Markdown. Nếu sửa tay trong Word thì phải sửa cả Markdown, vì lần tạo sau sẽ ghi đè.
- [bao-cao-hoan-chinh.md](bao-cao-hoan-chinh.md): bản ghép đủ.
- [muc-luc.md](muc-luc.md): mục lục, danh mục bảng, thuật toán và hình.
- [QUY-TAC-VIET.md](QUY-TAC-VIET.md): quy tắc viết, đọc trước khi sửa nội dung.
- `chuong/`: từng chương. Sửa ở đây rồi chạy, từ gốc repo, `python3 report2/scripts/ghep_markdown.py`.
- Tạo lại bản Word: `uv run --no-project --with python-docx python report2/scripts/tao_word.py` (cần pandoc). Script tự mở Microsoft Word để điền mục lục, danh mục bảng và hình rồi lưu; các tài liệu khác đang mở trong Word không bị ảnh hưởng; nếu chính file báo cáo đang mở trong Word thì bước này bị bỏ qua, khi đó mở file bằng Word, nhấn Cmd+A, F9 và lưu. Bìa và phiếu nhận xét lấy từ `scripts/khung-bao-cao.docx`.
- `hinh/`: các hình được dùng. Tên tệp giữ như trong `report/hinh/`, nên số trong tên tệp không trùng với số hình mới. Hai sơ đồ của Chương 4 vẽ bằng `uv run --group eda python report2/scripts/ve_hinh_chuong_4.py`. Ảnh chụp ViSQL tạo bằng `report2/scripts/chup_visql.py`, cách chạy mô hình ở [docs/van-hanh.md](../docs/van-hanh.md); dữ liệu thô của các ảnh ở `outputs/visql-eval/anh-chuong-4/`.

## Nội dung cũ nằm ở đâu

| Bản cũ (`report/`) | Bản mới (`report2/`) |
|:---|:---|
| Mở đầu 1–3 | Mở đầu 1–3 |
| Mở đầu 4 | Bỏ, trùng với Chương 3 |
| Mở đầu 5, mục 1.2.3 | 1.1.3 |
| 1.1 | 1.1.1, 1.1.2 |
| 1.2.1, 1.2.2 | 1.2.2, 1.2.3 |
| 2.1, 2.2, 2.4.1 | Rút gọn trong 1.2.1 |
| 2.3 | 1.1.2 |
| 2.4.2 | Bỏ, công thức mất mát đã có ở 2.1.3 |
| 2.4.3 | 2.1.2 |
| 2.5, 5.1.5 | 3.2.4, công thức Soft F1 ở Phụ lục E |
| 2.6 | Phụ lục E |
| 3.1, 3.2 / 3.3 / 3.4 | 3.1.1 / 3.1.2 (thêm Bảng 3.2) / 3.1.3 |
| 4.1 | Mở đầu Chương 2 |
| 4.2, 4.3, 4.4 | 2.1, 2.2, 2.3 |
| 4.4.5, 4.5.2 | 2.4 |
| 4.5.1 | 2.1.3c, 2.4, 3.2.3a |
| 5.1.1, 5.1.4 | 3.2.3 |
| 5.1.2 | Bỏ, trùng với 3.1 |
| 5.1.3, 5.2 | 3.2.1 |
| 5.3.1, 5.4 | 3.2.2 |
| 5.3.2, 5.3.3, 5.5.2 | 3.3.3 |
| 5.5.1, 5.5.3, 5.5.4 | 3.3.1 (phần few-shot và tự xem lại ở 3.3.2) |
| 5.6.1, 5.6.2, 5.6.4 | 3.3.4 |
| 5.6.3 | 3.3.2 |
| Chương 6 | Chương 4 |
| Kết luận | Chương 5 |
