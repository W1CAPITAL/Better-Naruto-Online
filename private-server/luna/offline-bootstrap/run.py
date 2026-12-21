"""Launch the downloaded Flash entry against an isolated local resource server."""

import argparse
import queue
import secrets
import os
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from resource_index import ReferenceReader
from luna_resources import IndexedResources
import json
import lzma
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import threading
from urllib.parse import unquote, urlsplit, urlencode
import xml.etree.ElementTree as ET
import zlib

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent


def normalize_swf(source):
    """Convert the module header using BNO play/androidwork/PlayModule.java."""
    if source[:8] != b'ZWS\x00\xff\xff\xff\xff':
        return source
    if not 29 <= len(source) <= 32 * 1024 * 1024:
        raise ValueError('Tamanho de módulo legado inválido')
    swf = bytearray(len(source) - 11)
    for i in range(3):
        swf[i] = (source[8 + 4 * i] & 15) | ((source[10 + 4 * i] & 15) << 4)
    for i in range(5):
        swf[3 + i] = source[9 + 2 * i]
    swf[8:] = source[19:]
    for i in range(9, min(136, len(swf)), 2):
        swf[i] ^= 255
    if swf[:3] != b'ZWS' or swf[3] < 13:
        raise ValueError('Cabeçalho de módulo legado incompatível')
    if int.from_bytes(swf[8:12], 'little') != len(swf) - 17:
        raise ValueError('Comprimento compactado incompatível')
    size = int.from_bytes(swf[4:8], 'little')
    if not 8 <= size <= 64 * 1024 * 1024:
        raise ValueError('Comprimento expandido fora do limite')
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE, memlimit=128 * 1024 * 1024)
    data = decoder.decompress(bytes(swf[12:17]) + b'\xff' * 8 + swf[17:], max_length=size - 7)
    if len(data) != size - 8 or not decoder.eof or decoder.unused_data:
        raise ValueError('Módulo LZMA truncado ou com bytes excedentes')
    return b'FWS' + bytes(swf[3:8]) + data


def localize_swf(source):
    """Remove the observed zero-symbol external import from served SWFs.

    RegisterUI's ImportAssets2 tag requests res.huoying.qq.com/empty.swf even
    though its symbol count is zero. The Flash loader waits for that request
    before completing. No imported symbol is removed by this transformation.
    """
    source = normalize_swf(source)
    if source[:3] not in (b'FWS', b'CWS'):
        return source
    data = source[8:] if source[:3] == b'FWS' else zlib.decompress(source[8:])
    if not data or len(data) + 8 != int.from_bytes(source[4:8], 'little'):
        raise ValueError('Comprimento SWF inválido')
    position = (5 + 4 * (data[0] >> 3) + 7) // 8 + 4
    result = bytearray(data[:position])
    changed = False
    while position < len(data):
        start = position
        if len(data) - position < 2:
            raise ValueError('Cabeçalho de tag SWF truncado')
        tag_header = int.from_bytes(data[position:position + 2], 'little')
        position += 2
        tag, size = tag_header >> 6, tag_header & 63
        if size == 63:
            if len(data) - position < 4:
                raise ValueError('Tamanho de tag SWF truncado')
            size = int.from_bytes(data[position:position + 4], 'little')
            position += 4
        if size > len(data) - position:
            raise ValueError('Conteúdo de tag SWF truncado')
        payload = data[position:position + size]
        position += size
        remove = False
        if tag in (57, 71) and b'\0' in payload:
            end = payload.index(0)
            count_position = end + 1 + (2 if tag == 71 else 0)
            remove = (payload[:end] in (b'http://res.huoying.qq.com/empty.swf',
                                       b'https://res.huoying.qq.com/empty.swf')
                      and payload[count_position:] == b'\0\0')
        if remove:
            changed = True
        else:
            result.extend(data[start:position])
    if not changed:
        return source
    return b'FWS' + source[3:4] + struct.pack('<I', len(result) + 8) + result


def local_login_config(data, origin, game_port=11002):
    document = ET.fromstring(zlib.decompress(data))
    login = document.find('LoginInfo')
    if login is not None:
        login.attrib.update(id='1', uin='1', useLocalResources='1')
    respath = document.find('localResPath')
    if respath is not None:
        respath.attrib.update(resPathCfg=origin, resPathAssets=origin)
    for link in list(document.findall('LinkInfo')):
        document.remove(link)
    ET.SubElement(document, 'LinkInfo', id='1', name='S1 Luna', ip='127.0.0.1', res=origin, prot=str(game_port))
    return zlib.compress(ET.tostring(document, encoding='utf-8'))


