# Kịch bản demo dashboard (khoảng 5 phút)

Chỉ phần demo dashboard; phần bài toán, kiến trúc, hợp đồng và kết luận đã có trong slide. Giao diện bằng tiếng Anh, lời thuyết trình bằng tiếng Việt. Mọi con số lấy từ `results/final` và `e0`; nếu số trên màn hình khác, tin màn hình và sửa kịch bản.

## Trước giờ demo

| Việc | Cách làm |
|---|---|
| Chạy dashboard | `python app/serve.py`, mở http://127.0.0.1:8355/ , cửa sổ trình duyệt toàn màn hình |
| Kiểm tra mạng | Vào "On-chain verification", bấm **Check all** một lần: phải ra 11 trên 11 |
| Dự phòng không mạng | Ảnh chụp trang Results và trang On-chain verification sau khi **Check all** |
| Tệp kéo thả | Bản `comparison.csv` lấy từ GitHub Release (không dùng bản Git đã đổi CRLF) và một bản đã sửa một byte |
| Mở sẵn | Một tab Etherscan địa chỉ `0xbf79Fba7fF16159246cD0E541CC5fF0AC1e9ADDD` |
| Anvil cho bước ghi | Trong một **bản sao repo riêng** (vì `register_results.py` ghi đè `results/final/registry_log.csv`): chạy `anvil`, rồi `ape run deploy --network ethereum:local:foundry`; địa chỉ contract nằm trong `deployment.json` của bản sao đó. Tập trước một lần: chưa ai chạy luồng này với Anvil thật. |

Không mở `.env`, keystore hay URL RPC có khóa API trên màn hình chiếu.

## Trình tự

| Thời gian | Màn hình | Làm gì và nói gì |
|---|---|---|
| 0:00–0:20 | Thanh bên và tiêu đề | Nói dashboard chỉ có hai mục: **Results** (mọi số liệu) và **On-chain verification**. Chỉ vào khối "Dataset" (SmartBugs-Curated, commit 230e649, 143 hợp đồng) và "Frozen configuration" (hash cấu hình). |
| 0:20–1:10 | **Results**, ba thẻ KPI | Slither 0.11.6 recall 0,94 và Mythril 0.24.8 recall 0,81. Thay đổi so với bản 2024 là −0,065 và −0,129, đều ghi "observed" (viền đứt) vì khoảng tin cậy chạm 0. Chỉ khi khoảng tin cậy không chứa 0 thẻ mới tô màu và ghi "significant". Dòng cuối mỗi thẻ: Slither mất 2 trên 31 hàm, Mythril mất 5 và được thêm 1 (p = 0,50 và 0,22). Thẻ thứ ba: 11 tệp kết quả có hash. |
| 1:10–1:50 | **Results**, thanh lọc và biểu đồ cột | Biểu đồ cột nhóm: Recall, Precision, F1 của sáu phiên bản; di chuột vào một cột để xem TP, FP, FN và khoảng tin cậy. Bấm "2026" trên thanh lọc: biểu đồ, bảng và các biểu đồ ở mục Performance bên dưới cùng đổi theo. Nhận xét: recall cao nhưng precision chỉ khoảng 0,24 đến 0,34, SmartCheck không báo Reentrancy nào. |
| 1:50–2:30 | **Results**, mục 2024 → 2026 | Biểu đồ dumbbell: chấm rỗng là bản 2024, chấm đặc là bản 2026; nhãn "obs." nghĩa là chưa có ý nghĩa thống kê. Mở khung **Which functions flip**: Holm p = 0,50 (Slither) và 0,44 (Mythril), nên nhóm không kết luận hướng thay đổi. Hai hàm Slither mất phát hiện là do quét thất bại, không phải do detector kém đi, và cả hai được phát hiện lại khi viết lại sang Solidity 0.8 (khung **RQ-B**). |
| 2:30–3:00 | **Results**, mục Performance | Tỷ lệ thành công kèm khoảng Wilson: Aderyn thấp nhất (87,4%), Mythril 0.24.8 là 93,7%. Thời gian: Slither khoảng 3 giây, Aderyn 1,6 giây, Mythril hàng trăm giây (453 giây bản cũ, 599 giây bản mới). Nói rõ hai bản Mythril bị SmartBugs đặt giới hạn nội bộ khác nhau (80% và 90%), nên chênh thời gian có thể bị thổi phồng. Các khung gập (Detailed results, Exact values, Stability) chỉ mở khi bị hỏi số cụ thể. |
| 3:00–4:00 | **On-chain verification**, đọc | Bấm **Check all**: 11 trên 11 tệp hiện "Registered" kèm thời điểm ghi. Mở khung **Tamper test**, bấm **Flip one bit**: bản gốc "Registered", bản đã sửa "Not on chain", và số chữ số hex của SHA-256 khác nhau. Nhấn mạnh hash tính ngay trong trình duyệt, không ký, không cần khóa riêng. Bấm liên kết địa chỉ hợp đồng để mở Etherscan đối chiếu độc lập. |
| 4:00–5:00 (tùy chọn) | **On-chain verification**, ghi | Chọn "Local registry (Anvil)", dán địa chỉ contract đã deploy trên máy (xem phần chuẩn bị). Ở khung **Register a new hash**, chọn một tệp, nhập label, bấm **Review transaction**, đọc bản tóm tắt rồi **Send transaction**. Trang báo khối, gas và bản ghi đọc lại từ chuỗi. Sau đó đổi sang Sepolia và kiểm tra tệp vừa ghi: "Not on chain" (vì chỉ ghi trên Anvil). Nói rõ: trên Sepolia, giao dịch phải do ví chủ sở hữu ký và bản ghi là vĩnh viễn. **Chỉ làm bước này nếu đã tập thành công trên Anvil thật**; nếu chưa, kết thúc sau phần đọc (4:00) và nói luồng ghi tồn tại, đã kiểm với nút RPC giả. |

