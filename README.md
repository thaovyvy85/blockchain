# How Far Are We Now? Revisiting SAST Tools for Smart Contracts

**IS355 – Blockchain Technology · UIT (VNU-HCM) · Nhóm Jojo Steel Ball Run · Lớp IS355.R11.CTTT.2 · 10/2026 – 12/2026**

Tái lập có chọn lọc nghiên cứu *"Static Application Security Testing (SAST) Tools for Smart Contracts: How Far Are We?"* (Li et al., FSE 2024, [doi:10.1145/3660772](https://doi.org/10.1145/3660772)) trên **SmartBugs-Curated** và lỗ hổng **Reentrancy**, và trả lời câu hỏi: *sau hai năm, các công cụ SAST đã cải thiện đến đâu?*

> **Trạng thái:** mới ở giai đoạn dựng khung repo (sau báo cáo Week 3, đang chuẩn bị Week 4). Các file trong `pipeline/`, `scripts/`, `contracts/`, `tests/` và các target trong `Makefile` còn là stub. **Chưa có số liệu thực nghiệm nào**; mọi con số đặt cạnh chữ "bài gốc" bên dưới được trích từ Li et al. (2024), không phải kết quả của nhóm.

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

Mỗi file kết quả cuối được đăng ký bằng hash, không lưu file lên chain. Hàm chính: `register(hash, label, uri)` (chỉ owner, hash chưa tồn tại), `verify(hash) → bool`, `get_record(hash)`. Mỗi bản ghi lưu submitter, `block.timestamp`, label, URI; event `ResultRegistered` được phát khi đăng ký. Đặc tả chi tiết (trạng thái, hàm, revert message, gas ước tính) sẽ viết ở báo cáo Week 4 và bổ sung vào `docs/week4/`.

## 7. Cách chạy

Yêu cầu: Docker, Python 3.10+, Git; WSL2/Ubuntu 22.04 được khuyến nghị cho SmartBugs. Trên chain: Anvil (local) và một RPC Sepolia, khoá riêng của ví test để trong `.env` (xem `.env.example`, không commit).

```bash
git clone --recurse-submodules <repo-url> && cd blockchain
cp .env.example .env     # điền RPC_URL, khoá ví test
make all                 # = setup run metrics register verify
```

Hoặc từng bước: `make setup | run | metrics | register | verify`. **Các target hiện in `TODO`**; sẽ nối với các script ở mục 4 khi cài đặt xong.

Nếu chưa có submodule dữ liệu:
```bash
git submodule add https://github.com/smartbugs/smartbugs-curated data/smartbugs-curated
git -C data/smartbugs-curated checkout 230e649
```

## 8. Cấu trúc repo

```
README.md  Makefile  requirements.txt  ape-config.yaml  .env.example  .gitignore
data/        smartbugs-curated/ (submodule), contracts.csv, ground_truth.csv, reference_li2024/
tools/       slither-0.9.3 (Dockerfile + config), tool_versions.csv, detectors/, detector_map.csv
pipeline/    prepare_data, run_smartbugs, parse_results, map_taxonomy, metrics, compare, hash_results
contracts/   ResultRegistry.vy
scripts/     deploy, register_results, verify_result  (Ape)
tests/       test_registry_functional (T3), test_registry_security (T4), test_pipeline_unit
results/     raw/ (gitignore, đưa lên GitHub release), final/ (csv, png, manifest.json)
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
