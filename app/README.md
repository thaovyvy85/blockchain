# Dashboard kết quả

Trang tĩnh (HTML, CSS, JavaScript, không cần cài gói, không cần build) đọc trực tiếp các tệp trong `results/final/` và `e0/`, và kiểm tra hash của chúng trên Sepolia.

## Chạy

Từ thư mục gốc của repo:

```powershell
python app/serve.py
```

Mở http://127.0.0.1:8355/ . Đổi cổng bằng `--port 9000`. Không mở `index.html` bằng cách bấm đúp, vì trình duyệt sẽ chặn việc đọc CSV từ tệp cục bộ.

`serve.py` chỉ phục vụ `app/`, `results/final/` và các tệp `e0/*.csv`. `.env`, keystore và `results/raw/` không truy cập được qua server này.

## Các mục

Giao diện bằng tiếng Anh. Kịch bản demo (tiếng Việt) ở [`docs/demo_script.md`](../docs/demo_script.md).

| Mục | Dữ liệu |
|---|---|
| Results | `reentrancy_metrics.csv`, `reentrancy_delta.csv`, `coverage.csv`, `coverage_delta.csv`, `efficiency.csv`, `stability.csv`, `manifest.json`, `e0/x3_flip*.csv` (RQ-A), `e0/x4_slither_summary.csv` (RQ-B) |
| On-chain verification | `manifest.json`, `registry_log.csv`, hợp đồng `ResultRegistry` trên Sepolia |

Trang **Results** gộp ba mục cũ (Overview, 2024 → 2026, Performance) thành một trang cuộn, chia bằng các nhãn "2024 → 2026" và "Performance". Chi tiết dài nằm trong các khung gập (Detailed results, Vulnerability-type coverage, Change on Reentrancy, Which functions flip, RQ-B, Coverage change, Exact values, Stability); bấm tiêu đề để mở. Địa chỉ cũ `#/overview`, `#/changes`, `#/performance` vẫn mở trang Results. Trên trang On-chain verification, "Tamper test" và "Check your own file" cũng là khung gập.

Trang không chứa con số nào gõ tay: chạy lại `make metrics` hoặc `python e0/...` rồi tải lại trang là thấy số mới.

Giao diện được giữ gọn: không có ghi chú, chú thích dưới bảng, dòng mô tả dưới tiêu đề trang hay khối "Research insights". Kết luận về khoảng tin cậy chạm 0 chỉ còn thể hiện qua nhãn "observed" / "significant" trên các thẻ KPI, biểu đồ và bảng.

## Tương tác

- **Results, thanh lọc ở đầu trang**: lọc theo công cụ, phiên bản (2024 hoặc 2026) và sắp xếp theo Recall, Precision hoặc F1. Biểu đồ cột, bảng chi tiết và toàn bộ mục Performance (hai biểu đồ, bảng giá trị, bảng ổn định) cập nhật cùng lúc; các thẻ KPI không đổi theo bộ lọc. Sắp xếp chỉ áp cho biểu đồ cột và bảng chi tiết.
- **Results, mục 2024 → 2026**: lọc theo metric và chỉ hiện thay đổi có khoảng tin cậy loại trừ 0 ("Significant only"). Biểu đồ dumbbell và bảng thay đổi cập nhật cùng lúc. Với dữ liệu hiện tại, chọn "Significant only" cho kết quả rỗng, và trang nói đúng như vậy.
- **On-chain verification, Tamper test**: chọn một tệp trong manifest, đảo một bit tại vị trí byte tùy chọn (hoặc byte ngẫu nhiên). Trang tính lại SHA-256, tô các chữ số hex khác đi, và hỏi hợp đồng về cả bản gốc lẫn bản đã sửa (bản gốc: registered, bản sửa: not on chain). Tệp được đọc từ `results/final/` cục bộ; nếu bản gốc báo "not on chain" thì bản cục bộ khác bản đã phát hành (ví dụ CRLF).

## Xác minh on-chain

