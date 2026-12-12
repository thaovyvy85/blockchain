# X1: so từng phát hiện với CSV của Li et al. (RQ-C)

**RQ-C.** Kết quả của các bản 2024 do nhóm chạy có tái lập được từng phát hiện mà Li et al. công bố trên cùng các tệp không?

**Trả lời ngắn.** Có, với Mythril 0.23.15 và SmartCheck 2.0: nhóm tái lập 99.5% và 99.9% phát hiện của Li et al. Với Slither chỉ 76.2%, nhưng gần như toàn bộ phần thiếu thuộc hai detector mà Slither đã đổi tên hoặc thu hẹp sau bản 0.8.3 (`arbitrary-send`, `external-function`). Khi tính đổi tên và bỏ detector `external-function`, tỉ lệ là 99.2%. Kết quả Reentrancy trên các đơn vị có nhãn trùng hoàn toàn ở cả ba công cụ.

## 1. Dữ liệu và cách so

- **Li et al.:** `data/reference_li2024/lietal_smartbugs_curated.csv` (`Smartbugs-Curated.csv` trong `evaluation_data.zip`, SHA-256 `3436cb1d…6c03d4`). Cấu trúc và cách đổi tên tệp: `e0/lietal_csv_schema.md`. Li et al. chạy mỗi công cụ một lượt.
- **Nhóm:** `results/findings.csv`, `results/status.csv` của lượt T1. So chính với lượt 1 (giống số lượt của Li et al.); lượt 2 và 3 là kiểm độ nhạy.
- **Công cụ:** Slither 0.9.3, Mythril 0.23.15, SmartCheck 2.0, đúng phiên bản Li et al. ghi trong bài.
- **Cùng tệp:** chỉ so các tệp mà cả hai bên đều chạy thành công. Bị loại: Slither 2 tệp (Li et al. lỗi), Mythril 3 tệp (nhóm lỗi hoặc timeout), SmartCheck 0 tệp. Chi tiết: `e0/x1_files.csv`.
- **Ba mức so**, mỗi mức là phép so tập hợp (cả hai cùng có / chỉ nhóm có / chỉ Li et al. có):
  - *phát hiện*: (tệp, detector, dòng);
  - *hàm*: (tệp, hợp đồng, hàm, detector); hàm được tìm từ số dòng bằng `data/functions.csv` cho **cả hai bên**, vì CSV của Li et al. không có tên hàm;
  - *Reentrancy*: các đơn vị có nhãn trong `data/ground_truth.csv` mà một detector Reentrancy của phiên bản đó báo.
- Tên detector so sau khi chuẩn hoá bằng `metrics.detector_key`. Tỉ lệ tái lập = số phát hiện cả hai cùng có / số phát hiện của Li et al.; khoảng tin cậy 95% bằng bootstrap theo tệp (B = 10.000, seed 355).

## 2. Kết quả (lượt 1)

| Công cụ | Mức | Tệp so | Li et al. | Nhóm | Cả hai | Chỉ nhóm | Chỉ Li | Jaccard | Tái lập [95% CI] |
|---|---|---|---|---|---|---|---|---|---|
| Slither 0.9.3 | phát hiện | 141 | 2.213 | 1.722 | 1.687 | 35 | 526 | 0.750 | 76.2% [72.5, 79.7] |
| | hàm | 141 | 1.859 | 1.377 | 1.343 | 34 | 516 | 0.709 | 72.2% [68.3, 76.2] |
| | Reentrancy | 141 | 30 | 30 | 30 | 0 | 0 | 1.000 | 100% |
| Mythril 0.23.15 | phát hiện | 140 | 574 | 578 | 571 | 7 | 3 | 0.983 | 99.5% [98.5, 100] |
| | hàm | 140 | 457 | 457 | 455 | 2 | 2 | 0.991 | 99.6% [98.6, 100] |
| | Reentrancy | 140 | 29 | 29 | 29 | 0 | 0 | 1.000 | 100% |
| SmartCheck 2.0 | phát hiện | 143 | 1.469 | 1.468 | 1.468 | 0 | 1 | 0.999 | 99.9% [99.8, 100] |
| | hàm | 143 | 1.203 | 1.202 | 1.202 | 0 | 1 | 0.999 | 99.9% [99.7, 100] |
| | Reentrancy | 143 | 0 | 0 | 0 | 0 | 0 | – | – |

