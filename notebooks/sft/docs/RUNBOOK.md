# Chạy SFT, chọn checkpoint và chấm dev

Chạy lệnh từ `D:\llm-text-to-sql`. Các ví dụ SFT dùng `gemma\run_sft.cmd`. Với Qwen, dùng `qwen\run_sft.cmd`. Gemma mặc định dùng `ayaka-cursor4/main`, Qwen dùng `huynghiem/main`.

## SFT và EX tune

Trước run mới, xác nhận dữ liệu SQLite, train/tune, các file index và audit tokenizer. `prepare` cần mã đã commit để gắn release với đúng dữ liệu và recipe. Xem [nguồn dữ liệu](../README.md#dữ-liệu-đã-chốt) và [kế hoạch](../PLAN.md).

```cmd
notebooks\sft\gemma\run_sft.cmd preview
notebooks\sft\gemma\run_sft.cmd prepare
notebooks\sft\gemma\run_sft.cmd train
notebooks\sft\gemma\run_sft.cmd result
notebooks\sft\gemma\run_sft.cmd serve
notebooks\sft\gemma\run_sft.cmd select --endpoint https://URL_MODAL_CUA_BAN/v1
```

| Lệnh | Việc thực hiện |
|---|---|
| `preview` | Xem cấu hình và session local |
| `prepare` | Tạo hoặc kiểm tra audit, chuẩn bị snapshot, deploy app và chạy CPU preflight. Dùng `prepare --reuse-snapshot` nếu snapshot đã có trên workspace của mô hình |
| `train` | Gửi job A100-80GB và lưu call ID |
| `result` | Chờ hoặc lấy kết quả của call đã ghi rồi lưu run ID |
| `serve` | Xác minh adapter, chuẩn bị secret `vits-vllm` và mở inference L40S/BF16. Dùng `LLM_API_KEY` phù hợp với secret đang có |
| `select` | Chấm EX trên 551 câu tune cho checkpoint 511 và 1.022, chọn EX cao nhất và ưu tiên mốc sớm hơn nếu hòa. Sau khi lưu `selection.json`, app inference tự dừng |

Khi mở lại laptop, dùng `result` để theo dõi call đã gửi. Nếu bị ngắt trước khi lưu call ID, tra đúng call trên Modal rồi truyền `result --call-id CALL_ID_THAT`. Với lượt `select` bị gián đoạn, các ID đã lưu được tái sử dụng khi tiếp tục. Nếu app inference đã dừng, lấy endpoint mới bằng `serve` trước khi chạy lại `select`. Dùng `run_sft.cmd stop` để dừng app inference của lượt tune.

Theo dõi train bằng `gemma\watch_sft.cmd` hoặc `qwen\watch_sft.cmd` dưới `notebooks\sft`. Mỗi mô hình cũng có `watch_gpu.cmd` và `watch_ex.cmd`. Xem [artifact và hướng dẫn lấy log](ARTIFACTS.md) để tải kết quả hoặc khôi phục run từ checkpoint.

## Chấm dev

Sau khi chọn checkpoint trên tune, chạy lệnh của mô hình cần đánh giá. Controller lấy checkpoint từ `selection.json`, kiểm tra hash adapter và chấm base cùng SFT trên đủ 1.534 ID.

```cmd
notebooks\sft\gemma\run_dev.cmd
notebooks\sft\qwen\run_dev.cmd
notebooks\sft\shared\watch_dev.cmd --once
```

Mỗi model dùng một controller. Wrapper Gemma có profile dự phòng `huynghiem` khi quota hoặc dịch vụ chặn lượt chạy. Khi nối tiếp, controller dùng lại prediction đã lưu nếu dữ liệu, prompt, cấu hình sinh và trọng số vẫn khớp. App inference riêng có hậu tố `-dev` và dừng sau khi sinh xong.

SQLite chạy trên máy local với `timeout=None` cho cả prediction và gold. Hai controller dùng khóa chung để tránh chấm CPU đồng thời. Nếu SQL chuẩn lỗi, controller ghi `completed_with_gold_errors`. Giữ máy local hoạt động khi sinh và chấm. Dùng `watch_dev.cmd --model gemma-4-e4b` nếu chỉ muốn xem Gemma.

Điểm từng lượt và chính sách chấm nằm trong [bảng EX dev](../SFT_BENCHMARK_SUMMARY.md). Đường dẫn prediction, score và bản sao Modal nằm trong [ARTIFACTS.md](ARTIFACTS.md#kết-quả-dev).
