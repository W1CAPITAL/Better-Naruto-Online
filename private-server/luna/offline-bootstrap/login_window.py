"""DPI-aware Windows login. Credentials use anonymous pipes, never command-line arguments."""
import base64
from pathlib import Path
import subprocess
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parent
FRAMEWORK=Path('C:/Windows/Microsoft.NET/Framework/v4.0.30319')


def login_command(origin, resources):
    source=ROOT/'Login.cs'
    icon=ROOT/'Luna.ico'
    exe=ROOT/'data'/'LunaLogin.exe'
    exe.parent.mkdir(exist_ok=True,parents=True)
    if not exe.exists() or exe.stat().st_mtime_ns < max(source.stat().st_mtime_ns,icon.stat().st_mtime_ns):
        references=[FRAMEWORK/'WPF'/(name+'.dll') for name in ('PresentationCore','PresentationFramework','WindowsBase')]
        references.append(FRAMEWORK/'System.Xaml.dll')
        subprocess.run([str(FRAMEWORK/'csc.exe'),'/nologo','/target:exe','/codepage:65001',
            '/win32icon:'+str(icon),'/out:'+str(exe),*('/reference:'+str(f) for f in references),str(source)],check=True)
    scene=resources.get('/assets/login/background.jpg','')
    hero=resources.get('/assets/user/ninja/ninjaBigImg/11000251.png','')
    return [str(exe),str(ROOT/'Login.xaml'),str(scene),str(hero),urlsplit(origin).hostname]


def prompt(origin,resources,authenticate):
    command=login_command(origin,resources)
    with subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          creationflags=subprocess.CREATE_NO_WINDOW) as child:
        while True:
            line=child.stdout.readline(4096)
            if not line:
                if child.wait()!=0:
                    raise OSError('Janela de login indisponível.')
                return None
            mode,user,pw,name,category=line.rstrip(b'\r\n').split(b'|')
            def read(value):
                return base64.b64decode(value,validate=True).decode('utf8')
            try:
                account=authenticate(origin,read(user),read(pw),mode==b'1',read(name),int(category))
                account.edit_main=mode in (b"1",b"2")
            except Exception as exc:
                child.stdin.write(base64.b64encode(str(exc)[:140].encode())+b'\n')
                child.stdin.flush()
            else:
                child.stdin.write(b'OK\n')
                child.stdin.flush()
                return account
            finally:
                del line,pw
