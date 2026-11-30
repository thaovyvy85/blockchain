# Hướng dẫn chạy T1 (3 lượt song song) và xin ETH Sepolia

Cấu hình đã chốt: tag `m2-config-freeze`, hash `0x0a2bad0e2e06636082f0940bc4dc91daa962bdeb648fbafad16cf84d632e4051`.
Hạn: các lượt chạy **cut-off Thứ Ba 01/12 20:00** (báo cáo kết quả Week 5 nộp **Thứ Sáu 04/12 lúc 20:00**, cần thời gian phân tích và viết bài).

| Máy | Lượt | Giá trị `RUNS` |
|---|---|---|
| Nhi (i7-1355U, 16 GB) | 1 | `RUNS=1` |
| Trâm Anh (i7-13700H, 32 GB) | 2 | `RUNS=2` |
| Nguyên (i5-11400H, 16 GB) | 3 | `RUNS=3` |

Mọi máy dùng **cùng** cấu hình: WSL2 10 GB, Mythril P = 2, nhóm công cụ nhanh P = 4, timeout 3.600 s, 4 GB mỗi container. Không đổi giá trị nào.

## A. Chuẩn bị máy (làm một lần, trong WSL Ubuntu, không làm trong PowerShell)

1. **WSL2 10 GB:** tạo hoặc sửa `C:\Users\<tên>\.wslconfig`:
   ```
   [wsl2]
   memory=10GB
   ```
   Chạy `wsl --shutdown` trong PowerShell rồi mở lại Ubuntu. Kiểm: `free -g` hiện khoảng 9–10.
2. **Docker** chạy được trong WSL (Docker Desktop có bật WSL integration), và user có quyền: `docker run hello-world`.
3. **Clone trong thư mục của Linux** (ví dụ `~`), **không** clone vào `/mnt/c/...`, và tắt đổi dấu xuống dòng (dataset phải giữ LF):
   ```bash
   git config --global core.autocrlf false
   cd ~
   git clone https://github.com/thaovyvy85/blockchain
   cd blockchain
   git checkout m2-config-freeze
   python3 pipeline/config_hash.py --check
   ```
   Lệnh cuối phải in `OK 0x0a2bad0e…4051`. Nếu in `MISMATCH`, dừng lại và báo Vy.
4. **Dataset** (repo không có submodule, phải clone riêng và ghim commit):
   ```bash
   git clone https://github.com/smartbugs/smartbugs-curated data/smartbugs-curated
   git -C data/smartbugs-curated checkout 230e649
   ls data/smartbugs-curated/dataset | head
   ```
5. **SmartBugs 2.2.0** đặt cạnh thư mục repo (mặc định `../smartbugs`):
   ```bash
   cd ~
   git clone https://github.com/smartbugs/smartbugs
   git -C smartbugs checkout a2460036
   cd smartbugs && install/setup-venv.sh && cd ~/blockchain
   ```
6. **Image Docker, đúng digest** trong `tools/tool_versions.csv`:
   ```bash
   docker pull smartbugs/slither:0.11.6
   docker pull smartbugs/mythril:0.23.15
   docker pull smartbugs/mythril:0.24.8
   docker pull smartbugs/smartcheck
   docker pull smartbugs/aderyn:0.6.8
   for i in slither:0.11.6 mythril:0.23.15 mythril:0.24.8 smartcheck aderyn:0.6.8; do docker image inspect smartbugs/$i --format '{{.RepoTags}} {{.RepoDigests}}'; done
   ```
   So từng digest với cột `digest` trong `tools/tool_versions.csv`. Nếu lệch thì **dừng và báo Vy**, không chạy.
7. **Slither 0.9.3 không có sẵn trên Docker Hub.** Image này do **Vy** build (ID `sha256:1ff89408ff04…` ghi trong `tools/tool_versions.csv`). **Không tự build lại** và không để script tự build: mỗi lần build từ nền `python:3.10-slim` ra một image khác. Cả ba máy (kể cả Nhi, bỏ bản build 16/11 của mình) nạp file Vy gửi:
   ```bash
   docker load -i slither-0.9.3.tar
   ```
   Kiểm bằng **chuỗi layer** (giống nhau trên mọi máy, còn "ID" thì Docker Desktop kiểu mới hiển thị khác):
   ```bash
   docker image inspect smartbugs/slither:0.9.3 --format '{{json .RootFS.Layers}}' | sha256sum
   ```
   Kết quả phải là `496586f068a1f71cbe63f2c07d1947890f4d052f9cdb6560079f1eb4b8a9dfd4`. Nếu khác, **dừng và báo Vy**, đừng chạy `slither-0.9.3`.
   (Trên máy Vy, `docker image inspect smartbugs/slither:0.9.3 --format '{{.Id}}'` ra đúng `sha256:1ff89408ff0415044e894e6850d3ee819f9c84fb10ce743fe66e5565b85c4d7a`.)

## B. Hiệu chỉnh tốc độ (khoảng 2 phút) và chạy chính thức

