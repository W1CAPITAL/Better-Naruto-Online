"""Build the Windows installer with the release archive embedded."""
import argparse
import hashlib
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from urllib.request import urlopen
import sys


BASE = Path(__file__).resolve().parent
PYTHON_NAME = 'python-3.14.11-amd64.exe'
PYTHON_URL = 'https://www.python.org/ftp/python/3.14.11/' + PYTHON_NAME
PYTHON_SHA256 = '6151191bc5710e215e92edd214056313415330105e563c8028b78054539dabae'
PYTHON_SIZE = 33396784


def python_payload(destination, supplied):
    if supplied:
        raw=supplied.read_bytes()
    else:
        with urlopen(PYTHON_URL,timeout=60) as response:
            raw=response.read(PYTHON_SIZE+1)
    if len(raw)!=PYTHON_SIZE or hashlib.sha256(raw).hexdigest()!=PYTHON_SHA256:
        raise ValueError('Falha na verificação do instalador oficial do Python.')
    destination.write_bytes(raw)
    return destination


def build(archive, output, python_installer=None):
    sys.path.insert(0,str(BASE/'offline-bootstrap'))
    from resource_index import SHA256
    archive=archive.resolve()
    output=output.resolve()
    with ZipFile(archive) as payload:
        if payload.testzip() is not None or 'luna/install.py' not in payload.namelist():
            raise ValueError('O ZIP do Luna está incompleto.')
        if hashlib.sha256(payload.read('luna/resource.cfg')).hexdigest()!=SHA256:
            raise ValueError('resource.cfg incompatível.')
    with archive.open('rb') as stream:
        digest=hashlib.file_digest(stream,'sha256').hexdigest()
    template=(BASE/'LunaSetup.cs').read_text('utf8')
    compiler=Path('C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe')
    with TemporaryDirectory() as folder:
        runtime=python_payload(Path(folder)/PYTHON_NAME,python_installer)
        source=Path(folder)/'LunaSetup.cs'
        source.write_text(template.replace('__LUNA_SHA256__',digest),'utf-8-sig')
        subprocess.run([str(compiler),'/nologo','/target:winexe','/optimize+','/codepage:65001',
            '/win32icon:'+str(BASE/'offline-bootstrap'/'Luna.ico'),
            '/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll',
            '/reference:System.IO.Compression.dll','/reference:System.IO.Compression.FileSystem.dll',
            '/resource:'+str(archive)+',Luna-S1.zip',
            '/resource:'+str(runtime)+','+PYTHON_NAME,'/out:'+str(output),str(source)],check=True)
    return output


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Compila o instalador do S1 Luna para Windows.')
    parser.add_argument('archive',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--python-installer',type=Path,help='Cópia local do instalador oficial, verificada pelo SHA-256.')
    args=parser.parse_args()
    print(build(args.archive,args.output,args.python_installer))
