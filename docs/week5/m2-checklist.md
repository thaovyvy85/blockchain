# M2: chốt cấu hình (checklist, 27–28/11/2026)

Sau M2 không chỉnh theo kết quả. Mọi thay đổi sau đó phải ghi vào báo cáo cuối kỳ. Hạn nộp báo cáo cuối kỳ: 11/12/2026.

## 1. Quyết định còn bỏ ngỏ (nhóm chốt, ghi vào `docs/test-plan.md`)

- [x] **Aderyn:** giữ ở mức tuỳ chọn (27/11). Căn cứ: pilot 18/11 chạy được 125/143 file (87,4%), trên ngưỡng dừng 50% của H4.
- [x] **Tập T7-02** (hợp đồng pragma ≥ 0.8): tuỳ chọn, làm sau M3 nếu còn thời gian; nguồn, licence, commit và danh sách file (10–15 file) được ghim và băm riêng trước lượt chạy T7-02, chậm nhất 04/12. Chưa ghim thì bỏ.
- [x] **Cỡ mẫu xem tay FP/FN** (T1-03): chỉ Slither 0.9.3 và 0.11.6; xem hết FN; FP xem hết nếu ≤ 20, ngược lại 20 FP ngẫu nhiên (seed 355); người thứ hai xem độc lập 10 mục.
- [x] **Phiên bản "2026":** đã kiểm PyPI 27/11: Slither 0.11.6 và Mythril 0.24.8 vẫn là bản mới nhất (Mythril không có bản mới từ 03/2024). Không đổi.
- [ ] Máy chạy: Nhi lượt 1, Trâm Anh lượt 2, Nguyên lượt 3, WSL2 10 GB, Mythril P = 2 (đã có trong `PARAMETERS["run_split"]`).

## 2. Chốt và ghi hash (theo thứ tự)

1. Commit và push mọi thay đổi (có cả `docs/test-plan.md`, vì hash băm file này). Làm trước rồi mới tạo hash.
2. Trong repo: `make config-hash` → ghi `results/final/config_m2.json` và in hash; commit file này.
3. Gắn tag: `git tag m2-config-freeze` rồi push tag.
4. Ghi hash lên Sepolia với nhãn `IS355-config-m2` (cần ETH Sepolia). Nếu chưa có ETH, vẫn bắt đầu chạy sau bước 3 và ghi hash lên chuỗi trước ngày 04/12 (trước mọi hash kết quả). Timestamp trên chuỗi chỉ chứng minh cấu hình có trước kết quả, còn tag git ghi lại ngày chốt.
5. Trước mỗi lượt chạy, mỗi máy: `git checkout m2-config-freeze` và `python pipeline/config_hash.py --check` (phải in `OK`).

## 3. Chuẩn bị 3 máy chạy T1 (Nhi, Trâm Anh, Nguyên)

- [ ] WSL2 `.wslconfig` 10 GB; Docker chạy được; cắm điện, chế độ hiệu năng cao, tắt ngủ và tự khởi động lại.
- [ ] Kéo image đúng digest trong `tools/tool_versions.csv`; kiểm tra phiên bản in ra.
- [ ] Chạy Slither 0.9.3 trên 31 file Reentrancy (hiệu chỉnh tốc độ), ghi `env.json`.
- [ ] Máy Ý (Apple M4, ARM): thử chạy 1 task Slither và 1 task Mythril qua Docker; chỉ để biết có dùng làm máy dự phòng được không.

## 4. Giá trị hiện đang nằm trong hash

Xem `PARAMETERS` trong `pipeline/config_hash.py` (dataset 230e649, SmartBugs 2.2.0, timeout 3.600 s, 3 lượt, 4 GB mỗi container, WSL2 10 GB, P mặc định 4 và Mythril 2, B = 10.000, seed 355, biên H1b 0,15, H2b/H2c mô tả, chia lượt theo máy).
Nếu đổi giá trị nào ở mục 1 thì sửa tại đó rồi chạy lại `make config-hash`.
