"""Opt-in HTTPS presence for Luna. Never transfers the save, inventory or login."""
import json
from collections import deque
from pathlib import Path
import re
import secrets
import threading
import time
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

from local_protocol import MAIN_IDS, blob, number, fields, status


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


def show(p, kind=1, trail=None):
    key = number(1,p['id']) + number(2,1) + number(3,1)
    ninja = MAIN_IDS[p['category'] - 1]
    points = b''.join(blob(4,number(1,x)+number(2,y)) for x,y in (trail or [(p['x'],p['y'])]))
    return (blob(1,key) + number(2,ninja) + number(3,kind) + points
            + blob(5,p['name']) + number(6,0) + number(7,0) + number(8,p['level'])
            + blob(10,b'') + number(12,ninja))


def patrol_stops(world,scene,nav):
    # Group variants of the same NPC. Approach on a walkable tile, never on top.
    import math
    out={}
    for npc in world.npcs(scene):
        name=npc.get('name','').strip()
        if not name or npc.get('npcType')!='6' or name in out:
            continue
        try:
            x,y=map(int,npc['destPixelPoint'].split(','))
            a,b=map(math.floor,nav.grid((x,y)))
        except (KeyError,ValueError):
            continue
        for radius in (2,1,3,4,5,6):
            cell=next(((a+i,b+j) for i,j in ((radius,0),(0,radius),(-radius,0),(0,-radius))
                       if (a+i,b+j) in nav.walkable),None)
            if cell:
                out[name]=cell
                break
    return out


def itinerary(nav,start,stops,seed):
    """Visit distinct objectives. Bound search even on a disconnected map."""
    from heapq import heappop,heappush
    import random
    rng=random.Random(seed)
    def center(cell):
        a,b=cell
        return (round((nav.width+(a-b)*nav.tile_width)/2),
                round((a+b+1-nav.width/nav.tile_width)*nav.tile_height/2))
    def distance(p,q):
        return abs(p[0]-q[0])+abs(p[1]-q[1])
    def path(origin,goal):
        heap=[(0,0,origin)]
        cost={origin:0}
        prev={}
        while heap and len(cost)<3200:
            _,d,current=heappop(heap)
            if current==goal:
                route=[center(current)]
                while current in prev:
                    current=prev[current]
                    route.append(center(current))
                return list(reversed(route))
            if d!=cost[current]:
                continue
            a,b=current
            for cell in ((a+1,b),(a-1,b),(a,b+1),(a,b-1)):
                if cell in nav.walkable and d+1<cost.get(cell,10**9):
                    prev[cell]=current
                    cost[cell]=d+1
                    heappush(heap,(d+1+distance(cell,goal),d+1,cell))
        return []
    legs=[(center(start),'')]
    here=start
    remaining=list(stops.items())
    for _ in range(10):
        choices=sorted((distance(here,c),n,c) for n,c in remaining if distance(here,c)>=10)
        if not choices:
            break
        _,name,dest=rng.choice(choices[:6])
        remaining.remove((name,dest))
        points=path(here,dest)
        if not points:
            continue
        i=0
        while i<len(points)-1:
            for j in range(min(len(points)-1,i+24),i,-1):
                if distance(points[i],points[j])>650:
                    continue
                try:
                    nav.validate_route([points[i],points[j]])
                except ValueError:
                    continue
                legs.append((points[j],name if j==len(points)-1 else ''))
                i=j
                break
            else:
                return legs
        here=dest
        if sum(bool(job) for _,job in legs)>=4:
            break
    return legs