def load_resources(visual_manifests=None):
    source = ROOT / 'resource.cfg'
    resources = IndexedResources(ROOT)
    for tag, name, *_ in ReferenceReader(source).entries():
        path = ROOT / 'cdn_full' / tag / name
        resources['/' + tag + '/' + name] = path
        resources['/' + name] = path
    # Same property taxonomy, requested under a legacy path by the crew window.
    if '/flash/ninja/defConfig.xml' in resources:
        resources.setdefault('/assets/user/ninja/propertyIcon/defConfig.xml', resources['/flash/ninja/defConfig.xml'])
    # The rabbit stage ships its own thumbnail under the preview directory.
    preview=resources.get('/assets/dungeon/previewDungeonIcon/2001.png')
    if preview:
        resources.setdefault('/assets/dungeon/dungeonImg/2001.png',preview)
    resources['/resource.cfg'] = source
    for activity in (820011,820012,820013):
        banner=BASE/f'LunaEvent{activity}.png'
        key=f'/assets/operatingActivity/tempTask/{activity}.png'
        if banner.is_file():
            for alias in [k for k in resources if k.endswith(key)]:
                resources[alias]=banner
    from visual_packs import apply_manifest
    if visual_manifests is None:
        visual_manifests=[ROOT.parent/'BNO'/'manifest.json',ROOT/'visual-mods'/'manifest.json']
    for manifest in visual_manifests:
        try:
            accepted,rejected=apply_manifest(resources,manifest)
        except (OSError,ValueError,AttributeError) as error:
            print(f'[visuais] {manifest.name}: {type(error).__name__}. Catálogo base em uso.',flush=True)
        else:
            if accepted or rejected:
                print(f'[visuais] {accepted} locais aplicados e {rejected} indisponíveis ou incompatíveis.',flush=True)
    return resources


