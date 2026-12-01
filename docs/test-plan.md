# Kế hoạch kiểm thử (đăng ký trước)

> **Trạng thái: bản nháp cho báo cáo Week 4.** Mọi kết quả ở đây là **dự kiến**, chưa có lần chạy nào. Các mục đánh dấu **[CHỐT]** là đề xuất cần cả nhóm thống nhất trước mốc M2. Từ tuần 5 nhóm chạy đúng các kịch bản và số lượt ghi ở đây; thay đổi nào cũng phải ghi lại trong báo cáo cuối kỳ.

Nguồn: đề cương và báo cáo Week 3 (mục 2.2 và 2.6, thí nghiệm E0–E7), yêu cầu Week 4. Mã cải tiến I1–I4 và RQ1–RQ3 xem [README](../README.md).

## 1. Giả thuyết

| ID | Gắn với | Giả thuyết (có thể sai) | Độ đo chính | Dự kiến và căn cứ | Điều kiện bác bỏ |
|---|---|---|---|---|---|
| H0 | Baseline (E0) | Pipeline tái lập đúng bài gốc khi chạy cùng phiên bản 2024 | Coverage, success rate, thời gian/contract | Coverage **đúng** 43 / 17 / 14 trên 45 (Slither / Mythril / SmartCheck), vì chỉ phụ thuộc bảng ánh xạ. Success rate và thời gian cùng bậc với bài gốc (Slither ≈ 97%, ≈ 17 s; Mythril ≈ 75%, ≈ 579 s). Căn cứ: số liệu Li et al. 2024 | Coverage lệch bất kỳ giá trị nào; hoặc success rate lệch > 10 điểm % **[CHỐT]**. Lệch thì tìm nguyên nhân (143 vs 788 file, máy khác, timeout) trước khi chạy tiếp |
| H1 | RQ1, I1 (E1) | Bản 2026 của Slither và Mythril có coverage ≥ bản 2024; SmartCheck không đổi | Δ coverage (số loại / 45) | Δ ≥ 0 với công cụ còn được bảo trì; Δ = 0 với SmartCheck. Có kiểm tra riêng Slither đã hỗ trợ Integer Overflow/Underflow và TOD chưa. Căn cứ: bài gốc nêu Slither thiếu hai loại này; chưa có số dự kiến cho Δ | Bản 2026 có coverage thấp hơn bản 2024, hoặc SmartCheck có Δ ≠ 0 (báo lỗi quy trình ánh xạ) |
| H2 | RQ2, I1 (E2) | Slither giữ Recall cao trên Reentrancy ở cả hai bản; Precision có thể thay đổi | ΔRecall, ΔPrecision, ΔF1 mức hàm (bản 2026 − 2024) | Slither bản 2024 có Recall cao trên Reentrancy (bài gốc: 85,63% detection rate theo hạng mục; [3]: bắt đủ reentrancy được tiêm). Không giả định chiều của ΔPrecision. Tập nhỏ (31 file, 32 lỗ hổng) nên khoảng tin cậy sẽ rộng | Khoảng bootstrap 95% của ΔRecall nằm hoàn toàn dưới 0. Với ΔPrecision / ΔF1 chỉ kết luận "có khác biệt" khi khoảng tin cậy 95% không chứa 0 |
| H3 | RQ3, I1 (E3) | Công cụ phân tích tĩnh (Slither, SmartCheck) vẫn nhanh (vài giây đến vài chục giây/contract); Mythril vẫn chậm hơn ít nhất một bậc | Thời gian trung bình / contract (3 lượt); success rate; số timeout; số lỗi biên dịch | Căn cứ: bài gốc (Slither 16,6 s; SmartCheck 112,7 s; Mythril 579,0 s) và Durieux 2020 (Slither 5 s). 142/143 file dùng solc 0.4.x nên lỗi biên dịch là rủi ro chính, hướng thay đổi giữa hai bản chưa biết | Mythril 2026 nhanh hơn Slither 2026; hoặc thứ tự tốc độ Slither < SmartCheck < Mythril bị đảo |
| H4 | I2 (E4, tuỳ chọn) | Aderyn chạy được trên contract solc 0.4.x | Success rate, coverage, R/P/F1 Reentrancy | Không giả định hướng; chỉ ghi nhận | Success rate < 50% thì ghi kết luận "không phù hợp với code cũ" và dừng I2 |
| H5 | I3 (E5) | Hai lần chạy toàn bộ độc lập cho kết quả giống nhau | Chênh lệch coverage, TP/FP/FN, R/P/F1; thời gian | Coverage, TP/FP/FN, R/P/F1 **giống hệt**; thời gian trung bình lệch trong ±10%. Phân tích tĩnh có tính tất định; Mythril có thể không tất định | Bất kỳ khác biệt nào ở TP/FP/FN. Ghi tên công cụ không tất định, không coi là lỗi pipeline |
| H6 | I4 (E6) | Registry xử lý đúng mọi ca chức năng và ca bị từ chối | Tỉ lệ ca có kết quả đúng | 100%: file gốc → `true`; bản sửa và hash ngẫu nhiên → `false`; đăng ký trùng và gọi bởi non-owner → revert | Có ≥ 1 ca sai kết quả |
| H7 | I4 (E7) | Gas mỗi lần `register` gần hằng số và cùng bậc 10⁵; độ trễ Sepolia 1–2 block | Gas/lần gọi, tổng gas, độ trễ trung vị và p95 | Gas: tính từ bảng phí EVM trước khi đo (số slot mới × 22.100 + 21.000 + calldata + event), **ước lượng cụ thể sẽ ghi ở báo cáo Week 4**. Độ trễ: block ≈ 12 s, trung vị ≈ 7–15 s, p95 ≈ 24–36 s (ví dụ trong yêu cầu Week 4) | Gas đo trên Anvil lớn hơn 2 lần ước tính (dấu hiệu thiết kế lưu trữ có vấn đề); `verify` tốn gas với người gọi ngoài (phải là view) |

