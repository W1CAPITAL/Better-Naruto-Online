"""Build the Windows installer with the release archive embedded."""
import argparse
import hashlib
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile


BASE = Path(__file__).resolve().parent


def build(archive, output):
    archive=archive.resolve()
    output=output.resolve()
    with ZipFile(archive) as payload:
        if payload.testzip() is not None or 'luna/install.py' not in payload.namelist():
            raise ValueError('O ZIP do Luna está incompleto.')
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    template=(BASE/'LunaSetup.cs').read_text('utf8')
    compiler=Path('C:/Windows/Microsoft.NET/Framework/v4.0.30319/csc.exe')
    with TemporaryDirectory() as folder:
        source=Path(folder)/'LunaSetup.cs'
        source.write_text(template.replace('__LUNA_SHA256__',digest),'utf-8-sig')
        subprocess.run([str(compiler),'/nologo','/target:winexe','/optimize+','/codepage:65001',
            '/reference:System.Windows.Forms.dll','/reference:System.Drawing.dll',
            '/reference:System.IO.Compression.dll','/reference:System.IO.Compression.FileSystem.dll',
            '/resource:'+str(archive)+',Luna-S1.zip','/out:'+str(output),str(source)],check=True)
    return output


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Compila o instalador do S1 Luna para Windows.')
    parser.add_argument('archive',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    print(build(args.archive,args.output))