Hiệu chỉnh để biết máy nhanh hay chậm hơn máy khác bao nhiêu lần (dùng Slither 0.9.3 trên 31 file Reentrancy). Ghi lại thời gian (cột `start`, `end` trong `results/raw/run_log.csv`), rồi xóa thư mục `calib`:
```bash
cd ~/blockchain
TOOLS="slither-0.9.3" RUNS=calib PROCESSES=4 FILES="reentrancy/*.sol" bash pipeline/run_smartbugs.sh
cat results/raw/run_log.csv
rm -r results/raw/slither-0.9.3/calib
```

Chạy chính thức, thay `N` bằng lượt của máy mình (Nhi 1, Trâm Anh 2, Nguyên 3). **Hai lệnh, chạy lần lượt, không chạy chung một lệnh**, vì Mythril phải P = 2 (4 container Mythril × 4 GB sẽ vượt 10 GB và bị Docker kill):
```bash
cd ~/blockchain
TOOLS="mythril-0.23.15 mythril-0.24.8" RUNS=N PROCESSES=2 bash pipeline/run_smartbugs.sh
TOOLS="slither-0.11.6 smartcheck aderyn-0.6.8" RUNS=N PROCESSES=4 bash pipeline/run_smartbugs.sh
TOOLS="slither-0.9.3" RUNS=N PROCESSES=4 bash pipeline/run_smartbugs.sh
```
- Mythril chạy **trước** vì là phần dài nhất (khoảng 38 giờ, trường hợp xấu khoảng 129 giờ) và không phụ thuộc image Slither. Hai lệnh sau mỗi lệnh chỉ khoảng vài phút đến vài chục phút.
- **Lệnh thứ ba (`slither-0.9.3`) chỉ chạy sau khi đã nạp image và chuỗi layer đúng (mục 7).** Nếu thiếu image, `run_smartbugs.sh` sẽ tự build một bản mới, sai.
- Chạy trong `tmux` hoặc `screen` để không mất khi đóng cửa sổ: `tmux new -s t1`.
- Nếu bị ngắt (mất điện, khởi động lại): chạy lại **đúng lệnh cũ**, các task đã xong được bỏ qua.
- Lệnh có in `WARNING: run N has X task logs, expected …` nghĩa là còn thiếu task; chạy lại lệnh đó.
- Cắm điện, bật chế độ hiệu năng cao, tắt ngủ và tắt tự khởi động lại của Windows Update trong suốt thời gian chạy.

## C. Gửi kết quả cho Vy (trước 01/12 20:00)

```bash
cd ~/blockchain
tar czf run-N-<tên>.tar.gz results/raw/*/N results/raw/env.json results/raw/run_log.csv
ls -lh run-N-<tên>.tar.gz
```
Tải lên một thư mục chung (Google Drive) và gửi link, kèm: thời gian hiệu chỉnh Slither (mục B), CPU, RAM, và bất kỳ lỗi nào gặp phải. Mỗi lượt phải có đủ task log: kiểm bằng
`find results/raw -path '*/N/*' -name smartbugs.json | wc -l` (kỳ vọng 6 phiên bản × 143 file = **858** cho mỗi lượt).

## D. Xin ETH Sepolia (việc của Vy)

ETH Sepolia là tiền thử nghiệm, không có giá trị thật. Cần cho: deploy và ghi hash cấu hình, T5-02 (60 giao dịch), T5-05, T6-02, đăng ký kết quả cuối. Ngân sách trong báo cáo: khoảng 10,5 M gas ≈ 0,021–0,21 SepoliaETH; mục tiêu xin **≥ 0,21 SepoliaETH**.

1. Tạo ví thử nghiệm bằng Ape (khoá được mã hoá bằng mật khẩu, không dán khoá riêng vào đâu cả):
   ```bash
   ape accounts generate sepolia-owner
   ape accounts list
   ```
   Chỉ **địa chỉ ví** (công khai) mới cần dán vào faucet. Không bao giờ gửi khoá riêng hay mật khẩu cho ai; không đưa vào repo (`.env` đã nằm trong `.gitignore`).
2. Xin từ nhiều faucet, mỗi faucet thường cho vài phần mười ETH mỗi ngày. Một số faucet thường dùng (tình trạng có thể đổi, kiểm lại trước khi dùng):
   - Google Cloud Web3 Sepolia faucet (đăng nhập tài khoản Google)
   - Alchemy Sepolia faucet (cần tài khoản Alchemy)
   - Infura Sepolia faucet (cần tài khoản Infura)
   - QuickNode Sepolia faucet
   - PoW faucet (đào bằng trình duyệt, không cần tài khoản, mất vài giờ; ví dụ `sepolia-faucet.pk910.de`)
3. Nhờ cả 5 thành viên cùng xin về địa chỉ của chính mình rồi gom về ví chung nếu cần (tiền thử nghiệm). Mỗi faucet có giới hạn theo ngày và theo tài khoản, nên chia đều và bắt đầu sớm.
4. **RPC Sepolia:** tạo khoá miễn phí ở Alchemy hoặc Infura, điền `RPC_URL` trong `.env` (copy từ `.env.example`). Không commit `.env`.
5. Khi có ETH: ghi hash cấu hình (nhãn `IS355-config-m2`) trước 01/12, rồi làm T5-02.

Nếu đến 01/12 vẫn chưa đủ ETH: giảm số giao dịch T5-02 và báo cáo trung vị với số mẫu nhỏ hơn, ghi vào hạn chế (rủi ro R4 trong báo cáo).