| H8 | I4 (E8) | Ghi **một gốc Merkle** cho toàn bộ log task của lượt T1 tốn ít gas hơn ghi từng file ít nhất 99%, và mọi log vẫn kiểm chứng được bằng bằng chứng ⌈log₂ n⌉ băm | Tổng gas (Anvil), số băm trong bằng chứng, kết quả `verify_proof` | Ước lượng viết trước khi đo: một gốc ≈ 120–125k gas; ghi từng file ≈ 603M gas (thiết kế lưu label/URI) hoặc ≈ 207M (chỉ event); n = 2.574 log, bằng chứng 12 băm. Ước lượng tính bằng bộ mã hoá gas khớp pilot Anvil 18/11, chưa phải số đo | Tiết kiệm < 99%; hoặc một bằng chứng đúng bị `verify_proof` từ chối, hoặc một log bị sửa / sai chỉ số / sai n được chấp nhận |
| H9 | I4 (E9) | Hash cấu hình được đăng ký on-chain **trước** mọi hash kết quả, và lượt chạy dùng đúng cấu hình đó | Thứ tự timestamp, `config_hash.py --check` | Timestamp hash cấu hình (nhãn `IS355-config-m2`) nhỏ hơn timestamp của mọi hash kết quả; `--check` thoát với mã 0 lúc bắt đầu lượt chạy chính thức | Hash cấu hình đăng ký sau một hash kết quả; hoặc `--check` báo lệch khi bắt đầu chạy mà không có ghi chép thay đổi |

**Biên không kém hơn và nhãn mô tả (quyết định 21/11/2026, theo góp ý ngày 20/11).** Đánh số H1b, H2b, H2c theo báo cáo Week 4 (H1 và H2 ở bảng trên được tách thành các ý a, b, c trong báo cáo). Các giá trị này nằm trong `PARAMETERS["hypothesis_margins"]` của `pipeline/config_hash.py` nên bị khoá cùng hash cấu hình tại M2.

