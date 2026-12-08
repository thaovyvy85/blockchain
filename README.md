# How Far Are We Now? Revisiting SAST Tools for Smart Contracts

**IS355 – Blockchain Technology · UIT (VNU-HCM) · Nhóm Jojo Steel Ball Run · Lớp IS355.R11.CTTT.2 · 10/2026 – 12/2026**

Tái lập có chọn lọc nghiên cứu *"Static Application Security Testing (SAST) Tools for Smart Contracts: How Far Are We?"* (Li et al., FSE 2024, [doi:10.1145/3660772](https://doi.org/10.1145/3660772)) trên **SmartBugs-Curated** và lỗ hổng **Reentrancy**, và trả lời câu hỏi: *sau hai năm, các công cụ SAST đã cải thiện đến đâu?*

> **Trạng thái (Week 5, release `v1.0-report`):** pipeline Steps 1–10, ba contract Vyper và các script đo đã chạy xong; 3 lượt T1 (858 task mỗi lượt) trên 3 máy; kết quả cuối ở `results/final/` (11 file, hash đã đăng ký trên Sepolia). Mọi sai khác so với kế hoạch đăng ký ở Week 4 nằm trong [`results/DEVIATIONS.md`](results/DEVIATIONS.md); mỗi bảng/hình của báo cáo có một dòng trong [`results/RESULTS_MANIFEST.csv`](results/RESULTS_MANIFEST.csv). **Chưa làm xong:** T6-01/T6-02 (kiểm đầu–cuối), xem DEVIATIONS dòng 20. Con số đặt cạnh chữ "bài gốc" được trích từ Li et al. (2024), không phải kết quả của nhóm.

### Kết quả chính (run 1 cho RQ2; báo cáo đầy đủ ở `docs/week5/paper/`)

| Nội dung | Kết quả |
|---|---|
| Coverage 2024 → 2026 | Slither không đổi; Mythril +2 loại (mức detector); Aderyn 26 |
| Recall Reentrancy 2026 − 2024 | Slither −0,065 [−0,16; 0,00]; Mythril −0,13 [−0,28; 0,00] |
| Thời gian (run 1–2) | Slither ≈ 3 s < SmartCheck ≈ 7 s < Mythril 453–599 s |
| Độ trễ Sepolia (`register`, n = 30) | trung vị 11,18 s; p95 28,00 s |
| Gas `register` | Anvil 234.320; Sepolia 1.026.901 (gấp 4,4 lần, chưa rõ nguyên nhân) |
| Merkle root của 2.574 log | 464.612 gas trên Sepolia |
| H9 | hash cấu hình (`0x0a2bad0e…4051`) được đăng ký trước mọi hash kết quả |

## 1. Bối cảnh

Hợp đồng thông minh gần như không thể sửa sau khi deploy nên lỗ hổng phải được phát hiện trước. Li et al. đánh giá 8 công cụ SAST trên benchmark 788 file / 10.394 lỗ hổng và thấy các công cụ bỏ sót khoảng 50% lỗ hổng, precision không vượt quá 10%. Bài dùng Slither v0.9.3, Mythril v0.23.15 và SmartCheck v2.0; từ đó các công cụ đã ra phiên bản mới và xuất hiện công cụ mới như Aderyn, nên chưa rõ kết luận cũ còn đúng không.

## 2. Câu hỏi nghiên cứu

| RQ | Nội dung | Bài gốc (RQ tương ứng) |
|---|---|---|
| RQ1 – Coverage | Bản 2026 của Slither, Mythril, SmartCheck (và Aderyn nếu kịp) hỗ trợ bao nhiêu / 45 loại lỗ hổng? Các khoảng trống như Slither thiếu Integer Overflow/Underflow và TOD đã được lấp chưa? | RQ1 |
| RQ2 – Effectiveness | Recall / Precision / F1 mức hàm trên tập Reentrancy (31 file) thay đổi thế nào giữa bản 2024 và 2026? | RQ2 (rút gọn) |
| RQ3 – Efficiency | Thời gian trung bình mỗi contract và tỉ lệ phân tích thành công / timeout / lỗi biên dịch ra sao so với bài gốc? | RQ4 |

Bài gốc báo cáo: coverage Slither 43/45, Mythril 17/45, SmartCheck 14/45; success rate Slither 97,34%, Mythril 74,87%; thời gian Slither 16,6 s, Mythril 579,0 s mỗi contract.

## 3. Bốn cải tiến so với bài gốc

| ID | Cải tiến |
|---|---|
| I1 | Chạy **cặp phiên bản 2024 (như bài gốc) và 2026** của từng công cụ trên cùng dữ liệu, máy, timeout; báo cáo Δ = 2026 − 2024. SmartCheck không có bản mới nên làm đối chứng |
| I2 | (Tuỳ chọn) Thêm **Aderyn**, ánh xạ detector vào taxonomy 45 loại |
| I3 | Pipeline **một lệnh**, hoàn toàn bằng script, chỉ dùng công cụ mã nguồn mở và dữ liệu đã gán nhãn |
| I4 | **Registry on-chain** (Vyper): lưu SHA-256 của từng file kết quả để phát hiện việc sửa đổi về sau |

## 4. Pipeline 10 bước

Bước 1–8 và 10 chạy off-chain (Python/Docker), bước 9 chạy on-chain. Output của bước trước là input của bước sau. Sơ đồ: [docs/figures/workflow.mmd](docs/figures/workflow.mmd).

| Bước | Việc làm | Code | Output |
|---|---|---|---|
| 1 | Chuẩn bị dữ liệu: 143 file, md5, phiên bản solc, nhãn Reentrancy mức hàm | `pipeline/prepare_data.py` | `data/contracts.csv`, `data/ground_truth.csv` |
| 2 | Môi trường công cụ: mỗi phiên bản một thư mục config SmartBugs + Docker image ghim digest | `tools/*/config.yaml` | `tools/tool_versions.csv` |
| 3 | Chạy hàng loạt bằng SmartBugs 2.0 (timeout 1 giờ, 3 lượt r1–r3) | `pipeline/run_smartbugs.sh` | `results/raw/<tool-version>/<run>/<file>/` |
| 4 | Parse và chuẩn hoá báo cáo | `pipeline/parse_results.py` | `findings.csv`, `status.csv` |
| 5 | Ánh xạ detector → taxonomy 45 loại (RQ1) | `pipeline/map_taxonomy.py` | `detector_mapping.csv`, `mapped_findings.csv`, `coverage.csv` |
| 6 | Tính metric: R/P/F1 mức hàm (+ Wilson/bootstrap), success rate, thời gian (RQ2, RQ3) | `pipeline/metrics.py` | `metrics.csv` |
| 7 | So sánh 2026 vs 2024 và với bài gốc, vẽ biểu đồ | `pipeline/compare.py` | `comparison.csv`, `*.png` |
| 8 | Băm SHA-256 các file kết quả cuối | `pipeline/hash_results.py` | `manifest.json` |
| 9 | Ghi hash lên chain (local Anvil, rồi Sepolia), log gas và độ trễ | `contracts/ResultRegistry.vy`, `scripts/deploy.py`, `scripts/register_results.py` | `registry_log.csv` |
| 10 | Xác minh: băm lại file tải về, gọi `verify` / `get_record` | `scripts/verify_result.py` | `verify_test.csv` |

Với bước 3: mỗi lượt có 143 × (số phiên bản công cụ) task, tức 858 task với 6 phiên bản, 1.001 task nếu thêm Aderyn.

## 5. Công cụ và dữ liệu

| Công cụ | Bản 2024 (như bài gốc) | Bản 2026 |
|---|---|---|
| Slither | 0.9.3 | 0.11.6 |
| Mythril | 0.23.15 | 0.24.8 |
| SmartCheck | 2.0 | không đổi (đối chứng) |
| Aderyn (nhóm quyết định giữ, 17/11/2026) | – | 0.6.8 |

Phiên bản "2026" là bản mới nhất mà SmartBugs 2.2.0 đóng gói; cần đối chiếu lại với trang phát hành của từng công cụ ngày chốt cấu hình (M2). Chỉ `tools/slither-0.9.3` nằm trong repo (SmartBugs không có bản này; thư mục gồm Dockerfile). Các bản còn lại dùng thư mục công cụ có sẵn của SmartBugs 2.2.0; image và digest của cả 6 phiên bản ghi trong `tools/tool_versions.csv`, danh sách detector trong `tools/detectors/`.

**Dữ liệu:** [SmartBugs-Curated](https://github.com/smartbugs/smartbugs-curated), ghim commit `230e649` (16/06/2024), Apache-2.0. 143 file Solidity, 207 lỗ hổng được tác giả gán nhãn theo dòng trong 10 hạng mục DASP, gần như toàn bộ dùng solc 0.4.x (142/143 file). RQ2 chỉ dùng tập Reentrancy: 31 file, 32 lỗ hổng. Nhãn dòng được đổi sang mức hàm ở bước 1 và đối chiếu với nhãn do Li et al. công bố.

**Phạm vi:** không làm CSA (thương mại), Manticore, Securify2, Osiris, Oyente; không chạy benchmark 788 file; không làm RQ3 của bài gốc (consistency / kết hợp công cụ).

## 6. Registry on-chain (`contracts/ResultRegistry.vy`)

Mỗi file kết quả cuối được đăng ký bằng hash, không lưu file lên chain. Hàm chính: `register(hash, label, uri)` (chỉ owner, hash chưa tồn tại), `verify(hash) → bool`, `get_record(hash)`. Mỗi bản ghi lưu submitter, `block.timestamp`, label, URI; event `ResultRegistered` được phát khi đăng ký. Có thêm `ResultRegistryLite` (label/URI chỉ nằm trong event) và `MerkleRegistry` (một root cho toàn bộ log của một lượt chạy). Registry dùng trên Sepolia: `ResultRegistry` tại `0xbf79Fba7fF16159246cD0E541CC5fF0AC1e9ADDD`; Merkle root tại `0x5093FFBe501F0dC52ea115c79B2a98eb10794025`. Thiết kế, gas và mô hình tin cậy: báo cáo Week 5 (`docs/week5/paper/section_contract_design.tex`).

## 7. Cách chạy

Yêu cầu: Docker, Python 3.10+, Git; WSL2/Ubuntu 22.04 được khuyến nghị cho SmartBugs 2.2.0 (đặt cạnh repo, commit `a2460036`). Trên chain: Anvil (local) và một RPC Sepolia. **Không để khoá riêng trong `.env` hay trong repo**: các script Week 5 đọc keystore Ape `~/.ape/accounts/sepolia-owner.json`, hỏi mật khẩu trên terminal, và đọc `RPC_URL` từ biến môi trường (không in, không lưu).

```bash
git clone <repo-url> && cd blockchain
git checkout v1.0-report
make setup                           # venv + requirements
make run                             # Steps 1-5, rất lâu (xem docs/week5/run-t1-guide.md)
make metrics                         # Steps 6-8 -> results/final/
make results                         # bảng/hình của báo cáo (requirements-results.txt)
```

Chạy lại riêng từng phần, không cần cả pipeline:

```bash
python pipeline/config_hash.py --check          # in OK nếu cấu hình khớp hash đã đóng băng ở M2
pytest tests/test_pipeline_unit.py tests/test_parse_results.py tests/test_compare.py tests/test_hash_results.py
pytest tests/test_register_manifest.py tests/test_register_config_hash.py tests/test_measure_latency.py   # chain thử trong bộ nhớ, không dùng Sepolia
ape test tests/test_registry_functional.py tests/test_registry_security.py                                # cần Ape + Anvil
```

Các bước ghi lên Sepolia (đo độ trễ, đăng ký hash cấu hình và hash kết quả) dùng ví của owner nên chỉ chạy lại được với khoá của họ; người khác có thể kiểm tra mà không cần khoá bằng `verify(hash)` trên contract hoặc bằng `results/final/registry_log.csv` (tx hash từng file). Kiểm tra một file kết quả: `sha256sum results/final/<file>` rồi gọi `verify` với giá trị đó.

Dữ liệu thô của 3 lượt (`results/raw/<tool>/<run>/`) không nằm trong git; lấy từ release `v1.0-report`. Hướng dẫn chạy T1: [`docs/week5/run-t1-guide.md`](docs/week5/run-t1-guide.md).

Dữ liệu SmartBugs-Curated (trước `make run`; thư mục `data/smartbugs-curated/` đã có sẵn file `.gitkeep` nên không dùng `git clone` vào đó):
```bash
cd data/smartbugs-curated
git init && git remote add origin https://github.com/smartbugs/smartbugs-curated
git fetch origin 230e649 && git checkout 230e649
```

### Triển khai contract (Anvil và Sepolia, không cần khoá của nhóm)

Bản chạy thử trên Anvil không cần khoá thật: Ape dùng tài khoản thử `accounts.test_accounts[0]`.

```bash
anvil &                                              # chain cục bộ
ape run deploy --network ethereum:local:foundry      # ResultRegistry; địa chỉ ghi vào results/final/deployment.json
ape run verify_result --network ethereum:local:foundry
```

Để tự triển khai lên Sepolia, tạo keystore của chính bạn (`ape accounts generate <alias>`, nạp ETH thử từ faucet), rồi `export OWNER_ALIAS=<alias>` và `export RPC_URL=<URL Sepolia của bạn>`; mật khẩu keystore được hỏi trên terminal. Không đưa khoá riêng, mật khẩu hay URL có API key vào repo. Muốn **chỉ kiểm tra** kết quả của nhóm thì không cần khoá: gọi `verify(hash)` trên `ResultRegistry` tại `0xbf79Fba7fF16159246cD0E541CC5fF0AC1e9ADDD` (Sepolia) bằng bất kỳ RPC công khai nào hoặc Etherscan (tab Read Contract).

### Nguồn dữ liệu và mã băm

- Dữ liệu nguồn: SmartBugs-Curated, commit `230e649` (xem mục 5). Mã định danh commit của git đã khoá nội dung; MD5 từng file nằm trong `data/contracts.csv`.
- Ba file dẫn xuất được sinh bởi `pipeline/prepare_data.py` (lần đầu commit 15/11/2026) và có SHA-256 như sau (kiểm bằng `sha256sum data/*.csv`):

| File | SHA-256 |
|---|---|
| `data/contracts.csv` | `2a7092cd983beb730b93b32a13a30428e3c490447faf39ebf0c756b47f575a6f` |
| `data/functions.csv` | `18330c5784d8603858ed30ba91d6bf5e90987574a3eaa9cf938103274468a748` |
| `data/ground_truth.csv` | `7a989c128566e2c70004fe8cf868e7dc28c25942a66354e6d929e63fd1e88f78` |

- Hash của 11 file kết quả cuối: `results/final/manifest.json` (kiểm bằng `sha256sum results/final/*` và so với `manifest.json`), đã đăng ký trên Sepolia (`results/final/registry_log.csv`).
- Ngày tải SmartBugs-Curated không được ghi lại riêng; mốc sớm nhất có bằng chứng là lần commit đầu của các file dẫn xuất (15/11/2026).

### Bài gốc và giấy phép

Bài được tái hiện: K. Li et al., *Static Application Security Testing (SAST) Tools for Smart Contracts: How Far Are We?*, Proc. ACM Softw. Eng. 1 (FSE), 2024, [doi:10.1145/3660772](https://doi.org/10.1145/3660772). Mã nguồn của nhóm theo giấy phép MIT ([LICENSE](LICENSE)); cách trích dẫn: [CITATION.cff](CITATION.cff). SmartBugs-Curated giữ giấy phép Apache-2.0 của nó.

## 8. Cấu trúc repo

```
README.md  LICENSE  CITATION.cff  Makefile  requirements.txt  ape-config.yaml  .env.example  .gitignore
data/        smartbugs-curated/ (submodule), contracts.csv, ground_truth.csv, reference_li2024/
tools/       slither-0.9.3 (Dockerfile + config), tool_versions.csv, detectors/, detector_map.csv
pipeline/    prepare_data, run_smartbugs, parse_results, map_taxonomy, metrics, compare, hash_results
contracts/   ResultRegistry.vy
scripts/     deploy, register_results, verify_result (Ape); measure_latency, register_config_hash, register_manifest, register_merkle (web3, Sepolia); rq2_analysis, to_results_kit, aggregate (Week 5)
tests/       test_registry_functional (T3), test_registry_security (T4), test_pipeline_unit
results/     raw/ (gitignore, đưa lên GitHub release), final/ (11 file + manifest.json + registry_log.csv), tables/, logs/, DEVIATIONS.md, RESULTS_MANIFEST.csv
app/         dashboard (tuỳ chọn)
docs/        week3/, week4/, figures/, test-plan.md
```

## 9. Kiểm thử

Kế hoạch kiểm thử đăng ký trước (T1–T7, số lượt chạy, giả thuyết, điều kiện bác bỏ) nằm ở [docs/test-plan.md](docs/test-plan.md). Sau mốc M2 (chốt cấu hình), chỉ chạy đúng các kịch bản và số lượt đã ghi ở đó; mọi thay đổi phải được ghi lại trong báo cáo cuối kỳ.

## 10. Thành viên

| Họ tên | MSSV |
|---|---|
| Trần Ngọc Thảo Vy (Leader) | 23521836 |
| Phạm Khôi Nguyên | 23521055 |
| Nguyễn Trương Yến Nhi | 23521114 |
| Đỗ Thị Như Ý | 23521842 |
| Đặng Thị Trâm Anh | 23520038 |

Phân công chi tiết: xem `docs/week4/`.

## 11. Tài liệu tham khảo chính

1. K. Li et al., "Static application security testing (SAST) tools for smart contracts: How far are we?", *Proc. ACM Softw. Eng.* 1(FSE), Art. 65, 2024. doi:10.1145/3660772. Website nghiên cứu: https://sites.google.com/view/sc-sast-study-fse2024/home
2. T. Durieux et al., "Empirical review of automated analysis tools on 47,587 Ethereum smart contracts", ICSE 2020. doi:10.1145/3377811.3380364
3. A. Ghaleb, K. Pattabiraman, "How effective are smart contract analysis tools? Evaluating smart contract static analysis tools using bug injection", ISSTA 2020. doi:10.1145/3395363.3397385
4. M. di Angelo et al., "SmartBugs 2.0: An execution framework for weakness detection in Ethereum smart contracts", ASE 2023. doi:10.1109/ASE56229.2023.00060
5. Slither, Mythril, SmartCheck, Aderyn, SmartBugs-Curated, Vyper: xem mục References của báo cáo Week 3.
