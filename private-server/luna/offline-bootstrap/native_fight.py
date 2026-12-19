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
import exam
import wild
from world_data import xml_file

# The command IDs and wire types use ProtocolCmdDef and serverProto in the supplied build.
START, SKILL, TINY, ROUND, OVER = 196625, 196626, 196627, 196628, 196629
LOADED, SURRENDER = 196634, 196694
ENTER, INCOME, LEAVE, FINISH = 196866, 196867, 196868, 196869
COMMANDS = {START, SKILL, ROUND, LOADED, SURRENDER, ENTER, INCOME, LEAVE, FINISH}
SPEED, CONFIRM = 196687, 196696
AUTO=196689
COMMANDS.update((SPEED,CONFIRM,AUTO))
ACKS = {LOADED, ROUND}
ROUND_LIMIT=10


def point(x,y):
    return number(1,x)+number(2,y)


def player(side):
    return number(1,1 if side==0 else 0)+number(2,1)+number(3,1)


@lru_cache(maxsize=1)
def costs():
    root=Path(__file__).parent
    cfg=json.loads((root/'local_world.json').read_text('utf8'))
    return {int(r.findtext('id')):tuple(max(0,int(r.findtext(k) or 0)) for k in ('mp','enterCd','cd'))
            for r in xml_file(root/cfg['skill_catalog'])
            if all((r.findtext(k) or '0').lstrip('-').isdigit() for k in ('mp','enterCd','cd'))}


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
    extra_chase:int=0
    motions:tuple=()
    disabled:int=0
    sealed:int=0
    burn:int=0
    paralysis:int=0
    techniques:dict=None
    stacks:int=0
    night_used:bool=False

    def effect(self,kind,turns):
        if 21001946 in self.skills or not self.hp:
            return False
        setattr(self,kind,max(getattr(self,kind),turns))
        return True
    last_special:int=-99

    def __post_init__(self):
        if self.skills and self.skills[0] in costs():
            self.cost,self.delay,self.cooldown=costs()[self.skills[0]]

    def displayed(self):
        return self.motions or self.skills

    def wire(self,energy):
        # SkillProhibitType from the client protocol.
        reason=0
        if not self.hp:
            reason=3
        elif self.disabled:
            reason=6
        elif self.sealed:
            reason=4
        elif self.delay:
            reason=1
        elif energy<self.cost:
            reason=2
        state=(number(1,0)+number(2,self.skills[0])+number(3,int(not reason))+(number(4,reason) if reason else b'')
               +number(6,self.delay)+number(7,self.cost))
        return (number(1,self.pos)+number(2,self.role)+number(3,self.hp)+number(4,self.stats[0])
                +b''.join(number(5,s) for s in self.skills)+number(6,0)+blob(9,state)
                +number(10,1)+number(11,self.key)+signed_number(12,self.key)
                +signed_number(13,self.level)+number(20,100-self.key))


def arena(world,scene,kind,stage=None):
    # Use a single stable setting per encounter, including retries.
    by_stage={2030:30004,2031:30104,2026:10035,2027:30067,2023:10034,
              4061:30013,4062:300312,4063:30054,4064:30038,4065:10029,4066:30059}
    modes={3:10050,5:300143,65:300168,66:300192,47:300313,22:30124}
    village={2015001:30013,2015002:300312,2015003:10032,2015004:30055,2015007:300160}
    preferred=by_stage.get(stage,modes.get(kind,village.get(scene,300313)))
    rows=xml_file(world.asset('config/battle/ScenePicture.xml'))
    for row in sorted(rows,key=lambda r:r.get('id')!=str(preferred)):
        if not row.get('id','').isdigit():
            continue
        name=row.get('resname')
        if getattr(world,'resources',None) and '/'+name in world.resources:
            return int(row.get('id'))
        try:
            world.asset(name)
        except (ValueError,OSError):
            continue
        return int(row.get('id'))
    raise ValueError('Fundo de batalha ausente.')