| ID | Loại | Quy tắc (viết trước khi có kết quả) |
|---|---|---|
| H1b | Không kém hơn, biên δ = 0,15 theo Coverage (= 15% của 45 loại, tức mất tối đa 6 loại) | Đạt nếu ΔCoverage = Coverage(2026) − Coverage(2024) ≥ −0,15 cho Slither và Mythril. Coverage tất định (chỉ phụ thuộc bảng ánh xạ), không có khoảng tin cậy. Luôn báo thêm danh sách loại bị mất S(2024) \ S(2026) và có thay đổi tên hay xoá thật; "tập rỗng" là kết quả mô tả, không còn là điều kiện đạt |
| H2b | **Mô tả** (không có điều kiện đạt/không đạt) | Báo ΔRecall mức hàm và khoảng bootstrap 95%. Lý do: 31 đơn vị, và pilot cho thấy chỉ riêng 2 file Slither 0.11.6 bị crash đã làm ΔRecall ≈ −0,06, nên không thể chọn biên có ý nghĩa mà vẫn kiểm định được |
| H2c | **Mô tả** | Báo ΔPrecision, ΔF1 và khoảng bootstrap 95%; chỉ nói "khác biệt rõ" khi khoảng không chứa 0; không có biên |

H7 sửa theo góp ý ngày 20/11/2026: nhóm đo **hai thiết kế** `ResultRegistry` (lưu label/URI) và `ResultRegistryLite` (label/URI chỉ trong event). Ước lượng viết trước: 170.152 / 238.036 / 261.008 gas so với 82.444 / 84.796 / 85.924 cho ba cỡ label/URI (10+20, 30+100, 64+128 ký tự); bản Lite tiết kiệm khoảng 51–67%. Quy tắc chọn thiết kế cho đăng ký chính thức (viết trước khi đo): dùng Lite nếu đo trên Anvil tiết kiệm ≥ 50% ở cỡ điển hình và label/URI đọc lại được từ log; ngược lại giữ thiết kế hiện tại.

Nếu một giả thuyết bị bác bỏ, nhóm báo cáo trung thực kết quả âm tính và phân tích nguyên nhân (phiên bản, cấu hình, lỗi biên dịch, quy tắc ánh xạ), không chạy lại để chọn lần đẹp nhất.

## 2. Các nhóm kịch bản

| Nhóm | Nội dung trong dự án | Chạy ở | Số kịch bản tối thiểu |
|---|---|---|---|
| T1 | Thí nghiệm chính: bản 2026 vs bản 2024 (baseline) cho từng công cụ, cùng 143 file, máy, timeout; Aderyn so với Slither (tuỳ chọn) | Docker (SmartBugs) | 1 cho mỗi cải tiến: I1 (H0–H3), I2 (H4), I3 (H5) |
| T2 | Ablation / độ nhạy | Python | 1 (xem T2-01) |
| T3 | Chức năng `ResultRegistry` | Anvil | 2 ca mỗi hàm external |
| T4 | Bảo mật / lạm dụng registry | Anvil | ≥ 5 |
| T5 | Gas và độ trễ | Anvil (gas), Sepolia (độ trễ) | mọi hàm ghi |
| T6 | Đầu–cuối: dữ liệu thô → on-chain → verify | Anvil rồi Sepolia | 2 |
| T7 | Độ bền / tổng quát hoá (khuyến khích, không bắt buộc) | tuỳ | 1 (xem T7-01, T7-02) |

## 3. Thẻ kịch bản

### T1-01 · Tái lập baseline 2024 (E0)
- **Mục tiêu:** kiểm tra pipeline trước mọi so sánh (H0).
- **Điều kiện trước:** bước 1–6 chạy được; image ghim digest cho Slither 0.9.3, Mythril 0.23.15, SmartCheck 2.0.
- **Dữ liệu vào:** 143 file SmartBugs-Curated (commit `230e649`), solc theo `versions.csv`, timeout 3.600 s.
- **Các bước:** (1) `make run` cho 3 phiên bản 2024 × 3 lượt; (2) parse, ánh xạ, tính metric; (3) so với bài gốc.
- **Kết quả mong đợi:** như H0.
- **Tiêu chí đạt:** coverage đúng 43 / 17 / 14; success rate trong ±10 điểm % **[CHỐT]**; mọi chênh lệch còn lại có giải thích bằng văn bản.
- **Số lượt, nơi chạy:** 3 lượt × 143 file × 3 công cụ = 1.287 task; Docker.

