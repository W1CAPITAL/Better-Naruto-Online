"""Download only indexed Luna client files, never a URL from a local request."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from http.client import HTTPSConnection, HTTPException
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile, TemporaryDirectory
import threading
import time
from urllib.parse import quote
import zlib
import xml.etree.ElementTree as ET

from resource_index import ReferenceReader, SHA256


HOST = 'cdnnaruto-pt.oasgames.com'
BASE = Path(__file__).resolve().parent
MARKER = '.luna-downloads'
PREFETCH = '.luna-preload'
ALLOWED = {'.bin', '.bmp', '.cfg', '.db', '.f4v', '.flv', '.gif', '.ini', '.jpg',
           '.map', '.mme', '.mp3', '.pkg', '.png', '.swf', '.txt', '.xml'}
LIMIT = 72 << 20
RUNTIME = ('CefSharp.dll', 'CefSharp.Core.dll', 'CefSharp.WinForms.dll',
           'CefSharp.BrowserSubprocess.exe', 'CefSharp.BrowserSubprocess.Core.dll',
           'libcef.dll', 'Naruto Online.exe.config', 'Plugins/pepflashplayer32.dll',
           'icudtl.dat', 'cef.pak', 'cef_100_percent.pak', 'cef_200_percent.pak',
           'cef_extensions.pak', 'devtools_resources.pak', 'chrome_elf.dll',
           'd3dcompiler_47.dll', 'libEGL.dll', 'libGLESv2.dll', 'natives_blob.bin',
           'snapshot_blob.bin', 'v8_context_snapshot.bin', 'swiftshader/libEGL.dll',
           'swiftshader/libGLESv2.dll', 'locales/en-US.pak', 'locales/pt-BR.pak')


# Vendor client v3.4.7.0, linked by the Portuguese download center.
# Pin both the transport archive and its only executable. Never reuse a partial ZIP.
CLIENT_URL='https://img.narutowebgame.com/gamebox3/v3.4.7.0/Naruto%20Online_pt_v3.4.7.0.zip'
CLIENT_ZIP='b5eb1351167ca6faba6ef1f3d90b3c99283fd133e928d695ce59f6a0abadb87e'
CLIENT_EXE='12aa7c634c4c2d1274b1f3e7233079c78fbe389b79ba8fd3a42ae0d2c1e82431'


def client_folder(source=None):
    if source:
        locations=[source]
    else:
        locations=[Path(os.environ[k])/name for k in ('ProgramFiles(x86)','ProgramFiles','LOCALAPPDATA')
                   if k in os.environ for name in ('Naruto Online','NarutoOnline','Programs/Naruto Online')]
    return next((d for d in locations if all((d/f).is_file() for f in RUNTIME[:8])),None)


def verified_copy(stream,dest,size,digest):
    h=hashlib.sha256()
    with dest.open('xb') as fp:
        while chunk:=stream.read(1<<20):
            size-=len(chunk)
            if size<0:
                raise ValueError('Tamanho inesperado do cliente BR.')
            h.update(chunk)
            fp.write(chunk)
    if size or h.hexdigest()!=digest:
        raise ValueError('O arquivo do cliente BR diverge da versão verificada.')


def prepare_vendor(folder):
    from urllib.request import Request,urlopen
    from zipfile import ZipFile
    archive=folder/'BR.zip'
    with urlopen(Request(CLIENT_URL,headers={'User-Agent':'S1-Luna/1.4.5'}),timeout=90) as response:
        if response.geturl()!=CLIENT_URL:
            raise ValueError('Origem do cliente BR alterada.')
        verified_copy(response,archive,160227359,CLIENT_ZIP)
    dest=folder/'Naruto Online_pt_v3.4.7.0.exe'
    with ZipFile(archive) as z:
        if z.namelist()!=[dest.name]:
            raise ValueError('Conteúdo inesperado na distribuição do cliente BR.')
        with z.open(dest.name) as stream:
            verified_copy(stream,dest,160429760,CLIENT_EXE)
    return dest


def ensure_runtime(root, source=None):
    target = root / 'NarutoOnline_Game'
    if target.exists():
        return
    client=client_folder(source)
    if not client:
        raise ValueError('Cliente BR não encontrado. Escolha a pasta do cliente BR no assistente.')
    with TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp) / target.name
        for name in RUNTIME:
            file = client / name
            if file.is_file():
                (stage/name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(file, stage/name)
        stage.rename(target)


def validate(path, data):
    if not data or data[:128].lstrip().lower().startswith((b'<!doctype html', b'<html')):
        raise ValueError('Resposta inválida do servidor de conteúdo')
    headers = {'.png': (b'\x89PNG\r\n\x1a\n',), '.jpg': (b'\xff\xd8',),
               '.swf': (b'CWS', b'FWS', b'ZWS')}
    if path.suffix in headers and not data.startswith(headers[path.suffix]):
        raise ValueError('Formato inesperado de ' + path.name)
    if path.suffix == '.xml' and path.parent.name != 'archives':
        xml = data if data.startswith((b'<', b'\xef\xbb\xbf')) else zlib.decompress(data)
        if ET.fromstring(xml).tag.lower() == 'html':
            raise ValueError('Página HTML em vez de XML')


class ClientCache:
    def __init__(self, root):
        self.root = root / 'cdn_full'
        self.root.mkdir(exist_ok=True)
        self.fence = self.root.resolve(strict=True)
        if self.fence.parent != root.resolve(strict=True):
            raise ValueError('A pasta cdn_full não pode redirecionar para outra instalação.')
        self.locks = [threading.Lock() for _ in range(64)]
        self.slots = threading.BoundedSemaphore(6)
        self.offline_until = {}

    def download(self, key):
        with closing(HTTPSConnection(HOST, timeout=15)) as connection:
            connection.request('GET', '/' + quote(key, safe='/'), headers={
                'User-Agent': 'S1-Luna/1.4.5 (Windows; installer)', 'Accept-Encoding': 'identity'})
            response = connection.getresponse()
            if response.status != 200:
                raise ValueError(f'HTTP {response.status}: {key}')
            size = response.length
            data = response.read(LIMIT + 1)
            if len(data) > LIMIT or (size is not None and len(data) != size):
                raise ValueError('Tamanho de arquivo inválido')
            return data

    def ensure(self, path):
        key = path.relative_to(self.root).as_posix()
        if path.suffix.lower() not in ALLOWED or '..' in path.parts:
            raise ValueError('Caminho de conteúdo recusado: ' + key)
        with self.locks[hash(key) % len(self.locks)]:
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.parent.resolve(strict=True).is_relative_to(self.fence) or path.is_symlink():
                raise ValueError('Destino fora da pasta cdn_full: ' + key)
            if path.is_file() and path.stat().st_size:
                return path
            if path.exists():
                raise ValueError('Arquivo local vazio ou inválido: ' + key)
            if self.offline_until.get(key, 0) > time.monotonic():
                raise ValueError('Recurso temporariamente indisponível: ' + key)
            with self.slots:
                for attempt in range(3):
                    try:
                        data = self.download(key)
                        validate(path, data)
                        break
                    except (HTTPException, OSError, ValueError, ET.ParseError, zlib.error) as exc:
                        if attempt == 2 or str(exc).startswith(('HTTP 403:', 'HTTP 404:')):
                            self.offline_until[key] = time.monotonic() + 30
                            raise ValueError(f'{key}: {exc}') from exc
                        time.sleep(0.5 * (attempt + 1))
            with NamedTemporaryFile(dir=path.parent, delete=False, suffix='.part') as temp:
                partial = Path(temp.name)
                try:
                    temp.write(data)
                    temp.close()
                    if not path.exists():
                        partial.rename(path)
                finally:
                    temp.close()
                    partial.unlink(missing_ok=True)
        return path


class IndexedResources(dict):
    """Do not fetch on ordinary lookups: the creator enumerates thousands of icons."""
    def __init__(self, root):
        super().__init__()
        self.cache = ClientCache(root) if (root / MARKER).is_file() else None

    def fetch(self, key):
        path = self.get(key)
        if self.cache and path and path.is_relative_to(self.cache.root) and not path.is_file():
            self.cache.ensure(path)
        return path

    def warm_library(self, stop):
        """Resume the installer's optional preload without blocking scene requests."""
        if not self.cache:
            return
        marker=self.cache.root.parent/PREFETCH
        if not marker.is_file():
            return
        # Re-read the pinned index. Neither mod paths nor user requests supply keys.
        missing=0
        done=0
        failures=0
        for tag,name,*_ in ReferenceReader(marker.parent/'resource.cfg').entries():
            if stop.is_set():
                return
            path=self.cache.root/tag/name
            if path.suffix.lower() not in ALLOWED or path.is_file():
                continue
            if shutil.disk_usage(self.cache.root).free < 2*1024**3+LIMIT:
                print('[resources] Pré-carga pausada por falta de espaço.',flush=True)
                return
            try:
                self.cache.ensure(path)
            except (OSError,ValueError):
                missing+=1
                failures+=1
                if failures>=12:
                    print('[resources] Pré-carga adiada após falhas consecutivas.',flush=True)
                    return
            else:
                done+=1
                failures=0
        if not missing:
            marker.unlink(missing_ok=True)
        print(f'[resources] Pré-carga concluída. Baixados {done}, pendentes {missing}.',flush=True)


