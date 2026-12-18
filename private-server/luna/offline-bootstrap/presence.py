"""Opt-in HTTPS presence for Luna. Never transfers the save, inventory or login."""
import json
from pathlib import Path
import re
import secrets
import threading
import time
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

from local_protocol import MAIN_IDS, blob, number


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def valid_peer(p, scene):
    if not isinstance(p,dict) or not isinstance(p.get('name'),str):
        return False
    limits = {'id':(2,2147483647),'category':(1,5),'level':(1,200),
              'x':(0,65535),'y':(0,65535),'scene':(scene,scene)}
    return (bool(p['name'].strip()) and bool(re.fullmatch(r'[A-Za-zÀ-ÖØ-öø-ÿ0-9 _.-]{1,24}',p['name']))
            and all(type(p.get(k)) is int and a<=p[k]<=b for k,(a,b) in limits.items()))


def show(p, kind=1):
    key = number(1,p['id']) + number(2,1) + number(3,1)
    ninja = MAIN_IDS[p['category'] - 1]
    point = number(1,p['x']) + number(2,p['y'])
    return (blob(1,key) + number(2,ninja) + number(3,kind) + blob(4,point)
            + blob(5,p['name']) + number(6,0) + number(7,0) + number(8,p['level'])
            + blob(10,b'') + number(12,ninja))


def patrol(game,session,scene,now):
    """Scene-only actors. Never upload synthetic identities or count them as players."""
    if session.get('bot_scene')!=scene:
        state=game.world()
        session.update(bot_scene=scene,bot_routes=[])
        if state.get('dungeon') or state['scene']!=scene:
            return {}
        nav=game.world_data().navigation(scene)
        x,y=state['x'],state['y']
        # Both endpoints and the full path must be on the walkable grid.
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
            for dist in (225,160,96):
                route=[(x+dx*step,y+dy*step//2) for step in range(dist-48,dist+49,24)]
                try:
                    nav.validate_route(route)
                except ValueError:
                    continue
                session['bot_routes'].append(route+route[-2:0:-1])
                break
            if len(session['bot_routes'])==3:
                break
    actors={}
    for index,route in enumerate(session['bot_routes']):
        at=(int(now//6)+index*2)%len(route)
        x,y=route[at]
        uid=2147483647-index
        actors[uid]=dict(id=uid,category=(3,4,1)[index],name=('Bot Lua','Bot Vale','Bot Sol')[index],
                         level=(23,35,28)[index],x=x,y=y,scene=scene)
    return actors


class Presence:
    def __init__(self, protocol, endpoint, diagnostics):
        url = urlsplit(endpoint)
        if (url.scheme != 'https' or not url.hostname or url.username or url.password
                or url.path not in ('','/') or url.query or url.fragment or url.port not in (None,443)):
            raise ValueError('O endereço do Luna deve ser uma origem HTTPS sem caminho.')
        self.url = endpoint.rstrip('/') + '/v1/presence'
        self.game, self.diag = protocol, diagnostics
        self.lock = threading.Lock()
        self.closed = threading.Event()
        self.last_play = None
        self.announced = False
        self.received = None
        self.peers = {}
        path = protocol.path.with_name('luna.key')
        if not path.exists():
            with path.open('x',encoding='ascii') as f:
                f.write(secrets.token_hex(32))
        self.key = path.read_text(encoding='ascii').strip()
        if not re.fullmatch('[0-9a-f]{64}',self.key):
            raise ValueError('Identidade do Luna inválida.')
        self.thread = threading.Thread(target=self.run,daemon=True)

    def exchange(self):
        state = self.game.world()
        name, category, _ = self.game.character()
        scene = state['scene']
        payload = dict(name=name,category=category,**{k:state[k] for k in ('scene','level','x','y')})
        if not valid_peer(dict(payload,id=2),scene):
            raise ValueError('Nome ou posição incompatível com o Luna.')
        req = Request(self.url, data=json.dumps(payload).encode(), headers={
            'User-Agent':'Luna-S1/1.0 (+https://github.com/W1CAPITAL/Better-Naruto-Online)',
            'Content-Type':'application/json', 'Authorization':'Bearer ' + self.key})
        with build_opener(NoRedirect()).open(req, timeout=5) as f:
            raw = f.read(32769)
            if len(raw) > 32768:
                raise ValueError('Resposta do Luna muito grande.')
            data = json.loads(raw)
        if data.get('server') != 1 or not isinstance(data.get('players'),list) or len(data['players'])>24:
            raise ValueError('Lista de presença inválida.')
        peers = {}
        nav = self.game.world_data().navigation(scene)
        for peer in data['players']:
            if not valid_peer(peer,scene):
                continue
            try:
                nav.validate_route([(peer['x'],peer['y'])])
            except ValueError:
                continue
            peers[peer['id']] = peer
        with self.lock:
            self.received = time.monotonic()
            self.peers = peers
        if not self.announced:
            print('[luna] S1 conectado por HTTPS.', flush=True)
            self.announced = True

    def run(self):
        errors = 0
        while not self.closed.wait(1):
            if self.last_play is None or time.monotonic() - self.last_play > 45:
                continue
            try:
                self.exchange()
                errors = 0
            except Exception as error:
                errors += 1
                self.diag.issue('luna_network',reason=type(error).__name__,attempt=errors,status=getattr(error,'code',None))
                if errors >= 3:
                    self.diag.issue('luna_offline',reason='Conexão pausada até reabrir o cliente.')
                    return
            if self.closed.wait(24 if not errors else 15*errors):
                return

    def visible(self, scene):
        with self.lock:
            if self.received is None or time.monotonic() - self.received >= 40:
                return {}
            return {k:v for k,v in self.peers.items() if v['scene'] == scene}

    def update(self, session, scene, initial=False):
        self.last_play = time.monotonic()
        current = self.visible(scene)
        if getattr(self.game,'patrol_enabled',False) and len(current)<3:
            try:
                for uid,actor in patrol(self.game,session,scene,self.last_play).items():
                    if len(current)>=3:
                        break
                    current.setdefault(uid,actor)
            except (OSError,ValueError):
                session.update(bot_scene=scene,bot_routes=[])
        old = {} if initial or session.get('luna_scene') != scene else session.get('luna_seen',{})
        session.update(luna_seen=current,luna_scene=scene)
        changes = [show(old[k],2) for k in old.keys()-current.keys()]
        for key,peer in current.items():
            if key not in old:
                changes.append(show(peer))
            elif old[key] != peer:
                changes.append(show(peer,4))
        return changes