def make_server(resources, port, game_port=11002, diagnostics=None, game=None, account=None, media=None):
    @lru_cache(maxsize=32)
    def small_module(file):
        return localize_swf(file.read_bytes())

    @lru_cache(maxsize=8)
    def actor(path, file):
        data = small_module(file) if file.stat().st_size < 524288 else localize_swf(file.read_bytes())
        return media.sprites(path,data)
    lock = threading.Lock()
    log_path = BASE / 'requests.jsonl'

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        protocol_version = 'HTTP/1.1'

        def setup(self):
            super().setup()
            self.connection.settimeout(20)

        def handle(self):
            try:
                super().handle()
            except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
                # CEF may close an idle keep-alive socket between requests.
                self.close_connection=True

        def do_POST(self):
            from luna_menu import post
            post(self,game)

        def do_GET(self):
            path = unquote(urlsplit(self.path).path)
            head=False
            if path == '/status':
                report = diagnostics.report() if diagnostics else {'error':'Monitor de sessão indisponível.'}
                payload = json.dumps(report, ensure_ascii=False, indent=2).encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type','application/json; charset=utf-8')
                self.send_header('Content-Length', str(len(payload)))
                self.send_header('Cache-Control','no-store')
                self.end_headers()
                self.wfile.write(payload)
                return
            if path == '/':
                origin = f'http://127.0.0.1:{self.server.server_port}/'
                params = urlencode(dict(zone_id='1', ip='127.0.0.1', port=str(self.server.game_port),
                                        host=origin, baseURL=origin, source='local', via='local'))
                data = (b'<!doctype html><html><head><meta charset="utf-8"><title>BNO local bootstrap</title>'
                        b'<style>html,body{margin:0;height:100%;overflow:hidden;background:#111}object{display:block;width:100%;height:100%}</style>'
                        b'<script>function getUin(){return "1";}function oss_report(){}function debugInstall(){}'
                        b'function reLoginGame(){window.setTimeout(function(){location.reload()},100);}'
                        b'function clientReport(){console.log("clientReport "+JSON.stringify(Array.prototype.slice.call(arguments)));}'
                        b'function getCookie(name){return (name==="skey" || name==="seperate_skey") ? '
                        + json.dumps(getattr(self.server, 'local_token', '')).encode('ascii') + b' : "";}</script>'
                        b'</head><body><object id="lunaGame" name="lunaGame" type="application/x-shockwave-flash" data="/entry.swf">'
                        b'<param name="movie" value="/entry.swf"><param name="allowScriptAccess" value="sameDomain">'
                        b'<param name="flashvars" value="' + params.encode('ascii') + b'">'
                        b'<param name="allowFullScreen" value="true"><param name="wmode" value="opaque">'
                        b'<p>O plugin Flash deve estar disponivel no cliente local.</p></object></body></html>')
                if game is not None:
                    from luna_panel import render
                    body=render(self.server.panel_key,getattr(game.protocol,'content',{}))
                    data=data.replace(b'</body>',body+b'</body>')
                mime = 'text/html; charset=utf-8'
            elif path.startswith('/announcement/') and path.endswith('.txt') and game:
                from village import event_notice
                data=event_notice(game.protocol.world())
                mime='text/plain; charset=utf-8'
            elif path in ('/luna/garden.jpg','/luna/moon.png','/luna/onsen.jpg','/luna/resort.png'):
                data=(BASE/({'garden.jpg':'Garden.jpg','moon.png':'Luna.png','onsen.jpg':'Onsen.jpg',
                             'resort.png':'ZeroResort.png'}[path.split('/')[-1]])).read_bytes()
                mime='image/jpeg' if path.endswith('.jpg') else 'image/png'
            elif path=='/luna/notice' and game:
                import time
                notice=getattr(game.protocol,'action_notice',None)
                data=json.dumps(dict(map=getattr(game.protocol,'map_controls',False),
                    combat=getattr(game.protocol,'battle_hud',None),
                    action=notice if notice and time.monotonic()-notice[0]<1.3 else None)).encode()
                mime='application/json'
            elif path == '/crossdomain.xml':
                data = b'<cross-domain-policy><allow-access-from domain="127.0.0.1" /></cross-domain-policy>'
                mime = 'text/xml'
            else:
                # CommonItemCFG uses a shared sprite for Pacote de Força.
                # Some views request the item ID instead of the sprite ID.
                if path.endswith('/assets/bag/item/10191137.png') and path not in resources:
                    path='/assets/bag/item/10100040.png'
                file = resources.get(path)
                character_asset=game is not None and any(part in path for part in ('/10000','/1310020','/1310180'))
                head=character_asset and path.endswith('.png')
                custom=None
                if head:
                    from creator_dialog import portrait_for
                    try:
                        custom=portrait_for(game.protocol,path)
                    except (ValueError, OSError, subprocess.SubprocessError) as error:
                        print('[creator] retrato original',type(error).__name__,flush=True)
                if not custom and media:
                    custom=media.asset(path)
                if not custom and game is not None and '/assets/scene/map/' in path:
                    regions=getattr(game.protocol,'regions',None)
                    if regions:
                        custom=regions.asset(path[path.index('/assets/'):])
                if not custom and isinstance(resources, IndexedResources):
                    try:
                        resources.fetch(path)
                    except (ValueError, OSError) as exc:
                        print('[cdn]', exc, flush=True)
                if not custom and (file is None or not file.is_file()) and any('/assets/battle/role/'+k+'/' in path for k in ('head_110_100','head_45_45')):
                    # Some NPCs ship only a widescreen portrait. Preserve the actor ID.
                    name=path.rsplit('/',1)[-1]
                    for size in ('head_110_100','head_45_45','head_176_68'):
                        key='/assets/battle/role/'+size+'/'+name
                        try:
                            alternate=resources.fetch(key) if isinstance(resources, IndexedResources) else resources.get(key)
                        except (OSError, ValueError):
                            continue
                        if alternate and alternate.is_file():
                            file=alternate
                            break
                if not custom and (file is None or not file.is_file()):
                    self.record(path, 404)
                    self.send_error(404, 'Recurso ausente no catalogo local')
                    return
                if file.name.startswith('LunaEvent') and '/assets/operatingActivity/tempTask/' in path:
                    from creator_dialog import event_texture
                    icon=None
                    if file.stem=='LunaEvent820011':
                        key='/assets/battle/role/head_110_100/11008561.png'
                        try:
                            icon=resources.fetch(key) if isinstance(resources, IndexedResources) else resources.get(key)
                        except (OSError,ValueError):
                            print('[events] retrato indisponível',flush=True)
                    try:
                        data=event_texture(file,icon)
                    except (OSError,ValueError,subprocess.SubprocessError) as error:
                        print('[events]',type(error).__name__,flush=True)
                        self.send_error(503,'Cabecalho indisponivel')
                        return
                elif custom:
                    data=custom
                elif file.suffix.lower() == '.swf':
                    if media and '/assets/' in path:
                        data = actor(path,file)
                    else:
                        data = small_module(file) if file.stat().st_size < 524288 else localize_swf(file.read_bytes())
                    if character_asset:
                        from zero_four import render
                        try:
                            data=render(game.protocol,path,data)
                            if '/10000' in path and '/assets/battle/role/left/' in path and file.stem.isdecimal():
                                from battle_motion import serve
                                data=serve(game.protocol,int(file.stem),data)
                        except (ValueError,IndexError,KeyError,OSError,StopIteration,ET.ParseError,
                                struct.error,zlib.error,subprocess.SubprocessError) as error:
                            if diagnostics:
                                diagnostics.issue('avatar_error',path=path[:240],error=type(error).__name__)
                            print('[creator] animação original',path,type(error).__name__,flush=True)
                    if path.endswith('/flash/vip/VIPPlugin.swf'):
                        from benefits import reward_art
                        sprite=resources.get('/assets/user/ninja/ninjaBigImg/11000251.png')
                        if sprite and sprite.is_file():
                            data=reward_art(data,sprite.read_bytes())
                else:
                    data = file.read_bytes()
                if path.endswith(('/config/task/TaskTransferCFG.cfg','/config/task/TaskTransferCFG.xml',
                                  '/config/reward/RewardItemTransferCFG.cfg','/config/reward/RewardItemTransferCFG.xml')):
                    from journey import served
                    data=served(file.name,data)
                if game is not None and path.endswith('/flash/hud/HudPlugin.swf'):
                    from luna_hud import plugin
                    data=plugin(data)
                if game is not None and path.endswith('/flash/hud/menusCfg.xml'):
                    from luna_hud import menus
                    data=menus(data)
                if game is not None and path.endswith('/flash/archives/item1.pkg'):
                    from luna_hud import archive
                    data=archive(data)
                if path.endswith(('/config/role/npc/scene/npccfg_scene2015007.xml',
                                  '/config/role/npc/scene/npccfg_scene2009001.xml')):
                    from world_data import field_xml
                    data=field_xml(int(file.stem.removeprefix('npccfg_scene')),data)
                if path.endswith(('/config/springBath/SpringBathEffectConfigCFG.xml','/config/springBath/SpringBathEffectConfigCFG.cfg')):
                    from garden import bath_config
                    data=bath_config(data,path.endswith('.cfg'))
                if path.endswith('/flash/task/openuiConfig.xml'):
                    from luna_menu import merchant_links
                    data=merchant_links(data)
                if path.endswith('/flash/core/LoginConfig.xml'):
                    data = local_login_config(data, f'http://127.0.0.1:{self.server.server_port}', self.server.game_port)
                mime = {'.swf':'application/x-shockwave-flash','.mp3':'audio/mpeg','.flv':'video/x-flv',
                        '.f4v':'video/mp4'}.get(Path(path).suffix,'application/octet-stream')
                if path.endswith(('.jpg','.png')):
                    mime = 'image/png' if data.startswith(b'\x89PNG') else 'image/jpeg'
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(data)))
            static = path not in ('/', '/crossdomain.xml','/luna/notice') and not path.endswith(('LoginConfig.xml','menusCfg.xml','HudPlugin.swf','/flash/archives/item1.pkg')) and '/assets/scene/map/' not in path
            self.send_header('Cache-Control','private, max-age=600' if static and not path.startswith('/announcement/') and '/tempTask/' not in path and not head and not path.endswith('.swf') else 'no-store')
            self.end_headers()
            try:
                self.wfile.write(data)
            except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
                return
            self.record(path, 200)

        def record(self, path, status):
            if status >= 400 and diagnostics:
                diagnostics.issue('asset_error', path=path[:240], status=status)
            if status < 400:
                return
            with lock:
                with log_path.open('a', encoding='utf-8') as log:
                    log.write(json.dumps({'path': path, 'status': status}, ensure_ascii=False) + '\n')
            print(f'{status} {path}', flush=True)

    class ResourceServer(ThreadingHTTPServer):
        request_queue_size = 96
    server = ResourceServer(('127.0.0.1', port), Handler)
    server.daemon_threads = True
    server.menu_key=secrets.token_hex(32)
    server.panel_key=secrets.token_hex(32)
    if game:
        game.protocol.menu_requests=queue.Queue(maxsize=5)
    server.game_port = game_port
    return server


