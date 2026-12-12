# CSV kết quả của Li et al.: cấu trúc và cách ánh xạ sang định dạng nhóm (X1)

File này mô tả bảng kết quả mà Li et al. (FSE 2024) công bố cho SmartBugs-Curated, cách đổi tên tệp và gán hàm cho từng finding để so được với kết quả của nhóm, và kết luận CSV có dùng được cho H0 ở mức hàm hay không.

## 1. Nguồn và cách tải

- Trang dữ liệu của bài, mục *Evaluation Data*: https://sites.google.com/view/sc-sast-study-fse2024/evaluation-data
- Bấm tải `evaluation_data.zip` (639 KB, Google Drive, id `1EA9g2pQDVBeNxW-784m0_OcGwECRwQNU`, sửa lần cuối 06/10/2023).
- Zip có 5 CSV, mỗi CSV một benchmark con: `BNB_Benchmark.csv`, `Not-So-Smart-Contracts.csv`, `Smart_Contract_Benchmark_Suite.csv`, `Smartbugs-Curated.csv`, `SolidiFI_Benchmark.csv`. Nhóm chỉ dùng `Smartbugs-Curated.csv` (457.693 byte, SHA-256 `3436cb1d1e19e5531ec221815c30b11a37fe4530fb8727c8592f93f75d6c03d4`).
- Khi dùng, lưu nguyên file (không sửa) tại `data/reference_li2024/lietal_smartbugs_curated.csv` và kiểm lại SHA-256 ở trên.
- Trên cùng trang còn có kết quả thô (861 MB) và mã nguồn (186 MB); X1 không cần hai gói này.

## 2. Cấu trúc

1.144 hàng = 8 công cụ × 143 file. Mỗi hàng là một lần chạy (công cụ, file). Đây là bảng `results.csv` mà SmartBugs xuất ra, gồm 13 cột. Ví dụ ở các cột `start` đến `findings` lấy từ hàng Slither của `reentrancy/simple_dao.sol`.

| Cột | Ý nghĩa | Ví dụ |
|---|---|---|
| `filename` | đường dẫn tuyệt đối trên máy của tác giả | `/home/anonymous/web3/sast-study/dataset/smartbugs-curated/dataset/reentrancy/simple_dao.sol` |
| `basename` | tên tệp, không có thư mục | `simple_dao.sol` |
| `toolid` | công cụ | `slither`, `mythril-0.23.15`, `smartcheck`, `manticore-0.3.7`, `osiris`, `oyente`, `securify`, `securify2` |
| `toolmode` | chế độ phân tích | luôn là `solidity` |
| `parser_version` | phiên bản parser SmartBugs (ghi bằng ngày) | `2022/11/14` (Slither, SmartCheck), `2023/01/20` (Mythril) |
| `runid` | mã lượt chạy | mỗi công cụ một lượt, chạy tháng 3–4/2023 |
| `start` | thời điểm bắt đầu, Unix time (giây) | `1680870195.35` |
| `duration` | thời gian chạy (giây) | `18.60` |
| `exit_code` | mã thoát của công cụ, rỗng nếu bị dừng | `7` (Slither trả về số finding, không phải mã lỗi) |
| `findings` | tập các cặp `(detector,dòng)` | `{(low_level_calls,16),(reentrancy_eth,16),(solc_version,7),...}` |
| `infos` | ghi chú của parser | thường là `{}` |
| `errors` | lỗi parser đọc được từ log | `{EXIT_CODE_255}` |
| `fails` | lỗi làm hỏng cả lượt chạy | `{DOCKER_RECEIVED_SIGNAL_20}` |

Ba công cụ nhóm dùng:

| `toolid` | Công cụ và phiên bản (theo bài) | Số finding | Trạng thái trên 143 tệp |
|---|---|---|---|
| `slither` | Slither 0.9.3 | 2.335 | 141 thành công; 2 lỗi: `access_control/parity_wallet_bug_1.sol` (lỗi biên dịch, exit 255) và `reentrancy/spank_chain_payment.sol` (Docker nhận tín hiệu dừng, exit 148) |
| `mythril-0.23.15` | Mythril 0.23.15 | 607 | 143 thành công |
| `smartcheck` | SmartCheck 2.0 | 1.469 | 143 thành công |

Lưu ý: CSV **không có tên hợp đồng hay tên hàm**, chỉ có tên detector và số dòng. Dòng 0 (Mythril hay dùng) nghĩa là finding không gắn với dòng nào.

## 3. Ánh xạ sang định dạng của nhóm

Đích là định dạng của `results/findings.csv`: `tool,version,run,file,contract,function,line,detector`, và trạng thái theo thang của `parse_results.py`.

