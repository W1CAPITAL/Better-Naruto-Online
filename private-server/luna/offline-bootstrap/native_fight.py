"""PVE sessions for the native client. Rules and damage values are local to Luna."""
from dataclasses import dataclass
import secrets
import time
import json
from functools import lru_cache
from pathlib import Path
from local_protocol import blob, number, signed_number, status, STAT_NAMES
from supplies import decode
import chapter
import survival
from world_data import xml_file

# The command IDs and wire types use ProtocolCmdDef and serverProto in the supplied build.
START, SKILL, TINY, ROUND, OVER = 196625, 196626, 196627, 196628, 196629
LOADED, SURRENDER = 196634, 196694
ENTER, INCOME, LEAVE, FINISH = 196866, 196867, 196868, 196869
COMMANDS = {START, SKILL, ROUND, LOADED, SURRENDER, ENTER, INCOME, LEAVE, FINISH}
SPEED, CONFIRM = 196687, 196696
COMMANDS.update((SPEED,CONFIRM))
ACKS = {LOADED, ROUND}


def point(x,y):
    return number(1,x)+number(2,y)


def player(side):
    return number(1,1 if side==0 else 0)+number(2,1)+number(3,1)


def chakra(value):
    return signed_number(1,value)+signed_number(2,100)


def nearest(nav,anchor):
    # Invert NavigationMap.grid at cell centers. Validate the rounded pixel.
    x,y=anchor
    def center(cell):
        a,b=cell
        return (round((nav.width+(a-b)*nav.tile_width)/2),
                round((a+b+1-nav.width/nav.tile_width)*nav.tile_height/2))
    def distance(p):
        return (x-p[0])**2+(y-p[1])**2
    candidates=(p for p in map(center,nav.walkable) if 0<=p[0]<nav.width and 0<=p[1]<nav.height)
    dest=min(candidates,key=distance,default=None)
    if dest is None:
        raise ValueError('Nenhum ponto de entrada caminhável nesta fase.')
    nav.validate_route([dest])
    return dest


# Custom attacks have a logic ID (donor) and a motion ID (main). The native
# animation player looks up frames by (role, SkillCFG.resId). A donor's motion
# can have no frames at all for the main and never emit a TINY acknowledgement.
@lru_cache(maxsize=1)
def main_moves():
    root=Path(__file__).parent
    cfg=json.loads((root/'local_world.json').read_text('utf8'))
    moves={}
    for row in xml_file(root/cfg['talent_catalog']):
        rid=int(row.findtext('ninjaId'))
        moves[rid]=tuple(int(row.findtext(tag)) for tag in ('specialSkill','normalSkill','skill'))
    return moves


ACK_TIMEOUT=45


def check_pending(game,session):
    match=session.get('pve')
    if match and match.wait and time.monotonic()-match.sent_at>=ACK_TIMEOUT:
        print('[battle] ack_timeout',match.wait,match.last_action,flush=True)
        # Never replay a damaging action or infer victory from a missing ACK.
        settle(game,session,match,False)


@dataclass
class Fighter:
    pos:int
    role:int
    level:int
    skills:list
    stats:list
    key:int
    hp:int

    cost:int=20
    delay:int=0
    cooldown:int=0
    chase:int=0
    motions:tuple=()

    def displayed(self):
        return self.motions or self.skills

    def wire(self,energy):
        state=(number(1,0)+number(2,self.displayed()[0])+number(3,int(energy>=self.cost and self.hp>0 and not self.delay))
               +number(6,self.delay)+number(7,self.cost))
        return (number(1,self.pos)+number(2,self.role)+number(3,self.hp)+number(4,self.stats[0])
                +b''.join(number(5,s) for s in self.displayed())+number(6,0)+blob(9,state)
                +number(10,1)+number(11,self.key)+signed_number(12,self.key)
                +signed_number(13,self.level)+number(20,100-self.key))


