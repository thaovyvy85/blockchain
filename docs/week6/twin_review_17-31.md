# Duyệt chéo song sinh 0.8, đơn vị 17–31 (phần của Trâm Anh)

Người duyệt: Vy. Bản được duyệt: nhánh `tramanh`, commit `094f762` (12 file mới trong `twins/sol08/reentrancy/` cho các đơn vị 17–22, 24, 25, 27–29, 31, cộng 3 pilot cho các đơn vị 23, 26, 30); kiểm lại ở commit `70ef037`, khi ba pilot đã được sao sang `twins/sol08/reentrancy/`. Bản gốc: SmartBugs-Curated commit `230e649`. Quy tắc: `docs/week6/twin_rules.md` v1 kèm R17.1–R17.4 do Trâm Anh thêm.

## Kết quả

| Kiểm | Cách làm | Kết quả |
|---|---|---|
| C1, C3 | `scripts/check_twins.py` cần solc 0.8.19. **Vy chưa chạy lại**: máy Vy không có solc và Docker đang tắt. Kết quả C1–C3 lấy từ cột `status` của `twins/units.csv` (Trâm Anh ghi "checked C1-C3") | chưa kiểm độc lập |
| C2 | Vy tự viết đoạn so sánh: số dòng bằng bản gốc, các dòng `<yes> <report>` giống hệt và cùng số dòng | 15/15 đạt |
| C4 | so từng dòng khác nhau giữa bản gốc (bỏ `\r`) và bản 0.8, gán mỗi dòng vào một quy tắc | 15/15: mọi dòng đổi đều có quy tắc; tập quy tắc dùng thật khớp cột `rules` của `twins/units.csv` |
| C5 | đọc hàm có nhãn và các thay đổi quanh nó | 15/15: lời gọi ra ngoài vẫn đứng trước lệnh cập nhật trạng thái, không thêm `require`, khoá hay đổi thứ tự; riêng đơn vị 21 có lưu ý bên dưới |

**Tỉ lệ đồng ý: 15/15 (100%), trong đó đơn vị 21 đồng ý có điều kiện (xem mục "Cần quyết định").**

## Từng đơn vị

| Đơn vị | Hợp đồng.hàm (dòng nhãn) | Thay đổi riêng | Quy tắc khai báo = dùng thật | C5 | Đồng ý |
|---|---|---|---|---|---|
| 17 | ETH_VAULT.CashOut (41) | d.17 → `constructor` (R5, tên trùng hợp đồng); d.68 `string memory` (R10) | R1 R3a R5 R6 R8 R10 R12 | gọi d.41, trừ d.43 | có |
| 18 | MONEY_BOX.Collect (63) | `throw` → `revert()`, `now`, `var acc` → `Holder storage acc` (R8, R10) | R1 R3a R6 R8 R10 R12 | gọi d.63, trừ d.65 | có |
| 19 | WALLET.Collect (29) | d.56 → `constructor(address log) public` (R5; giữ `public`, chỉ cảnh báo) | R1 R3a R5 R6 R8 R10 R12 | gọi d.29, trừ d.31 | có |
| 20 | MY_BANK.Collect (29) | như đơn vị 19 | R1 R3a R5 R6 R8 R10 R12 | gọi d.29, trừ d.31 | có |
| 21 | EtherBank.withdrawBalance (21) | `constant` → `public view`, thêm `public` (R7, R8); `throw` → `revert()`; **d.14 `addToBalance` thêm `payable` (R17.1)** | R1 R3a R7 R8 R17.1 | gọi d.21, gán 0 sau đó (không đổi) | có, kèm điều kiện |
| 22 | EtherStore.withdrawFunds (27) | d.25 `require` bọc `unchecked`; d.27 `require(call)` → `(bool success, ) = …; require(success)` (R3c) | R1 R3c R8 R12 | gọi d.27, trừ d.28, ghi `lastWithdrawTime` d.29 | có |
| 23 | ModifierEntrancy.airDrop (15) | d.16 `unchecked`; d.32 bỏ `pure` ở `supportsToken` (R13) | R1 R12 R13 | modifier gọi ra ngoài trước khi cộng d.16; hết `STATICCALL` | có |
| 24 | Reentrance.withdraw (24) | d.31 `fallback() external payable` (R6) | R1 R3a R6 R12 | gọi d.24, trừ d.27 | có |
| 25 | Reentrancy_bonus.getFirstWithdrawalBonus (28) | d.19 `call.value(x)("")` → `call{value: x}("")` (R3, bản gốc đã dùng tuple kiểu 0.5); d.26 `unchecked` | R1 R3 R12 | `withdrawReward` trước `claimedBonus = true`, thứ tự không đổi | có |
| 26 | Reentrancy_cross_function.withdrawBalance (24) | d.14 `transfer` thêm `public` (R7); d.24 R3 | R1 R3 R7 | gọi d.24, gán 0 sau (không đổi) | có |
| 27 | ReentrancyDAO.withdrawAll (18) | d.16 `unchecked`; d.18 `bool callResult = call` → `(bool callResult, ) = call{…}("")` (R3b) | R1 R3b R12 | thứ tự không đổi so với gốc | có |
| 28 | Reentrancy_insecure.withdrawBalance (17) | d.17 R3 (bản gốc đã dùng tuple) | R1 R3 | gọi d.17, gán 0 sau (không đổi) | có |
| 29 | Reentrance.withdrawBalance (24) | `constant` → `public view`; ba hàm thêm `public`; `throw` → `revert()`; d.24 R3a | R1 R3a R7 R8 | gọi d.24, gán 0 sau (không đổi) | có |
| 30 | SimpleDAO.withdraw (19) | `donate`, `withdraw`, `queryCredit` thêm `public`; d.19 R3b; d.20 `unchecked` | R1 R3b R7 R12 | gọi d.19, trừ d.20 | có |
| 31 | LedgerChannel.LCOpenTimeout (426; 430) | 82 dòng đổi; toàn file được chuyển (`abstract`, `virtual`/`override`, `memory`, `payable(...)`, `address(this)`, `bytes1(uint8(...))`, `block.timestamp`, NatSpec `@return <tên>`) | R1 R3c R4 R8 R9 R10 R15 R17.2 R17.3 R17.4 | hai dòng nhãn d.426, d.430 giữ nguyên vị trí; `transfer` ETH vẫn đứng trước `delete Channels[_lcID]` | có |