### T1-02 · Tiến hoá công cụ: coverage (E1, I1)
- **Mục tiêu:** H1. **Trước:** `detector_mapping.csv` cho cả hai bản, hai thành viên ánh xạ độc lập rồi đối chiếu.
- **Các bước:** liệt kê detector từng bản (`slither --list-detectors`, module Mythril, luật SmartCheck); ánh xạ detector mới/đổi tên vào 45 loại; tính Coverage = số loại hỗ trợ / 45; liệt kê loại được thêm/bỏ.
- **Kết quả mong đợi / đạt:** như H1; bảng Δ coverage và danh sách loại thay đổi.
- **Lượt, nơi chạy:** tất định, 1 lượt; Python.

### T1-03 · Tiến hoá công cụ: Reentrancy (E2, I1)
- **Mục tiêu:** H2. **Dữ liệu vào:** 31 file Reentrancy, `ground_truth.csv` mức hàm.
- **Các bước:** lấy finding từ lượt r1; ánh xạ mỗi finding vào (file, contract, function); TP = |R ∩ G|, FP = |R \ G|, FN = |G \ R|; contract không phân tích được tính là FN; kiểm tra r2, r3 cho cùng finding; khoảng tin cậy Wilson cho Recall/Precision và bootstrap cho ΔF1; xem tay để giải thích khác biệt (**chốt 27/11/2026, trước khi có kết quả**): chỉ Slither 0.9.3 và 0.11.6; xem **hết mọi FN**; FP xem hết nếu ≤ 20, nếu nhiều hơn thì lấy **ngẫu nhiên 20 FP** mỗi phiên bản với seed 355; một người xem hết, người thứ hai xem độc lập 10 mục và báo tỉ lệ đồng ý; mỗi FP phân loại: báo nhầm thật / nhãn thiếu (lỗ hổng thật) / không rõ; mỗi FN phân loại: crash / chạy nhưng bỏ sót. Với 20 mẫu khoảng tin cậy của một tỉ lệ rộng khoảng ±0,19, chỉ kết luận xu hướng.
- **Kết quả mong đợi / đạt:** như H2.
- **Lượt, nơi chạy:** 3 lượt (chỉ dùng r1 để tính, r2–r3 để kiểm tra ổn định); Python.

### T1-04 · Tiến hoá công cụ: hiệu năng và độ bền (E3, I1)
- **Mục tiêu:** H3. **Các bước:** từ `status.csv` phân loại success / timeout (≥ 3.600 s) / lỗi biên dịch / lỗi khác; tính success rate = số task thành công / 143, thời gian trung bình qua 3 lượt.
- **Kết quả mong đợi / đạt:** như H3; ghi cấu hình máy (CPU, RAM, OS).
- **Lượt:** 3; Docker, Python.

### T1-05 · Aderyn (E4, I2, tuỳ chọn)
- **Mục tiêu:** H4. **Các bước:** viết parser Aderyn, ánh xạ detector, chạy 143 file × 3 lượt, tính cùng bộ metric; so với Slither 2026 và Slither 2024 trong bài gốc.
- **Quyết định 27/11/2026:** giữ Aderyn ở mức tuỳ chọn (pilot 18/11: 125/143 file = 87,4%, trên ngưỡng dừng).
- **Điều kiện dừng:** Aderyn không tích hợp được vào SmartBugs kịp hạn, hoặc success rate < 50% (xem H4). I2 bỏ không ảnh hưởng RQ1–RQ3.

### T1-06 · Tái lập pipeline (E5, I3)
- **Mục tiêu:** H5. **Các bước:** từ bản clone sạch chạy `make all` hai lần độc lập; đếm số bước thủ công, đo tổng thời gian, so metric hai lần.
- **Đạt:** một lệnh; metric đúng H5. **Lượt:** 2 lần chạy đầy đủ.

