import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest import mock
import zipfile

from bno.cache_export import export_all, export_zip
from bno.resources import Inventory

KEY="PT_NarutoAlpha6.00Build300/assets/scene/map/10054/ImgItem/tile.jpg"
OTHER="PT_NarutoAlpha9.44Build300/flash/scene.swf"
INDEX={KEY:5,OTHER:4}
HOST="https://cdnnaruto-pt.oasgames.com/"


def example(path,body=b"image",status=200,url=HOST+KEY+"?sid=PRIVATE",retired=0):
    root=path/"Browers"/"Cache"/"account@example.invalid"/"Cache"
    root.mkdir(parents=True,exist_ok=True)
    (root.parent/"Cookies").write_bytes(b"private content")
    head=bytearray(368+8*4)
    head[:4]=b"\xc3\xca\x03\xc1"
    struct.pack_into("<I",head,28,8)
    ptr=0xa0010000
    struct.pack_into("<I",head,368,ptr)
    (root/"index").write_bytes(head)
    d=bytearray(8192+512)
    d[:4]=b"\xc3\xca\x04\xc1"
    struct.pack_into("<I",d,12,256)
    headers=f"HTTP/1.1 {status} Test\0Set-Cookie: PRIVATE".encode()
    key=url.encode()
    assert len(key)<=160
    struct.pack_into("<18I",d,8192,0,ptr,0,0,0,retired,0,0,len(key),0,len(headers),
                     len(body),0,0,ptr+1,0x80000007,0,0)
    d[8288:8288+len(key)]=key
    d[8448:8448+len(headers)]=headers
    (root/"data_1").write_bytes(d)
    (root/"f_000007").write_bytes(body)


class CacheExportTest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)
        self.data=self.path/"Naruto Online"
        self.out=self.path/"result.zip"

    def test_export_cache_folder_and_archive(self):
        example(self.data)
        archive=self.path/"in.zip"
        with zipfile.ZipFile(archive,"w") as z:
            for item in self.data.rglob("*"):
                if item.is_file():
                    z.write(item,item.relative_to(self.data))
        for path in (self.data,archive):
            inv=Inventory(INDEX).read(path)
            self.assertEqual(inv.source,"Cache do PC")
            self.assertEqual(export_zip(inv,self.out),(1,0))
            with zipfile.ZipFile(self.out) as z:
                self.assertEqual(set(z.namelist()),{"resources/"+KEY,"inventario.json"})
                self.assertEqual(z.read("resources/"+KEY),b"image")
                doc=json.loads(z.read("inventario.json"))
                self.assertEqual(doc["itens"][0]["sha256"],hashlib.sha256(b"image").hexdigest())
            for forbidden in (b"PRIVATE",b"account@",b"Cookies"):
                self.assertNotIn(forbidden,self.out.read_bytes())

    def test_export_all_reuses_complete_source_and_includes_records(self):
        archive=self.path/"capture.zip"
        with zipfile.ZipFile(archive,"w") as z:
            z.writestr(KEY,b"image")
            z.writestr(OTHER,b"code")
            z.writestr("Cookies",b"session")
        inv=Inventory(INDEX).read(archive)
        self.assertEqual(export_all(inv,self.out),(2,0))
        with zipfile.ZipFile(self.out) as z:
            self.assertEqual(set(z.namelist()),{"resources/"+KEY,"resources/"+OTHER,
                                              "inventario.json","registros.json"})
            self.assertEqual(json.loads(z.read("registros.json"))["exibidos"],2)

    def test_export_imported_log_uses_recognized_records_without_media(self):
        log=self.path/"log.json"
        log.write_text(json.dumps({"registros":[
            {"recurso":KEY,"fase":"COMPLETE","bytes":5,"http":200,"private":"secret"},
            {"recurso":OTHER,"fase":"ERROR","bytes":0,"http":404},
        ]}))
        inv=Inventory(INDEX).read(log)
        self.assertEqual(export_all(inv,self.out),(0,0))
        with zipfile.ZipFile(self.out) as z:
            self.assertEqual(set(z.namelist()),{"inventario.json","registros.json"})
            doc=z.read("registros.json")
            self.assertNotIn(b"secret",doc)
            self.assertEqual(json.loads(doc)["exibidos"],2)

    def test_cache_filters(self):
        for opts in (dict(status=404),dict(retired=1),dict(body=b"<html>err"),
                     dict(url=HOST+"unlisted"),dict(url="https://other.invalid/"+KEY)):
            example(self.data,**opts)
            self.assertEqual(Inventory(INDEX).read(self.data).found,{})

    def test_modified_entry_does_not_overwrite_output(self):
        example(self.data)
        inv=Inventory(INDEX).read(self.data)
        example(self.data,body=b"other")
        self.out.write_bytes(b"existing")
        with self.assertRaises(ValueError):
            export_zip(inv,self.out)
        self.assertEqual(self.out.read_bytes(),b"existing")

    def test_zip_and_folder_filters(self):
        self.data.mkdir()
        archive=self.path/"in.zip"
        with zipfile.ZipFile(archive,"w") as z:
            for name,data in [(KEY,b"image"),(OTHER,b"code"),("Cookies",b"ignored")]:
                p=self.data/name
                p.parent.mkdir(exist_ok=True,parents=True)
                p.write_bytes(data)
                z.writestr(name,data)
            z.writestr("../"+KEY,b"wrong")
        for p in (self.data,archive):
            inv=Inventory(INDEX).read(p)
            self.assertEqual(export_zip(inv,self.out,images=True),(1,0))
            with zipfile.ZipFile(self.out) as z:
                self.assertEqual(z.read("resources/"+KEY),b"image")
                self.assertNotIn("resources/"+OTHER,z.namelist())
            self.assertEqual(export_zip(inv,self.out,".swf"),(1,0))
        with self.assertRaises(ValueError):
            export_zip(Inventory(INDEX).read(archive),archive)
        with self.assertRaises(ValueError):
            export_zip(Inventory(INDEX),self.out)