## Cần quyết định (nhóm)

1. **R17.1, đơn vị 21 (`etherbank.sol`).** Trong 0.4.26, `addToBalance()` không có `payable`, nên nhận ETH bị từ chối và `msg.value` luôn bằng 0. Bản 0.8 không cho đọc `msg.value` trong hàm không `payable`, nên hoặc phải thêm `payable` (cách Trâm Anh chọn), hoặc xóa chỗ dùng `msg.value`. Thêm `payable` làm bản twin **khác bản gốc về hành vi lúc chạy** (bản twin có thể bị khai thác, bản gốc không nạp được tiền). Với công cụ phân tích tĩnh (Slither, Mythril) thì không ảnh hưởng nhãn. **Đề xuất của Vy: giữ `payable` (đúng ý đồ của benchmark), ghi rõ trong bài như một lệch có chủ ý, và báo cáo kết quả đơn vị 21 kèm chú thích; nếu nhóm không muốn, loại đơn vị 21 khỏi so sánh X4.** Cần Nhi và Ý đồng ý.
2. **Ba pilot trong `twins/sol08/reentrancy/` (đã xử lý ngày 12/12).** Bản duyệt đầu (`094f762`) thiếu `modifier_reentrancy.sol`, `reentrancy_cross_function.sol`, `simple_dao.sol` (đơn vị 23, 26, 30), nên `sol08/` chỉ có 28 file. Trâm Anh đã sao ba file này từ `twins/pilot/` (commit `fb1fce0`) và đổi `twin_path` trong `units.csv` (commit `70ef037`). Vy kiểm lại: nhánh `tramanh` có đủ 31 file, ba bản sao giống hệt (SHA-256) bản pilot và bản Vy đã duyệt ở trên.

## Ghi chú thêm

- Đơn vị 28 (`reentrancy_insecure.sol`) có pragma gốc `^0.5.0`, nên đây là tệp **không phải 0.4.x** (tệp thứ 143). Đơn vị 25 và 28 dùng kiểu `(bool success, ) = …call.value(…)("")` của 0.5 dù pragma gốc ghi 0.4.24 hoặc 0.5.0; bản gốc có thể không biên dịch với solc 0.4.26. `check_twins.py --solc04` sẽ cho biết, và kết quả này liên quan trực tiếp tới RQ-B.
- Đơn vị 31, dòng 259: biến cục bộ `success` trùng tên biến trả về `success` của `approveAndCall`. Đây chỉ là cảnh báo "shadows" của 0.8, không phải lỗi, nên cho qua theo quy tắc "không sửa cảnh báo". Vẫn nên xác nhận khi chạy C1.
- Mọi `unchecked` được bọc nơi quy tắc R12 yêu cầu hoặc cho cả `require` ở đơn vị 22; việc bọc thừa không đổi hành vi (không có phép tính nào cần revert khi tràn).
- Không có dòng nào thêm `require`, khoá chống reentrancy, đổi thứ tự lệnh hoặc thêm `view`/`pure`. Số học ngoài hàm có nhãn vẫn để checked.
