# X4: Slither 0.9.3 và 0.11.6 trên 31 cặp song sinh (RQ-B)

**RQ-B.** Recall của Slither thấp hơn ở bản 2026 là do bỏ hỗ trợ cú pháp cũ, hay do khả năng phát hiện thay đổi?

**Trả lời ngắn.** Do cú pháp cũ, không do khả năng phát hiện. Slither 0.11.6 bỏ sót 2/31 đơn vị trên mã 0.4 vì **2 task bị lỗi** (Slither dừng với `AssertionError`), không phải vì chạy xong mà không báo. Hai đơn vị đó, khi viết lại bằng Solidity 0.8, được 0.11.6 phân tích và phát hiện đúng. Trong mọi task chạy được, cả hai phiên bản đều phát hiện 100% đơn vị có nhãn, ở cả hai cú pháp. **Một lượt chạy**; chênh lệch chỉ gồm 2 cặp nên không đủ để kết luận về thống kê (McNemar chính xác p = 0.50).

## 1. Thiết kế

- **Đơn vị:** 31 hàm Reentrancy có nhãn của SmartBugs-Curated (`twins/units.csv`).
- **Cặp:** bản gốc 0.4 (SmartBugs-Curated `230e649`) và bản song sinh 0.8 (`twins/sol08/reentrancy/`, quy tắc `docs/week6/twin_rules.md` v1). Bản song sinh giữ nguyên tên hàm, vị trí dòng và lỗ hổng; cả 31 cặp đã được duyệt chéo (đơn vị 1–16: `docs/week6/twin_review_1-16.md`; 17–31: Vy), `review_agree = yes`.
- **Công cụ:** Slither 0.9.3 (image của Vy, `sha256:1ff89408…`, chuỗi layer `496586f0…`) và Slither 0.11.6 (`sha256:3df09b62…`), đúng digest trong `tools/tool_versions.csv`.
- **Chạy:** `bash scripts/x4_run.sh` ngày 12/12/2026, 124 task (31 × 2 cú pháp × 2 phiên bản), **1 lượt**, cấu hình T1: SmartBugs 2.2.0 `a2460036`, timeout 3.600 s, 4 GB mỗi container, P = 4. Máy i7-1355U, WSL2 9 GB, Docker 29.5.3. Repo `f076bbb`, song sinh `0f145f1`. Toàn bộ 124/124 task có log, chạy hết 3 phút 57 giây.
- **Hai lớp** (`e0/x4_slither.py`):
  - lớp 1, *chạy được*: trạng thái task theo `pipeline/parse_results.classify`;
  - lớp 2, *phát hiện*: chỉ xét task chạy được; đơn vị có nhãn (tệp, hợp đồng, hàm) được một detector Reentrancy của phiên bản đó báo (tập detector trong `tools/detector_map.csv`, giống RQ2).

## 2. Kết quả

| Slither | Cú pháp | Chạy được | Phát hiện / chạy được | Phát hiện / tất cả |
|---|---|---|---|---|
| 0.9.3 | 0.4 | 31/31 | 31/31 | 31/31 |
| 0.9.3 | 0.8 | 31/31 | 31/31 | 31/31 |
| 0.11.6 | 0.4 | **29/31** (2 `other_error`) | 29/29 | **29/31** |
| 0.11.6 | 0.8 | 31/31 | 31/31 | 31/31 |

Phân loại từng cặp:

| Slither | Phát hiện cả hai | Chỉ trượt ở 0.4 vì lỗi chạy (`syntax_only`) | Khác về phát hiện | Lỗi ở 0.8 |
|---|---|---|---|---|
| 0.9.3 | 31 | 0 | 0 | 0 |
| 0.11.6 | 29 | 2 | 0 | 0 |

Kiểm định McNemar chính xác (lỗi chạy tính là không phát hiện), `e0/x4_slither_summary.csv`:

| So sánh | Chỉ bên trái phát hiện | Chỉ bên phải phát hiện | p |
|---|---|---|---|
| 0.11.6: 0.4 vs 0.8 | 0 | 2 | 0.50 |
| 0.9.3: 0.4 vs 0.8 | 0 | 0 | 1.00 |
| Cú pháp 0.4: 0.9.3 vs 0.11.6 | 2 | 0 | 0.50 |
| Cú pháp 0.8: 0.9.3 vs 0.11.6 | 0 | 0 | 1.00 |

Kết quả phía 0.4 khớp với lượt T1 đã đăng ký: Slither 0.9.3 TP 31, Slither 0.11.6 TP 29 với 2 FN do lỗi chạy (RQ2).

## 3. Hai đơn vị bị lỗi

