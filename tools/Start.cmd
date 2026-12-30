@echo off
setlocal
chcp 65001 >nul
set "APP=%~dp0VietHoa-Native-0.0.1.exe"
echo VietHoa Native 0.0.1
echo Kiểm tra Python 3.10+ x64 và Tcl/Tk. Không tự tải hoặc cài phần mềm.
if not exist "%APP%" (
 echo Thiếu EXE. Hãy giải nén toàn bộ gói Windows trước.
 pause
 exit /b 1
)
set "CHECK=import sys,tkinter as t,zipfile,zlib,ctypes;assert sys.version_info[:2] >= (3,10) and sys.maxsize > 2**32;r=t.Tk();r.withdraw();print('Python',sys.version.split()[0],'x64 / Tk',t.TkVersion);r.destroy()"
py.exe -3 -I -c "%CHECK%" 2>nul
if not errorlevel 1 (
 py.exe -3 -I "%APP%"
 goto finish
)
python.exe -I -c "%CHECK%" 2>nul
if not errorlevel 1 (
 python.exe -I "%APP%"
 goto finish
)
echo Chưa tìm thấy Python 3.10+ x64 có Tcl/Tk hoạt động.
echo Cài hoặc sửa Python tại https://www.python.org/downloads/windows/
echo Chọn Tcl/Tk và Python Launcher hoặc thêm Python vào PATH.
echo Chưa thay đổi game hoặc thư mục mods.
pause
exit /b 1
:finish
if errorlevel 1 pause
