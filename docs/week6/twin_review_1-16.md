# Duyệt chéo song sinh 0.8, đơn vị 1–16 (phần của Ý)

Người duyệt: Nhi. Bản được duyệt: nhánh `y-twins-1-16`, commit `48f0d59` (`twins/sol08/reentrancy/`, 16 file). Bản gốc: SmartBugs-Curated commit `230e649`. Quy tắc: `docs/week6/twin_rules.md` v1.


## Kết quả

| Kiểm | Cách làm | Kết quả |
|---|---|---|
| C1–C3 | `python3 scripts/check_twins.py --twins twins/sol08/reentrancy --solc ~/.solcx/solc-v0.8.19` trên máy Nhi | 16/16 đạt |
| C4 | `diff` bản gốc (bỏ `\r`) với bản 0.8, gán mỗi dòng đổi vào một quy tắc | 16/16: mọi dòng đổi đều có quy tắc; tập quy tắc dùng thật bằng đúng cột `rules` của `twins/units.csv` |
| C5 | đọc hàm có nhãn và các thay đổi quanh nó | 16/16: lời gọi ra ngoài vẫn đứng trước lệnh trừ số dư, lệnh trừ nằm trong `unchecked`, không thêm `require`, khoá hay đổi thứ tự |

**Tỉ lệ đồng ý: 16/16 (100%).**

## Từng đơn vị

Các thay đổi chung, gặp ở hầu hết đơn vị, kèm quy tắc:

- `pragma solidity ^0.4.x;` → `pragma solidity 0.8.19; // twin of …` (R1)
- `if(msg.sender.call.value(_am)())` → `(bool success, ) = msg.sender.call{value: _am}(""); if(success)` trên cùng dòng (R3a)
- lệnh trừ số dư sau lời gọi → bọc `unchecked { … }` trên cùng dòng (R12)
- `function() public [payable]` → `fallback() external [payable]` (R6)
- `string _data` trong `AddMessage` → `string memory _data` (R10)
- `now` → `block.timestamp`; `throw` → `revert()`; `var` → kiểu tường minh (R8)

| Đơn vị | Hợp đồng.hàm (dòng nhãn) | Thay đổi riêng ngoài nhóm chung | Quy tắc khai báo = dùng thật | C5 | Đồng ý |
|---|---|---|---|---|---|
| 1 | PERSONAL_BANK.Collect (54) | không | R1 R3a R6 R8 R10 R12 | gọi d.54, trừ d.56 | có |
| 2 | PrivateBank.CashOut (38) | d.17 `function PrivateBank` → `constructor` (R5, đúng tên hợp đồng); d.33 thêm `public` (R7) | R1 R3a R5 R6 R7 R8 R10 R12 | gọi d.38, trừ d.40 | có |
| 3 | ACCURAL_DEPOSIT.Collect (55) | không | R1 R3a R6 R8 R10 R12 | gọi d.55, trừ d.57 | có |
| 4 | PRIVATE_ETH_CELL.Collect (54) | không | R1 R3a R6 R8 R10 R12 | gọi d.54, trừ d.56 | có |
| 5 | BANK_SAFE.Collect (54) | d.22, 29 `throw` → `revert()` (R8) | R1 R3a R6 R8 R10 R12 | gọi d.54, trừ d.56 | có |
| 6 | TokenBank.WithdrawToHolder (94) | d.38, 56 `owner` → `owner_Token` (R14); d.43 `sha3` + đối số của `call` → `abi.encodeWithSelector(bytes4(keccak256(…)),…)` (R4); d.66 `Deposit()` thêm `public` (R7) | R1 R3a R4 R6 R7 R12 R14 | gọi d.94, trừ d.96 | có |
| 7 | U_BANK.Collect (29) | d.15, 25 `var acc` → `Holder storage acc` (R8, R10: giữ con trỏ storage như 0.4); d.56 `function U_BANK` → `constructor` (R5) | R1 R3a R5 R6 R8 R10 R12 | gọi d.29, trừ d.31 | có |
| 8 | PrivateDeposit.CashOut (52) | d.23 → `constructor` (R5); d.31 `setLog` và d.47 `CashOut` thêm `public` (R7) | R1 R3a R5 R6 R7 R8 R10 R12 | gọi d.52, trừ d.54 | có |
| 9 | W_WALLET.Collect (29) | như đơn vị 7 (`Holder storage`, `constructor` d.56) | R1 R3a R5 R6 R8 R10 R12 | gọi d.29, trừ d.31 | có |
| 10 | ETH_VAULT.CashOut (41) | d.17 → `constructor` (R5) | R1 R3a R5 R6 R8 R10 R12 | gọi d.41, trừ d.43 | có |
| 11 | X_WALLET.Collect (29) | như đơn vị 7 (`Holder storage`, `constructor` d.56) | R1 R3a R5 R6 R8 R10 R12 | gọi d.29, trừ d.31 | có |
| 12 | ETH_FUND.CashOut (44) | d.19 → `constructor` (R5) | R1 R3a R5 R6 R8 R10 R12 | gọi d.44, trừ d.46 | có |
| 13 | PENNY_BY_PENNY.Collect (63) | d.28, 35 `throw` → `revert()`; d.49, 59 `var acc` → `Holder storage acc`; d.51 `now` (R8, R10) | R1 R3a R6 R8 R10 R12 | gọi d.63, trừ d.65 | có |
| 14 | DEP_BANK.Collect (54) | d.22, 29 `throw` → `revert()` (R8) | R1 R3a R6 R8 R10 R12 | gọi d.54, trừ d.56 | có |
| 15 | Private_Bank.CashOut (40) | d.17 → `constructor` (R5) | R1 R3a R5 R6 R8 R10 R12 | gọi d.40, trừ d.42 | có |
| 16 | PrivateBank.CashOut (38) | d.17 → `constructor` (R5); d.33 thêm `public` (R7) | R1 R3a R5 R6 R7 R8 R10 R12 | gọi d.38, trừ d.40 | có |

