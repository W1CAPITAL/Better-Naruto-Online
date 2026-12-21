"""Build the GUI entry point using the interpreter that passed installation checks."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent.parent


def build(root=ROOT,out=None):
    csc=Path('C:/Windows/Microsoft.NET/Framework/v4.0.30319/csc.exe')
    source=(root/'offline-bootstrap'/'Launcher.cs').read_text('utf8')
    out=out or root/'Jogar Luna.exe'
    with TemporaryDirectory(dir=root) as temp:
        cs=Path(temp)/'Launcher.cs'
        cs.write_text(source.replace('__INSTALL__',str(root.resolve()).replace('"','""')).replace('__PYTHON__',sys.executable.replace('"','""')),'utf-8-sig')
        target=Path(temp)/out.name
        subprocess.run([str(csc),'/nologo','/target:winexe','/reference:System.Windows.Forms.dll',
                        '/win32icon:'+str(root/'offline-bootstrap'/'Luna.ico'),
                        '/out:'+str(target),str(cs)],check=True)
        target.replace(out)
    return out


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='Compila o iniciador do S1 Luna para esta instalação.')
    parser.add_argument('--desktop',action='store_true',help='Criar o executável na Área de Trabalho')
    args=parser.parse_args()
    if args.desktop:
        import ctypes
        buffer=ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None,0x10,None,0,buffer):
            raise OSError('Área de Trabalho indisponível')
        print(build(out=Path(buffer.value)/'S1 Luna.exe'))
    else:
        print(build())
