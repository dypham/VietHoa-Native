# VietHoa Native 0.0.1

[English](README.md) · [Xem trước tab Hệ thống](docs/system.png)

Công cụ cá nhân hỗ trợ cài giao diện, phụ đề và phông tiếng Việt cho chế độ Native của Vodka Continued 1.1.4 trên Windows x64. Công cụ dùng thành phần Hustler A1 trong ZIP **NeverDie 1.4 R9** của bạn. Gói phát hành không chứa game hoặc bản dịch.

![Bản xem trước giao diện cài đặt](docs/install.png)

## Chuẩn bị

- **Gói Windows có Start.cmd** — Giải nén cả thư mục và chạy **Start.cmd** trước. Tệp này kiểm tra Python 3.10 trở lên bản 64-bit và Tcl/Tk. Nếu thiếu, dùng [bộ cài Python cho Windows](https://www.python.org/downloads/windows/) và chọn Tcl/Tk cùng Python Launcher. EXE bản gọn dùng pyw.exe. Start.cmd cũng hỗ trợ python.exe có trong PATH.
- **Bản độc lập từ GitHub Actions** — Đã tích hợp Python và Tk. Mở trực tiếp EXE.
- **Cả hai bản** — Công cụ không tự tải hay cài phần mềm hệ thống. Nếu thiếu VCRUNTIME140.dll, hãy cài hoặc sửa Microsoft Visual C++ Redistributable x64. Nếu thiếu bcryptprimitives.dll, hãy kiểm tra Windows Update. Đóng game và launcher trước khi cài hoặc khôi phục.

## Cài Việt hóa

1. Chạy Native một lần để tạo cache rồi đóng game và launcher.
2. Trong **Cài đặt**, chọn thư mục chứa vodka-continued.exe. Ở mục **File Zip Việt Hóa**, chọn ZIP NeverDie 1.4 R9 gốc, không giải nén.
3. Chỉ cần chọn thư mục Continued và ZIP. Các thành phần Native và thư mục mods được nhận diện tự động. Nếu đã chuyển cache, dùng **Cache Native → Chọn** để chọn thư mục cache, native hoặc thư mục con chứa larp.exe. Thư mục chỉ chứa shader sẽ không đủ. Bấm **Tự dò** để đặt lại. Lựa chọn có hiệu lực đến khi chọn lại thư mục Continued hoặc đóng ứng dụng. Vào **Hệ thống → Kiểm tra lại** để xem thư viện hệ thống, tiến trình đang chạy, tính toàn vẹn của ZIP, quyền ghi, dung lượng và mod trùng. Công cụ tạo rồi xóa tệp tạm để thử quyền ghi. Ổ đĩa cần đủ chỗ cho dữ liệu giải nén cộng 4 MiB.
4. Đọc nội dung miễn trừ và đánh dấu nếu đồng ý. Bấm **Cài Việt hóa**, xem thư mục đích cùng danh sách tệp rồi xác nhận. Ứng dụng kiểm tra lại trước khi ghi.
5. Bật mod trong launcher, chọn Native, để ngôn ngữ English và bật phụ đề. Nếu không thấy tiếng Việt, mở **Tiện ích → Nhật ký Việt hóa**.

## Thay đổi và khôi phục

Công cụ thêm NerverDieTeamViethoa.dll, ba bảng DTX và một phông GFX vào mods. Các tệp Việt hóa cũ nhận diện được sẽ chuyển sang VH-A1-backup-mods bên cạnh mods. Phông game chỉ nằm trong mods. Phông giao diện chỉ được nạp cho tiến trình hiện tại. Công cụ không chỉnh sửa save hoặc EXE game.

**Native và Legacy có thể dùng chung mods.** Khi cần quay lại, đóng game và launcher, chọn thư mục Continued rồi bấm **Khôi phục**. Không cần ZIP hoặc đánh dấu miễn trừ. Bạn có thể cài lại trực tiếp và vẫn giữ bản Legacy gốc nếu bản sao lưu hợp lệ. Nếu tệp đã thay đổi, ứng dụng có thể dừng để tránh ghi đè. Khi cài bị lỗi, công cụ sẽ thử hoàn tác. Nhật ký tại `%LOCALAPPDATA%\VietHoaNative` có thể chứa đường dẫn cá nhân.

## Phát triển và đóng gói

Mở PowerShell tại thư mục dự án với Python 3.10+ x64 có Tk.

```powershell
$env:PYTHONPATH = "src"
py -3 src/app.py
py -3 -m unittest discover -s tests -v
py -3 tests/roundtrip.py "D:\NeverDie.zip"
```

Lệnh cuối cần ZIP gốc để tạo bảng tiếng Anh mô phỏng từ DTX. Bài kiểm thử cửa sổ chỉ chạy trên Windows. Ảnh trong docs được dựng từ bố cục của ứng dụng.

Để tạo EXE độc lập, chạy workflow **Windows** trên GitHub Actions hoặc làm theo [hướng dẫn build](README.md#build). Để tạo bản gọn với pip 26.3, chạy `py -3 tools/build.py` rồi phát hành EXE kèm tools/Start.cmd.

## Phạm vi

Đây là công cụ độc lập hỗ trợ Native. Kiểm tra đạt không đảm bảo tương thích trên mọi máy. Hãy giữ bản sao lưu và cân nhắc rủi ro trước khi sử dụng.

[Montserrat](assets/fonts/OFL.txt) được cung cấp theo SIL OFL 1.1. Giấy phép distlib nằm trong EXE bản gọn. Không đưa tệp game hoặc bộ dịch của bên thứ ba lên kho mã nguồn.