## Điểm đã kiểm thêm

- **R5 (constructor).** Ở cả 9 đơn vị dùng R5 (2, 7, 8, 9, 10, 11, 12, 15, 16), tên hàm cũ trùng đúng tên hợp đồng chứa nó, nên trong 0.4 đây thật sự là constructor. Đơn vị 7, 9, 11 giữ chữ `public` sau `constructor(...)`: 0.8 chỉ cảnh báo, và quy tắc không cho sửa cảnh báo, nên giữ là đúng.
- **R14 ở đơn vị 6.** Trong 0.4, `Token.owner` che `Ownable.owner`. `TokenBank.initTokenBank` (d.56) ghi vào `owner` của hợp đồng dẫn xuất gần nhất, tức `Token.owner`, nên đổi thành `owner_Token` là đúng. Modifier `onlyOwner` trong `Ownable` vẫn đọc `Ownable.owner`, giống 0.4. Không còn chỗ dùng `owner` nào khác trong `Token` hoặc `TokenBank`.
- **R10 ở đơn vị 7, 9, 11, 13.** `var acc = Acc[msg.sender]` trong 0.4 là con trỏ storage; `Holder storage acc` giữ đúng hành vi (nếu viết `memory` thì việc trừ số dư không còn ghi vào storage và lỗ hổng mất).
- **C5, vì sao lỗ hổng còn.** Trong mọi hàm có nhãn, kiểm tra số dư đứng trước, lời gọi `call{value: …}("")` chuyển hết gas còn lại, lệnh trừ đứng sau. Kẻ tấn công gọi lại hàm trong `fallback` và qua được kiểm tra vì số dư chưa bị trừ. Khi các lời gọi trả về, lệnh trừ chạy nhiều lần; nhờ `unchecked` nó tràn dưới như 0.4 thay vì revert cả giao dịch. Đơn vị 6 vẫn bị `onlyOwner` chặn như bản gốc, không đổi.
- Không có dòng nào thêm `require`, khoá chống reentrancy, đổi thứ tự lệnh, hoặc thêm `view`/`pure`. Số học ngoài hàm có nhãn vẫn để checked, đúng quy tắc R12.
