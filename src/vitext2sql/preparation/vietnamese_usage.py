"""Write a small usage guide next to a verified Vietnamese SFT package."""

import hashlib
import json
from pathlib import Path

from .vietnamese_exclusions import read_vietnamese_exclusions
from .vietnamese_sft import OUTPUT_DIR, peek_vietnamese_sft_manifest


def _sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_vietnamese_usage(root, data_dir):
    """Describe the current package without starting model training or GPU work."""
    root, data_dir = Path(root), Path(data_dir)
    out = data_dir / OUTPUT_DIR
    manifest = peek_vietnamese_sft_manifest(data_dir)
    exclusions = read_vietnamese_exclusions(root, data_dir)
    token_path = out / "token_audit_qwen.json"
    if token_path.is_file():
        token = json.loads(token_path.read_bytes())
        if token["dataset_manifest_sha256"] != _sha256(out / "manifest.json"):
            raise ValueError("Token audit does not match the dataset manifest")
        for split in ("train", "tune"):
            info = token["splits"][split]
            if (
                _sha256(out / f"{split}_token_lengths_qwen.jsonl") != info["lengths_sha256"]
                or info["source_sha256"] != manifest["output_sha256"][f"{split}.jsonl"]
                or info["index_sha256"] != manifest["output_sha256"][f"{split}_index.jsonl"]
            ):
                raise ValueError(f"Token audit does not match {split}")
        token_text = (
            f"Tokenizer: `{token['model']}`; revision `{token['revision']}`. "
            "Độ dài đã tính cả SQL và không cắt ngắn. "
            f"Train dài nhất {token['splits']['train']['total_tokens']['quantiles']['100']} token; "
            f"tune dài nhất {token['splits']['tune']['total_tokens']['quantiles']['100']} token. "
            "Xem `token_audit_qwen.json` để biết phân phối và số mẫu vượt từng ngưỡng."
        )
    else:
        token_text = "Chưa có kết quả đếm token khớp với gói này."
    counts = manifest["counts"]
    text = f"""# Gói SFT ViBIRD tiếng Việt

Gói này có **{counts["train"]} record train** và **{counts["tune"]} record tune**.
Train chỉ dùng ID thuộc `fit` chính thức và đã qua sàng lọc; `tune` được giữ
đầy đủ để đánh giá, không dùng cập nhật trọng số. Dev không tham gia gói này.
Có {exclusions["fit_excluded"]} ID fit chưa vào train và
{exclusions["clean_outside_fit"]} ID clean nằm ngoài fit, không tự thêm vào train.

## Các file

- `train.jsonl`, `tune.jsonl`: mỗi dòng có `messages` gồm `system`, `user`, `assistant`.
  `user` có schema SQLite, toàn bộ mô tả cột có sẵn của database, evidence và
  câu hỏi tiếng Việt; `assistant` là SQL đáp án.
  Evidence tiếng Anh của năm mẫu thiếu bản Việt đã được dịch và đối chiếu
  với bản gốc. Khi không có evidence gốc dùng được, prompt ghi
  `Không có thông tin.` và không tự bổ sung evidence từ CSV.
- `train_index.jsonl`, `tune_index.jsonl`: ID, database và provenance theo cùng
  thứ tự với file hội thoại. Giữ ID khi xáo trộn hoặc nối dữ liệu.
- `metadata.jsonl`: metadata đã kiểm tra, dùng chung khi tạo prompt đánh giá.
- `review.jsonl`, `fit_exclusions.jsonl`, `clean_outside_fit.jsonl`: các quyết định
  cần xem lại hoặc không vào train; `fit_exclusions_summary.json` có hash và số lượng.
- `manifest.json`: hash nguồn, code, SQLite và file gói; đọc file này làm nguồn
  chính xác hơn là chép lại số lượng từ tài liệu.
- `token_audit_qwen.json`, `train_token_lengths_qwen.jsonl`,
  `tune_token_lengths_qwen.jsonl`: thông tin tokenizer và độ dài theo ID.

## Sử dụng

Dùng `train.jsonl` để huấn luyện; `tune.jsonl` chỉ để validation/chọn cấu hình.
Áp dụng đúng chat template của model, tính loss trên SQL của `assistant`, mask
`system`, `user` và padding. Dùng trainer `vitext2sql.training.cli` của repo;
kiểm tra nhãn và EOS bằng mẫu thật trước khi huấn luyện.

{token_text}

Khi đánh giá bằng pipeline của repo, cần `--lang vi` và
`--column-descriptions data/processed/vibird_sft_vi/metadata.jsonl`; chỉ chạy
sau khi đã có model server và được phép sử dụng tài nguyên. Không đưa SQL đáp án
vào prompt hoặc dùng Dev để chọn checkpoint.

Để tái lập cần repository, split, dữ liệu ViBIRD gốc, SQLite/CSV và các file
nguồn được băm trong `manifest.json`. Xác minh sâu trên cloud bằng
`read_vietnamese_sft(ROOT, DATA_DIR)`; thao tác này đọc toàn bộ SQLite.
`peek_vietnamese_sft_manifest(DATA_DIR)` chỉ kiểm tra manifest, không thay thế
xác minh sâu. Nếu đổi source, prompt, model hoặc tokenizer, tạo và kiểm tra lại.

`clean` không chứng nhận mọi SQL đúng nghĩa; evidence hoặc mô tả còn thiếu không
được tự bịa. Kết quả fine-tuning phải được đọc từ run đã xác minh, không suy ra từ gói dữ liệu.
"""
    path = out / "README.md"
    temp = path.with_suffix(".md.tmp")
    temp.write_text(text, encoding="utf-8")
    temp.replace(path)
    return path
