"""Package the GUI with distlib's Windows x64 Python launcher and application icon."""
from io import BytesIO
from pathlib import Path
from struct import pack,pack_into,unpack_from
import hashlib
import zipfile
from pip._vendor import distlib

ROOT=Path(__file__).resolve().parents[1]
VENDOR=Path(distlib.__file__).parent

def launcher(icon):
    data=bytearray((VENDOR/'w64.exe').read_bytes())
    # This layout is specific to the pinned distlib launcher. Update icon and version resources.
    if hashlib.sha256(data).hexdigest()!='55b21889fd3d28799b834fba3d29482e7aa1b0519864b790e3914af7cdda666b':
        raise RuntimeError('Unexpected launcher. Use pip 26.3 or the PyInstaller build.')
    if unpack_from('<HHH',icon)!=(0,1,7):
        raise ValueError('Expected a seven-size ICO')
    rsrc=0x13600
    cursor=0x250
    group=bytearray(icon[:6])
    data[rsrc+cursor:rsrc+0x4f28]=bytes(0x4f28-cursor)
    for i in range(7):
        off=6+i*16
        size,pos=unpack_from('<II',icon,off+8)
        blob=icon[pos:pos+size]
        if len(blob)!=size or cursor+size>0x4f28:
            raise ValueError('Invalid or oversized icon')
        pack_into('<II',data,rsrc+0x1b0+i*16,0x19000+cursor,size)
        data[rsrc+cursor:rsrc+cursor+size]=blob
        group.extend(icon[off:off+12]+pack('<H',i+1))
        cursor=(cursor+size+3)&~3
    data[rsrc+0x4f28:rsrc+0x4f90]=group
    # Preserve the launcher notice and manifest, update File Properties.
    base=rsrc+0x4f90
    sig=data.index(pack('<I',0xfeef04bd),base,base+0x308)
    pack_into('<IIII',data,sig+8,0,1<<16,0,1<<16)
    for field,old,new in [('FileVersion','1.1.0.14','0.0.1'),('ProductVersion','1.1.0.14','0.0.1'),
                          ('ProductName','Simple Launcher','VietHoa Native'),
                          ('FileDescription','Simple Launcher Executable','VietHoa Native')]:
        tag=data.index(field.encode('utf-16le'),base,base+0x308)
        pos=data.index(old.encode('utf-16le'),tag,base+0x308)
        data[pos:pos+len(old)*2]=new.encode('utf-16le').ljust(len(old)*2,b'\0')
        pack_into('<H',data,tag-4,len(new)+1)
    return data

def build():
    icon=(ROOT/'assets/app.ico').read_bytes()
    stream=BytesIO()
    with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as bundle:
        for p in sorted((ROOT/'src').glob('*.py')):
            bundle.write(p,p.name)
        bundle.write(VENDOR/'LICENSE.txt','distlib-LICENSE.txt')
        for p in sorted((ROOT/'assets').rglob('*')):
            if p.is_file():bundle.write(p,p.relative_to(ROOT).as_posix())
        bundle.writestr('__main__.py','from bootstrap import launch\nlaunch()\n')
    exe=ROOT/'dist/VietHoa-Native-0.0.1.exe'
    exe.parent.mkdir(exist_ok=True)
    exe.write_bytes(launcher(icon)+b'#!pyw.exe -3\n'+stream.getvalue())
    print(exe)

if __name__=='__main__':
    build()