def patrol(game,session,scene,now):
    from pilots import PARTIES
    if session.get('bot_scene')!=scene:
        w=game.world()
        cache=session.setdefault('bot_regions',{})
        session.update(bot_scene=scene,bot_routes=[],bot_clock=[],bot_trips=[],bot_indices=[])
        if w.get('dungeon') or w['scene']!=scene:
            return {}
        if scene in cache:
            session.update(cache[scene])
        else:
            world=game.world_data()
            # Each party keeps its own circuit. An observer crossing a portal
            # does not move that party to the observer's new scene.
            regions=(2015001,2015002,2015003,2015007,2015011)
            indices=[i for i in range(len(PARTIES)) if scene==regions[i]]
            if not indices:
                return {}
            nav=world.navigation(scene)
            cells=sorted(nav.walkable)
            if not cells:
                return {}
            goals=patrol_stops(world,scene,nav)
            if len(goals)<10:
                goals.update({f'Patrulha {i}':cells[(scene+i*7919)%len(cells)] for i in range(32)})
            session['bot_goals']=goals
            routes=session['bot_routes']
            for i in range(45):
                start=cells[(scene+i*7919)%len(cells)]
                a,b=start
                x,y=(nav.width+(a-b)*nav.tile_width)/2,(a+b+1-nav.width/nav.tile_width)*nav.tile_height/2
                if any((x-r[0][0][0])**2+(y-r[0][0][1])**2<350**2 for r in routes):
                    continue
                route=itinerary(nav,start,goals,scene+i)
                if len(route)>1:
                    session['bot_indices'].append(indices[len(routes)])
                    routes.append(route)
                    session['bot_clock'].append(now+1+len(routes)*0.5)
                    session['bot_trips'].append(0)
                if len(routes)==len(indices):
                    break
            cache[scene]={key:session[key] for key in (
                'bot_indices','bot_goals','bot_routes','bot_clock','bot_trips')}
    actors={}
    for route_index,route in enumerate(session['bot_routes']):
        index=session['bot_indices'][route_index]
        name,category,level,_,_=PARTIES[index]
        if now>=session['bot_clock'][route_index]:
            (x,y),job=route[0]
            if job and hasattr(getattr(game,'presence',None),'arrivals'):
                game.presence.arrivals[index]=(scene,x,y,job)
            if len(route)==1:
                import math
                nav=game.world_data().navigation(scene)
                start=tuple(map(math.floor,nav.grid((x,y))))
                session['bot_trips'][route_index]+=1
                route[:]=itinerary(nav,start,session['bot_goals'],scene+index*71+session['bot_trips'][route_index])
            if len(route)>1:
                route.pop(0)
            (nx,ny),stop=route[0]
            travel=((x-nx)**2+(y-ny)**2)**0.5/180
            session['bot_clock'][route_index]=now+max(0.6,travel)+(3+index%3 if stop else 0)
        (x,y),_=route[0]
        uid=2147483647-index
        sheet=getattr(getattr(game,'presence',None),'sheets',{}).get(index,{})
        actors[uid]=dict(id=uid,category=category,name=name,level=sheet.get('level',level),x=x,y=y,scene=scene)
    return actors