def check_installation():
    from bno_media import Media, BadZipFile
    try:
        media = Media()
        try:
            if not media.actors or not media.asset('/assets/sound/scene/SE/rpg00.mp3'):
                raise ValueError('Faltam sprites ou áudio')
        finally:
            media.close()
    except (OSError, ValueError, BadZipFile) as error:
        print(f'Biblioteca BNO ausente ou incompleta: {error}',file=sys.stderr)
        return 1
    config = json.loads((BASE / 'local_world.json').read_text(encoding='utf-8'))
    required = [BASE / value for value in config.values()
                if isinstance(value, str) and value.startswith('../cdn_full/')]
    required.extend(ROOT / 'NarutoOnline_Game' / filename for filename in (
        'CefSharp.dll', 'CefSharp.Core.dll', 'CefSharp.WinForms.dll',
        'CefSharp.BrowserSubprocess.exe', 'Plugins/pepflashplayer32.dll',
        'Naruto Online.exe.config', 'libcef.dll'))
    required.append(Path('C:/Windows/Microsoft.NET/Framework/v4.0.30319/csc.exe'))
    try:
        resources = load_resources()
        required.append(resources['/entry.swf'])
    except (KeyError, OSError, ValueError, lzma.LZMAError) as error:
        print(f'Índice local incompatível. {error}', file=sys.stderr)
        return 1
    missing = [str(path) for path in required if not path.is_file()]
    for filename in missing:
        print(f'Ausente — {filename}', file=sys.stderr)
    print(f'{config["build"]} — {len(required)-len(missing)}/{len(required)} dependências básicas disponíveis.', file=sys.stderr)
    return int(bool(missing))


