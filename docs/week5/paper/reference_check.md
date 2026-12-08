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
