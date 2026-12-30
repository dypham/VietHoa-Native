import hashlib
import os
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import discovery
from app import work
from viet import CHECK, DLL, reserve

def fixture(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data)
    return path

def sample_host():
    binary=bytearray(1024)
    binary[:2]=b'MZ'
    binary[60]=128
    binary[128:134]=b'PE\0\0\x64\x86'
    binary[134]=1
    struct.pack_into('<III',binary,164,0x56a1ec8,32,512)
    binary[191]=32
    binary[512:525]=bytes.fromhex('4883ec28e80b0000004883c428')
    return binary

class Tests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base=Path(temp.name).resolve()
        self.root=base/'Thử nghiệm Continued'
        self.exe=fixture(self.root/'native/vodka-native.exe',b'launcher')
        self.lib=fixture(self.root/'native/bin/hustler_game.dll',b'library')
        self.m=base/'Local/VODKA/mods'
        self.old=fixture(self.m/'NeverDie-VietHoa.dll',b'old')
        self.other=fixture(self.m/'protagonist-swap.dll',b'other')
        self.host=fixture(base/'Roaming/app.skuza.vodka/cache/native/bin/larp.exe',sample_host())
        self.package=base/'sample.zip'
        data={k:(b'DTXT0002' if k.endswith('.dtx') else b'sample') for k in CHECK}
        with zipfile.ZipFile(self.package,'w') as archive:
            for k,v in data.items():
                archive.writestr('Data/'+k,v)
        for p in [
            patch.dict(os.environ,{'APPDATA':str(base/'Roaming'),'LOCALAPPDATA':str(base/'Local'),
                'LARP_CACHE_DIR':'','LARP_MODS_DIR':'','USERPROFILE':str(base),'HOME':str(base)}),
            patch.object(discovery,'LIB',hashlib.sha256(b'library').hexdigest()),
            patch.object(discovery,'EXPECTED',hashlib.sha256(b'launcher').hexdigest()),
            patch.dict(CHECK,{k:hashlib.sha256(v).hexdigest() for k,v in data.items()})
        ]:
            p.start()
            self.addCleanup(p.stop)

    def test_custom_cache(self):
        cache=self.root.parent/'Ổ khác/cache'
        old=fixture(cache/'native/old/larp.exe',sample_host())
        host=fixture(cache/'native/new/larp.exe',sample_host())
        os.utime(old,(1650000000,1650000000))
        for folder in (cache,cache/'native',host.parent):
            result=discovery.discover(self.root,{'cache':folder}).selected
            self.assertEqual(result['host'],host)
            self.assertEqual(result['mods'],self.m)
        host.write_bytes(b'incompatible')
        self.assertNotIn('host',discovery.discover(self.root,{'cache':host.parent}).selected)
        self.assertNotIn('host',discovery.discover(self.root,{'cache':cache/'missing'}).selected)
        self.assertEqual(self.scan()['host'],self.host)

    def scan(self):
        return discovery.discover(self.root,{'zip':self.package}).selected

    def test_explicit_zip_and_consent(self):
        from app import can_install
        fixture(self.root/'NeverDie.zip',self.package.read_bytes())
        nozip=discovery.discover(self.root).selected
        self.assertNotIn('zip',nozip)
        self.assertFalse(can_install(nozip,True))
        self.assertFalse(can_install(self.scan(),False))
        self.assertTrue(can_install(self.scan(),True))
        work(self.scan(),'install')
        self.assertTrue(can_install(self.scan(),True))
        work(discovery.discover(self.root).selected,'restore')

    def test_install_restore(self):
        paths=self.scan()
        self.assertEqual(paths,dict(exe=self.exe,host=self.host,lib=self.lib,mods=self.m,zip=self.package))
        work(paths,'install')
        self.assertTrue((reserve(self.m)/'state.json').is_file())
        self.assertEqual((self.m/DLL).read_bytes(),b'sample')
        self.host.unlink()
        work(self.scan(),'restore')
        self.assertEqual(self.old.read_bytes(),b'old')
        self.assertEqual(self.other.read_bytes(),b'other')

    def test_ambiguous_mods(self):
        fixture(self.root/'mods/protagonist-swap.dll',b'x')
        self.assertEqual(self.scan()['mods'],self.m)

    def test_repeat_install_then_restore_original(self):
        import preflight
        work(self.scan(),'install')
        snap=reserve(self.m)
        manifest=(snap/'state.json').read_bytes()
        (self.m/DLL).write_bytes(b'outdated')
        self.assertTrue(preflight.inspect(self.scan())['disk'][0])
        work(self.scan(),'install')
        self.assertEqual((self.m/DLL).read_bytes(),b'sample')
        work(self.scan(),'install')
        self.assertEqual((snap/'state.json').read_bytes(),manifest)
        work(self.scan(),'restore')
        self.assertEqual(self.old.read_bytes(),b'old')
        self.assertEqual(self.other.read_bytes(),b'other')

    def test_repeat_failure_preserves_previous_install(self):
        work(self.scan(),'install')
        original=Path.rename
        def fail(src,target):
            if src.name==DLL and src.parent.name=='payload':
                raise PermissionError('simulated')
            return original(src,target)
        with patch.object(Path,'rename',fail):
            with self.assertRaises(PermissionError):work(self.scan(),'install')
        from viet import verified
        verified(self.m)
        work(self.scan(),'restore')
        self.assertEqual(self.old.read_bytes(),b'old')

    def test_alpha(self):
        import theme,zlib
        image=theme.soft_shape(92,32,16,'#ffcc00','#cc33dd')
        start=image.index(b'IDAT')+4
        data=zlib.decompress(image[start:])
        alpha=data[4:369:4]
        self.assertIn(0,alpha)
        self.assertIn(255,alpha)
        self.assertTrue(any(0<a<255 for a in alpha))

    def test_cache_change(self):
        paths=self.scan()
        self.host.write_bytes(b'incorrect')
        self.assertNotIn('host',self.scan())
        with self.assertRaises(ValueError):
            work(paths,'install')
        self.assertTrue(self.old.is_file())

    def test_mismatched_payload(self):
        paths=self.scan()
        with patch.dict(CHECK,{next(iter(CHECK)):'invalid'}):
            with self.assertRaises(ValueError):
                work(paths,'install')
        self.assertTrue(self.old.is_file())

    def test_portable_config(self):
        self.host.unlink()
        new=self.root.parent/'Portable/cache/native/larp.exe'
        fixture(new,sample_host())
        fixture(self.root/'launcher-config.json',discovery.json.dumps({'cacheDir':str(new.parent.parent)}).encode())
        self.assertEqual(self.scan()['host'],new)

    @unittest.skipUnless(os.name=='nt','Windows GUI')
    def test_ui(self):
        import tkinter as tk
        from app import Window
        root=tk.Tk()
        self.addCleanup(root.destroy)
        with patch.object(Window,'refresh'):
            ui=Window(root)
            root.update_idletasks()
            self.assertFalse(ui.ready())
            ui.root=self.root
            ui.paths=self.scan()
            ui.checks={k:(True,'ok') for k in ('runtime','disk','process','zip')}
            for page in range(3):ui.switch(page)
            self.assertFalse(ui.ready())
            ui.toggle()
            self.assertTrue(ui.ready())
            ui.checks['disk']=(False,'full')
            self.assertFalse(ui.ready())
            ui.release()

    def test_low_disk_and_busy(self):
        import preflight
        with patch('preflight.shutil.disk_usage') as usage:
            usage.return_value.free=1024
            self.assertFalse(preflight.inspect(self.scan())['disk'][0])
            with self.assertRaises(ValueError):work(self.scan(),'install')
        with patch('preflight.running',return_value=['larp.exe']):
            with self.assertRaises(ValueError):work(self.scan(),'install')
        self.assertEqual(self.old.read_bytes(),b'old')

    def test_wrong_zip_or_mod(self):
        import preflight
        fixture(self.m/'other-viethoa.dll',b'x')
        self.assertFalse(preflight.inspect(self.scan())['disk'][0])
        self.package.write_bytes(b'broken')
        paths=self.scan()
        paths['zip']=self.package
        self.assertFalse(preflight.inspect(paths)['zip'][0])

if __name__=='__main__':
    unittest.main()