def list_players(game,session,action,arg):
    from accounts import remote
    from guild import announcement
    if not game.presence or not game.account:
        raise ValueError('Entre no S1 para consultar os jogadores.')
    if arg and (not arg.isdecimal() or not 1<=int(arg)<=1000000):
        raise ValueError('Use '+action+' e o número da página.')
    page=int(arg or 1)
    if action=='/online':
        a=game.account
        data=remote(a.origin,'online',{'page':page},a.token)
        rows,total=data['players'],data['total']
        label='Outros jogadores online'
    else:
        if game.presence.directory_received is None:
            raise ValueError('Aguardando a lista do S1. Tente novamente em instantes.')
        people=sorted(game.presence.players().values(),key=lambda p:p['name'].casefold())
        rows,total=people[(page-1)*8:page*8],len(people)
        label='Outros personagens do S1'
    pages=max(1,(total+7)//8)
    if page>pages:
        raise ValueError(f'Última página disponível • {action} {pages}')
    more=f' • próxima {action} {page+1}' if page<pages else ''
    announcement(session,f'{label} • {total}{more}')
    for p in rows:
        if action=='/online':
            detail=(game.world_data().scene_names.get(p['scene']) or f"Mapa {p['scene']}") if p['scene'] else 'Em atividade'
        else:
            detail=f"Força {p['power']}" if p.get('power') else 'Força ainda não publicada'
        level=f" • Nv. {p['level']}" if p.get('level') else ''
        announcement(session,f"{p['name']}{level} • {detail}")


def inspect_actor(game,session,request):
    raw=request.get(1)
    if not isinstance(raw,bytes):
        raise ValueError('Escolha um personagem do mapa.')
    key=fields(raw)
    uid=key.get(1)
    peer=session.get('luna_seen',{}).get(uid)
    local=uid in session.get('local_actors',set())
    if not peer and type(uid) is int and game.presence:
        scene=game.world()['scene']
        peer=game.presence.visible(scene).get(uid)
        sheet=game.presence.sheets.get(2147483647-uid)
        if sheet and not peer and getattr(game,'patrol_enabled',False):
            peer=dict(sheet,scene=scene)
            local=True
    public=getattr(game.presence,'directory',{})
    record=public.get(uid) if type(uid) is int and isinstance(public,dict) else None
    if not peer and record:
        peer=dict(record,scene=game.world()['scene'],x=0,y=0)
    if (not peer or not valid_peer(peer,game.world()['scene']) or
            key!={1:uid,2:1,3:1} or peer['id']!=uid):
        raise ValueError('Personagem fora desta cena.')
    body=(status()+blob(2,raw)+blob(3,peer['name'])+number(7,peer['level'])
          +number(15,peer['category'])+number(16,0)+blob(18,b''))
    if not local:
        return body+number(13,record['power']) if record and record.get('power') else body
    # Generate the bot's own sheet. Never include the viewer's talents or inventory.
    pilot=getattr(game.presence,'parties',{}).get(2147483647-uid)
    if pilot:
        state=pilot.world()
        team=pilot.roster()
        row=team[0]
        hp=pilot.attributes(row,state)[0][0]
        power=sum(pilot.attributes(r,state)[1] for r in team)
        skills=pilot.current_skills(row[1],True,state)
        return (body+number(4,hp)+number(5,hp)+number(6,20)+
                b''.join(blob(8,pilot.ninja_info(r,state)) for r in team)+
                blob(9,pilot.formation_info(1,state,team))+number(10,skills[0])+number(11,skills[1])+
                b''.join(number(12,n) for n in skills[2:])+number(13,power)+number(14,0))
    role=MAIN_IDS[peer['category']-1]
    state=dict(level=peer['level'],exp=0)
    row=(0,role,peer['level'],0)
    stats,power=game.attributes(row,state)
    skills=game.current_skills(role,True,state)
    return (body+number(4,stats[0])+number(5,stats[0])+number(6,20)
            +blob(8,game.ninja_info(row,state))+blob(9,game.formation_info(1,state,[row]))
            +number(10,skills[0])+number(11,skills[1])+b''.join(number(12,s) for s in skills[2:])
            +number(13,power)+number(14,0))


def messages(service):
    from pilots import PARTIES
    while service.bulletins:
        index,text=service.bulletins.popleft()
        key=number(1,2147483647-index)+number(2,1)+number(3,1)
        yield number(1,9)+number(2,1)+blob(3,'[Patrulha] '+text)+blob(4,PARTIES[index][0])+blob(5,key)+blob(8,b'')+number(9,0)+number(12,0)


class Presence:
    def __init__(self, protocol, endpoint, diagnostics):
        self.sheets={}
        self.bulletins=deque(maxlen=12)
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
        self.actors={}
        self.directory={}
        self.directory_received=None
        self.changed=threading.Event()
        self.parties={}
        self.next_party=0
        self.arrivals={}
        path = protocol.path.with_name('luna.key')
        if not path.exists():
            with path.open('x',encoding='ascii') as f:
                f.write(secrets.token_hex(32))
        self.key = path.read_text(encoding='ascii').strip()
        if not re.fullmatch('[0-9a-f]{64}',self.key):
            raise ValueError('Identidade do Luna inválida.')
        self.thread = threading.Thread(target=self.run,daemon=True)

    def refresh_directory(self):
        from accounts import remote
        account=self.game.account
        after=0
        people={}
        while not self.closed.is_set():
            data=remote(account.origin,'players',{'after':after},account.token)
            rows=data.get('players')
            if not isinstance(rows,list) or len(rows)>100:
                raise ValueError('Lista de jogadores inválida.')
            for row in rows:
                if not isinstance(row,dict) or not valid_peer(dict(row,scene=1,x=0,y=0),1):
                    continue
                uid=row['id']
                if uid==account.row['id']+1 or uid<=after+1:
                    continue
                scene=row.get('scene')
                if scene is not None and (type(scene) is not int or not 1<=scene<=2147483647):
                    continue
                if any(type(row.get(k)) is not int or not lo<=row[k]<=hi
                       for k,lo,hi in [('exp',0,2147483647),('ninjas',1,129)]):
                    continue
                power=row.get('power')
                if power is not None and (type(power) is not int or not 1<=power<=2147483647):
                    continue
                people[uid]={k:row.get(k) for k in ('id','name','level','category','power','exp','ninjas','scene')}
            cursor=data.get('next')
            if type(cursor) is not int or cursor and (not after<cursor<2147483647 or not rows
                    or cursor+1!=rows[-1].get('id')):
                raise ValueError('Página de jogadores inválida.')
            if not cursor:
                with self.lock:
                    self.directory=people
                    self.directory_received=time.monotonic()
                return
            after=cursor

    def players(self):
        # The directory never supplies map coordinates or spawns an offline actor.
        with self.lock:
            now=time.monotonic()
            recent=self.directory_received is not None and now-self.directory_received<45
            people={uid:dict(p,scene=p['scene'] if recent else None) for uid,p in self.directory.items()}
            for uid,(seen,peer) in self.actors.items():
                if now-seen>=45:
                    continue
                if peer:
                    people.setdefault(uid,dict(power=None,exp=0,ninjas=None)).update(peer)
                elif uid in people and (not recent or seen>=self.directory_received):
                    people[uid]['scene']=None
            return people

    def exchange(self):
        state = self.game.world()
        if state.get('dungeon'):
            return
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
            if self.peers!=peers:
                self.changed.set()
            self.peers = peers
        if not self.announced:
            print('[luna] S1 conectado por HTTPS.', flush=True)
            self.announced = True

    def run(self):
        errors = 0
        next_exchange=next_list=next_actor=0
        while not self.closed.wait(1):
            now=time.monotonic()
            active=self.last_play is not None and now-self.last_play<=45
            if getattr(self.game,'account',None) and now>=next_list and (active or not next_list):
                next_list=now+25
                try:
                    self.refresh_directory()
                except Exception as error:
                    self.diag.issue('luna_players',reason=type(error).__name__)
            if not active:
                continue
            if now>=next_actor:
                next_actor=now+5
                try:
                    self.send_actor()
                except Exception as error:
                    self.diag.issue('luna_actor',reason=type(error).__name__)
            if now<next_exchange:
                continue
            try:
                self.exchange()
                errors = 0
            except Exception as error:
                errors += 1
                self.diag.issue('luna_network',reason=type(error).__name__,attempt=errors,status=getattr(error,'code',None))
                if errors == 3:
                    self.diag.issue('luna_offline',reason='Presença indisponível. Tentando reconectar.')
            next_exchange=now+(25 if not errors else min(60,15*errors))
            if getattr(self.game,'patrol_enabled',False):
                try:
                    from pilots import tick
                    tick(self)
                except Exception as error:
                    self.diag.issue('patrol_error',reason=type(error).__name__)

    def walk(self,session):
        scene=session.get('luna_scene')
        if not scene or session.get('bot_scene')!=scene:
            return None
        previous=session.get('luna_seen',{})
        changes=[]
        for uid,peer in patrol(self.game,session,scene,time.monotonic()).items():
            if uid not in session.get('local_actors',()) or uid not in previous:
                continue
            old=previous[uid]
            if old!=peer:
                changes.append(self.step(session,old,peer))
                previous[uid]=peer
        if changes:
            return b''.join(blob(1,p) for p in changes)+number(3,scene)

    @staticmethod
    def step(session,old,peer):
        return show(peer,3,[(old['x'],old['y']),(peer['x'],peer['y'])])

    def receive_actor(self,message,own):
        # Keep authenticated live positions ahead of the slower HTTP snapshot.
        peer=message.get('actor')
        if peer is not None:
            if (not isinstance(peer,dict) or type(peer.get('scene')) is not int
                    or not 1<=peer['scene']<=2147483647 or not valid_peer(peer,peer.get('scene'))):
                return
            uid=peer['id']
        else:
            uid=message.get('gone')
        if type(uid) is not int or uid==own or uid<2:
            return
        with self.lock:
            if uid not in self.actors and len(self.actors)>=96:
                self.actors.pop(min(self.actors,key=lambda k:self.actors[k][0]))
            self.actors[uid]=(time.monotonic(),peer)
            self.changed.set()

    def visible(self, scene):
        with self.lock:
            now=time.monotonic()
            self.actors={uid:row for uid,row in self.actors.items() if now-row[0]<45}
            live={uid:p for uid,(_,p) in self.actors.items() if p and p['scene']==scene}
            if self.received is not None and now-self.received<40:
                live.update({k:v for k,v in self.peers.items() if v['scene']==scene and k not in self.actors})
        if live:
            nav=self.game.world_data().navigation(scene)
            for uid,peer in list(live.items()):
                try:
                    nav.validate_route([(peer['x'],peer['y'])])
                except ValueError:
                    del live[uid]
        return dict(list(live.items())[:24])

    def send_actor(self,scene=None):
        account=getattr(self.game,'account',None)
        if getattr(account,'presence',None) is self:
            import live_chat
            w=self.game.world()
            if scene is None:
                scene=w['scene']
            if w['scene']==scene and not w.get('dungeon'):
                live_chat.move(account,scene,dict(scene=scene,x=w['x'],y=w['y'],level=w['level'],
                                                  category=self.game.character()[1]))
            else:
                live_chat.move(account,scene)

    def update(self, session, scene, initial=False):
        self.last_play = time.monotonic()
        self.changed.clear()
        self.send_actor(scene)
        if self.game.world().get('dungeon'):
            session.update(luna_seen={},luna_scene=scene,local_actors=set())
            return []
        current = self.visible(scene)
        session['local_actors']=set()
        if getattr(self.game,'patrol_enabled',False) and len(current)<5:
            try:
                for uid,actor in patrol(self.game,session,scene,self.last_play).items():
                    if len(current)>=5:
                        break
                    if uid not in current:
                        current[uid]=actor
                        session['local_actors'].add(uid)
            except (OSError,ValueError):
                session.update(bot_scene=scene,bot_routes=[])
        old = {} if initial or session.get('luna_scene') != scene else session.get('luna_seen',{})
        session.update(luna_seen=current,luna_scene=scene)
        changes = [show(old[k],2) for k in old.keys()-current.keys()]
        for key,peer in current.items():
            if key not in old:
                changes.append(show(peer))
            elif old[key] != peer:
                if key in session['local_actors'] or (key in self.actors and
                        peer['category']==old[key]['category'] and peer['level']==old[key]['level']
                        and (peer['x']-old[key]['x'])**2+(peer['y']-old[key]['y'])**2<=600**2):
                    changes.append(self.step(session,old[key],peer))
                else:
                    changes.append(show(peer,4))
        return changes



def party_index(raw,session,scene):
    if isinstance(raw,bytes):
        key=fields(raw)
        uid=key.get(1)
        if (type(uid) is int and uid in session.get('local_actors',set())
                and key=={1:uid,2:1,3:1} and session.get('luna_scene')==scene):
            from pilots import PARTIES
            index=2147483647-uid
            if 0<=index<len(PARTIES):
                return index
    raise ValueError('Escolha um patrulheiro presente neste mapa.')


def contacts(game,cmd,req,session):
    from pilots import PARTIES
    players=game.presence.players() if isinstance(game.presence,Presence) else {}
    if cmd==458753:
        data=status()+number(3,0)
        state=game.world()
        for uid in state.get('player_contacts',[]):
            peer=players.get(uid)
            if not peer:
                continue
            key=number(1,uid)+number(2,1)+number(3,1)
            info=blob(1,key)+blob(2,peer['name'])+number(3,peer['level'])+number(4,peer['category'])
            data+=blob(2,info+number(5,1 if peer['scene'] else 2)+number(7,1)+blob(11,b''))
        for i in state.get('rivals_known',[]):
            name,category,level,_,_=PARTIES[i]
            uid=2147483647-i
            key=number(1,uid)+number(2,1)+number(3,1)
            info=blob(1,key)+blob(2,name)+number(3,level)+number(4,category)
            data+=blob(2,info+number(5,1 if uid in session.get('local_actors',()) else 2)+number(7,1)+blob(11,b''))
        return data
    raw=req.get(1)
    key=fields(raw) if isinstance(raw,bytes) else {}
    uid=key.get(1)
    with game.update_world() as (w,_):
        known=w.setdefault('rivals_known',[])
        saved=w.get('player_contacts',[])
        if type(uid) is int and key=={1:uid,2:1,3:1} and (uid in players or uid in saved):
            if cmd==458755 and uid not in saved:
                w.setdefault('player_contacts',[]).append(uid)
                session.setdefault('native_events',[]).append((458756,blob(1,raw)))
            elif cmd==458759 and uid in saved:
                saved.remove(uid)
                session.setdefault('native_events',[]).append((458760,blob(1,raw)))
        elif cmd==458755:
            i=party_index(raw,session,w['scene'])
            if i not in known:
                known.append(i)
                session.setdefault('native_events',[]).append((458756,blob(1,raw)))
        else:
            for i in known:
                if key=={1:2147483647-i,2:1,3:1}:
                    known.remove(i)
                    session.setdefault('native_events',[]).append((458760,blob(1,raw)))
                    break
            else:
                raise ValueError('Personagem ausente da lista de contatos.')
    return status()