### T2-01 · Độ nhạy của cách khớp finding
- **Mục tiêu:** xem kết luận H2 có phụ thuộc quy tắc khớp không. **Biến đổi:** (a) khớp mức hàm (mặc định); (b) khớp mức dòng như Durieux 2020; (c) chỉ tính finding có detector ánh xạ đúng loại Reentrancy so với tính mọi finding trong hàm. **Đạt:** báo cáo ΔF1 theo cả ba cách; kết luận chỉ "vững" khi cùng chiều ở cả ba. **Lượt:** tất định trên cùng finding; Python.

### T3 · Chức năng `ResultRegistry`
Tên hàm, tham số và thông báo lỗi dưới đây là **đề xuất**, sẽ chốt khi viết contract. Test: `tests/test_registry_functional.py`.

| Hàm | Ca hợp lệ | Ca bị từ chối (revert mong đợi) |
|---|---|---|
| `register(hash, label, uri)` | owner đăng ký hash mới → lưu record, phát `ResultRegistered`, đếm bản ghi +1 | non-owner → revert "Only owner"; hash đã tồn tại → revert "Already registered"; hash = 0x00…00 → revert "Empty hash"; uri rỗng → revert "Empty URI" (label rỗng vẫn được chấp nhận) |
| `verify(hash)` | hash đã đăng ký → `True`; hash chưa đăng ký → `False` (không revert) | – (view; kiểm tra thêm: không cần quyền, không tốn gas với người gọi ngoài) |
| `get_record(hash)` | hash đã đăng ký → submitter, timestamp, label, URI đúng | hash chưa đăng ký → revert "Not registered" |
| `deploy` / constructor | owner = người deploy, count = 0 | – |

### T4 · Bảo mật và lạm dụng
Test: `tests/test_registry_security.py` (Hypothesis).

| Mã | Kịch bản | Mong đợi |
|---|---|---|
| T4-01 | Non-owner gọi `register` | revert, trạng thái không đổi |
| T4-02 | Đăng ký trùng hash (kể cả label/URI khác) | revert, record gốc không bị ghi đè |
| T4-03 | Biên: hash toàn 0, label/URI dài đúng giới hạn (`String[64]`, `String[128]`) và vượt giới hạn 1 ký tự; URI rỗng; label có dấu tiếng Việt < 64 ký tự nhưng > 64 byte | hash 0 bị từ chối; URI rỗng bị từ chối ("Empty URI"); vượt giới hạn (tính theo byte) bị từ chối; đúng giới hạn thành công |
| T4-04 | Sửa 1 byte của file đã đăng ký rồi `verify` | `False` |
| T4-05 | Thuộc tính (Hypothesis, ≥ 200 hash ngẫu nhiên): hash chưa đăng ký luôn `verify = False`; đăng ký xong luôn `True`; số bản ghi = số lần đăng ký thành công | luôn đúng |
| T4-06 | *(rìa thiết kế, **không chặn được**)* Lộ khoá owner | kẻ tấn công đăng ký hash tuỳ ý; registry không phát hiện. Giới hạn: tin vào owner |
| T4-07 | *(rìa thiết kế, **không chặn được**)* Owner đăng ký hash của file sai/đã chỉnh trước khi công bố | registry chứng minh "tồn tại tại thời điểm T", không chứng minh kết quả đúng |
| T4-08 | *(rìa thiết kế, **không chặn được**)* File ở URI bị xoá hoặc đổi | hash vẫn còn on-chain nên bản sao đúng vẫn kiểm chứng được, nhưng contract không giữ file |

Ca khó thêm theo góp ý ngày 20/11/2026, áp dụng cho `MerkleRegistry` (test `tests/test_merkle.py` cho phần Python, `tests/test_registry_security.py` cho hợp đồng):

| Mã | Kịch bản | Mong đợi |
|---|---|---|
| T4-09 | Đăng ký trùng gốc Merkle | revert "already registered", bản ghi gốc giữ nguyên |
| T4-10 | Bằng chứng thiếu hoặc thừa một băm anh em | `verify_proof` = `False` |
| T4-11 | Chỉ số `index ≥ n` | `False` |
| T4-12 | Nút trong được đưa ra như một lá (tách miền 0x00 / 0x01) | `False` |
| T4-13 | Bằng chứng đúng cho n nhưng kiểm với n+1 (cam kết có gắn n) | `False` |
| T4-14 | Non-owner gọi `register_root` | revert "not owner" |
| T4-15 | Cây có 1, 2, 3, 2ⁿ và 2ⁿ+1 lá (số lẻ, nút được nâng lên) | bằng chứng của mọi lá đều đúng; khớp `pipeline/merkle.py` |

