# Week 3 – Tổng quan nghiên cứu liên quan và phương pháp đề xuất

Báo cáo nộp: `IS355_Week3_Project_Report_JojoSteelBallRun.docx` (nằm ngoài repo, trong thư mục `đồ án/Week 3`). Nộp 30/10/2026, mục Exercise 3 trên Moodle. Yêu cầu: `IS355_Week3_Project_Requirements_VIE.docx`.

## Nội dung chính

**Related work (4 nghiên cứu)**

| # | Nghiên cứu | Vai trò trong đồ án |
|---|---|---|
| [1] | Li et al., FSE 2024, [doi:10.1145/3660772](https://doi.org/10.1145/3660772) | Baseline: taxonomy 45 loại, detector mapping, metric, số liệu để so sánh |
| [2] | Durieux et al., ICSE 2020, [doi:10.1145/3377811.3380364](https://doi.org/10.1145/3377811.3380364) | Dataset SmartBugs-Curated, framework SmartBugs gốc |
| [3] | Ghaleb & Pattabiraman, ISSTA 2020, [doi:10.1145/3395363.3397385](https://doi.org/10.1145/3395363.3397385) | SolidiFI; điểm tham chiếu thứ hai cho Reentrancy |
| [4] | di Angelo et al., ASE 2023, [doi:10.1109/ASE56229.2023.00060](https://doi.org/10.1109/ASE56229.2023.00060) | SmartBugs 2.0: engine chạy nhiều phiên bản công cụ |

**Khoảng trống và cải tiến**

| Gap | Cải tiến |
|---|---|
| G1 Các nghiên cứu chỉ là ảnh chụp một phiên bản công cụ | I1: chạy bản 2024 và 2026 cạnh nhau |
| G2 Công cụ mới (Aderyn) chưa được đặt vào taxonomy chung | I2: thêm Aderyn (tuỳ chọn) |
| G3 Tái lập bài gốc tốn kém (11 người-tháng gán nhãn; CSA không tái lập được) | I3: pipeline một lệnh, chỉ công cụ mã nguồn mở |
| G4 Kết quả công bố là file có thể bị sửa mà không để lại dấu vết | I4: lưu SHA-256 kết quả trên chain (Vyper) |

**Phương pháp:** pipeline 10 bước, xem [README](../../README.md#4-pipeline-10-bước) và [workflow.mmd](../figures/workflow.mmd). **Dữ liệu:** SmartBugs-Curated commit `230e649`, 143 file, tập Reentrancy 31 file. **Đánh giá:** thí nghiệm E0–E7, được cụ thể hoá thành T1–T7 trong [test-plan.md](../test-plan.md).

## Việc đã nêu cho tuần 4–5
- Dựng SmartBugs 2.0 và Docker image cho các phiên bản Slither, Mythril, SmartCheck.
- Bước 1 (ground truth Reentrancy mức hàm) và ánh xạ detector (bước 2 và 5).
- Viết và test `ResultRegistry.vy` trên mạng local.

## Câu hỏi còn mở
- Các bản công cụ mới xử lý solc 0.4.x (142/143 file) thế nào; Aderyn có phân tích được code cũ không.

## Lưu ý khi dùng báo cáo
- Bước 10 trong báo cáo đề tên "Hashing" nhưng nội dung là bước **xác minh** (verify); repo gọi là `verify_result.py`.
- Thí nghiệm E4 xuất hiện hai lần liên tiếp trong bảng kế hoạch đánh giá của báo cáo (lặp do sao chép).
- Phần "Table 1" ở mục 1.3 vẫn còn chú thích mẫu `[Short description of the table]`.
