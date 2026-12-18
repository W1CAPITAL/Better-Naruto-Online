"""Install Luna next to an existing compatible set of resources on Windows."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from package import FILES, BASE

TARGETS = ('offline-bootstrap', 'ABRIR-CLIENTE-LOCAL.cmd', 'PREPARAR-LUNA.cmd', 'JOGAR-LUNA-ONLINE.cmd')


def has_resources(folder):
    return ((folder/'resource.cfg').is_file() and (folder/'cdn_full').is_dir()
            and (folder/'NarutoOnline_Game').is_dir())


def check(folder):
    cmd = [sys.executable, '-B', str(folder/'offline-bootstrap'/'run.py'), '--check']
    return subprocess.run(cmd, cwd=folder).returncode


def install(folder):
    folder = folder.resolve()
    if not has_resources(folder):
        raise ValueError('Selecione a pasta que contém resource.cfg, cdn_full e NarutoOnline_Game.')
    if folder != BASE:
        if any(os.path.lexists(folder/part) for part in TARGETS):
            raise ValueError('Já existe uma instalação ou parte dela. Os arquivos foram preservados.')
        with TemporaryDirectory(dir=folder) as tmp:
            stage = Path(tmp)
            for name in FILES:
                if name.split('/')[0] in TARGETS:
                    target = stage/name
                    target.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(BASE/name,target)
            # On Windows rename refuses an existing target. Only roll back our own new files.
            moved = []
            try:
                for part in TARGETS:
                    os.rename(stage/part,folder/part)
                    moved.append(part)
                if check(folder):
                    raise ValueError('A verificação da instalação falhou.')
            except BaseException:
                for part in reversed(moved):
                    os.rename(folder/part,stage/part)
                raise
    elif check(folder):
        raise ValueError('Confira as dependências acima.')
    try:
        subprocess.run([sys.executable, '-B', str(folder/'offline-bootstrap'/'build_launcher.py')],
                       cwd=folder, check=True)
        print('Para entrar no S1, abra',folder/'Jogar Luna.exe')
    except (OSError,subprocess.CalledProcessError) as error:
        print('Não consegui compilar o executável.',error,file=sys.stderr)
        print('Para entrar no S1, abra',folder/'JOGAR-LUNA-ONLINE.cmd')


def main():
    parser=argparse.ArgumentParser(description='Instalar o S1 Luna em uma cópia separada dos seus recursos.')
    parser.add_argument('destino',type=Path,nargs='?',help='Pasta com resource.cfg, cdn_full e NarutoOnline_Game. Sem argumento, abre a seleção de pasta.')
    args=parser.parse_args()
    if sys.platform != 'win32':
        parser.error('O cliente requer Windows.')
    folder = args.destino
    if folder is None:
        if has_resources(BASE):
            folder=BASE
        else:
            from tkinter import filedialog
            selected=filedialog.askdirectory(title='Selecione a pasta com resource.cfg, cdn_full e NarutoOnline_Game',mustexist=True)
            if not selected:
                return 1
            folder=Path(selected)
    try:
        install(folder)
    except (ValueError,OSError) as error:
        print(error,file=sys.stderr)
        return 1
    return 0


if __name__=='__main__':
    sys.exit(main())