Reentrancy: không áp dụng vì contract không nhận hay chuyển ETH. Replay chữ ký: không áp dụng vì không dùng chữ ký off-chain.

### T5 · Gas và độ trễ
- **T5-01 Gas (Anvil):** `register` đo ở ≥ 3 độ dài label/URI (ví dụ rỗng, 32, giới hạn tối đa); mỗi cấu hình 10 lần gọi với hash khác nhau; so với ước tính EVM. Báo cáo trung bình, min/max.
- **T5-02 Độ trễ (Sepolia):** 30 giao dịch `register`, chia ≥ 2 khung giờ khác nhau; thời gian từ lúc gửi đến khi có receipt; báo cáo trung vị và p95. Nếu kết luận dựa vào p95 thì cần ≈ 100 giao dịch (xem mục 5, rủi ro faucet).
- **T5-03 Chi phí:** đổi gas × giá gas Sepolia lúc đo ra ETH; `verify`/`get_record` là view nên không tốn phí.
- **T5-04 So sánh hai thiết kế (Anvil, H7):** chạy `python scripts/pilot_gas.py contracts/ResultRegistry.vy` và `... ResultRegistryLite.vy` với cùng 3 cỡ × 10 lần; báo cáo ước lượng, số đo và chênh lệch.
- **T5-05 Gốc Merkle (Anvil, H8):** ghi gốc của 2.574 log T1 bằng `MerkleRegistry.register_root`; đo gas; so với tổng gas nếu ghi từng log (đo trên mẫu 30 log × thiết kế đã chọn, nhân với 2.574); xác nhận 10 log ngẫu nhiên bằng `verify_proof`.
- **T5-06 Hash cấu hình (H9):** tại M2 chạy `python pipeline/config_hash.py`, đăng ký hash với nhãn `IS355-config-m2`; trước lượt chạy chính thức chạy `--check`; sau T1 so timestamp với hash kết quả.
- Dữ liệu ghi vào `results/final/registry_log.csv` (file, sha256, tx_hash, block, gas_used, latency_s).

### T6 · Đầu–cuối
- **T6-01 (Anvil):** chain mới + bản clone sạch, dùng lại `results/raw` của T1 (không chạy lại SmartBugs; tái lập bước 3 đã kiểm ở T1-06), chạy bước 4–10, đăng ký mọi file trong `manifest.json`; kiểm tra số bản ghi on-chain = số file, mọi hash on-chain = hash trong manifest, `verify` trên mọi file gốc là `True`, trên bản sửa là `False`. **3 lượt.**
- **T6-02 (Sepolia):** như trên trên mạng thật, **1 lượt** đầy đủ sau khi T6-01 đạt; ghi địa chỉ contract và tx hash.
- **Đạt:** `verify_test.csv` có cột `correct` = đúng ở mọi dòng.

### T7-01 · Độ bền theo cấu hình (tuỳ chọn)
Chạy lại Slither/SmartCheck với timeout ngắn hơn (ví dụ 300 s) và/hoặc trên máy thứ hai để xem metric nào nhạy với môi trường. Chỉ làm nếu còn thời gian dự phòng; **không** thuộc phạm vi đã cam kết nếu mục này bị bỏ, và báo cáo cuối kỳ sẽ nêu rõ.

### T7-02 · Aderyn trên tập hợp đồng Solidity mới (tuỳ chọn, I2)
Chỉ làm nếu giữ I2. Aderyn 0.6.8 không đọc được AST của solc 0.4.x nên chạy riêng trên một tập nhỏ hợp đồng pragma ≥ 0.8 ngoài SmartBugs-Curated (10–15 file; nguồn, licence, commit ghim và danh sách file sẽ được commit và băm riêng **trước lượt chạy T7-02, chậm nhất 04/12**, không nằm trong hash M2; nếu chưa ghim kịp thì bỏ T7-02 và ghi vào hạn chế; làm sau M3 nếu còn thời gian). Vì Aderyn đã chạy được trên dữ liệu chính, đây là kịch bản phụ, nhằm đáp góp ý Week 3 và để Aderyn không bị đánh giá chỉ trên code cũ. Chạy Aderyn 0.6.8 và Slither 0.11.6, 3 lượt, cùng cấu hình T1; báo cáo success rate, thời gian/contract, số finding theo loại đã ánh xạ. Tập không có nhãn nên không tính R/P/F1. Dừng nếu success rate < 50% ngay cả trên tập này.

