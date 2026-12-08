# Kiểm tra tài liệu tham khảo và trích dẫn (bản PDF Week 5)

Phạm vi: 11 mục trong References và mọi chỗ trích dẫn [1]–[11] trong thân bài. Mỗi mục được đối chiếu với nguồn gốc (PDF, DOI, dblp, GitHub) và với các số đã kiểm trong `IS355_project_handoff.md`.

Kết luận chung: cả 11 tài liệu đều có thật, tác giả, nơi đăng, năm, trang và DOI đều đúng. Cần sửa 4 chỗ bắt buộc và 4 chỗ nên sửa.

## A. Cần sửa (bắt buộc)

| # | Vị trí trong bài | Hiện tại | Sửa thành | Lý do |
|---|---|---|---|---|
| A1 | Mục 4.6 và reference [11] | `release v1.0-report (commit be37e20)` | `release v1.0-report (commit 669d426)`, hoặc gắn lại tag vào be37e20 (lệnh bên dưới) | Tag `v1.0-report` trên GitHub trỏ tới commit `669d426`; `be37e20` là commit sinh sau tag, nên commit ghi trong bài không phải commit của release |
| A2 | Bảng 3, trang 8, tiêu đề cột | `Tool [1] ours [1] ours [95% CI] [1] ours (n)` | thay ba chữ `[1]` bằng `[7]` | Các số 43/17/14, 97.34%, 74.87%, 100%, 16.6 s, 112.7 s, 579.0 s là của Li et al. [7]; [1] là bài SmartBugs 2.0. Caption của bảng đã ghi đúng [7] |
| A3 | Mục 4.3 | `three runs, as in [7], give 2,574` | `three runs (as [7] did for its timing measurements) give 2,574` | [7] chỉ lặp phép đo thời gian ba lần và lấy trung bình; các chỉ số phát hiện lỗi của [7] không lấy từ ba lượt |
| A4 | Mục 3.3, "Task status" | `... so its labelled units become false negatives, as in [7].` | bỏ `, as in [7]` | [7] không nói task lỗi hoặc timeout được tính là false negative |

Nếu chọn cách gắn lại tag cho A1 (chỉ Vy làm, vì đổi release):

```
git tag -f v1.0-report be37e20
git push -f origin v1.0-report
```

rồi tạo lại GitHub release `v1.0-report` từ tag mới.

## B. Nên sửa

| # | Vị trí | Vấn đề | Đề xuất |
|---|---|---|---|
| B1 | Reference [8] | `v2.2.0, commit a2460036`: commit a2460036 nằm ngay sau tag v2.2.0 (code vẫn ghi phiên bản 2.2.0), không phải chính tag | `v2.2.0 (commit a2460036, one commit after the tag)` |
| B2 | Reference [11] | Tên tác giả viết đầy đủ (`Tran, Ngoc Thao Vy, ...`), khác kiểu viết tắt của các mục còn lại | `Tran, N.T.V., Pham, K.N., Nguyen, T.Y.N., Do, T.N.Y., Dang, T.T.A.` |
| B3 | Footnote trang 1, mục 4.6, Code and Data Availability, [11] | Repo `thaovyvy85/blockchain` đang private, người ngoài nhóm mở link không được | Mở public hoặc thêm giảng viên vào repo trước khi nộp |
| B4 | Bảng 4, mục 5.2, mục 8 | Aderyn ghi 26 loại; `tools/type_support.csv` sau khi đối chiếu hai người ánh xạ cho 27 loại | Thống nhất một con số (người viết RQ1 kiểm lại) |

## C. Đã kiểm, không cần sửa

| Ref | Tài liệu | Đã đối chiếu |
|---|---|---|
| [1] | di Angelo et al., SmartBugs 2.0, ASE 2023 | trang 2102–2105, DOI 10.1109/ASE56229.2023.00060 |
| [2] | Mythril, GitHub | repo có thật, có tag v0.24.8 |
| [3] | Aderyn, GitHub | repo có thật, có tag aderyn-v0.6.8 |
| [4] | Durieux et al., ICSE 2020 | trang 530–541, DOI 10.1145/3377811.3380364; 9 tool |
| [5] | Feist et al., Slither, WETSEB 2019 | trang 8–15, DOI 10.1109/WETSEB.2019.00008 |
| [6] | Ghaleb và Pattabiraman, ISSTA 2020 | trang 415–427, DOI 10.1145/3395363.3397385 |
| [7] | Li et al., Proc. ACM Softw. Eng. 1(FSE) | 9 tác giả đúng thứ tự, trang 1447–1470 (Article 65, 24 trang), DOI 10.1145/3660772 |
| [9] | SmartBugs-Curated | commit 230e649 có thật, ngày 16/06/2024 |
| [10] | Tikhomirov et al., SmartCheck, WETSEB 2018 | trang 9–16, DOI 10.1145/3194113.3194115 |