1. **Tên tệp.** Lấy phần sau `/smartbugs-curated/dataset/` của cột `filename`, ví dụ `reentrancy/simple_dao.sol`. Đây đúng là khoá `file` trong `results/findings.csv`, `data/contracts.csv` và `data/ground_truth.csv`. Không dùng `basename`: tệp `0x627fa62ccbb1c1b04ffaecd72a53e37fc0e17839.sol` có ở cả `reentrancy/` và `unchecked_low_level_calls/` với nội dung khác nhau. Đã kiểm: 143/143 tệp khớp `data/contracts.csv`, không thiếu, không thừa.
2. **Công cụ và phiên bản.** `slither` → `slither,0.9.3`; `mythril-0.23.15` → `mythril,0.23.15`; `smartcheck` → `smartcheck,2.0` (phiên bản theo bài báo). Năm công cụ còn lại giữ `toolid`, phiên bản ghi `li2024`. Cột `run` ghi `li`.
3. **Hợp đồng và hàm.** Gán mỗi finding cho hàm nhỏ nhất trong `data/functions.csv` có `start_line ≤ dòng ≤ end_line` (cùng cách Step 1 gán nhãn dòng vào hàm). Dòng không thuộc hàm nào (dòng 0, `pragma`, biến trạng thái, đầu hợp đồng) → `contract` để trống, `function = <none>`; theo `metrics.py` các finding này luôn là FP.
4. **Tên detector.** Giữ nguyên chữ trong CSV. Khi so với `tools/detector_map.csv` hoặc với kết quả của nhóm, chuẩn hoá bằng `metrics.detector_key` (chữ thường, mọi ký tự không phải chữ hoặc số thành `_`). Sau khi chuẩn hoá, mọi tên detector của ba công cụ trong CSV đều có trong `detector_map.csv` (Slither 49, Mythril 13, SmartCheck 32 tên).
5. **Trạng thái.** `fails` chứa `DOCKER_TIMEOUT` → `timeout`; `fails` khác rỗng hoặc `exit_code` rỗng → `other_error`; còn lại → `success`. Như quy tắc của nhóm, finding của lượt không thành công bị bỏ.

Đoạn mã sau làm đúng các bước 1–3 (chạy ở thư mục gốc repo):

```python
import csv, re
from collections import defaultdict

PAIR = re.compile(r"\(([^,()]+),(\d+)\)")
VER = {"slither": ("slither", "0.9.3"), "mythril-0.23.15": ("mythril", "0.23.15"), "smartcheck": ("smartcheck", "2.0")}

funcs = defaultdict(list)
for r in csv.DictReader(open("data/functions.csv", encoding="utf-8")):
    funcs[r["file"]].append((int(r["start_line"]), int(r["end_line"]), r["contract"], r["function"]))

def locate(file, line):
    hits = [f for f in funcs[file] if f[0] <= line <= f[1]]
    if not hits:
        return "", "<none>"
    _, _, contract, function = min(hits, key=lambda f: f[1] - f[0])
    return contract, function

rows = []
for r in csv.DictReader(open("data/reference_li2024/lietal_smartbugs_curated.csv", encoding="utf-8-sig")):
    tool, version = VER.get(r["toolid"], (r["toolid"], "li2024"))
    file = r["filename"].split("/smartbugs-curated/dataset/", 1)[1]
    for detector, line in sorted(set(PAIR.findall(r["findings"]))):
        contract, function = locate(file, int(line))
        rows.append([tool, version, "li", file, contract, function, line, detector])
```

## 4. Kết luận: CSV dùng được cho H0 ở mức hàm

Mỗi finding có số dòng, và số dòng gán được vào hàm bằng chính bảng `data/functions.csv` mà nhóm dùng cho ground truth. Vì vậy X1 so được ở mức hàm như kế hoạch, **không cần hạ H0 thành mô tả**.

## 5. Kiểm nhanh khả năng so khớp (chưa phải kết quả X1)

So theo bộ ba (tệp, detector đã chuẩn hoá, dòng) giữa CSV của Li et al. và lượt 1 của nhóm:

| Công cụ | Li et al. | Nhóm (lượt 1) | Trùng | Jaccard |
|---|---|---|---|---|
| Slither 0.9.3 | 2.335 | 1.850 | 1.656 | 0.655 |
| Mythril 0.23.15 | 607 | 578 | 549 | 0.863 |
| SmartCheck 2.0 | 1.469 | 1.468 | 1.468 | 0.999 |

Những điểm cần lưu ý khi làm X1:

- SmartCheck trùng gần như hoàn toàn, cho thấy cách đổi tên tệp và đọc số dòng là đúng.
- Slither của Li et al. có 566 finding `external_function` (nhóm có 75), và báo `arbitrary_send` ở đúng 33 vị trí mà bản của nhóm báo `arbitrary_send_eth`. Tên `arbitrary-send` có trước tên `arbitrary-send-eth`, nên image Slither hoặc parser SmartBugs của Li et al. có thể khác bản 0.9.3 của nhóm. Cần đối chiếu changelog Slither trước khi kết luận.
- Khi so ở mức hàm phải gán hàm cho **cả hai phía** bằng cùng quy tắc ở bước 3. `results/findings.csv` lấy tên hàm do công cụ báo; nếu trộn hai cách gán thì độ trùng thấp giả.
- Li et al. chạy mỗi công cụ một lượt, nên so với lượt 1 của nhóm.

Kết quả X1 chính thức (chỉ so trên tệp mà cả hai bên chạy thành công, có giải thích chênh lệch): `e0/x1_report.md`.
