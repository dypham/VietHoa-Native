"""Việt hóa Native • Windows • Python 3.10+ • standard library only."""
from pathlib import Path
from datetime import datetime
import hashlib, json, os, re, struct, tempfile, zipfile, shutil
BASE=Path(__file__).resolve().parent
CHECK={
  "viet-hoa/movies/926563-1ad215aec65fc7a5.gfx": "8fec8c509a9f8a9b6374ab3af3a327592c1b698319192ad19477337d4c94a5e6",
  "viet-hoa/text/story000.dtx": "f645a1e16df68d157fc04511de68eb2524af70320605c54d0a76e55326b0f640",
  "viet-hoa/text/shared_minigame000.dtx": "a145a0e14e8d79bd3cd9f2c53b5437796f55f04fb2c538b7b6b24cda3c08050f",
  "viet-hoa/text/data.dtx": "ece8f634b141c9b1cfb8d76d7a5e78e267a26858ce77fc60b767be1ac7f06b19",
  "Ports/LarpSandwich-Native/NerverDieTeamViethoa.dll": "585d6fa403beced7b5721be6c90723c0424c237ad8f6dc70de64bf8155f6cbd0"
}
NAME='NerverDieTeamViethoa'
DLL=NAME+'.dll'
OLD={'neverdie-viethoa.dll',DLL.lower(),'cnf_viethoa.asi','cnf_viethoa.dll','neverdieteamviethoa.dll'}
EXPECTED='1ee8a6d973e85e7824fd0f7c061a4f3f074d5f36252818617b12d376b820edc4'
LIB='a10e36f01b9f8d08cc9fb18993264f961d0d6e384878b48398758a2678d1c408'
def require(ok,msg):
    if not ok: raise ValueError(msg)
def sha(data): return hashlib.sha256(data).hexdigest()
def dest(k):
    return Path(DLL) if k.startswith('Ports/') else Path(NAME)/k.split('/',1)[1]