def prepare_base(root, source=None):
    root.mkdir(exist_ok=True, parents=True)
    index = root / 'resource.cfg'
    if not index.exists():
        packaged = BASE.parent / 'resource.cfg'
        if hashlib.sha256(packaged.read_bytes()).hexdigest() != SHA256:
            raise ValueError('Índice do instalador incompatível.')
        with TemporaryDirectory(dir=root) as folder:
            temp = Path(folder)/index.name
            shutil.copyfile(packaged, temp)
            temp.rename(index)
    entries = {name: tag + '/' + name for tag, name, *_ in ReferenceReader(index).entries()}
    ensure_runtime(root, source)
    config = json.loads((BASE / 'local_world.json').read_text('utf8'))
    required = {v.removeprefix('../cdn_full/') for v in config.values()
                if isinstance(v, str) and v.startswith('../cdn_full/')}
    required.update(entries[k] for k in (
        'entry.swf', 'assets/login/background.jpg', 'assets/user/ninja/ninjaBigImg/11000251.png',
        'flash/core/naruto.core.swf', 'flash/core/LoginConfig.xml', 'flash/core/PluginConfig.xml',
        'config/role/npc/scene/npccfg_scene2015001.xml', 'config/bag/conf/GemItemCFG.xml',
        'config/battle/ScenePicture.xml', 'config/tabard/FashionConfigCFG.xml',
        'config/cardPackage/CardPackageConfig.xml', 'config/cardPackage/CardConfig.xml',
        'config/battleFrameData/skill_frame.xml', 'config/exam/conf/ExamConfCFG.xml'))
    if not required.issubset(set(entries.values())):
        raise ValueError('O índice não corresponde aos catálogos do S1.')
    cache = ClientCache(root)
    def fetch(key):
        try:
            cache.ensure(cache.root / key)
        except (OSError, ValueError) as error:
            return str(error)
    with ThreadPoolExecutor(max_workers=5) as pool:
        errors = list(filter(None, pool.map(fetch, sorted(required))))
        if errors:
            raise ValueError(f'Faltam {len(errors)} arquivos. Verifique a internet e tente novamente.\n' + '\n'.join(errors[:3]))
        villages=tuple(f'assets/scene/map/{n}/' for n in (10054,10055,10056,10057,30007,300140))
        extra = [key for name, key in entries.items() if
                 name.startswith(('flash/core/', 'config/throughTheBeast/', 'flash/varietyShop/',
                                  'config/varietyShop/', 'flash/welfare/', *villages))
                 and name.endswith(('.png', '.jpg', '.swf', '.xml', '.cfg', '.map'))]
        for i in range(1, 6):
            role = f'10000{i}01'
            for pattern in ('assets/user/ninja/ninjaBigImg/trim/{}.png',
                            'assets/battle/role/head_110_100/{}.png',
                            'assets/role/npc/scene/npcres/{}_outdoor.swf',
                            'assets/battle/role/left/{}.swf', 'assets/user/ninja/ninjaImg/{}.swf'):
                if pattern.format(role) in entries:
                    extra.append(entries[pattern.format(role)])
        extra.extend(entries[name] for name in ('flash/register/RegisterUI.swf', 'flash/login/LoginPlugin.swf',
            'assets/battle/scene/30104.jpg', 'assets/battle/scene/300313.jpg', 'flash/task/openuiConfig.xml',
            'flash/ninja/ui.ninjaSystem.UpgradeAwake.swf', 'config/newplot/10105.xml',
            'config/newplot/10108.xml', 'config/newplot/10109.xml') if name in entries)
        for error in filter(None, pool.map(fetch, extra)):
            print('Opcional:', error)
    marker = root / MARKER
    if not marker.exists():
        marker.touch(exist_ok=False)
    print(f'{len(required)} recursos iniciais disponíveis.')