- Phần đọc chỉ gọi `verify(bytes32)`, `get_record(bytes32)`, `owner()` qua `eth_call`. Dashboard không bao giờ cầm khóa riêng; phần ghi dùng ví của bạn để ký.
- Mặc định dùng RPC công khai `https://ethereum-sepolia-rpc.publicnode.com`. Có thể đổi trên trang; giá trị được lưu trong `localStorage` của trình duyệt. **Không dán URL RPC có khóa API (Alchemy, Infura) vào đây.**
- Có thể kéo tệp kết quả vào trang: SHA-256 được tính trong trình duyệt, tệp không rời máy. Tệp phải trùng từng byte với bản đã đăng ký; tệp Git đã đổi sang CRLF sẽ cho hash khác.
- Địa chỉ hợp đồng nằm ở đầu `app/app.js` (`CONTRACTS`), khớp bảng triển khai trong `README.md` gốc. Bốn byte đầu của hàm (`SEL`) đã được tính từ keccak256 và kiểm với vector thử chuẩn.

## Giới hạn

- Phần ghi (Register a new hash) đã được thử với Anvil thật (ghi `comparison.csv`, đọc lại bằng web3, hash trùng bị chặn); chưa thử với MetaMask hay Sepolia. Đăng ký hàng loạt vẫn làm qua `scripts/register_results.py` (Ape).
- Chưa có biểu đồ cho từng loại lỗi trong 45 loại; độ phủ hiển thị dưới dạng bảng.
- Mới thử bằng trình duyệt tích hợp của ứng dụng Claude (cỡ máy tính và 375 px, không tràn ngang); chưa thử Safari và Firefox.

## Giao diện

- Không có thư viện ngoài, không cần build. Biểu đồ (cột nhóm, dumbbell, khoảng tin cậy, độ phủ) vẽ bằng HTML/CSS từ chính các file CSV ở trên; biểu tượng là Lucide (ISC) nhúng sẵn trong `app.js`.
- Phông chữ: dùng Inter nếu máy đã cài, nếu không thì dùng phông hệ thống. Không tải phông từ mạng.
- Quy ước màu: mỗi công cụ một màu cố định (Slither xanh dương, Mythril tím, SmartCheck cam, Aderyn xanh ngọc); Recall/Precision/F1 là ba sắc chàm. Thay đổi có khoảng tin cậy chạm 0 luôn hiển thị là "observed" (viền đứt), chỉ "significant" mới có màu đỏ hoặc xanh.

## Đăng ký hash mới (mục "Register a new hash")

Trang On-chain verification có thêm phần ghi: chọn tệp (hoặc dán SHA-256), nhập label (≤ 64 byte) và URI (≤ 128 byte), bấm **Review transaction**, kiểm lại bản tóm tắt rồi bấm **Send transaction**. Dashboard không bao giờ cầm khóa riêng; giao dịch do ví ký.

- **Sepolia:** cần MetaMask trong cùng trình duyệt, ví phải là tài khoản `owner` của contract và đang ở mạng Sepolia. Trang tự kiểm owner, hash trùng và độ dài trước khi gửi, và cảnh báo rằng bản ghi trên Sepolia là vĩnh viễn.
- **Local (Anvil):** chạy Anvil (ví dụ `docker run -d --name sast-anvil -p 127.0.0.1:8545:8545 ghcr.io/foundry-rs/foundry:latest "anvil --host 0.0.0.0"`), deploy bằng `python scripts/deploy_local.py` (cần `pip install "vyper==0.4.3" web3`; không cần Ape; script từ chối mọi RPC không phải localhost và không ghi gì vào `results/final/`). Chọn "Local registry (Anvil)", dán địa chỉ script in ra (trên Anvil mới luôn là `0x5FbDB2315678afecb367f032d93F642f64180aa3`); RPC tự đổi thành `http://127.0.0.1:8545`. Anvil khởi động lại là mất chuỗi, phải deploy lại. Anvil có sẵn tài khoản mở khóa nên không cần ví. Đây là cách demo "Thực hiện Transaction" mà không đụng bản ghi thật.
- Lưu ý: `register_results.py` ghi đè `results/final/registry_log.csv`; đừng chạy nó trên máy demo nếu không muốn đổi tệp đã băm.