## Nếu có sự cố

| Tình huống | Cách xử lý |
|---|---|
| RPC công khai chậm hoặc lỗi | Khung cảnh báo "Cannot reach the RPC": đổi sang RPC công khai khác trong ô **RPC endpoint**, hoặc chiếu ảnh chụp dự phòng. Không dán URL có khóa API. |
| Một tệp hiện "Not on chain" | Kiểm tra ô **Contract** đang chọn đúng hợp đồng; xem hash có khớp manifest không; bản Git trên Windows có thể đã đổi CRLF. |
| Trang trắng hoặc báo không đọc được dữ liệu | Không mở bằng `file://`; chạy lại `python app/serve.py`. |
| Hết giờ | Bỏ mục Performance trong Results và bước ghi trên Anvil; giữ phần đọc trên On-chain verification. |
| Bước ghi lỗi (Anvil chưa chạy, sai địa chỉ) | Trang báo lỗi rõ ("Cannot reach the RPC", "Enter the local contract address first"); bỏ bước ghi và nói luồng này đã được kiểm với một nút RPC giả, chưa chạy trên Anvil thật. |

## Câu hỏi có thể gặp

| Câu hỏi | Trả lời gọn |
|---|---|
| Dashboard có giữ khóa riêng không? | Không. Phần đọc gọi `verify` và `get_record` qua `eth_call`. Phần ghi chỉ tạo giao dịch `register`; ví (MetaMask trên Sepolia, tài khoản mở sẵn của Anvil ở local) ký và gửi. Giao dịch cho 11 tệp kết quả đã được gửi trước đó bằng `scripts/register_results.py`. |
| Dashboard có gọi dịch vụ ngoài không? | Chỉ RPC công khai (mặc định PublicNode) để đọc chuỗi và liên kết sang Etherscan. Dữ liệu kết quả đọc từ máy. |
| Số trên dashboard lấy từ đâu? | Từ `results/final/*.csv` và `e0/*.csv`; không có số nhập tay. Hash của chính các tệp đó là thứ được kiểm ở trang On-chain verification. |
| Vì sao "observed" mà không phải "significant"? | Với 31 hàm, khoảng tin cậy của hiệu chạm 0 và McNemar chính xác ít sức mạnh. Nhóm báo cáo đúng giới hạn đó. |
| Vì sao precision thấp? | Số FP lớn (khoảng 78 đến 88 phát hiện sai mỗi công cụ Slither/Mythril) so với 31 hàm có nhãn; đây là kết quả đo, nhóm không chỉnh. |

## Điều chưa được kiểm chứng

- Chưa thử trên Firefox hoặc Safari, và chưa thử kéo thả bằng tệp thật trên màn hình chiếu: hãy tập dượt một lần.
- Thời lượng từng phần là ước tính; hãy bấm giờ khi tập.
- Phần ghi (Register a new hash) mới chỉ được thử với một nút RPC giả mô phỏng `owner`, `verify`, `get_record` và `register`; chưa thử với Anvil hoặc MetaMask thật. Tập trước, và không ghi bản thử lên Sepolia.