class Battle:
    """A round advances only for the matching client acknowledgement."""
    def __init__(self,game,kind,state,opponents,title,target=None,capture=None):
        self.kind=kind
        self.rules=game.content
        self.notice=None
        self.target=target
        self.floor=None
        self.boss=None
        self.field=False
        self.trial=None
        self.capture=capture
        self.scene=state['scene']
        self.started=time.monotonic()
        self.sent_at=self.started
        self.last_action=None
        self.turn=0
        self.tiny=0
        self.wait=None
        self.special=None
        self.auto=False
        self.aid=game.aid_bonus(state)
        self.energy=min(100,20+int(self.aid.get(8,0)))
        self.order=[]
        self.units={}
        from clan import MAIN_IDS
        player,category,_=game.character()
        selected=state.get('avatar_slot',{}).get(str(MAIN_IDS[category-1]))
        self.names=(player,title)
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
                    unit.techniques={s['id']:s for s in setup}
                    unit.cost=setup[0]['cost']
                    unit.cooldown=setup[0]['cd']
                    unit.delay=setup[0]['entry']
                    unit.chase=next((s['id'] for s in setup if s['kind']=='chase'),0)
                    extras=[s['id'] for s in setup if s['kind']=='chase']
                    unit.extra_chase=extras[1] if len(extras)>1 else 0
                    unit.motions=main_moves()[role][:3 if unit.chase else 2]
        self.follow_up=None
        self.next_chase=0
        self.auto_notice=None
        self.night=None
        for i,(role,level) in enumerate(opponents):
            info=game.ninja_definition(role)
            stats=[int(info['base'+k])+(level-1)*int(info['growth'+k])//10 for k in STAT_NAMES]
            slot=(104,101,107,103)[i]  # UIData uses (pos-100)//9 for odd team IDs.
            try:
                moves=list(main_moves()[role]) if role in main_moves() else game.current_skills(role)
            except ValueError:
                if kind!=5:
                    raise
                model=int(info.get('artisticId') or role)
                try:
                    moves=game.current_skills(model)
                except ValueError:
                    # If this build lacks both move lists use a supported training opponent.
                    role=11000801
                    moves=game.current_skills(role)
            self.units[slot]=Fighter(slot,role,level,moves,stats,i,stats[0])
        if not self.living(0) or not self.living(1) or any(not u.skills for u in self.units.values()):
            raise ValueError('Formação ou habilidades incompatíveis com a luta.')
        world=game.world_data()
        self.background=arena(world,self.scene,kind,target)

    def living(self,side):
        return [u for u in self.units.values() if u.hp>0 and int(u.pos>=100)==side]

    def team(self,side,stage):
        units=self.living(side)
        energy=20 if side else self.energy
        if not stage:
            # A zero-HP member is a final update, not an absent member.
            units=[u for u in self.units.values() if int(u.pos>=100)==side]
            return (number(1,side)+blob(2,chakra(energy))
                    +b''.join(blob(3,u.wire(energy)) for u in units))
        body=number(1,1)+b''.join(blob(4,u.wire(energy)) for u in units)
        return (blob(1,player(side))+number(2,side)+blob(3,chakra(energy))+number(4,side)
                +blob(5,body)+blob(7,self.names[side])+number(8,0)
                +signed_number(9,max(u.level for u in units))
                +signed_number(10,sum(u.stats[0]//5+sum(u.stats[1:]) for u in units))
                +signed_number(11,units[0].role)+signed_number(12,side)+signed_number(13,1)+number(23,1))

    def resources(self):
        battle_id=number(1,1)+number(2,secrets.randbelow(2**31-1)+1)
        data=(blob(1,self.team(0,True))+blob(1,self.team(1,True))+number(3,0)
              +blob(4,number(1,self.background)+number(2,0))+number(5,self.kind)
              +signed_number(6,0)+signed_number(10,60)+blob(11,battle_id))
        return status()+blob(2,data)+number(3,1)

    def sync(self):
        if self.turn>=ROUND_LIMIT:
            raise ValueError('Limite de dez rodadas atingido.')
        self.turn+=1
        if self.turn>1:
            for u in self.units.values():
                u.delay=max(0,u.delay-1)
                u.sealed=max(0,u.sealed-1)
                u.disabled=max(0,u.disabled-1)
                u.paralysis=max(0,u.paralysis-1)
                if u.hp and u.burn:
                    u.burn-=1
                    u.hp=max(0,u.hp-max(1,u.stats[0]//20))
        self.tiny=0
        self.wait=(self.turn,self.turn,None)
        self.sent_at=time.monotonic()
        self.last_action=None
        self.order=[unit.pos for unit in sorted(self.units.values(),
                    key=lambda unit:(unit.key-(self.aid.get(7,0)/50 if unit.pos<100 else 0),unit.pos))]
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
        if not self.living(1) or not self.turn or not src or src.pos>=100 or not src.hp:
            raise ValueError('Selecione um ninja ativo da sua equipe.')
        if self.special:
            raise ValueError('Aguarde a esotérica que já foi selecionada.')
        if src.disabled or src.sealed:
            raise ValueError('Este ninja está impedido de agir.')
        if src.delay:
            raise ValueError(f'Recarga de {src.delay} rodada(s).')
        if self.energy<src.cost:
            raise ValueError(f'A técnica exige {src.cost} de chakra. Disponível agora {self.energy}.')
        if decode(request.get(3,0))!=0:
            raise ValueError('Este ninja tem uma esotérica ativa.')
        if not dest or dest.pos<100 or not dest.hp:
            dest=self.living(1)[0]
        self.special=(src.pos,dest.pos)
        self.energy-=src.cost
        if src.skills[0]==21008507 and src.last_special!=self.turn-1:
            src.delay=1
        else:
            src.delay=max(1,src.cooldown)
        src.last_special=self.turn
        delta=number(1,0)+signed_number(2,-src.cost)+signed_number(3,src.pos)+blob(4,chakra(self.energy))
        points=signed_number(1,src.pos)+signed_number(2,0)+blob(3,number(1,0))
        return status()+blob(2,delta)+blob(3,self.team(0,False))+blob(4,points)+number(5,dest.pos)

    def chakra_notice(self,src):
        skill=signed_number(1,src.skills[0])+signed_number(2,0)
        use=(number(1,0)+number(2,0)+signed_number(3,-src.cost)
             +blob(4,number(1,src.pos)+blob(2,skill))+blob(5,chakra(self.energy)))
        return 196630,blob(1,use)+blob(2,self.team(0,False))

    def strike(self,src,dest,special,follow=False,night=False):
        # IDs and percentages from SkillCFG. Extra damage and chances without
        # numeric definitions follow the local rules and use integer HP.
        def health(unit,diff):
            return (signed_number(1,unit.pos)+signed_number(2,unit.hp)
                    +blob(3,number(1,0)+number(2,diff))+signed_number(7,max(0,-diff)))
        before=src.hp
        if not night:
            if 21001945 in src.skills:
                src.hp=max(1,src.hp-max(1,src.hp//10))
                src.stacks=min(3,src.stacks+1)
            if special and 21001946 in src.skills:
                src.hp=max(1,src.hp-max(1,src.hp//10))

        # Ordinary and special attacks use the two active slots of the selected talent page.
        idx=0 if special or len(src.skills)==1 else 1
        chase=self.next_chase or src.chase
        if follow:
            idx=src.skills.index(chase)
            self.next_chase=0
        attack,guard=(3,4) if special else (1,2)
        power=src.stats[attack]
        if not special:
            power=power*(100+60*src.stacks)//100
        allies=self.living(int(src.pos>=100))
        loss=max([100*(u.stats[0]-u.hp)//u.stats[0] for u in allies if 21001946 in u.skills] or [0])
        if not special:
            power=power*(100+2*loss)//100
        critical=bool(loss and secrets.randbelow(100)<loss)
        damage=max(1,(3 if night else 2 if special else 1)*power-dest.stats[guard]//2)
        if critical:
            damage+=damage//2
        if src.pos<100:
            damage+=int(damage*self.aid.get(6,0)/100)
            if self.aid.get(5,0) and secrets.randbelow(100)<self.aid[5]:
                damage+=damage//2
        sid=src.skills[idx]
        technique=(src.techniques or {}).get(sid)
        rules=self.rules.get('combat',{})
        if technique and not night:
            self.notice=(sid,technique['icon_id'],technique['title'])
            if rules:
                key='special' if special else 'chase' if follow else 'attack'
                damage=max(1,damage*rules.get(key,200 if special else 100)//(200 if special else 100))
        immune=21001946 in dest.skills
        dodge=(not night and not follow and not special and sid!=21001943 and
               ((21001945 in dest.skills and secrets.randbelow(100)<40) or
                (21000306 in dest.skills and secrets.randbelow(100)<15)))
        if dodge:
            damage=0
        def apply_status(target):
            if technique and not night and not dodge:
                for buff in technique['buffs']:
                    effect=self.rules.get('effects',{}).get(buff)
                    if effect:
                        target.effect(effect,min(5,rules.get('burn',3) if effect=='burn' else rules.get('control',2)))
        apply_status(dest)
        if night:
            sid=21001944
        elif special and sid==21008507:
            dest.effect('disabled',2)
        elif sid==21001947:
            dest.effect('sealed',2)
            src.effect('sealed',2)
        elif sid in (21000256,21030256):
            dest.effect('burn',3)
        if follow and chase==21030256:
            damage=max(1,damage*90//100)
        healing=special and sid==21000304
        extras=b''
        if healing:
            damage=0
            for unit in allies:
                if 21001946 not in unit.skills:
                    gain=min(unit.stats[0]-unit.hp,src.stats[3])
                    if gain>0:
                        unit.hp+=gain
                        extras+=blob(7,health(unit,gain))
        def hit_target(target,amount):
            amount=min(amount,target.hp)
            if amount==target.hp and 21001944 in target.skills and not target.night_used and not night:
                amount-=1
                target.night_used=True
                self.night=(target.pos,src.pos)
            target.hp-=amount
            return amount
        damage=hit_target(dest,damage)
        targets=12 if special and sid in (21001947,21000257) else 1
        if technique and not night and not healing and not dodge:
            targets=self.rules.get('targets',{}).get(str(sid),targets)
        if targets>1:
            others=[u for u in self.living(int(dest.pos>=100)) if u is not dest]
            if sid==21008503:
                others=[u for u in others if u.pos%3==dest.pos%3]
            for u in others[:targets-1]:
                apply_status(u)
                taken=hit_target(u,max(1,damage*rules.get('area',65)//100) if technique else max(1,power-u.stats[4]//2))
                extras+=blob(4,number(1,u.pos)+number(3,0)+number(4,0)+number(5,0)+number(11,0))
                extras+=blob(7,health(u,-taken))
        if night:
            src.hp=0
        if special and src.chase and dest.hp and not immune and not healing and not src.paralysis:
            self.follow_up=(src.pos,dest.pos)
        elif follow and chase==src.chase and src.extra_chase and dest.hp and not immune:
            self.follow_up=(src.pos,dest.pos)
            self.next_chase=src.extra_chase
        motion=src.displayed()[2 if follow and src.motions else idx]
        self.last_action=dict(role=src.role,pos=src.pos,skill=sid,motion=motion,hp=dest.hp,chakra=self.energy,
                              target=dest.pos,turn=self.turn,tiny=self.tiny+1)
        self.sent_at=time.monotonic()
        skill=signed_number(1,motion)+signed_number(2,2 if follow and src.motions else idx)
        attacker=number(1,src.pos)+blob(2,skill)+number(4,1)+number(6,1)
        victim=number(1,dest.pos)+number(3,0)+number(4,0)+number(5,0)+number(11,1)
        victim+=number(7,int(critical))+number(8,int(dodge))+number(13,int(immune))
        hit=number(1,int(follow))+blob(2,attacker)+blob(4,victim)+blob(7,health(dest,-damage))+extras
        if src.hp<before:
            hit+=blob(7,health(src,src.hp-before))
        self.tiny+=1
        self.wait=(self.turn,self.turn,self.tiny)
        if special:
            # The selection response (or auto broadcast) already applied the debit.
            hit+=blob(6,number(1,0)+signed_number(2,0)+signed_number(3,src.pos)+blob(4,chakra(self.energy)))
        last=int(not self.living(0) or not self.living(1))
        action=(number(1,1)+blob(2,hit)+blob(10,self.team(0,False))+blob(10,self.team(1,False))
                +number(100,last)+number(101,self.turn*100+self.tiny))
        payload=(blob(1,action)+number(2,last)+number(3,self.turn)+number(4,self.turn)
                 +number(5,self.tiny)+signed_number(6,ROUND_LIMIT-self.turn))
        return TINY,payload

    def advance(self,request):
        received=(request.get(1),request.get(2),request.get(3))
        if self.wait!=received:
            print('[battle] unexpected_ack',received,'expected',self.wait,flush=True)
            return []
        self.wait=None
        if not self.living(0) or not self.living(1):
            return None
        if self.night:
            source,target=self.night
            self.night=None
            source=self.units[source]
            if source.hp:
                dest=self.units[target]
                if not dest.hp:
                    dest=self.living(int(source.pos<100))[0]
                return [self.strike(source,dest,False,night=True)]
        if self.follow_up:
            source,target=self.follow_up
            self.follow_up=None
            if self.units[source].hp and self.units[target].hp and not self.units[source].disabled and not self.units[source].paralysis:
                return [self.strike(self.units[source],self.units[target],False,True)]
        if self.auto and not self.special:
            eligible=[u for u in self.living(0) if not u.delay and not u.disabled and not u.sealed and self.energy>=u.cost and u.last_special!=self.turn]
            if eligible:
                unit=min(eligible,key=lambda u:u.key)
                dest=min(self.living(1),key=lambda u:u.hp)
                self.choose({1:unit.pos,2:dest.pos})
                self.auto_notice=self.chakra_notice(unit)
        if self.special:
            source,target=self.special
            self.special=None
            unit=self.units[source]
            if unit.hp and not unit.disabled and not unit.sealed:
                dest=self.units[target]
                return [self.strike(unit,dest if dest.hp else self.living(1)[0],True)]
            if 21001944 in unit.skills:
                unit.delay=0
        while self.order:
            src=self.units[self.order.pop(0)]
            if src.hp and not src.disabled:
                return [self.strike(src,self.living(int(src.pos<100))[0],False)]
        return [self.sync()] if self.turn<ROUND_LIMIT else None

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
    return game.battles.resolve(phase)


def enter(game,request):
    stage=district(game,request.get(1))
    scene=stage['scene']
    world=game.world_data()
    nav=world.navigation(scene)
    rows=world.npcs(scene)
    if stage.get('direct'):
        rows=[r for r in rows if r['id']==stage['npc']]
    anchor=next((n for n in rows if n['npcType']=='2'),None)
    if anchor is None:
        anchor=next((n for n in rows if n['npcType']=='4'),None)
    if anchor:
        x,y=map(int,anchor['destPixelPoint'].split(','))
    else:
        x,y=nav.width//2,nav.height//2
    x,y=nearest(nav,chapter.start_point(world,scene) if stage['id'] in chapter.ROUTES else (x-140,y+40))
    with game.update_world() as (state,_):
        if not state.get('intro_route') and not game.content.get('freePlay'):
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


def collect_rabbit(game,session):
    from guild import announcement
    with game.update_world() as (state,db):
        run=state.get('dungeon',{})
        if run.get('id')!=2001 or run.get('won') or state['scene']!=2001001:
            return
        caught=run.setdefault('caught',[])
        for row in game.world_data().npcs(state['scene']):
            if row['id'] in caught or row.get('roleId')!='19006301':
                continue
            x,y=map(int,row['destPixelPoint'].split(','))
            if (state['x']-x)**2+(state['y']-y)**2>160**2:
                continue
            caught.append(row['id'])
            session.setdefault('native_events',[]).append((chapter.NPC_UPDATE,blob(1,chapter.npc_wire(row,False))))
            announcement(session,f"Coelhos capturados: {len(caught)}/3")
            if len(caught)==3:
                chapter.complete(game,state,2001,db,session)
                game.earn(state,60,120)
                session.update(income=(2001,60,0),pending_finish=True,show_finish=True,changed_player=True,task_updated=True)
            break


def npcs(game,state):
    if 'dungeon' not in state:
        return []
    stage=district(game,state['dungeon']['id'])
    if stage['scene']!=state['scene'] or state['dungeon'].get('won'):
        return []
    rows=game.world_data().npcs(stage['scene'])
    if stage.get('collect'):
        return [n for n in rows if n['id'] not in state['dungeon'].get('caught',[])]
    if stage.get('direct'):
        return [n for n in rows if n['id']==stage['npc']]
    if stage['id'] in chapter.ROUTES:
        return [n for n in rows if int(n['id']) in chapter.visible(state['dungeon'])]
    return [n for n in rows if n['npcType'] in ('2','4')]


def balance(match,stage=0,elite=False):
    """Keep total enemy health proportional to one full round of surviving allies."""
    party,rivals=match.living(0),match.living(1)
    total_hp=sum(u.stats[0] for u in party)
    armor=sum(u.stats[2] for u in party)//len(party)
    offense=sum(u.stats[1] for u in party)//len(party)
    resistance=sum(u.stats[3] for u in party)//len(party)
    # Scale a team as a unit. Four opponents must not each deal a whole party's damage.
    target=4
    if match.boss:
        target=10
    elif match.kind==3:
        target=7
    elif match.kind==47:
        target=5+stage//2+int(elite)
    elif match.kind in (5,65,66):
        target=5+min(5,stage//30)
    elif match.target:
        target=5 if elite else 4
    guard=offense*3//4
    dpr=sum(max(1,u.stats[1]-guard//2) for u in party)
    damage=max(1,total_hp//(len(rivals)*(12 if target<6 else 9)))
    for i,u in enumerate(rivals):
        hp=max(1,dpr*target*(100+(i%3)*8)//(len(rivals)*100))
        u.stats[0]=u.hp=hp
        u.stats[1]=armor//2+damage
        u.stats[2]=guard
        u.stats[3]=resistance
        u.stats[4]=resistance*3//4
        if match.boss and i==0:
            # The same 2% per awakening rank used for owned ninjas.
            rank=min(20,u.level//3) if u.level>=3 else 0
            u.stats=[v*(100+2*rank)//100 for v in u.stats]
            u.hp=u.stats[0]


def begin(game,session,request,*,route=None):
    state=game.world()
    kind=request.get(1)
    capture=stage=trial=floor=boss=None
    field=False
    rival=None
    if route and kind in (13,25) and 'dungeon' not in state:
        from local_protocol import MAIN_IDS
        name='Escolta · '+route['nickname']
        _,opponents=wild.squad(route['id'],state['level'],MAIN_IDS[route['category']-1])
    elif kind==3 and 'dungeon' not in state:
        from presence import party_index
        from pilots import PARTIES
        idx=party_index(request.get(2),session,state['scene'])
        rival=getattr(game.presence,'parties',{}).get(idx)
        name,category,level,_,team=PARTIES[idx]
        from local_protocol import MAIN_IDS
        opponents=[(role,level) for role in (MAIN_IDS[category-1],*team)]
        if rival:
            rs=rival.world()
            opponents=[(rival.effective_role(r,rs),r[2]) for r in rival.roster() if r[3] is not None][:4]
    elif kind in (65,66) and 'dungeon' not in state:
        current=state.get('group_exam',1)
        floor=exam.group_levels(game,kind-64).get(current)
        if not floor or decode(request.get(5,0)) not in (0,current,floor['battle']):
            raise ValueError('Reabra o Teste Shinobi em grupo para atualizar o andar.')
        if current%5==0:
            boss,opponents=wild.squad(current//5-1,state['level'])
            name=game.ninja_definition(boss)['name']
        else:
            _,opponents=wild.squad(current,state['level'],wild.ALLIES[(current-1)%len(wild.ALLIES)])
            name='Grupo · Andar '+str(current)
    elif kind==5 and 'dungeon' not in state:
        floor,opponents=exam.encounter(game,state,decode(request.get(5,0)))
        name='Teste Shinobi '+str(floor['id'])
        if floor['id']%5==0:
            boss,opponents=wild.squad(floor['id']//5-1,state['level'])
            name=game.ninja_definition(boss)['name']
    elif kind==47 and 'dungeon' not in state:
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
        if info.get('collect'):
            raise ValueError('Aproxime-se de três coelhos brancos no mapa.')
        if active.get('won') or kind not in (1,2,4,6,17,18) or (
                active and state['scene']!=info['scene']):
            raise ValueError('A fase não está ativa.')
        if request.get(7) and decode(request[7])!=stage:
            raise ValueError('A fase solicitada diverge do mapa.')
        name=info['name']
        opponents=[(info['role'],info['level'])]
        if stage==2059:
            opponents.append((11001801,info['level']))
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
        field=True
        seed=state['scene']+npc+state.get('wild_wins',0)
        chosen=role if role in (*wild.BOSSES,wild.KABUTO_SAGE) or seed%3 else None
        boss,opponents=wild.squad(seed,max(state['level'],level),chosen)
        name=game.ninja_definition(boss or role)['name']
    else:
        raise ValueError('Tipo de encontro ainda indisponível.')
    match=Battle(game,kind,state,opponents,name,stage,capture)
    if rival:
        for u in match.living(1):
            if u.role in main_moves():
                u.skills=rival.current_skills(u.role,True,rs)
                u.motions=main_moves()[u.role]
                u.__post_init__()
    if kind in (65,66):
        exam.guests(game,match,session.get('trial_guests',[]),state)
    match.route=route
    match.boss=boss
    match.field=field
    match.floor=floor
    match.trial=trial
    elite=survival.current(state)['mode']>=2 if trial else bool(stage and district(game,stage)['elite'])
    balance(match,floor['id'] if floor else trial or 0,elite)
    if trial:
        run=survival.current(state)
        match.trial_key=(run['day'],run['mode'])
    answer=match.resources()
    session['pve']=match
    return answer


def settle(game,session,match,won):
    if won and (match.living(1) or not match.living(0)):
        raise ValueError('Vitória recusada enquanto houver inimigos vivos.')
    amount=reward=0
    events=session.setdefault('native_events',[])
    if getattr(match,'route',None):
        if won:
            import guild
            try:
                guild.query(game.account,'raid',target=match.route['id'])
            except (OSError,ValueError):
                guild.announcement(session,'A luta terminou, mas a rota já foi encerrada ou não pôde ser confirmada.')
            else:
                guild.announcement(session,'Saque concluído. Você recebeu 30 pontos de contribuição.')
    elif won and match.kind!=3:
        with game.update_world() as (state,db):
            if state['scene']!=match.scene:
                raise ValueError('O mapa mudou durante o combate.')
            from village import monthly_win
            from hall import progress
            progress(state,'wins')
            if match.field:
                progress(state,'field')
            if match.trial or match.floor or match.target or match.field or match.capture:
                monthly_win(state,game.content.get('freePlay'))
            if match.field or match.boss:
                reward=wild.drops(game,state,db,match,session)
                if match.field:
                    state['wild_wins']=state.get('wild_wins',0)+1
            if match.kind in (65,66):
                exam.group_finish(game,state,match,session)
            elif match.floor:
                exam.finish(state,match.floor,session)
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
            if match.floor:
                game.earn(state,match.floor['xp'],match.floor['money'])
            else:
                game.earn(state,amount,amount*2)
            if match.target in chapter.ROUTES:
                chapter.victory(game,state,session,match,amount,runes)
            elif match.target:
                chapter.complete(game,state,match.target,db,session)
            elif match.capture:
                state['last_stage_win']=int(time.time())
        if reward:
            if game.account:
                game.account.pending_award.set()
            else:
                import market
                market.settle(game,reward=reward)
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
    if cmd==AUTO:
        if not match:
            raise ValueError('Nenhum combate ativo.')
        match.auto=not match.auto
        return status()+signed_number(2,int(match.auto))
    if cmd==SPEED:
        session['speed']=2 if decode(request.get(1,0)) else 1
        return status()
    if cmd==LEAVE:
        session.pop('arena_attempted',None)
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
        if match and time.monotonic()-match.sent_at<45:
            raise ValueError('Já existe uma batalha em andamento.')
        session.pop('pve',None)
        if cmd==START and session.get('income') and game.world().get('dungeon',{}).get('won'):
            session['show_finish']=True
            return status(-1,'Fase concluída. Recolha o prêmio para sair.')
        result=enter(game,request) if cmd==ENTER else begin(game,session,request)
        if cmd==ENTER:
            session.pop('arena_attempted',None)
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
        if match.notice:
            game.action_notice=(time.monotonic(),*match.notice)
            match.notice=None
        if sent is None:
            settle(game,session,match,not match.living(1) and bool(match.living(0)))
        else:
            if match.auto_notice:
                session.setdefault('native_events',[]).append(match.auto_notice)
                match.auto_notice=None
            session.setdefault('native_events',[]).extend(sent)
        return b''
    raise ValueError('Comando de combate não reconhecido.')