## 4. Số lượt chạy và lập luận

| Kịch bản | Một "lượt" là | Số lượt | Lý do | Tổng hợp |
|---|---|---|---|---|
| T1 (I1) | một lần chạy toàn bộ 143 file với một phiên bản công cụ | 3 | Giống bài gốc để so sánh được; đo ổn định thời gian | Thời gian: trung bình ± độ lệch chuẩn; metric chính: giá trị r1 và kiểm tra r2–r3 |
| T1 (R/P/F1) | một bộ finding của lượt r1 trên 31 file | 1 (+2 kiểm tra) | Công cụ tĩnh gần như tất định; sai số chủ yếu đến từ cỡ mẫu nhỏ, không phải từ lượt chạy | Wilson 95% cho Recall/Precision; bootstrap 95% cho ΔF1 **[CHỐT: 1.000 lần lấy mẫu lại]** |
| T2 | một cách khớp finding | 3 cách | Xem độ nhạy | Bảng ΔF1 |
| T3 | một ca | 1 tất định | Chứng minh từng ca | Đạt/không đạt |
| T4 | một ca; mỗi bộ input ngẫu nhiên là một lượt với T4-05 | 1; ≥ 200 | Hypothesis tìm biên chưa nghĩ tới | Đạt/không đạt; số ví dụ chạy |
| T5 gas (2 thiết kế, T5-04) | một lần gọi | 3 kích thước × 10 lần × 2 thiết kế | Như dòng dưới, thêm so sánh thiết kế | Ước lượng, số đo, chênh lệch |
| T5 gas | một lần gọi | 3 kích thước × 10 lần | Gas tất định, khác biệt đến từ kích thước input và slot mới/ghi đè | Trung bình, min, max |
| T5 độ trễ | một giao dịch | 30 (≈ 100 nếu cần p95) | Phân phối lệch phải; p95 của 30 mẫu chỉ dựa trên 2–3 giá trị lớn nhất | Trung vị, p95, min/max |
| T6 | một lần chạy toàn bộ quy trình trên môi trường mới | 3 (Anvil) + 1 (Sepolia) | Phát hiện lỗi phụ thuộc trạng thái cũ | Đạt/không đạt mỗi lượt |

Khoảng tin cậy 95% của trung bình n lượt: x̄ ± t(0,975; n−1) · s/√n. Với n = 3, t = 4,303, nên nửa độ rộng = 4,303 · s/√3 ≈ 2,48 s; chỉ đáng tin khi độ lệch chuẩn thời gian giữa các lượt nhỏ. Vì vậy H5 yêu cầu thời gian lệch trong ±10% chứ không đòi bằng nhau, và Mythril được theo dõi riêng vì có thể không tất định.

## 5. Ước lượng thời lượng

Ước tính từ số liệu **bài gốc** (chưa đo trên máy nhóm): thời gian một lượt chạy 143 file tuần tự = thời gian trung bình/contract × 143.

| Công cụ | Thời gian/contract (bài gốc) | Một lượt tuần tự | 3 lượt |
|---|---|---|---|
| Slither | 16,6 s | ≈ 40 phút | ≈ 2 giờ |
| SmartCheck | 112,7 s | ≈ 4,5 giờ | ≈ 13,5 giờ |
| Mythril | 579,0 s | ≈ 23 giờ | ≈ 69 giờ |

Mythril có hai phiên bản nên tuần tự có thể vượt 130 giờ máy; kế hoạch là chạy song song bằng SmartBugs và bắt đầu từ sớm. Trường hợp xấu nhất mỗi task timeout là 1 giờ. **[CHỐT]** sau khi đo thử 1 lượt trên máy nhóm.

