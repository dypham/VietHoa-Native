"""Resolve a single Continued installation without scanning entire drives."""
import struct
import json
import os
import zipfile
from pathlib import Path
from dataclasses import dataclass
from viet import CHECK, LIB, EXPECTED, OLD, reserve, inspect_host, sha, require

LABELS = {
    "exe": "Vodka Native",
    "lib": "Hustler",
    "host": "Bộ nhớ đệm Native",
    "mods": "Thư mục mods",
    "zip": "File Zip Việt Hóa",
}
NAMES = {"exe":"vodka-native.exe","lib":"hustler_game.dll","host":"larp.exe"}

def unique(paths):
    result = {}
    for p in paths:
        try:
            if p.exists():
                result.setdefault(os.path.normcase(str(p.resolve())), p)
        except OSError:
            continue
    return list(result.values())

def walk(root, depth=5):
    if not root.is_dir() or root == root.parent:
        return
    for folder, dirs, files in os.walk(root):
        p = Path(folder)
        def allow(d):
            try:
                sub = p / d
                return (d.lower() not in {'game','_game','shaders','node_modules','.git','dstorage'}
                        and not sub.is_symlink() and not getattr(sub.lstat(),'st_file_attributes',0)&1024)
            except OSError:
                return False
        dirs[:] = [d for d in dirs if allow(d)] if len(p.relative_to(root).parts)<depth else []
        for f in files:
            if f.lower() in NAMES.values():
                yield p/f

def settings(root, roaming):
    for cfg in (root/'launcher-config.json', roaming/'launcher-config.json'):
        try:
            if cfg.stat().st_size > 8388608:
                continue
            data = json.loads(cfg.read_text('utf-8-sig'))
            return {k.lower().replace('_',''):Path(os.path.expandvars(v))
                    for k,v in data.items() if isinstance(v,str) and os.path.isabs(os.path.expandvars(v))}
        except (OSError, ValueError, AttributeError):
            continue
    return {}

def is_package(p):
    try:
        with zipfile.ZipFile(p) as archive:
            names=archive.namelist()
            return all(any(('/'+n).endswith('/Data/'+k) for n in names) for k in CHECK)
    except (OSError,zipfile.BadZipFile):
        return False

def check(key,p):
    if key=='mods':
        return p.is_dir() and p.name.lower()=='mods'
    if key=='zip':
        return p.suffix.lower()=='.zip' and is_package(p)
    if p.name.lower()!=NAMES[key]:
        return False
    try:
        if key=='host':
            return inspect_host(p)
        return p.stat().st_size<32*1024*1024 and sha(p.read_bytes())=={'exe':EXPECTED,'lib':LIB}[key]
    except (OSError, ValueError, struct.error):
        return False

@dataclass
class Result:
    options: dict
    selected: dict

def discover(root, manual=None):
    manual=manual or {}
    require(root.is_dir() and root.parent!=root,'Chọn thư mục Vodka Continued, không chọn cả ổ đĩa.')
    local=Path(os.environ.get('LOCALAPPDATA',Path.home()/'AppData/Local'))/'VODKA'
    roaming=Path(os.environ.get('APPDATA',Path.home()/'AppData/Roaming'))/'app.skuza.vodka'
    cfg=settings(root,roaming)
    files=list(walk(root,4))
    caches=[roaming/'cache/native',local/'cache/native',root/'cache/native']
    if 'cachedir' in cfg:
        caches[:0]=[cfg['cachedir']/'native',cfg['cachedir']]
    if os.getenv('LARP_CACHE_DIR'):
        caches.insert(0,Path(os.environ['LARP_CACHE_DIR']))
    for cache in unique(caches):
        files.extend(walk(cache,7))
    files=unique(files)
    if 'cache' in manual:
        files=[p for p in files if p.name.lower()!=NAMES['host']]
        files=unique(files+[p for p in walk(manual['cache'],7)
                            if p.name.lower() in (NAMES['host'],NAMES['lib'])])
    opts={k:[p for p in files if p.name.lower()==n and check(k,p)] for k,n in NAMES.items()}
    # Use a matching host from the most recent compatible generation.
    if opts['host']:
        opts['host']=[max(opts['host'],key=lambda f:f.stat().st_mtime_ns)]
    if opts['exe']:
        opts['exe']=sorted(opts['exe'],key=lambda p:len(p.parts))[:1]
    if 'host' in manual:
        opts['lib']=unique([manual['host'].parent/'hustler_game.dll',*opts['lib']])
    opts['lib']=[p for p in opts['lib'] if check('lib',p)]
    folders=[root/'mods',local/'mods',root/'native/mods',roaming/'mods']
    if 'modsdir' in cfg:
        folders.insert(0,cfg['modsdir'])
    if os.getenv('LARP_MODS_DIR'):
        folders.insert(0,Path(os.environ['LARP_MODS_DIR']))
    mods=[p for p in unique(folders) if check('mods',p)]
    backups=[m for m in mods if (reserve(m)/'state.json').is_file()]
    active=[m for m in mods if any((m/f).is_file() for f in OLD|{'protagonist-swap.dll','cnf_viethoa.log','NeverDie-VietHoa.dll','NerverDieTeamViethoa.dll'})]
    explicit=os.getenv('LARP_MODS_DIR') or cfg.get('modsdir')
    candidates=backups or active or mods
    if explicit and Path(explicit) in mods:
        candidates=[Path(explicit)]
    if len(candidates)>1:
        logs=[m for m in candidates if (m/'cnf_viethoa.log').is_file()]
        if logs:
            candidates=[max(logs,key=lambda m:(m/'cnf_viethoa.log').stat().st_mtime_ns)]
        else:
            candidates=[next((m for m in [local/'mods',root/'mods',root/'native/mods'] if m in candidates),candidates[0])]
    opts['mods']=candidates
    opts["zip"]=[]  # Only an explicit user selection is accepted.
    selected={}
    for k,items in opts.items():
        if k in manual:
            opts[k]=[manual[k]] if check(k,manual[k]) else []
        elif k=='lib' and items:
            opts[k]=items[:1]
        if len(opts[k])==1:
            selected[k]=opts[k][0]
    return Result(opts,selected)
