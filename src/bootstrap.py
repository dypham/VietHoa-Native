"""Startup diagnostics for the lightweight Windows launcher."""
import sys

def launch():
    try:
        if sys.version_info<(3,10) or sys.maxsize<=2**32:
            raise RuntimeError('Cần Python 3.10 trở lên, bản 64-bit.')
        import tkinter as tk
        from app import main
        main()
    except Exception as error:
        if sys.platform!='win32':
            raise
        import ctypes
        text=(str(error)+'\n\nHãy chạy Start.cmd để kiểm tra Python 3.10+ x64 và Tcl/Tk. '
              'Công cụ không tự cài thêm phần mềm.')
        ctypes.windll.user32.MessageBoxW(None,text,'Việt hóa Native 0.0.1',16)
        raise SystemExit(1)