class CacheDiscoveryTest(unittest.TestCase):
    @mock.patch('bno.cache_export.appdata_locations')
    def test_finds_late_appdata_nested_and_portable_caches(self, appdata):
        from bno.cache_export import cache_locations
        from bno.cosmetics import scan_locations

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            roaming,local,installation = (root/name for name in ('Roaming','Local','Install'))
            (roaming/'Naruto Online'/'Browers'/'Cache').mkdir(parents=True)
            appdata.return_value = [roaming,local]
            self.assertEqual(cache_locations(installation),())
            app = local/'OASGames'/'Naruto Online'
            url = HOST+'PT_NarutoAlpha6.00Build300/assets/skill/40/11000101.png'
            example(app,body=b'icon',url=url)
            nested = app/'Browers'/'Cache'/'account@example.invalid'
            (nested/'Cache').rename(nested/'Cache_Data')
            example(installation,body=b'another icon',url=url)
            profile = installation/'Browers'/'Cache'/'account@example.invalid'/'Cache'
            example(roaming/'Naruto Online',url=HOST+'PT_NarutoAlpha6.00Build300/assets/bag/item/10002.png')
            blocked = roaming/'Naruto Online'/'Browers'/'Cache'/'account@example.invalid'
            (blocked/'Cache').rename(blocked/'GPUCache')
            found = cache_locations(installation)
            self.assertEqual(set(found),{profile,nested/'Cache_Data'})
            self.assertEqual(cache_locations(installation,nested)[0],nested/'Cache_Data')
            profiles,failed = scan_locations(found)
            self.assertEqual(failed,0)
            self.assertEqual({slot.kind for _,slots in profiles for slot in slots},{'Ícone'})
            self.assertEqual(len(profiles),2)
            self.assertEqual((nested/'Cookies').read_bytes(),b'private content')


class LiveExportTest(unittest.TestCase):
    def test_locked_media_is_skipped_and_readable_profile_is_exported(self):
        from bno import cache_export as cx

        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            example(root/'first')
            example(root/'second',body=b'test',url=HOST+OTHER)
            profiles=tuple(next((root/name).rglob('index')).parent for name in ('first','second'))
            available=cx.shared_cache_read

            def writer_lock(path,limit):
                if path==profiles[0]/'f_000007':
                    raise PermissionError('cache busy')
                return available(path,limit)

            archive=root/'capture.zip'
            with mock.patch.object(cx,'shared_cache_read',side_effect=writer_lock):
                inv=cx.scan_live(Inventory(INDEX),profiles)
                self.assertEqual(set(inv.found),{OTHER})
                self.assertEqual(cx.export_all(inv,archive),(1,0))
            with zipfile.ZipFile(archive) as z:
                self.assertEqual(z.read('resources/'+OTHER),b'test')
                self.assertNotIn('resources/'+KEY,z.namelist())
                meta=json.loads(z.read('inventario.json'))
                self.assertEqual(meta['leiturasIndisponiveis'],1)
                self.assertNotIn(b'PRIVATE',z.read('registros.json'))

    def test_inventory_json_does_not_claim_to_contain_media(self):
        with tempfile.TemporaryDirectory() as folder:
            report=Path(folder)/'BNO-PC-recursos.json'
            inv=Inventory(INDEX)
            inv.found[KEY]=('Mesmo tamanho',5)
            report.write_text(inv.export('', 'Todos'),encoding='utf-8')
            read=Inventory(INDEX).read(report)
            self.assertEqual(read.source,'Inventário do PC • só lista')
            self.assertEqual(read.found,{KEY:('Listados no JSON',0)})
            self.assertFalse(read.has_file(KEY))

    @unittest.skipUnless(os.name=='nt','Teste de compartilhamento de arquivo no Windows')
    def test_read_while_writer_holds_shared_windows_handle(self):
        import ctypes
        from ctypes import wintypes
        from bno import cache_export as cx

        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            example(root)
            profile=next(root.rglob('index')).parent
            kernel=ctypes.WinDLL('kernel32',use_last_error=True)
            create=kernel.CreateFileW
            create.argtypes=(wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,wintypes.LPVOID,
                             wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE)
            create.restype=wintypes.HANDLE
            kernel.CloseHandle.argtypes=(wintypes.HANDLE,)
            handle=create(str(profile/'f_000007'),0x40000000,3,None,3,0,None)
            self.assertNotEqual(handle,ctypes.c_void_p(-1).value)
            try:
                current=cx.scan_live(Inventory(INDEX),(profile,))
                self.assertEqual(cx.export_all(current,root/'live.zip'),(1,0))
            finally:
                kernel.CloseHandle(handle)