Lượt 2 và 3 cho Slither và SmartCheck kết quả y hệt lượt 1. Với Mythril, lượt 2 tái lập 100% và lượt 3 tái lập 99.8% phát hiện của Li et al.; gộp cả ba lượt thì tái lập 574/574 (100%). Toàn bộ số liệu: `e0/x1_summary.csv`.

## 3. Giải thích chênh lệch

### Slither: chênh lệch do phiên bản Slither mà Li et al. thực sự chạy

526 phát hiện chỉ Li et al. có và 35 chỉ nhóm có gồm (theo `e0/x1_by_detector.csv`):

| Detector | Li et al. | Nhóm | Chỉ Li | Chỉ nhóm |
|---|---|---|---|---|
| `external-function` | 546 | 65 | 481 | 0 |
| `arbitrary-send` | 32 | 0 | 32 | 0 |
| `arbitrary-send-eth` | 0 | 32 | 0 | 32 |
| `naming-convention` | 551 | 538 | 13 | 0 |
| `reentrancy-no-eth` | 7 | 8 | 0 | 1 |
| `reentrancy-unlimited-gas` | 40 | 41 | 0 | 1 |
| `solc-version` | 281 | 282 | 0 | 1 |
| 43 detector còn lại | trùng hoàn toàn | | 0 | 0 |

