"""Assemble the player's new PyInstaller archive with the project's existing x64 Python 3.11 runtime."""
import hashlib, io, marshal, struct, sys, tempfile
from pathlib import Path
from PyInstaller.archive.readers import CArchiveReader
from PyInstaller.archive.writers import CArchiveWriter, ZlibArchiveWriter
import pefile

def freeze(root, runtime, output):
    if sys.version_info[:2] != (3, 11):
        raise SystemExit('Use Python 3.11')
    raw = runtime.read_bytes()
    # The standalone STABLE file and the W1 repository build have distinct PE hashes.
    if hashlib.sha256(raw).hexdigest() not in {
        'bdc4e07057e67ddf621b35fbee04d24bb9b1e70230053a25d9d6b080dee00ee6',
        'cc8bdc086acfc211663d6a865dca858e70e54cbdf938d0ec0fbcc5b08619056c',
    }:
        raise SystemExit('Expected BNO STABLE 0.3.5 x64')
    old = CArchiveReader(str(runtime))
    pyz = old.open_embedded_archive('PYZ.pyz')
    codes = {}
    files = []
    for name, (kind, _, _) in pyz.toc.items():
        if name.split('.')[0] in {'companion','inspector','inspector_core','flash_cache','pynput','websocket','naruto_pc_mod','bno'}:
            continue
        codes[name] = pyz.extract(name)
        files.append((name, '__init__.py' if kind else 'module.py','PYMODULE'))
    for path in sorted((root/'bno').glob('*.py')):
        name = 'bno' if path.stem == '__init__' else 'bno.'+path.stem
        codes[name] = compile(path.read_bytes(),'bno/'+path.name,'exec')
        files.append((name, path.name,'PYMODULE'))
    with tempfile.TemporaryDirectory() as folder:
        archive=Path(folder)/'PYZ.pyz'
        ZlibArchiveWriter(str(archive),files,codes)
        frozen=archive.read_bytes()
    writer=CArchiveWriter.__new__(CArchiveWriter)
    data=io.BytesIO()
    entries=[writer._write_blob(data,b'',option,'o') for option in old.options]
    for name,(_,_,_,compressed,kind) in old.toc.items():
        if name.startswith(('websocket','pynput')):
            continue
        if name=='launcher':
            payload=marshal.dumps(compile((root/'launcher.py').read_bytes(),'launcher.py','exec'))
        elif name=='PYZ.pyz':
            payload=frozen
        elif name.startswith('assets\\'):
            payload=(root/name.replace('\\','/')).read_bytes()
        else:
            payload=old.extract(name)
        entries.append(writer._write_blob(data,payload,name,kind,bool(compressed)))
    offset=data.tell()
    toc=writer._serialize_toc(entries)
    data.write(toc)
    data.write(struct.pack(writer._COOKIE_FORMAT, writer._COOKIE_MAGIC_PATTERN,
                           data.tell()+writer._COOKIE_LENGTH,offset,len(toc),311,b'python311.dll'))
    pe=pefile.PE(data=raw[:old._start_offset]+data.getvalue(),fast_load=True)
    pe.OPTIONAL_HEADER.CheckSum=pe.generate_checksum()
    output.write_bytes(pe.write())
    print(output,output.stat().st_size,hashlib.sha256(output.read_bytes()).hexdigest())
if __name__=='__main__':
    freeze(*(Path(a) for a in sys.argv[1:]))

