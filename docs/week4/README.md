# Week 4 – Chi tiết phương pháp và kế hoạch kiểm thử

Thay cho Lab 4. Nộp ở mục Exercise 4 trên Moodle; hạn nộp ghi trong yêu cầu là `[dd/mm/2026]`, **chưa điền**, cần hỏi lại. Tài liệu nguồn (ngoài repo, trong `đồ án/Week 4`): `IS355_Week4_Project_Requirements_VIE.docx` và mẫu `IS355_Week4_Project_Report_Template.docx`. Báo cáo viết bằng **tiếng Anh**, khoảng 12–18 trang A4 (không tính bìa, tài liệu tham khảo, phụ lục), file `GroupNo_GroupName_IS355_Week4_Project.docx` hoặc `.pdf`.

> Kế hoạch nộp tuần này là **kế hoạch đăng ký trước**: từ tuần 5 chạy đúng kịch bản và số lượt đã nộp; thay đổi phải được ghi lại trong báo cáo cuối kỳ.

## Báo cáo cần có và vị trí trong repo

| Phần yêu cầu | Nội dung | Trạng thái | Nơi có sẵn tài liệu |
|---|---|---|---|
| 1 Cập nhật sau tuần 3 | Bảng phản hồi nhận xét của giảng viên; ghi thay đổi so với tuần 3 | Chưa làm: cần nhận xét của giảng viên | – |
| 2-1a Sơ đồ quy trình | Cập nhật sơ đồ tuần 3, số bước trùng 1b | Nháp nguồn | [figures/workflow.mmd](../figures/workflow.mmd); bản nộp vẽ bằng draw.io |
| 2-1b Đặc tả 10 bước | Mỗi bước: mục đích, input (schema, ví dụ), xử lý (mã giả 5–15 dòng), tham số, thư viện + phiên bản, output, nơi chạy, kiểm tra đúng, lỗi, thời gian | Chưa làm (Week 3 chỉ ở mức "làm gì") | [README mục 4](../../README.md#4-pipeline-10-bước) là khung |
| 2-1c Đặc tả smart contract | Biến trạng thái, bảng hàm (+ gas ước tính), event, tương tác Ape ↔ on-chain | Chưa làm | [test-plan T3/T4](../test-plan.md) có bảng hàm đề xuất |
| 2-1d Mô hình/thuật toán off-chain | Đề tài không dùng AI/ML nên áp dụng cách thay thế dành cho Track B (cần xác nhận với giảng viên): mô tả quy tắc khớp finding, công thức R/P/F1, bộ sinh dữ liệu kiểm thử | Chưa làm | test-plan T1-03, T2-01 |
| 2-1e Môi trường và tái lập | Phần cứng, OS, phiên bản Python/Vyper/Ape/SmartBugs, mạng (Anvil, Sepolia, nhà cung cấp RPC), seed, link repo, lệnh chạy | Chưa làm: cần ghi cấu hình thật của máy | README mục 7 |
| 2-2 Giả thuyết và kịch bản | H0–H7, T1–T7 với thẻ kịch bản đầy đủ | **Nháp** | [test-plan.md](../test-plan.md) |
| 3 Số lượt và lập luận | Đơn vị lặp, số lượt, công thức khoảng tin cậy | **Nháp** | test-plan mục 4 |
| 4 Kết quả dự kiến | Số hoặc khoảng, căn cứ, điều kiện bác bỏ. Gas phải ước tính từ bảng phí EVM trước khi đo | Một phần (chưa có ước tính gas cụ thể) | test-plan mục 1 |
| 5 Lịch, mốc, rủi ro | Bảng tuần 5 → báo cáo cuối kỳ; M1–M4; ≥ 3 rủi ro | **Nháp**, thiếu người phụ trách và ngày | test-plan mục 6, 7 |

Khuyến khích nộp kèm kết quả chạy thử (pilot) thật, ví dụ đo gas 1–2 hàm trên Anvil hoặc tái hiện Slither 0.9.3 trên vài file. Kết quả chạy thử chỉ được đưa vào nếu đã thực sự chạy, kèm ngày và cấu hình; báo cáo kết quả không có thật bị coi là gian lận.

## Việc cần làm trước khi nộp
1. Hỏi hạn nộp và lấy nhận xét của giảng viên cho báo cáo tuần 3 (và các điểm [Cao] trong nhận xét đề cương).
2. Chốt phân công thành viên và ngày/người phụ trách trong lịch (test-plan mục 6).
3. Viết `ResultRegistry.vy` bản đầu, tính gas bằng bảng phí EVM, đo thử trên Anvil để có pilot.
4. Chạy thử 1 lượt Slither 0.9.3 để biết thời gian thật trên máy nhóm, thay cho số ước tính từ bài gốc.
5. Đóng khung các mục **[CHỐT]** trong test-plan.
6. Vẽ lại sơ đồ bằng draw.io, đúng số bước.

## Thang điểm (10 điểm)
| Tiêu chí | Điểm |
|---|---|
| Cập nhật sau tuần 3 | 0,5 |
| Đặc tả từng bước | 2,0 |
| Smart contract và môi trường | 1,0 |
| Kịch bản kiểm thử (đủ T1–T6, có ca bị từ chối, bảo mật đủ khó) | 2,0 |
| Số lượt test và lập luận (có ngân sách Sepolia) | 1,5 |
| Kết quả dự kiến và lập luận (có điều kiện bác bỏ) | 1,5 |
| Kế hoạch và thời gian (đủ 4 mốc, dự phòng, rủi ro) | 1,0 |
| Trình bày và tài liệu tham khảo | 0,5 |

Lỗi hay gặp cần tránh: bước chỉ có tên mà không có tham số/ví dụ; chỉ có ca thành công; kết quả mong đợi không kiểm tra được; đo độ trễ trên Anvil rồi coi là độ trễ chuỗi thật; chọn ngưỡng trên tập test; kế hoạch dồn vào tuần cuối.
