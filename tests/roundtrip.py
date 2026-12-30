import sys
from viet import *
from unittest.mock import patch
def test(archive):
    with tempfile.TemporaryDirectory() as t:
        tmp=Path(t); m=tmp/'mods';m.mkdir(); stage=tmp/'stage'
        result=unpack(archive,stage)
        assert sum(a for a,b in result.values())==579495
        assert sum(b for a,b in result.values())==555659
        print('DTX',result)
        src=tmp/'en';src.mkdir();n=0
        for f in (stage/NAME/'text').glob('*.dtx'):
            group={}
            for tbl,h,en,vi in rows(f.read_bytes()):
                group.setdefault(tbl,{})[f'0x{h:08X}']=en
            print(f.name,len(group))
            for tbl,obj in group.items():
                (src/f'{f.stem}-{tbl}.zldbmt.json').write_text(json.dumps(obj,ensure_ascii=False),'utf-8')
                n+=len(obj)
        assert n==579495,n
        (src/'mismatch.zldbmt.json').write_text('{"0xB381007C":"Wrong English","0xFFFFFFFF":"Missing"}')
        out=tmp/'vi';counts=translate(stage,src,out);print('JSON',counts)
        assert counts==(579497,579495,555659)
        assert not (out/'mismatch.zldbmt.json').exists()
        for f in (stage/NAME/'text').glob('*.dtx'):
            prev=None
            for tbl,h,en,vi in rows(f.read_bytes()):
                if tbl!=prev:
                    p=out/f'{f.stem}-{tbl}.zldbmt.json';data=json.loads((p if p.exists() else src/p.name).read_text('utf-8'));prev=tbl
                assert data[f'0x{h:08X}']==vi
        print('Round trip all labels OK')
        old=m/'NeverDie-VietHoa.dll';old.write_bytes(b'old')
        other=m/'protagonist-swap.dll';other.write_bytes(b'Mandy')
        (m/NAME).mkdir();(m/NAME/'keep').write_bytes(b'keep')
        def restored():
            assert old.read_bytes()==b'old' and other.read_bytes()==b'Mandy'
            assert (m/NAME/'keep').read_bytes()==b'keep' and not (m/DLL).exists()
        install(m,stage);verified(m);assert not old.exists();undo(m);restored()
        print('Restore OK')
        unpack(archive,tmp/'again')
        original=Path.rename
        def interrupted(self,target):
            if self==tmp/'again'/DLL:raise PermissionError('simulated failure')
            return original(self,target)
        with patch.object(Path,'rename',interrupted):
            try:install(m,tmp/'again')
            except PermissionError:pass
            else:raise AssertionError
        restored()
        print('Rollback OK')
        assert not inspect_host(Path(sys.argv[2])) if len(sys.argv)>2 else True
        binary=bytearray(1024);binary[:2]=b'MZ';binary[60]=128;binary[128:134]=b'PE\0\0\x64\x86';binary[134]=1
        struct.pack_into('<III',binary,164,0x56a1ec8,32,512);binary[191]=32
        binary[512:525]=bytes.fromhex('4883ec28e80b0000004883c428')
        pe=tmp/'test.bin';pe.write_bytes(binary);assert inspect_host(pe)
        binary[514]=1;pe.write_bytes(binary);assert not inspect_host(pe)
        print('PE fixtures OK')
if __name__=='__main__':test(Path(sys.argv[1]))