def rows(d):
    require(d[:8]==b'DTXT0002','Sai định dạng DTX')
    i=8
    while i<len(d):
        table,n,size=struct.unpack_from('<QII',d,i); i+=16
        end=i+size
        require(end<=len(d) and n<=size//12,'Bảng DTX bị thiếu')
        for _ in range(n):
            h,a,b=struct.unpack_from('<III',d,i); i+=12
            require(i+a+b<=end,'Sai độ dài câu')
            yield table,h,d[i:i+a].decode(),d[i+a:i+a+b].decode()
            i+=a+b
        require(i==end,'Sai kích thước bảng')
def unpack(z,out):
    out.mkdir()
    report={}
    with zipfile.ZipFile(z) as arc:
        for k,digest in CHECK.items():
            matches=[m for m in arc.infolist() if ('/'+m.filename).endswith('/Data/'+k)]
            require(len(matches)==1 and matches[0].file_size<33000000,'Cần ZIP NeverDie 1.4 R9 gốc, thiếu hoặc trùng '+k)
            data=arc.read(matches[0])
            require(sha(data)==digest,'Sai SHA-256 '+k)
            if k.endswith('.dtx'):
                count=changed=0
                for _,_,a,b in rows(data):
                    count+=1; changed+=a!=b
                report[Path(k).stem]=[count,changed]
            target=out/dest(k);target.parent.mkdir(exist_ok=True,parents=True)
            target.write_bytes(data)
    return report
def inspect_host(path):
    # Read-only compatibility test against the startup bytes expected by A1.
    with path.open('rb') as f:
        require(f.read(2)==b'MZ','Không phải PE')
        f.seek(60); pe=struct.unpack('<I',f.read(4))[0];f.seek(pe)
        head=f.read(24)
        require(head[:6]==b'PE\0\0\x64\x86','Cần PE x64')
        count=struct.unpack_from('<H',head,6)[0]
        f.seek(struct.unpack_from('<H',head,20)[0],1)
        rva=0x56a1ec8
        for _ in range(count):
            section=f.read(40)
            va,size,pos=struct.unpack_from('<III',section,12)
            if va<=rva and rva+13<=va+size and section[39]&32:
                f.seek(pos+rva-va)
                return f.read(13)==bytes.fromhex('48 83 ec 28 e8 0b 00 00 00 48 83 c4 28')
    return False
def verified(folder):
    for k,v in CHECK.items():
        p=folder/dest(k)
        require(p.is_file() and sha(p.read_bytes())==v,'Tệp thay đổi hoặc thiếu: '+str(p))
def clean_path(p):
    require(not p.is_symlink() and not (getattr(p.lstat(),'st_file_attributes',0)&1024),'Không dùng link/junction: '+str(p))
def reserve(mods):
    return mods.parent/('VH-A1-backup-'+mods.name)
def store(b,info):
    tmp=b/'state.tmp'
    tmp.write_text(json.dumps(info,ensure_ascii=False,indent=2),'utf-8')
    tmp.replace(b/'state.json')
def undo(mods):
    b=reserve(mods);clean_path(b)
    state=json.loads((b/'state.json').read_text('utf-8'))
    require(state['mods']==str(mods.resolve()),'Sai thư mục mods')
    for item in state['old']:
        require(Path(item).name==item and item.lower() in OLD|{NAME.lower()},'Sai thông tin sao lưu')
        if (b/item).exists():
            require(not (mods/item).exists() or item.lower() in [DLL.lower(),NAME.lower()],'Tệp mới trùng tên '+item)
    for name in [DLL,NAME]:
        p=mods/name
        if name not in state['adding'] or not p.exists(): continue
        clean_path(p)
        if p.is_dir():
            require({x.relative_to(mods) for x in p.rglob('*') if x.is_file()}=={dest(k) for k in CHECK if k.startswith('viet-hoa/')},'Có file mới trong thư mục font/chữ. Giữ nguyên backup.')
        for k,v in CHECK.items():
            if dest(k).parts[0]==name:
                require(sha((mods/dest(k)).read_bytes())==v,'Mod đã thay đổi. Giữ nguyên backup.')
    for name in [DLL,NAME]:
        if name in state['adding'] and (mods/name).exists():
            (mods/name).rename(b/('A1-'+name))
    for item in state['old']:
        if (b/item).exists():
            require(not (mods/item).exists(),'Trùng tên khi khôi phục '+item)
            (b/item).rename(mods/item)
    b.rename(b.with_name(b.name+'-restored-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')))
def plan(mods):
    clean_path(mods)
    old=[p for p in mods.iterdir() if p.name.lower() in OLD|{NAME.lower()}]
    for p in old:
        clean_path(p)
        if p.is_dir():
            require(p.name.lower()==NAME.lower(),'Tên DLL trùng thư mục')
    for p in mods.iterdir():
        if p.is_dir() and p.name.lower()!=NAME.lower() and (p/'text'/'data.dtx').exists():
            require(sha((p/'text'/'data.dtx').read_bytes())==CHECK['viet-hoa/text/data.dtx'],'Phát hiện bộ chữ khác trong '+str(p)+'. Hãy tách mod này trước.')
    require(not any(p.suffix.lower() in ['.dll','.asi'] and ('viethoa' in p.name.lower() or 'viet-hoa' in p.name.lower()) and p not in old for p in mods.iterdir()),'Đang có một mod Việt hóa lạ. Hãy tắt mod đó trước.')
    return old

def reinstall(mods,stage,old,b):
    """Keep the original Legacy snapshot. Roll a failed refresh back to the last live files."""
    clean_path(b)
    journal=Path(tempfile.mkdtemp(prefix='refresh-',dir=b))
    parked=[]
    added=[]
    try:
        for p in old:
            p.rename(journal/p.name)
            parked.append(p)
        for name in (NAME,DLL):
            target=mods/name
            require(not target.exists(),'Đường dẫn đang dùng')
            (stage/name).rename(target)
            added.append(target)
        verified(mods)
    except Exception:
        for p in reversed(added):
            p.rename(stage/p.name)
        for p in parked:
            require(not p.exists(),'Tệp mới trùng tên '+str(p))
            (journal/p.name).rename(p)
        journal.rmdir()
        raise
    # Only remove redundant, byte-identical app files. Preserve custom files.
    try:
        verified(journal)
        if all(not x.is_symlink() and not (getattr(x.lstat(),'st_file_attributes',0)&1024)
               for x in journal.rglob('*')):
            for key in CHECK:
                (journal/dest(key)).unlink()
            for sub in ('movies','text'):
                (journal/NAME/sub).rmdir()
            (journal/NAME).rmdir()
            journal.rmdir()
    except (ValueError,OSError):
        pass