def build_host():
    game = ROOT / 'NarutoOnline_Game'
    compiler = Path('C:/Windows/Microsoft.NET/Framework/v4.0.30319/csc.exe')
    target = game / 'LunaS1Client.exe'
    source = BASE / 'OfflineClient.cs'
    hall = BASE / 'Hall.cs'
    garden = BASE / 'Garden.cs'
    icon = BASE / 'Luna.ico'
    if not target.exists() or target.stat().st_mtime < max(f.stat().st_mtime for f in (source,hall,icon,garden)):
        subprocess.run([str(compiler), '/nologo', '/target:winexe', '/codepage:65001', '/platform:x86',
                        '/win32icon:' + str(icon),
                        '/out:' + str(target), '/r:System.Windows.Forms.dll', '/r:System.Drawing.dll',
                        '/r:' + str(game / 'CefSharp.dll'), '/r:' + str(game / 'CefSharp.Core.dll'),
                        '/r:' + str(game / 'CefSharp.WinForms.dll'), '/r:System.Web.Extensions.dll',
                        '/nowarn:0649', str(source), str(hall),str(garden)], check=True)
        shutil.copyfile(game / 'Naruto Online.exe.config', game / 'LunaS1Client.exe.config')
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8767)
    parser.add_argument('--game-port', type=int, default=11002)
    parser.add_argument('--serve-only', action='store_true', help='Servir recursos sem abrir o cliente Flash')
    parser.add_argument('--diagnose', action='store_true', help='Capturar exceções da inicialização do Flash')
    parser.add_argument('--monitor', action='store_true', help='Capturar erros do cliente e do protocolo sem traçar a interface')
    parser.add_argument('--diagnose-loaders', action='store_true', help='Registrar módulos e erros nas cópias instrumentadas disponíveis em analysis')
    parser.add_argument('--luna-url', metavar='HTTPS_ORIGIN', help='Compartilhar nome, classe, nível, cena e posição com este Worker de presença. Desativado por padrão.')
    parser.add_argument('--visual-manifest',type=Path,action='append',
                        help='Manifesto local de mod visual do BNO. Pode ser repetido.')
    parser.add_argument('--check', action='store_true', help='Verificar catálogos e dependências do cliente, sem abrir o jogo.')
    args = parser.parse_args()
    if not (ROOT / 'resource.cfg').is_file():
        parser.error('Falta resource.cfg ao lado da pasta cdn_full.')
    if not (ROOT / 'cdn_full').is_dir():
        parser.error('Falta a pasta cdn_full.')
    if args.check:
        return check_installation()
    if args.luna_url and not args.serve_only and not os.environ.get('LUNA_RESTARTED'):
        import updater
        if args.luna_url == updater.ORIGIN and updater.check():
            return subprocess.call([sys.executable,'-B','-u',*sys.argv],env=dict(os.environ,LUNA_RESTARTED='1'))
    resources = load_resources(args.visual_manifest)
    if args.diagnose:
        resources['/game-entry.swf'] = resources['/entry.swf']
        resources['/entry.swf'] = BASE / 'analysis' / 'entry-wrapper.swf'
    if args.diagnose_loaders or args.monitor:
        for key in list(resources):
            if key.endswith('/flash/core/naruto.core.swf'):
                core = BASE / 'analysis' / 'core-diagnostic.swf'
                if core.is_file():
                    resources[key] = core
            for module, diagnostic in [('flash/archives/item2.pkg', 'server-archive-diagnostic.pkg'),
                                       ('flash/ninja/NinjaPlugin.swf', 'ninja-development.swf')]:
                candidate = BASE / 'analysis' / diagnostic
                if args.monitor and not args.diagnose_loaders and module.endswith('NinjaPlugin.swf'):
                    continue
                if key.endswith('/' + module) and candidate.is_file():
                    resources[key] = candidate
    account = None
    profile = None
    if args.luna_url:
        from accounts import prompt_account
        if (BASE / 'data' / 'claim-s1.key').is_file():
            account = prompt_account(args.luna_url)
        else:
            from accounts import authenticate
            from login_window import prompt
            try:
                account = prompt(args.luna_url,resources,authenticate)
            except (OSError,subprocess.CalledProcessError):
                account = prompt_account(args.luna_url)
        if not account:
            return 0
        new_main=account.row.get('save') is None and not account.row.get('claimed')
        profile = account.install(BASE / 'data', resources)
        if (new_main or getattr(account,'edit_main',False)) and not args.serve_only:
            from local_protocol import LocalProtocol
            from creator_dialog import choose
            from clan import configure
            hero=LocalProtocol(profile)
            hero.world_data().resources=resources
            try:
                selection=choose(hero)
                if selection:
                    configure(hero,*selection)
                    account.flush()
            except (ValueError,OSError,subprocess.SubprocessError) as error:
                print('[creator] Reabra por Trocar classe.',type(error).__name__,flush=True)
    from bno_media import Media
    from contextlib import closing
    library = Media()
    host = None if args.serve_only else build_host()
    try:
        from game_server import GameServer
        game = GameServer(host='127.0.0.1', port=args.game_port, log_path=BASE / 'game.log.jsonl', endpoint=args.luna_url, profile=profile)
        if account:
            import updater
            from realm_content import catalog,Regions
            game.protocol.content=catalog()
            game.protocol.online_battles = account.origin == updater.ORIGIN
            game.protocol.regions=Regions(resources,game.protocol.content)
            game.protocol.account = account
            game.protocol.presence.key = account.token
            account.presence = game.protocol.presence
        game.protocol.creator_enabled = not args.serve_only
        game.protocol.patrol_enabled = bool(account)
        game.protocol.world_data().resources = resources
        game.protocol.preload()
        def warm():
            try:
                import battle_motion, packs, luna_menu
                if game.protocol.character():
                    battle_motion.preload(game.protocol)
                    packs.recruits(game.protocol)
                    packs.recruit_cost(game.protocol,20400002)
                    luna_menu.traits(game.protocol)
            except (ValueError,IndexError,KeyError,OSError,StopIteration,ET.ParseError,
                    struct.error,zlib.error,subprocess.SubprocessError) as error:
                game.diagnostics.issue('preload_error',error=type(error).__name__)
        threading.Thread(target=warm,daemon=True).start()
        game.start()
        if account:
            account.start(game.diagnostics)
            if isinstance(resources,IndexedResources):
                threading.Thread(target=resources.warm_library,args=(account.stop,),
                                 name='luna-resource-cache',daemon=True).start()
    except Exception as e:
        library.close()
        print(f'[game] não iniciou listener 127.0.0.1:{args.game_port}: {e}', flush=True)
        return 1
    with closing(library) as media, make_server(resources, args.port, game_port=args.game_port, diagnostics=game.diagnostics, game=game, account=account, media=media) as server:
        server.local_token = game.protocol.token if game else ''
        if host is None:
            try:
                server.serve_forever()
            finally:
                if game: game.stop()
                if account: account.finish()
        else:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                from village import launcher_ready
                redeemed=bool(game.protocol.character() and launcher_ready(game.protocol.world()))
                env=dict(os.environ,LUNA_MENU_KEY=server.menu_key,LUNA_WELCOME_REDEEMED=str(int(redeemed)))
                return subprocess.call([str(host), f'http://127.0.0.1:{server.server_port}/'],cwd=host.parent,env=env)
            finally:
                server.shutdown()
                thread.join(timeout=5)
                if game: game.stop()
                if account: account.finish()


if __name__ == '__main__':
    sys.exit(main())
