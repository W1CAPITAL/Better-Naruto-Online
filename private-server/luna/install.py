"""Prepare and verify the S1 client before publishing the launcher."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from package import FILES, BASE
sys.path.insert(0,str(BASE/'offline-bootstrap'))
from luna_resources import prepare_base, client_folder, prepare_vendor

TARGETS = ('offline-bootstrap', 'ABRIR-CLIENTE-LOCAL.cmd', 'PREPARAR-LUNA.cmd', 'JOGAR-LUNA-ONLINE.cmd')


def has_resources(folder):
    return ((folder/'resource.cfg').is_file() and (folder/'cdn_full').is_dir()
            and (folder/'NarutoOnline_Game').is_dir())


def check(folder):
    cmd = [sys.executable, '-B', '-X', 'utf8', '-c',
           'import run, sys; result=run.check_installation(); '
           'sys.exit(result) if result else run.build_host(); '
           'from creator_dialog import warm_images; warm_images()']
    return subprocess.run(cmd, cwd=folder/'offline-bootstrap').returncode


def install(folder, client=None):
    folder = folder.resolve()
    if folder != BASE and any(os.path.lexists(folder/part) for part in (*TARGETS, 'Jogar Luna.exe', 'data')):
        raise ValueError('Já existe uma instalação ou parte dela. Seus arquivos foram preservados. Escolha outra pasta.')
    prepare_base(folder, client)
    if folder != BASE:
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
                subprocess.run([sys.executable, '-B', str(folder/'offline-bootstrap'/'build_launcher.py')],
                               cwd=folder, check=True)
            except BaseException:
                for part in reversed(moved):
                    os.rename(folder/part,stage/part)
                raise
        print('Para entrar no S1, abra',folder/'Jogar Luna.exe')
        return
    if check(folder):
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
    parser.add_argument('destino',type=Path,nargs='?',help='Pasta de instalação. Pode estar vazia.')
    parser.add_argument('--prepare-client',type=Path,help='Preparar e verificar o assistente oficial na pasta temporária do Luna.')
    parser.add_argument('--client',type=Path,help='Pasta do cliente BR instalado.')
    args=parser.parse_args()
    if sys.platform != 'win32':
        parser.error('O cliente requer Windows.')
    if args.prepare_client:
        try:
            if not client_folder():
                prepare_vendor(args.prepare_client)
            return 0
        except (ValueError,OSError) as error:
            print(error,file=sys.stderr)
            return 1
    folder = args.destino
    if folder is None:
        if has_resources(BASE):
            folder=BASE
        else:
            from tkinter import filedialog
            selected=filedialog.askdirectory(title='Escolha onde instalar o S1 Luna',mustexist=False)
            if not selected:
                return 1
            folder=Path(selected)
    try:
        install(folder,args.client)
    except (ValueError,OSError,subprocess.CalledProcessError) as error:
        print(error,file=sys.stderr)
        return 1
    return 0


if __name__=='__main__':
    sys.exit(main())