def install(mods,stage):
    verified(stage)
    old=plan(mods)
    b=reserve(mods)
    if b.exists():
        clean_path(b)
        state_file=b/'state.json'
        try:
            prev=json.loads(state_file.read_text('utf-8'))
            valid=(isinstance(prev,dict) and prev.get('mods')==str(mods.resolve())
                   and prev.get('adding')==[NAME,DLL] and isinstance(prev.get('old'),list))
        except (OSError,ValueError):
            valid=False
        if valid:
            return reinstall(mods,stage,old,b)
        # Never overwrite an unrelated or incomplete snapshot.
        b.rename(b.with_name(b.name+'-preserved-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')))
    b.mkdir()
    state={'mods':str(mods.resolve()),'old':[p.name for p in old],'adding':[]}
    store(b,state)
    try:
        for p in old: p.rename(b/p.name)
        for name in (NAME,DLL):
            require(not (mods/name).exists(),'Đường dẫn đang dùng')
            state['adding'].append(name);store(b,state)
            (stage/name).rename(mods/name)
        verified(mods)
    except Exception:
        undo(mods);raise
def translate(folder,source,out):
    # Only plain, exported English JSON tables. Keep every unmatched key intact.
    verified(folder)
    require(not out.exists(),'Thư mục kết quả đã tồn tại')
    files=list(source.rglob('*.zldbmt.json'))
    require(files,'Không tìm thấy *.zldbmt.json')
    db={}
    for d in (folder/NAME/'text').glob('*.dtx'):
        for _,h,en,vi in rows(d.read_bytes()):
            key=(h,en)
            if key in db and db[key]!=vi: db[key]=None
            else: db[key]=vi
    total=hit=changed=0
    out.mkdir()
    for file in files:
        table=json.loads(file.read_text('utf-8-sig'))
        require(isinstance(table,dict),'Cần JSON dạng mã → chuỗi')
        edits=0
        for key,en in table.items():
            total+=1
            if not isinstance(en,str) or not re.fullmatch(r'(?:0[xX])?[0-9a-fA-F]{1,10}',key): continue
            options=[int(key,16)]
            if key.isdigit(): options.append(int(key))
            candidates={db[(h,en)] for h in options if (h,en) in db}
            if len(candidates)!=1 or None in candidates:continue
            hit+=1;vi=candidates.pop()
            if vi and en!=vi: table[key]=vi;edits+=1
        if edits:
            dst=out/file.relative_to(source);dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_text(json.dumps(table,ensure_ascii=False,indent=2),'utf-8')
            changed+=edits
    return total,hit,changed
def diagnose(text):
    s=text.lower()
    if 'unsupported build' in s or 'mismatch at' in s:return 'Phiên bản không khớp. Khôi phục Legacy.'
    if 'timed out' in s:return 'Hết thời gian chờ module game. Khôi phục Legacy.'
    if 'no .dtx' in s or 'no .gfx' in s or 'skipped (' in s:return 'Có lỗi nạp chữ hoặc font. Kiểm tra log.'
    if 'viet_hoa text:' in s and ' tables,' in s and 'movies: active' in s:return 'Log xác nhận đã nạp bảng và font. Hãy kiểm tra dấu tiếng Việt trong game.'
    if 'detected title image' in s:return 'Đã thấy module game. Chưa xác nhận đủ chữ và font.'
    return 'Chưa xác nhận kích hoạt Việt hóa. Chờ vào menu rồi đọc lại log.'