Các câu trích dẫn trong thân bài đã khớp nguồn:

- Mục 2: Durieux et al. [4] chạy 9 tool trên 47,587 hợp đồng; Ghaleb [6] dùng lỗi tiêm vào; cả hai báo nhiều lỗi bỏ sót và báo nhầm; Li et al. [7] đánh giá 8 tool, 788 file, 45 loại.
- Mục 4.2: coverage 43/17/14 và success rate 97.34%, 74.87%, 100% của [7].
- Bảng 3: thời gian 16.6 s, 112.7 s, 579.0 s của [7].
- Mục 5.4: Slither phát hiện 85.63% lỗi Reentrancy trong [7]; precision của [7] dưới 10%; Mythril 98/1,434 (6.8%) và SmartCheck 201/1,434 (14%) trong [7].
- Mục 5.4: "line-level matching [4]" đúng, Durieux tính một lỗi là phát hiện khi tool báo đúng loại tại đúng dòng.

## D. Bổ sung khi kiểm lại (Ý, 08/12)

Đã kiểm lại độc lập: 6 DOI trên Crossref (tiêu đề, tác giả, trang khớp), tag và commit trên GitHub. Kết luận A1–A4 và B1–B3 của Nhi đúng. Thêm các điểm sau.

### D1. Trích dẫn và tài liệu tham khảo

| # | Vị trí | Hiện tại | Sửa thành | Lý do |
|---|---|---|---|---|
| D1.1 | Mục 4.6, [11], Code and Data Availability (bổ sung A1) | `release v1.0-report` | tạo GitHub Release từ tag, hoặc ghi `tag v1.0-report` | `gh release view v1.0-report` báo "release not found": repo chỉ có tag, chưa có Release. Tag `669d426` cũ hơn các commit 07/12 (`c0130bb`, `64617e1`), nên `results/logs/T3_T4_tests.xml` không có trong bản đó; nên gắn tag vào commit cuối (Vy) |
| D1.2 | Mục 4.3 | `SmartBugs 2.2.0 [1] (commit a2460036)` | `SmartBugs 2.2.0 [8] (commit a2460036)` hoặc `[1,8]` | [1] là bài SmartBugs 2.0; phiên bản 2.2.0 và commit nằm ở [8] |
| D1.3 | Mục 2 | `SmartBugs [8,1]` | `SmartBugs [1,8]` | thứ tự số tăng dần như các chỗ khác |
| D1.4 | Reference [6] | `...analysis tools? evaluating smart contract...` | `...analysis tools? Evaluating smart contract...` | splncs04 viết thường tiêu đề; trong bib phải bọc `{E}valuating` |
| D1.5 | Reference [11] (bổ sung B2) | `Dang, Thi Tram Anh` | thống nhất với trang đầu (`Tram Anh Dang`) hoặc sửa trang đầu thành `Thi Tram Anh Dang` | tên tác giả ở trang đầu và ở [11] khác nhau |
| D1.6 | Mục 5.4, "Mythril detector scope" | `Following [7], both Mythril SWC-107 findings count as Reentrancy` | Nhi đối chiếu lại với bảng ánh xạ của [7] (study website) | chi tiết này không có trong `IS355_project_handoff.md`, chưa kiểm được nguồn |
| D1.7 | `docs/week5/paper/references.bib`, `main.tex` trong repo | bib ghi `ConsenSys Diligence`, không có mục [11]; `main.tex` còn placeholder ở Author Contributions | push bản `main.tex` và `.bib` cuối từ Overleaf vào repo | PDF được build từ Overleaf, bản trong repo lệch; zip nộp cần mã LaTeX đúng |
| D1.8 | Mục 3.4, 4.4 (nên có) | `Vyper 0.4.3`, Anvil, Ape không có trích dẫn | trích `@misc{vyper}` (đã có trong bib) | công cụ chính của phần on-chain chưa có nguồn |

### D2. Phần on-chain (mục 3.4, 5.5–5.6, Bảng 1, 8, 9)

Các số đã đối chiếu với file gốc và đều khớp: `results/pilot/gas_register*.csv` (167,957 / 234,320 / 257,601; Lite 79,919 / 80,591 / 81,716; lần đầu 183,351, lần hai 166,251), `results/pilot/merkle_gas.json` (117,847; 597,861,950; 209,019,353; 10/10 proof, log sửa bị từ chối), `results/logs/T5-05_merkle_sepolia.json` (464,612, block 12268880, deploy 3,336,886), `results/logs/T5-02_notes.md` (latency, gas Sepolia), `results/logs/T5-06_config_tx.json` và `step9_registration.json` (block 12248648 trước 12270072), `results/logs/T3_T4_tests.xml` (45 test: 42 pass, 3 xfail). Các chỗ cần sửa:

| # | Mức | Vị trí | Hiện tại | Sửa thành | Lý do |
|---|---|---|---|---|---|
| D2.1 | Bắt buộc | Mục 6.2 và Bảng 9 | Bảng 9: H7 `Supported`; mục 6.2: `H7 is Inconclusive until the 4.4× gas gap on Sepolia is explained` | giữ `Supported` ở Bảng 9; mục 6.2: `Conditional for the registry (H7 and H8 hold; the 4.4× Sepolia gas gap is unexplained, DEVIATIONS 16)` | hai chỗ mâu thuẫn. Tiêu chí H7 đã đăng ký (test-plan) chỉ so gas Anvil với ước tính và `verify` miễn phí; số Sepolia báo cáo bên cạnh |
| D2.2 | Bắt buộc | Bảng 9, cột Criterion của H7 | `gas ≤ 2× estimate; Lite ≥ 50%; ≤ 2 blocks` | `Anvil gas ≤ 2× estimate; verify free` | "Lite ≥ 50%" là quy tắc chọn thiết kế (DEVIATIONS 17), "1–2 block" là kỳ vọng latency; cả hai không phải điều kiện bác bỏ H7 trong test-plan |
| D2.3 | Nên sửa | Bảng 1, dòng MerkleRegistry, cột Deployment | `3,336,886 (Sepolia)` trong bảng có caption `Gas on Anvil` | `–` và chú thích dưới bảng: `MerkleRegistry deployment on Sepolia: 3,336,886 gas (not measured on Anvil)` | bảng ghi là gas trên Anvil nhưng ô này là số Sepolia |
| D2.4 | Nên sửa | Mục 3.4, đoạn MerkleRegistry | `about four times the Anvil figure, as for the single-hash designs (T5-02)` | `about four times the Anvil figure, as for ResultRegistry (T5-02)` | chỉ `ResultRegistry` đo trên Sepolia; `ResultRegistryLite` chưa deploy lên Sepolia (DEVIATIONS 17) |
| D2.5 | Nên sửa | Mục 3.4, đoạn Variants | `so the rule was not followed (a deviation)` | `so the rule was not followed (DEVIATIONS 17)` | các chỗ khác đều ghi số dòng DEVIATIONS |
| D2.6 | Nên sửa | Mục 5.5, đoạn MerkleRegistry | không nhắc owner | thêm `on a separate MerkleRegistry (0x5093...0025) with a different owner (DEVIATIONS 19)` | hai registry có owner khác nhau (`0x87B2…` và `0x49F2…`), mục 3.4 lại nói chung "the owner" |
| D2.7 | Nên sửa | Mục 3.4, câu về H8 | chỉ nêu `a log with one flipped bit was rejected` | thêm `; a wrong index and a wrong n are rejected in tests/test_merkle.py` | điều kiện bác bỏ H8 gồm cả "sai chỉ số / sai n được chấp nhận"; on-chain chỉ thử log bị sửa, hai ca kia có trong `test_changed_leaf_wrong_index_wrong_root_and_wrong_size_fail` |
| D2.8 | Nên sửa | Bảng 8 và mục 4.5 (H9) | Bảng 8 không ghi ngày | ghi `09–11h, 30 Nov` và `20–22h, 1 Dec`; thêm câu `the 30 latency hashes are test values, not result hashes` | 15 giao dịch latency ngày 30/11 ghi vào chính contract `0xbf79…ADDD` trước hash cấu hình (01/12). H9 vẫn đúng vì đó không phải hash kết quả, nhưng nên nói rõ |
| D2.9 | Nên sửa | Mục 3.4 (cuối) và 5.6 | `three are expected failures (an empty URI is accepted and get_record ...)` | `three are expected failures (an empty URI is accepted, tested in T3 and T4-03; get_record of an unknown hash does not revert)` | 3 xfail nhưng chỉ nêu 2 lý do. Đoạn test lặp ở 3.4 và 5.6: giữ một chỗ để tiết kiệm trang |
| D2.10 | Nên sửa | Author Contributions | `Ý: contract design, Merkle registry (T5-05).` | `Ý: ResultRegistry and Steps 9–10 scripts, T3/T4 tests, gas measurements (T5-01, T5-04), Merkle root registration (T5-05), contract design and on-chain results text.` | ghi thiếu phần Ý đã làm (git log của `nhuydohihi`) |
| D2.11 | Nên sửa | `results/RESULTS_MANIFEST.csv` | `R-T5-05-1` chỉ trỏ `results/logs/T5-05_merkle_sepolia.json` | thêm `R-T5-05-2` cho `results/pilot/merkle_gas.json` | số Anvil của H8 (117,847 gas, ngoại suy, 10 proof) chưa có R-ID |
