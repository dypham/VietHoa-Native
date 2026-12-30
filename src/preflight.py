"""Checks before changing localization files. No downloads or system installs."""
from pathlib import Path
import csv
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from discovery import check, LABELS
from viet import CHECK, dest, plan, sha, require

VERSION = '0.0.1'
PROCESSES = {'vodka.exe','vodka-launcher.exe','vodka-continued.exe',
             'vodka-continued-launcher.exe','vodka-native.exe','larp.exe','hustler.exe'}

def running():
    if os.name != 'nt':
        return []
    tasklist = Path(os.environ['SystemRoot'])/'System32/tasklist.exe'
    result = subprocess.run([str(tasklist),'/FO','CSV','/NH'], capture_output=True,
                            timeout=12, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    rows = csv.reader(result.stdout.decode('mbcs',errors='replace').splitlines())
    return sorted({row[0] for row in rows if row and row[0].lower() in PROCESSES})

def verify_zip(path):
    require(check('zip',path),'Chọn tệp ZIP NeverDie 1.4 R9 gốc, chưa giải nén.')
    size=0
    with zipfile.ZipFile(path) as z:
        for key,digest in CHECK.items():
            found=[x for x in z.infolist() if ('/'+x.filename).endswith('/Data/'+key)]
            require(len(found)==1 and found[0].file_size<33000000,'Sai cấu trúc ZIP tại '+key)
            require(sha(z.read(found[0]))==digest,'Tệp sai phiên bản hoặc bị hỏng: '+key)
            size+=found[0].file_size
    return size

def storage(mods, payload):
    old=plan(mods)
    required=payload+4*1024**2
    free=shutil.disk_usage(mods.parent).free
    require(free>=required, f'Cần {required/1024**2:.1f} MiB trống, hiện có {free/1024**2:.1f} MiB.')
    for folder in [mods.parent,mods]:
        try:
            with tempfile.NamedTemporaryFile(dir=folder,prefix='vh-check-',suffix='.tmp') as probe:
                probe.write(b'OK')
        except OSError as e:
            raise ValueError('Không thể ghi tệp tạm vào '+str(folder)) from e
    return old,free

def runtime():
    require(sys.version_info >= (3,10),'Cần Python 3.10 trở lên.')
    require(sys.maxsize>2**32,'Cần Python 64-bit.')
    if os.name=='nt':
        import ctypes
        for name in ('VCRUNTIME140.dll','bcryptprimitives.dll'):
            try:
                ctypes.WinDLL(name,winmode=0x00000800)
            except OSError as e:
                raise ValueError('Thiếu thư viện hệ thống x64 '+name) from e
    return 'Python tích hợp' if getattr(sys,'frozen',False) else 'Python '+sys.version.split()[0]+' x64'

def closed():
    busy=running()
    require(not busy,'Đóng các tiến trình sau rồi kiểm tra lại: '+', '.join(busy))
    return 'Game và launcher đã đóng'

def inspect(paths):
    state={}
    def run(key,fn):
        try:
            detail=fn()
            state[key]=(True,detail)
        except Exception as exc:
            state[key]=(False,str(exc))
    run('runtime',runtime)
    run('process',closed)
    size=0
    if 'zip' in paths:
        try:
            size=verify_zip(paths['zip'])
            state['zip']=(True,f'5 tệp hợp lệ  •  {size/1024**2:.1f} MiB')
        except Exception as e:
            state['zip']=(False,str(e))
    if 'mods' in paths:
        def probe():
            old,free=storage(paths['mods'],size or 59_117_000)
            return f'Ghi được  •  {free/1024**3:.1f} GiB trống'
        run('disk',probe)
    return state

def final_check(paths):
    runtime()
    closed()
    for key in LABELS:
        require(key in paths and check(key,paths[key]),'Kiểm tra lại '+LABELS[key])
    size=verify_zip(paths['zip'])
    old,_=storage(paths['mods'],size)
    return sorted(x.name for x in old)

def summary(paths,old):
    items='\n'.join('  + '+str(dest(k)) for k in CHECK)
    return ('Thư mục đích\n'+str(paths['mods'])+'\n\nTệp sẽ cài\n'+items+
            '\n\nKhông tải hoặc cài Python, phông hệ thống hay phần mềm khác. '
            'Native và Legacy có thể dùng chung mods. Tiếp tục cài?')