Kiểm thử registry trên Anvil: viết test mất nhiều thời gian hơn chạy test, ước tính theo số ca (T3 + T4 ≈ 20–25 ca).
Sepolia: 30 giao dịch × ≈ 15 s ≈ 8 phút mỗi hàm chính, chia 2 khung giờ; cộng 1–2 ngày dự phòng xin ETH faucet.
Ngân sách ETH = tổng gas × số lượt × giá gas dự kiến; so với lượng nhóm xin được, nếu thiếu thì giảm số lượt trên Sepolia và ghi vào kế hoạch.

## 6. Lịch và mốc

Dự án 10 tuần (10/2026–12/2026). Lịch theo tuần dựa trên kế hoạch ở đề cương; **người phụ trách và ngày cụ thể: [CHỐT]**. Dành ≥ 20% thời gian làm dự phòng.

| Tuần | Công việc | Kịch bản | Mốc |
|---|---|---|---|
| 4–5 | Cài SmartBugs + Docker cho các phiên bản; bước 1; ánh xạ detector; viết và test `ResultRegistry.vy` trên Anvil | T1-02, T3 | **M1** Cài xong: contract và pipeline chạy được trên Anvil; mọi T3 đạt |
| 5–6 | Chạy thử 1 lượt đo thời gian; **chốt cấu hình** | T1-01 (thử) | **M2** Chốt cấu hình: commit đánh dấu; từ đây không chỉnh theo kết quả |
| 6–7 | Chạy đầy đủ 3 lượt cho mọi phiên bản; parser; Aderyn nếu kịp | T1-01, T1-04, T1-05 | |
| 7–8 | Nhãn mức hàm, metric R/P/F1, phân tích FP/FN; T4; T5 gas | T1-03, T2-01, T4, T5-01 | |
| 8–9 | Sepolia: độ trễ, đầu–cuối; kiểm tra tái lập | T5-02, T6, T1-06 | **M3** Chạy xong T1–T6 với số lượt đã đăng ký; có CSV/log thô cho mỗi kịch bản |
| 9–10 | So sánh với bài gốc, báo cáo, slide, demo | – | **M4** Bản nháp báo cáo cuối kỳ |

## 7. Rủi ro

| Rủi ro | Khả năng | Ảnh hưởng | Dự phòng |
|---|---|---|---|
| Công cụ bản mới không biên dịch được solc 0.4.x (142/143 file) | Cao | RQ2, RQ3: success rate thấp, F1 thấp do FN | Dùng image đã ghim của SmartBugs; báo cáo success rate riêng với các chỉ số tính trên file phân tích được |
| Mythril quá chậm (≈ 579 s/contract theo bài gốc) | Cao | Trễ T1 | Chạy song song, bắt đầu sớm; nếu cần, giảm số lượt Mythril xuống 1 và ghi lại |
| Aderyn không tích hợp được hoặc không đọc được code cũ | Trung bình | Mất I2 | Bỏ I2 theo kế hoạch, không ảnh hưởng RQ1–RQ3 |
| Faucet Sepolia hết ETH hoặc RPC giới hạn request | Trung bình | T5-02, T6-02 | Làm T5/T6 chủ yếu trên Anvil; báo cáo độ trễ Sepolia với số mẫu nhỏ hơn và nêu rõ là hạn chế |
| Nhãn ground truth thiếu (207 nhãn của tác giả vs 257 nhãn mức hàm của Li et al.) làm FP bị tính quá tay | Trung bình | Precision thấp giả | Đối chiếu nhãn của Li et al.; xem tay mẫu FP; nêu trong hạn chế |
| Tập Reentrancy nhỏ (31 file, 32 lỗ hổng) nên khoảng tin cậy rộng | Chắc chắn | Khó kết luận về chênh lệch nhỏ | Báo khoảng tin cậy; kết luận thận trọng; không diễn giải khác biệt nhỏ |
| Thiếu người / trễ lịch | Trung bình | Dồn kiểm thử vào cuối | Dự phòng ≥ 20%; ưu tiên T1-01…T1-04, T3, T4 |