1. **`arbitrary-send` → `arbitrary-send-eth` (32 cặp).** Cả 32 phát hiện nằm đúng cùng tệp, cùng dòng, chỉ khác tên (`e0/x1_renames.csv`). Bảng detector của Slither 0.8.3 (21/04/2022) vẫn dùng tên `arbitrary-send`; bản 0.9.0 (05/10/2022) thêm `arbitrary-send-erc20` (PR #1025), và bản 0.9.3 của nhóm báo tên `arbitrary-send-eth`. Vậy việc đổi tên nằm sau 0.8.3.
2. **`external-function` (481 phát hiện).** Ghi chú phát hành Slither 0.9.0 có mục "Remove FPs on the external-functions detectors (#1318)". Li et al. có 546 phát hiện, nhóm chỉ còn 65, đúng chiều của thay đổi này.
3. **`naming-convention` (13)** đều nằm ngoài hàm (khai báo biến trạng thái, hằng số), là thay đổi nhỏ của detector giữa các phiên bản.
4. **3 phát hiện chỉ nhóm có:** hai phát hiện Reentrancy trong hàm có vòng lặp gọi ngoài (`etheraffle.sol` dòng 143, `0xec329…` dòng 87; Li et al. chỉ báo `calls-loop` ở đó) và một `solc-version` không có số dòng. Cả ba đều không nằm trong đơn vị có nhãn.
5. **2 tệp Li et al. chạy lỗi** mà bản 0.9.3 của nhóm chạy được: `parity_wallet_bug_1.sol` (xem mục SmartCheck) và `spank_chain_payment.sol` (Docker dừng, exit 148).

Kết luận: tên detector và số `external-function` trong CSV khớp với một bản Slither **trước 0.9.0**, không phải 0.9.3 như bài ghi. Đây là điểm không nhất quán trong dữ liệu công bố, không phải lỗi pipeline của nhóm. Nếu tính 32 cặp đổi tên là trùng và bỏ `external-function` (detector đã đổi định nghĩa), nhóm tái lập **1.654/1.667 = 99.2%** phát hiện Slither của Li et al.; 13 phát hiện còn lại là `naming-convention`.

### Mythril: biến động của thực thi tượng trưng

- Lượt 1 thiếu 3 phát hiện của Li et al. và có thêm 7, tất cả nằm ở 3 tệp `unchecked_low_level_calls` (`0x9d06…` dòng 54, `0xb0510…` dòng 69–75, `0xbebb…` dòng 14); mỗi phát hiện chênh lệch đều có phát hiện khác ở cùng dòng hoặc cùng detector ở dòng khác (`e0/x1_causes.csv`).
- Kết quả của chính nhóm cũng đổi giữa các lượt (lượt 2 tái lập 100%, lượt 3 99.8%). Gộp ba lượt, mọi phát hiện của Li et al. đều có. Vì vậy chênh lệch này là do tính không xác định của Mythril (thứ tự khám phá đường đi, giới hạn solver), không phải khác phiên bản.
- 3 tệp bị loại vì nhóm không chạy xong còn Li et al. chạy được: `parity_wallet_bug_1.sol` (`other_error`), `spank_chain_payment.sol` và `0x663e…` (timeout). Đây là chênh lệch về tỉ lệ thành công đã nêu ở H0, không phải về phát hiện.

### SmartCheck: trùng gần như tuyệt đối

Chỉ 1 phát hiện khác: `SOLIDITY_PRAGMAS_VERSION` ở dòng 18 của `access_control/parity_wallet_bug_1.sol`, chỉ Li et al. có. Trong SmartBugs-Curated, tệp này được sửa ngày 08/02/2023 (commit `618cc4b`): `pragma solidity ^0.4.9;` thành `pragma solidity 0.4.9;` vì bản `^` không biên dịch được. Detector này báo pragma có `^`, nên Li et al. đã chạy trên bản tệp **trước** sửa đổi. Cùng nguyên nhân giải thích việc Slither của Li et al. lỗi biên dịch trên tệp này. Ngoài ra commit `98913fe` (29/04/2024) đổi pragma của 12 tệp khác, sau thời điểm Li et al. chạy; không có chênh lệch nào nằm ở các dòng pragma đó.

### Reentrancy trên đơn vị có nhãn

Slither báo đúng 30/30 đơn vị có nhãn ở cả hai bên; Mythril 29/29, cả hai bên cùng bỏ sót `reentrancy_bonus.sol:getFirstWithdrawalBonus`; SmartCheck 0 ở cả hai bên (không có detector Reentrancy nào phát hiện). Kết quả giống nhau ở cả ba lượt của nhóm (`e0/x1_reentrancy.csv`). Vì vậy các chênh lệch ở trên không ảnh hưởng tới kết quả RQ2.

## 4. Hạn chế

- CSV của Li et al. không có tên hợp đồng hay hàm; mức hàm dựa trên số dòng cho cả hai bên. Số ở mức hàm vì thế có thể lệch nhẹ so với bảng RQ2 (vốn dùng tên hàm công cụ báo).
- Li et al. chạy một lượt; không biết Mythril của họ dao động bao nhiêu giữa các lượt.
- Phiên bản Slither thật sự của Li et al. chỉ suy ra từ tên detector và ghi chú phát hành, chưa kiểm bằng kết quả thô (861 MB) hay image Docker của họ.
- Khoảng tin cậy bootstrap theo tệp coi các tệp là độc lập; các phát hiện trong một tệp không độc lập.

## 5. Đoạn cho bài báo (RQ-C)

> **RQ-C (X1).** On the same files, our 2024 runs reproduce 99.5\% [98.5, 100] of the findings that Li et al. publish for Mythril 0.23.15 (100\% when pooling our three runs; the remaining differences vary between our own runs) and 99.9\% [99.8, 100] for SmartCheck 2.0. For Slither the share is 76.2\% [72.5, 79.7]; almost all missing findings come from two detectors that changed after Slither 0.8.3: \texttt{arbitrary-send}, now \texttt{arbitrary-send-eth} (32 findings at identical lines), and \texttt{external-function}, whose false positives release 0.9.0 removed (481 findings). Counting the rename and excluding \texttt{external-function}, we reproduce 99.2\% (1{,}654/1{,}667). The published Slither output therefore matches a release before 0.9.0 rather than the stated 0.9.3. The one SmartCheck difference comes from a dataset file whose pragma was edited in February 2023, after the copy Li et al. analysed. On the labelled Reentrancy units both sides agree exactly (Slither 30/30, Mythril 29/29, SmartCheck 0).

## 6. Tệp và cách chạy lại

```
python3 e0/x1_compare.py
```

| Tệp | Nội dung |
|---|---|
| `e0/x1_compare.py` | script so sánh (kiểm SHA-256 của CSV Li et al. trước khi chạy) |
| `e0/x1_summary.csv` | mỗi công cụ × mức × lượt: số đếm, Jaccard, tỉ lệ tái lập và CI |
| `e0/x1_findings.csv` | từng phát hiện (lượt 1, tệp được so): nhóm, nguyên nhân chênh lệch |
| `e0/x1_by_detector.csv` | mỗi công cụ × detector: cả hai / chỉ nhóm / chỉ Li |
| `e0/x1_causes.csv` | số phát hiện chênh lệch theo nguyên nhân |
| `e0/x1_renames.csv` | cặp detector đổi tên (cùng tệp, cùng dòng) |
| `e0/x1_files.csv` | trạng thái từng tệp ở hai bên, có được so hay không |
| `e0/x1_reentrancy.csv` | từng đơn vị có nhãn: Li et al. và ba lượt của nhóm có báo không |