| Đơn vị | Tệp | Hàm có nhãn | 0.4 với 0.11.6 | 0.8 với 0.11.6 |
|---|---|---|---|---|
| 25 | `reentrancy/reentrancy_bonus.sol` | `Reentrancy_bonus.getFirstWithdrawalBonus` | `other_error`, 4,4 s | chạy được, `reentrancy-eth` |
| 26 | `reentrancy/reentrancy_cross_function.sol` | `Reentrancy_cross_function.withdrawBalance` | `other_error`, 4,7 s | chạy được, `reentrancy-eth` |

Nguyên nhân (đọc từ `result.log` của cùng hai task trong lượt T1, cùng image và cùng tệp; thông báo lỗi trong X4 giống hệt):

- Cả hai tệp có dòng `(bool success, ) = <addr>.call.value(x)("");`. Trong Solidity 0.4, `call.value(...)()` chỉ trả về **một** giá trị `bool`, nên vế trái có 2 thành phần còn vế phải có 1. solc 0.4.26 vẫn biên dịch, chỉ cảnh báo *"Different number of components on the left hand side (2) than on the right hand side (1)"*.
- Slither 0.11.6 dừng ở bước chuyển sang SlithIR: `assert isinstance(right, TupleVariable)` trong `slither/visitors/slithir/expression_to_slithir.py` (`_post_assignement_operation`), ra `AssertionError`, không ghi được kết quả. Slither 0.9.3 xử lý được dòng này.
- Trong bản 0.8, dòng đó thành `call{value: x}("")` (quy tắc R3), trả về `(bool, bytes)`, nên hai vế khớp và 0.11.6 phân tích bình thường.

Vì vậy hai lần bỏ sót là do bản mới không còn xử lý một cấu trúc chỉ có ở Solidity 0.4 (gán tuple lệch số thành phần), không phải do detector Reentrancy kém đi. Việc tìm hiểu nguyên nhân trong mã nguồn Slither và gửi issue là việc riêng (dòng 24 của sheet).

## 4. Hạn chế

- **Một lượt.** Slither là phân tích tĩnh và cho cùng kết quả qua ba lượt T1 (H5), nên một lượt là đủ để thấy mẫu hình, nhưng vẫn ghi rõ là một lượt.
- **31 đơn vị, chỉ Reentrancy, phần lớn là các hợp đồng "honeypot" giống nhau.** Hai đơn vị khác biệt không đủ cho kết luận thống kê (p = 0.50); đây là mô tả, không phải bằng chứng "kém hơn" hay "tốt hơn".
- Bản song sinh thay đúng dòng gây lỗi (R3). Đây chính là cú pháp cần so, nhưng cũng có nghĩa là thí nghiệm không tách được "cú pháp" khỏi "kiểu trả về của `call`": hai thứ đi cùng nhau khi chuyển 0.4 → 0.8.
- Mythril chạy riêng (Trâm Anh, `e0/x4_mythril.csv`), không gộp vào bảng này (N3).

## 5. Đoạn cho bài báo (RQ-B, phần Slither)

> **RQ-B (X4, Slither, one run).** On the 31 labelled Reentrancy functions in 0.4 syntax and in their 0.8 twins, Slither 0.9.3 analyses and detects all 31 functions in both syntaxes. Slither 0.11.6 detects 29/31 in 0.4 syntax and 31/31 in 0.8 syntax. Its two misses in 0.4 syntax are not detection failures: both tasks abort (\texttt{AssertionError} while building SlithIR) on \texttt{(bool success, ) = a.call.value(x)("")}, a 0.4 statement that assigns the single \texttt{bool} returned by \texttt{call.value} to a two-element tuple; solc 0.4.26 accepts it with a warning. In 0.8 syntax the same functions are analysed and detected. Among tasks that ran, both versions detect 100\% of the labelled functions in both syntaxes. The lower recall of Slither 0.11.6 on SmartBugs-Curated therefore comes from dropped support for an old construct, not from a change in detection; with only two discordant pairs this is descriptive (exact McNemar p = 0.50).

## 6. Tệp và cách chạy lại

```
bash scripts/x4_run.sh        # trong WSL, cần Docker và image Slither 0.9.3 của Vy
python3 e0/x4_slither.py
```

| Tệp | Nội dung |
|---|---|
| `e0/x4_slither.csv` | 31 đơn vị × 2 phiên bản: trạng thái, phát hiện, thời gian, lỗi, finding Reentrancy trong hàm có nhãn, phân loại |
| `e0/x4_slither_summary.csv` | tổng hợp theo phiên bản × cú pháp, phân loại, McNemar |
| `results/raw/x4/` | kết quả thô và `run_info.txt` (không đưa vào git, như `results/raw/*`) |