class Battle:
    """A round advances only for the matching client acknowledgement."""
    def __init__(self,game,kind,state,opponents,title,target=None,capture=None):
        self.kind=kind
        self.target=target
        self.capture=capture
        self.scene=state['scene']
        self.started=time.monotonic()
        self.sent_at=self.started
        self.last_action=None
        self.turn=0
        self.tiny=0
        self.wait=None
        self.special=None
        self.energy=20
        self.order=[]
        self.units={}
        self.names=(game.character()[0],title)
        roster=game.roster()
        team=game.formation(state,roster)
        for record in roster:
            seq=record[0]
            if str(seq) not in team['slots']:
                continue
            slot=team['slots'][str(seq)]
            role=game.effective_role(record,state)
            stats,_=game.attributes(record,state)
            self.units[slot]=Fighter(slot,role,record[2],game.current_skills(role,main=seq==0),
                                     stats,team['keys'].index(seq),stats[0])
            if seq==0 and state.get('main_builds'):
                import clan
                setup=clan.combat(game,state,role)
                if setup:
                    unit=self.units[slot]
                    unit.cost=setup[0]['cost']
                    unit.cooldown=setup[0]['cd']
                    unit.delay=setup[0]['entry']
                    unit.chase=next((s['id'] for s in setup if s['kind']=='chase'),0)
                    unit.motions=main_moves()[role][:3 if unit.chase else 2]
        self.follow_up=None
        for i,(role,level) in enumerate(opponents):
            info=game.ninja_definition(role)
            stats=[int(info['base'+k])+(level-1)*int(info['growth'+k])//10 for k in STAT_NAMES]
            slot=(104,101,107,103)[i]  # UIData uses (pos-100)//9 for odd team IDs.
            self.units[slot]=Fighter(slot,role,level,game.current_skills(role),stats,i,stats[0])
        if not self.living(0) or not self.living(1) or any(not u.skills for u in self.units.values()):
            raise ValueError('Formação ou habilidades incompatíveis com a luta.')
        # ScenePicture.xml is paired with actual background assets from this build.
        world=game.world_data()
        for row in xml_file(world.asset('config/battle/ScenePicture.xml')):
            if not row.get('id','').isdigit():
                continue
            try:
                world.asset(row.get('resname'))
            except ValueError:
                continue
            self.background=int(row.get('id'))
            break
        else:
            raise ValueError('Fundo de batalha ausente.')

    def living(self,side):
        return [u for u in self.units.values() if u.hp>0 and int(u.pos>=100)==side]

    def team(self,side,stage):
        units=self.living(side)
        energy=20 if side else self.energy
        if not stage:
            return (number(1,side)+blob(2,chakra(energy))
                    +b''.join(blob(3,u.wire(energy)) for u in units))
        body=number(1,1)+b''.join(blob(4,u.wire(energy)) for u in units)
        return (blob(1,player(side))+number(2,side)+blob(3,chakra(energy))+number(4,side)
                +blob(5,body)+blob(7,self.names[side])+number(8,0)
                +signed_number(9,max(u.level for u in units))
                +signed_number(10,sum(u.stats[0]//5+sum(u.stats[1:]) for u in units))
                +signed_number(13,side)+number(23,1))

    def resources(self):
        battle_id=number(1,1)+number(2,secrets.randbelow(2**31-1)+1)
        data=(blob(1,self.team(0,True))+blob(1,self.team(1,True))+number(3,0)
              +blob(4,number(1,self.background)+number(2,0))+number(5,self.kind)
              +signed_number(6,0)+signed_number(10,60)+blob(11,battle_id))
        return status()+blob(2,data)+number(3,1)

    def sync(self):
        self.turn+=1
        if self.turn>1:
            for u in self.units.values():
                u.delay=max(0,u.delay-1)
        self.tiny=0
        self.wait=(self.turn,self.turn,None)
        self.sent_at=time.monotonic()
        self.last_action=None
        self.order=[unit.pos for unit in sorted(self.units.values(),key=lambda unit:(unit.key,unit.pos))]
        self.energy=min(100,self.energy+(20 if self.turn>1 else 0))
        data=b''
        if self.turn==1:
            stage=blob(1,self.team(0,True))+blob(1,self.team(1,True))+signed_number(2,1)
            data=blob(1,number(1,3)+blob(4,stage)+number(101,1))
        data+=blob(2,self.team(0,False))+blob(2,self.team(1,False))
        return ROUND,data+number(3,0)+number(4,self.turn)+number(5,self.turn)

    def choose(self,request):
        src=self.units.get(request.get(1,0))
        dest=self.units.get(request.get(2))
        if (not self.living(1) or not self.turn or not src or src.pos>=100 or not src.hp or src.delay or self.energy<src.cost or
                self.special or decode(request.get(3,0))!=0):
            raise ValueError('Técnica indisponível neste turno.')
        if not dest or dest.pos<100 or not dest.hp:
            dest=self.living(1)[0]
        self.special=(src.pos,dest.pos)
        self.energy-=src.cost
        src.delay=max(1,src.cooldown)
        delta=number(1,0)+signed_number(2,-src.cost)+signed_number(3,src.pos)+blob(4,chakra(self.energy))
        return status()+blob(2,delta)+blob(3,self.team(0,False))+number(5,dest.pos)

    def strike(self,src,dest,special,follow=False):
        # Ordinary and special attacks use the two active slots of the selected talent page.
        idx=0 if special or len(src.skills)==1 else 1
        if follow:
            idx=src.skills.index(src.chase)
        attack,guard=(3,4) if special else (1,2)
        damage=max(1,(2 if special else 1)*src.stats[attack]-dest.stats[guard]//2)
        damage=min(damage,dest.hp)
        dest.hp-=damage
        if special and src.chase and dest.hp:
            self.follow_up=(src.pos,dest.pos)
        motion=src.displayed()[idx]
        self.last_action=dict(role=src.role,pos=src.pos,skill=src.skills[idx],motion=motion,
                              target=dest.pos,turn=self.turn,tiny=self.tiny+1)
        self.sent_at=time.monotonic()
        skill=signed_number(1,motion)+signed_number(2,idx)
        attacker=number(1,src.pos)+blob(2,skill)+number(4,1)+number(6,1)
        victim=number(1,dest.pos)+number(3,0)+number(4,0)+number(5,0)+number(11,1)
        change=(signed_number(1,dest.pos)+signed_number(2,dest.hp)
                +blob(3,number(1,0)+number(2,-damage))+signed_number(7,damage))
        hit=number(1,int(follow))+blob(2,attacker)+blob(4,victim)+blob(7,change)
        self.tiny+=1
        self.wait=(self.turn,self.turn,self.tiny)
        action=number(1,1)+blob(2,hit)+number(101,self.turn*100+self.tiny)
        payload=(blob(1,action)+number(2,0)+number(3,self.turn)+number(4,self.turn)
                 +number(5,self.tiny)+signed_number(6,50-self.turn))
        return TINY,payload

    def advance(self,request):
        received=(request.get(1),request.get(2),request.get(3))
        if self.wait!=received:
            print('[battle] unexpected_ack',received,'expected',self.wait,flush=True)
            return []
        self.wait=None
        if not self.living(0) or not self.living(1):
            return None
        if self.follow_up:
            source,target=self.follow_up
            self.follow_up=None
            if self.units[source].hp and self.units[target].hp:
                return [self.strike(self.units[source],self.units[target],False,True)]
        if self.special:
            source,target=self.special
            self.special=None
            if self.units[source].hp and self.units[target].hp:
                return [self.strike(self.units[source],self.units[target],True)]
        while self.order:
            src=self.units[self.order.pop(0)]
            if src.hp:
                return [self.strike(src,self.living(int(src.pos<100))[0],False)]
        return [self.sync()] if self.turn<50 else None

    def over(self,won):
        info=b''
        for side in (0,1):
            info+=blob(1,blob(1,player(side))+number(2,side)+number(3,1 if won!=(side==1) else 2)
                       +number(6,0)+number(8,side))
        return OVER,info+signed_number(3,1)+number(5,int(time.monotonic()-self.started))

def district(game,dungeon_id):
    phase=game.battles.catalog().get(dungeon_id)
    if not phase:
        raise ValueError('Fase sem encontro configurado no Luna.')
    return phase


def enter(game,request):
    stage=district(game,request.get(1))
    scene=stage['scene']
    world=game.world_data()
    nav=world.navigation(scene)
    rows=world.npcs(scene)
    anchor=next((n for n in rows if n['npcType']=='2'),None)
    if anchor is None:
        anchor=next((n for n in rows if n['npcType']=='4'),None)
    if anchor:
        x,y=map(int,anchor['destPixelPoint'].split(','))
    else:
        x,y=nav.width//2,nav.height//2
    x,y=nearest(nav,chapter.start_point(world,scene) if stage['id'] in chapter.ROUTES else (x-140,y+40))
    with game.update_world() as (state,_):
        if not state.get('intro_route'):
            raise ValueError('Ative a rota de introdução primeiro.')
        previous=state.get('dungeon')
        if previous and previous['id']!=stage['id']:
            raise ValueError('Saia da fase atual primeiro.')
        if not previous:
            state['dungeon']=dict(id=stage['id'],route_version=2,back={k:state[k] for k in ('scene','x','y')})
            state.update(scene=scene,x=x,y=y)
        else:
            x,y=state['x'],state['y']
    return status()+number(2,stage['id'])+number(3,scene)+blob(4,point(x,y))


def leave(game):
    with game.update_world() as (state,_):
        instance=state.pop('dungeon',None)
        if instance:
            state.update(instance['back'])
        return status()+number(2,state['strength'])+number(3,state['scene'])+blob(4,point(state['x'],state['y']))


def npcs(game,state):
    if 'dungeon' not in state:
        return []
    stage=district(game,state['dungeon']['id'])
    if stage['scene']!=state['scene'] or state['dungeon'].get('won'):
        return []
    rows=game.world_data().npcs(stage['scene'])
    if stage['id'] in chapter.ROUTES:
        return [n for n in rows if int(n['id']) in chapter.visible(state['dungeon'])]
    return [n for n in rows if n['npcType'] in ('2','4')]


def begin(game,session,request):
    state=game.world()
    kind=request.get(1)
    capture=stage=trial=None
    if kind==47 and 'dungeon' not in state:
        trial=decode(request.get(14,0))
        opponents,name=survival.encounter(game,state,trial)
    elif kind==22:
        sel=session.get('capture_target')
        if not sel or sel[1]!=state['scene'] or time.monotonic()-sel[2]>300:
            raise ValueError('Abra a captura próxima da invocação.')
        capture=sel[0]
        info,role=game.capture_target(state,capture)
        if state['level']<info['level'] or not game.capture_budget(state,capture)[1]:
            raise ValueError('Confira o nível e as tentativas de captura.')
        name,level=info['name'],info['level']
        opponents=[(role,level)]
    elif 'dungeon' in state or kind in (17,18):
        active=state.get('dungeon',{})
        stage=active.get('id') or decode(request.get(7,0))
        info=district(game,stage)
        if active.get('won') or kind not in (1,2,4,6,17,18) or (
                active and state['scene']!=info['scene']):
            raise ValueError('A fase não está ativa.')
        if request.get(7) and decode(request[7])!=stage:
            raise ValueError('A fase solicitada diverge do mapa.')
        name=info['name']
        opponents=[(info['role'],info['level'])]
        if stage in chapter.ROUTES:
            opponents=chapter.encounter(game,state,kind,request)
    elif kind in (1,2):
        npc=decode(request.get(3,0))
        target=game.world_data().enemies(state['scene']).get(npc)
        if not target:
            raise ValueError('Inimigo ausente nesta cena.')
        _,(x,y),level,role=target
        if (x-state['x'])**2+(y-state['y'])**2>400**2:
            raise ValueError('Aproxime-se do inimigo.')
        name=game.ninja_definition(role)['name']
        opponents=[(role,level)]
    else:
        raise ValueError('Tipo de encontro ainda indisponível.')
    match=Battle(game,kind,state,opponents,name,stage,capture)
    match.trial=trial
    if trial:
        run=survival.current(state)
        match.trial_key=(run['day'],run['mode'])
    answer=match.resources()
    session['pve']=match
    return answer


def settle(game,session,match,won):
    amount=0
    events=session.setdefault('native_events',[])
    if won:
        with game.update_world() as (state,db):
            if state['scene']!=match.scene:
                raise ValueError('O mapa mudou durante o combate.')
            if match.trial:
                survival.victory(game,state,match)
            if match.capture:
                key=str(match.capture)
                if not game.capture_budget(state,match.capture)[1]:
                    raise ValueError('Limite diário de captura atingido.')
                day=int(time.time())//86400
                if state.get('capture',{}).get('day')!=day:
                    state['capture']=dict(day=day,total=0)
                counter=state['capture']
                counter[key]=counter.get(key,0)+1
                counter['total']+=1
                owned=state.setdefault('summons',{})
                if key not in owned:
                    owned[key]=max(owned.values(),default=0)+1
            items=state.setdefault('items',{})
            runes=min(5 if match.capture else 2,999-items.get('10600009',0))
            if runes>0:
                items['10600009']=items.get('10600009',0)+runes
                session['changed_bag']=True
            amount=10*sum(u.level for u in match.units.values() if u.pos>=100)
            if match.target:
                amount+=amount*game.benefits.current(state)[0]*5//100
            game.earn(state,amount,amount*2)
            if match.target in chapter.ROUTES:
                chapter.victory(game,state,session,match,amount,runes)
            elif match.target:
                chapter.complete(game,state,match.target,db,session)
            elif match.capture:
                state['last_stage_win']=int(time.time())
        session.update(changed_player=True,task_updated=True)
    session.pop('pve',None)
    session.pop('capture_target',None)
    events.insert(0,match.over(won))
    if match.capture:
        award=blob(2,number(1,10600009)+number(2,runes)) if won and runes else b''
        events.append((214277,number(1,match.capture if won else 0)+award))
    if match.target and match.target not in chapter.ROUTES and won:
        session['income']=(match.target,amount,runes)
        session['pending_finish']=True
    return status()


def receipt_body(receipt,summary=False):
    _,amount,runes=receipt
    award=number(1,amount*2)+number(2,0)+number(3,amount)
    if runes:
        award+=blob(11,number(1,10600009)+number(2,runes))
    if summary:
        return status()+blob(2,award)
    return status()+number(2,1)+blob(3,award)+blob(4,number(1,1)+number(2,1)+number(3,1))


def handle(game,cmd,request,session):
    match=session.get('pve')
    if cmd==CONFIRM:
        if session.pop('pending_finish',False):
            session['show_finish']=True
        return status()
    if cmd==SPEED:
        session['speed']=2 if decode(request.get(1,0)) else 1
        return status()
    if cmd==LEAVE:
        session.pop('pve',None)
        session.pop('income',None)
        session.pop('pending_finish',None)
        session.pop('show_finish',None)
        return leave(game)
    if cmd in (INCOME,FINISH):
        receipt=session.get('income')
        if not receipt:
            raise ValueError('Termine a batalha antes de pedir o resultado.')
        if cmd==FINISH:
            session.pop('pending_finish',None)
        return receipt_body(receipt,cmd==INCOME)
    if cmd in (ENTER,START):
        if match and time.monotonic()-match.started<180:
            raise ValueError('Já existe uma batalha em andamento.')
        session.pop('pve',None)
        if cmd==START and session.get('income') and game.world().get('dungeon',{}).get('won'):
            session['show_finish']=True
            return status(-1,'Fase concluída. Recolha o prêmio para sair.')
        result=enter(game,request) if cmd==ENTER else begin(game,session,request)
        session.pop('income',None)
        session.pop('pending_finish',None)
        return result
    if not match:
        if cmd in ACKS:
            return b''
        raise ValueError('Nenhum combate ativo.')
    if cmd==SURRENDER:
        settle(game,session,match,False)
        return status()+number(2,1)
    if cmd==SKILL:
        return match.choose(request)
    if cmd==LOADED:
        if not match.turn:
            session.setdefault('native_events',[]).append(match.sync())
        return b''
    if cmd==ROUND:
        if not match.turn:
            return b''
        sent=match.advance(request)
        if sent is None:
            settle(game,session,match,not match.living(1) and bool(match.living(0)))
        else:
            session.setdefault('native_events',[]).extend(sent)
        return b''
    raise ValueError('Comando de combate não reconhecido.')
