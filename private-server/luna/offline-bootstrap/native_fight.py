"""PVE sessions for the native client. Rules and damage values are local to Luna."""
from dataclasses import dataclass, field
import secrets
import time
import json
import re
import scope_rules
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
def catalog_skills():
    root=Path(__file__).parent
    cfg=json.loads((root/'local_world.json').read_text('utf8'))
    return {int(row.findtext('id')):row for row in xml_file(root/cfg['skill_catalog'])}


def ids(row,tag):
    return tuple(int(value) for item in row.findall(tag)
                 for value in (item.text or '').split(',') if value.strip().isdecimal())


@lru_cache(maxsize=1)
def costs():
    return {sid:tuple(max(0,int(r.findtext(k) or 0)) for k in ('mp','enterCd','cd'))
            for sid,r in catalog_skills().items()
            if all((r.findtext(k) or '0').lstrip('-').isdigit() for k in ('mp','enterCd','cd'))}


@dataclass(frozen=True)
class Technique:
    states: tuple
    buffs: tuple
    trigger: int
    threshold: int
    hits: int
    body: bool


@lru_cache(maxsize=None)
def technique(sid):
    row=catalog_skills().get(sid)
    if row is None:
        return Technique((),(),0,0,1,False)
    states=ids(row,'exStates')
    desc=re.sub('<[^>]+>','',row.findtext('desc') or '')
    count=re.search(r'combo de (\d+)',desc,re.I) if 11 in states else None
    chase=row.findtext('type')=='1'
    return Technique(states,ids(row,'buffIds'),
                     (ids(row,'beHitState1') or (0,))[0] if chase else 0,
                     (ids(row,'beHitState1Param') or (0,))[0] if chase else 0,
                     min(30,int(count[1])) if count else 1,
                     ids(row,'type1')==(0,))


# SkillCFG outputs and requirements use distinct numbering. This table covers
# knockdown, float, high float and repel, in that order.
CHASE_CONDITIONS={3:1,1:2,2:3,4:7}
# Buff IDs from the local SkillCFG and the client HintType enum.
BUFF_RULES={
    40000001:('burn',2,0),
    40000006:('confused',2,18),
    40020006:('confused',2,18),
    40000007:('sealed',2,0),
    40000009:('poison',3,2),
    40000042:('palsy',1,20),
    40003042:('palsy',1,20),
    40030040:('marked',2,22),
    40100014:('suppress_status',1,0),
    40110014:('suppress_status',1,0),
    40000003:('blind',2,19),
    40000004:('palsy',2,20),
    40000008:('sleep',2,21),
    40000010:('disabled',2,17),
    40000040:('marked',2,22),
    40010040:('marked',2,22),
    40100011:('poison',3,2),
    40120011:('poison',3,2),
    40101011:('poison',3,2),
    40121011:('poison',3,2),
    40130011:('poison',3,2),
    40100013:('burn',3,1),
    40200013:('burn',3,1),
    40400006:('confused',2,18),
    40400278:('weak',2,0),
    40600094:('bleeding',2,0),
}

# Exact SkillCFG variants. The percent, recipients and lifetime are part of
# the behavior, independent of the animation the selected body can play.
OPENING_STATS={
    21003305:(3,30,5),21013305:(3,30,ROUND_LIMIT),
    21023305:(3,20,5),21103305:(3,20,2),
    21003406:(1,30,5),21013406:(1,30,ROUND_LIMIT),
}
OPENING_SKILLS=frozenset(OPENING_STATS)|{21003407,21001946,21043308,21023316,21053316,21063316,21033308}
ROUND_BLIND={21013407:1,21023407:2}
CHAKRA_HEAL={21003308:5,21023308:10,21033308:10}
PRE_ACTION_HEAL={21003316:20,21033316:25,21043316:25}
LOWEST_ALLY_HEAL={21002315:2,21022315:3,21032315:4}
RECOVERY_ON_HIT={21023316:2,21053316:3,21063316:3}
PASSIVE_IMMUNITY={21001946,21043308,21023316,21053316,21063316}
SENJU_PASSIVES=(OPENING_SKILLS|set(ROUND_BLIND)|set(CHAKRA_HEAL)|set(PRE_ACTION_HEAL)
                |set(LOWEST_ALLY_HEAL)|set(RECOVERY_ON_HIT)
                |{21002317,21022317,21032317,21033407,21073316,21083316})

# SkillCFG describes conditions separately from playback. Rules with no
# number in the local text use the rates defined here for Luna.
INITIAL_MP={21003506:20,21003909:20,21003915:20,21003925:20,21023905:30,
            21023915:30,21033905:40,21033915:40}
ARMOR_NIN={21000254,21020254,21030254}
ARMOR_TAI={21011706,21021706,21031706}
ANTI_CHASE=ARMOR_NIN|ARMOR_TAI|{21008506,21001946,21001945,30000000}
PASSIVE_IMMUNITY.update({21003106,21008506,21400336,21000186})
CHAKRA_HEAL.update({21006605:10,21003205:10,21007704:8,21027704:10,21037704:14})
ROUND_RECOVERY={21000906:10,21000916:10,21000926:10,21020926:12,21030926:12,
                21040926:10,21050926:10}
ALLY_RESTORE={21000325:(1,0),21000335:(1,1),21010325:(1,1),21200335:(1,99),
              21300335:(2,99),21005106:(1,1)}
FALLEN_ALLY={21007211:(10,10),21027211:(10,11),21037211:(10,13),
             21006205:(10,10),21026205:(10,15),21036205:(15,15)}
CHAKRA_LEECH={21201124:70,21301124:100,21008806:100,21208806:100,21308806:100,21004105:50}
DODGE={21000306:15,21000326:15,21003105:15,21000706:15,21000716:15,21001635:40,
       21005206:35,21000185:85}
DOUBLE_ATTACK={21001645,21005208}
OPENING_SKILLS=OPENING_SKILLS|set(INITIAL_MP)|{21001636,21000717}
PERSISTENCE={21000146,29002506,29002705,29003406,29004906,29005505}
FORTITUDE={29000605,29001105,29004305,29007005,29007105,29009206,30000013,
           *range(29012005,29012905,100),*range(29013004,29013904,100)}
REVIVE_ALLY={21002036,21202036,21302036,21402036}
REAPER={21002407:21002409,21022407:21022414}
DODGE.update(dict.fromkeys((21001807,21001817,29000606,29002706,29003206,29004206,29004306),20))
TRIGGERED_PASSIVES=(PERSISTENCE|{21001944,21002166}|SENJU_PASSIVES|OPENING_SKILLS|PASSIVE_IMMUNITY|ARMOR_NIN|ARMOR_TAI|
                    FORTITUDE|REVIVE_ALLY|set(REAPER)|
                    set(ROUND_RECOVERY)|set(ALLY_RESTORE)|set(FALLEN_ALLY)|set(CHAKRA_LEECH)|
                    set(CHAKRA_HEAL)|set(DODGE)|DOUBLE_ATTACK|
                    {21001226,21001218,21001805,21001815,21001809,21007806,21006604,21000925,
                     21000915,21006406,21001637,21000176,21000726,21010916,21020916,21000230})

WATER_DRAGON={21003404,21003408,21023404,21033404,21043404,21053404}
WOOD_DRAGON={21003314,21023314,21033314,21043314,21053314}
WATER_WALL={21003405,21023405,21033405,21043405}
WATER_CRIT={21023404:20,21033404:45}
COOLDOWN_ON_HIT={21043405,21053314}
DAMAGE_MODIFIERS={
    21030256:90,21023405:70,21033405:90,
    21023314:120,21033314:120,21043314:120,21053314:120,
}


def opening_passives(unit):
    return tuple(sid for sid in unit.skills[2:] if sid in OPENING_SKILLS)


EFFECT_NAMES={'burn':'Chamas','blind':'Cegueira','poison':'Veneno','palsy':'Paralisia',
              'disabled':'Imóvel','confused':'Confusão','sleep':'Sono','marked':'Marca',
              'sealed':'Selamento','weak':'Fraqueza','bleeding':'Sangramento',
              'suppress_status':'Imunidade suspensa','slow':'Lentidão'}
EFFECT_IDS={kind:buff for buff,(kind,_,_) in reversed(list(BUFF_RULES.items()))}


def buff_action(unit,buff_id,phase,hint=0,value=0):
    # BUFF_ACTION and BIG_ROUND_CALC are understood by the Flash converter.
    payload=(number(1,1)+blob(2,number(1,buff_id)+number(2,buff_id)+number(3,1))
             +number(3,phase)+number(5,unit.pos)+number(6,unit.pos)+number(7,unit.hp)
             +number(8,int(unit.pos>=100)))
    if hint:
        payload+=blob(10,number(1,hint)+signed_number(2,value))
    return number(1,4)+blob(5,payload)


def bubble_action(unit,caption,seconds=1):
    # DialoguePlayer.onTimerEvent decrements both fields once per SECOND.
    # Zero is invalid. A millisecond count here outlives the battle ACK timeout.
    dialogue=blob(1,caption)+number(2,seconds)+number(3,seconds)+number(4,unit.pos)
    return number(1,9)+blob(9,blob(1,dialogue))


def health_change(unit,diff,hints=()):
    # BaseConverter consumes the active actor before its targets. Loose
    # ProtoNinjaHintInfo entries for a target can be mistaken for an unbound
    # third-party HP change. Keep each hint in that actor's HP record.
    return (signed_number(1,unit.pos)+signed_number(2,unit.hp)
            +blob(3,number(1,0)+number(2,diff))
            +b''.join(blob(3,number(1,kind)+number(2,0)) for kind in dict.fromkeys(hints))
            +signed_number(7,max(0,-diff)))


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
    effects:dict=field(default_factory=dict)
    initiative:int=0
    queue:int=0
    techniques:dict=None
    stacks:int=0
    night_used:bool=False
    no_revive:bool=False
    last_special:int=-99
    toxin_until:int=0
    death_turn:int=0
    modes:int=0
    modes_this_turn:int=0
    modifiers:dict=field(default_factory=dict)
    passive_uses:dict=field(default_factory=dict)
    debuff_stacks:int=0
    revived:bool=False
    healed_stacks:int=0
    curse_stacks:int=0
    cleansed:bool=False

    def status_immune(self):
        return (self.cleansed or bool(PASSIVE_IMMUNITY.intersection(self.skills)) or any(scope_rules.immunity(i) for i in self.skills[2:])) and 'suppress_status' not in self.effects

    def stat(self,index):
        boost=sum(value for stat,value,_ in self.modifiers.values() if stat==index)
        if index in (1,3):
            boost-=8*self.debuff_stacks
        if index==4:
            boost+=30 if 21030254 in self.skills else 15 if 21020254 in self.skills else 0
        if index in (2,4) and 21001218 in self.skills:
            boost+=max(0,150*(self.stats[0]-self.hp)//self.stats[0])
        if index in (2,4) and FORTITUDE.intersection(self.skills):
            boost+=max(0,50*(self.stats[0]-self.hp)//self.stats[0])
        if index in (3,4):
            boost+=10*self.curse_stacks
        if (index in (1,2) and {21006604,21000925}.intersection(self.skills)) or (index==3 and 21000915 in self.skills):
            boost+=10*self.healed_stacks
        return max(1,self.stats[index]*(100+boost)//100)

    def heal(self,amount):
        if not self.hp or 21001946 in self.skills or 'burn' in self.effects:
            return 0
        gained=max(0,min(amount,self.stats[0]-self.hp))
        if gained:
            self.healed_stacks+=1
        self.hp+=gained
        return gained

    @property
    def disabled(self):
        return bool(self.effects.keys() & {'disabled','sleep'})

    @property
    def sealed(self):
        return bool(self.effects.keys() & {'sealed','confused'})

    def effect(self,kind,turns):
        if not self.hp or (kind!='suppress_status' and self.status_immune()):
            return False
        self.effects[kind]=max(self.effects.get(kind,0),turns)
        return True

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
                +b''.join(blob(7,number(1,EFFECT_IDS[k])+number(2,EFFECT_IDS[k])+number(3,1))
                          for k in self.effects if k in EFFECT_IDS and self.hp)
                +number(10,1)+number(11,self.key)+signed_number(12,self.queue)
                +signed_number(13,self.level)+number(20,1000-self.queue))


def arena(world,scene,kind,stage=None):
    # Use a single stable setting per encounter, including retries.
    by_stage={2030:30004,2031:30104,2026:10035,2027:30067,2023:10034,
              4061:30013,4062:300312,4063:30054,4064:30038,4065:10029,4066:30059}
    modes={3:10050,5:300143,65:300168,66:300192,47:300313,22:30124}
    village={2015001:30013,2015002:300312,2015003:10032,2015004:30055,2015007:300160}
    if kind in (1,2) and not stage:
        village.update({2006001:10052,2007001:10022,2009001:30117,2010001:10027,
                        2011001:10051,2013001:30110,2014001:10052,2015006:30025,
                        2015011:30066,2015020:10028,2033001:10031,2034001:30124})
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


def enemy_moves(moves):
    """NPC lists can put the basic attack before the active skill."""
    table=catalog_skills()
    def pick(kind):
        return next((sid for sid in moves if sid in table and table[sid].findtext('type')==kind),None)
    basic=pick('0')
    special=pick('2')
    if basic is None:
        return list(moves)
    return [special or basic,basic]+[sid for sid in moves if sid not in (special,basic)]


HEAL_TEAM={21000304,29000604}
HEAL_SINGLE={29001904}
EVADE_TURN=29004104


class Battle:
    """A round advances only for the matching client acknowledgement."""
    def __init__(self,game,kind,state,opponents,title,target=None,capture=None):
        self.kind=kind
        self.rules=game.content
        self.notice=None
        self.target=target
        self.floor=None
        self.boss=None
        self.guard=None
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
        self.enemy_energy=20
        self.enemy_cast_turn=0
        self.order=[]
        self.actor=game
        self.opening=None
        self.units={}
        self.shown_effects={}
        from clan import MAIN_IDS
        player,category,_=game.character()
        selected=state.get('avatar_slot',{}).get(str(MAIN_IDS[category-1]))
        self.names=(player,title)
        self.main_pos=None
        roster=game.roster()
        team=game.formation(state,roster)
        for record in roster:
            seq=record[0]
            if str(seq) not in team['slots']:
                continue
            slot=team['slots'][str(seq)]
            if seq==0:
                self.main_pos=slot
            role=game.effective_role(record,state)
            stats,_=game.attributes(record,state)
            self.units[slot]=Fighter(slot,role,record[2],game.current_skills(role,main=seq==0,state=state),
                                     stats,team['keys'].index(seq),stats[0])
            from equipment import equipped_items
            self.units[slot].initiative=self.aid.get(7,0)+sum(
                state.get('forge',{}).get(str(uid),0) for _,_,uid in equipped_items(state,seq))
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
        self.chases_used={}
        self.combo_hits=0
        self.party_deaths=0
        self.auto_notice=None
        self.night=[]
        for i,(role,level) in enumerate(opponents):
            info=game.ninja_definition(role)
            # Some scene-only models have placeholder base attributes.
            # Keep them in the formation so the encounter scaling supplies their real stats.
            stats=[max(1,int(info['base'+k])+(level-1)*int(info['growth'+k])//10) for k in STAT_NAMES]
            slot=(104,101,107,103)[i]  # UIData uses (pos-100)//9 for odd team IDs.
            try:
                moves=wild.FIELD_SKILLS.get(role) or main_moves().get(role) or game.current_skills(role)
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
            self.units[slot]=Fighter(slot,role,level,enemy_moves(moves),stats,i,stats[0])
        if not self.living(0) or not self.living(1) or any(not u.skills for u in self.units.values()):
            raise ValueError('Formação ou habilidades incompatíveis com a luta.')
        # Give PvE formations a chance to act in short encounters. Never
        # waive an entry cooldown or fund an expensive ultimate in full.
        if kind!=3:
            ready=[u.cost for u in self.living(1) if self.eligible(u,100)]
            if ready:
                cap=min(100,self.rules.get('combat',{}).get('enemyOpeningCap',40))
                self.enemy_energy=max(20,min(cap,min(ready)))
        world=game.world_data()
        self.background=arena(world,self.scene,kind,target)
        self.arrange()

    def arrange(self):
        # Both boards use the fighter's local perspective. Read each front
        # column top to bottom. Equivalent turns compete on initiative.
        teams=[]
        for side in (0,1):
            team=sorted(self.living(side),key=lambda u:(-(u.pos%100%3),u.pos%100//3))
            teams.extend((i,-u.initiative,u.pos) for i,u in enumerate(team))
        self.order=[]
        for rank,(_,_,pos) in enumerate(sorted(teams)):
            self.units[pos].queue=rank
            self.order.append(pos)

    def effects_delta(self):
        current={(u.pos,k):turns for u in self.units.values() if u.hp
                 for k,turns in u.effects.items() if k in EFFECT_IDS}
        changes=[]
        for pos,k in sorted(self.shown_effects.keys() | current.keys()):
            before=self.shown_effects.get((pos,k),0)
            after=current.get((pos,k),0)
            if bool(before)!=bool(after) or after>before:
                phase=2 if not after else 4 if before else 1
                changes.append(buff_action(self.units[pos],EFFECT_IDS[k],phase))
        self.shown_effects=current
        return changes

    def hud(self):
        rows=[]
        for unit in sorted(self.units.values(),key=lambda u:u.queue):
            if not unit.hp:
                continue
            effects=[f"{EFFECT_NAMES.get(k,k)} ×{n}" for k,n in unit.effects.items()]
            if effects or self.guard and self.guard.due and unit.pos==self.guard.target:
                if unit.pos==self.main_pos:
                    label=self.names[0]
                else:
                    label=self.actor.ninja_definition(unit.role).get('name') or f'Ninja {unit.role}'
                rows.append([int(unit.pos>=100),label,effects,unit.pos])
        guard=self.guard
        active=guard and self.units[guard.leader].hp
        if not rows and not active:
            return None
        return dict(effects=rows,turn=self.turn,guard=dict(phase=guard.phase,vigor=guard.vigor,
            posture=guard.posture,due=guard.due,marked=guard.target,response=guard.response,
            ritual=guard.ritual,attack=guard.windup) if active else None)

    def living(self,side):
        return [u for u in self.units.values() if u.hp>0 and int(u.pos>=100)==side]

    def team(self,side,stage):
        units=self.living(side)
        energy=self.enemy_energy if side else self.energy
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
                +signed_number(11,units[0].role)+signed_number(12,side)+signed_number(13,1)
                # StageActionConverter.isAutoFight checks hasAiLevel, even if its value is zero.
                +(signed_number(16,1) if side==0 and self.auto else b'')+number(23,1))

    def resources(self):
        self.arrange()
        battle_id=number(1,1)+number(2,secrets.randbelow(2**31-1)+1)
        data=(blob(1,self.team(0,True))+blob(1,self.team(1,True))+number(3,0)
              +blob(4,number(1,self.background)+number(2,0))+number(5,self.kind)
              +signed_number(6,0)+signed_number(10,60)+blob(11,battle_id))
        return status()+blob(2,data)+number(3,1)

    def sync(self):
        if self.turn>=ROUND_LIMIT:
            raise ValueError('Limite de dez rodadas atingido.')
        self.turn+=1
        self.chases_used.clear()
        for unit in self.units.values():
            unit.modes_this_turn=0
            unit.passive_uses.clear()
            unit.cleansed=False
            unit.modifiers={key:mod for key,mod in unit.modifiers.items() if mod[2]>=self.turn}
            if self.turn==1:
                continue
            unit.delay=max(0,unit.delay-1)
            if unit.hp:
                for effect in unit.effects.keys() & {'burn','poison','bleeding'}:
                    self.damage(unit,max(1,unit.stats[0]//20),None)
            elif not unit.no_revive and unit.death_turn and 21002166 in unit.skills and self.turn==unit.death_turn+2:
                unit.hp=max(1,unit.stats[0]*40//100)
                unit.death_turn=0
                unit.effects.clear()
            unit.effects={kind:turns-1 for kind,turns in unit.effects.items() if turns>1}
        self.tiny=0
        self.wait=(self.turn,self.turn,None)
        self.sent_at=time.monotonic()
        self.last_action=None
        self.arrange()
        self.order.extend([pos for pos in self.order if DOUBLE_ATTACK.intersection(self.units[pos].skills)])
        data=b''
        if self.turn==1:
            # Deployment passives are a separate phase. Leaders go first.
            self.opening=[(unit,active) for unit in sorted(self.units.values(),key=lambda u:(u.key!=0,u.queue)) if unit.hp
                          if (active:=opening_passives(unit))]
            stage=blob(1,self.team(0,True))+blob(1,self.team(1,True))+signed_number(2,1)
            data=blob(1,number(1,3)+blob(4,stage)+number(101,1))
        else:
            self.change_energy(0,20)
            self.change_energy(1,20)
        # Round triggers affect the next command and run before the first strike.
        for unit in (self.units[pos] for pos in dict.fromkeys(self.order) if self.units[pos].hp):
            for sid in unit.skills[2:]:
                if sid in ROUND_RECOVERY:
                    if sid in (21040926,21050926):
                        self.cleanse(unit,len(unit.effects))
                        unit.cleansed=sid==21050926
                    unit.heal(unit.stat(3)*ROUND_RECOVERY[sid]//100)
                if sid in ROUND_BLIND:
                    for enemy in self.living(int(unit.pos<100))[:ROUND_BLIND[sid]]:
                        enemy.effect('blind',1)
                if sid in (21073316,21083316):
                    allies=self.living(int(unit.pos>=100))[:3 if sid==21073316 else 6]
                    for ally in allies:
                        if ally.delay>1:
                            ally.delay-=1
                        if sid==21083316:
                            self.cleanse(ally,2)
                            ally.heal(unit.stat(3)//5)
        if self.guard:
            self.guard.start_round(self.turn,self.units[self.guard.leader],self.living(0))
        data+=b''.join(blob(1,action+number(101,self.turn*10000+i))
                       for i,action in enumerate(self.effects_delta(),2))
        data+=blob(2,self.team(0,False))+blob(2,self.team(1,False))
        return ROUND,data+number(3,0)+number(4,self.turn)+number(5,self.turn)

    def change_energy(self,side,delta):
        attr='enemy_energy' if side else 'energy'
        before=getattr(self,attr)
        after=max(0,min(100,before+delta))
        setattr(self,attr,after)
        heals=[]
        if after>before:
            for unit in self.living(side):
                rate=max((CHAKRA_HEAL.get(sid,0) for sid in unit.skills),default=0)
                gain=unit.heal(unit.stats[0]*rate//100)
                if gain:
                    heals.append((unit,gain))
        return after-before,heals

    def can_play(self,unit,sid):
        # The HTTP asset request happens *after* START. Check the installed
        # actions when sending each command, never during construction.
        role,available=getattr(self.actor,'actor_motion',(None,()))
        return unit.pos<100 and unit.role==role and sid in available

    def open_next(self,unit,passives):
        side=int(unit.pos>=100)
        labels=[]
        meta=[]
        for sid in passives:
            row=catalog_skills()[sid]
            labels.append(row.findtext('name') or '')
            if sid in INITIAL_MP:
                self.change_energy(side,INITIAL_MP[sid])
            elif sid==21001636:
                for enemy in self.living(1-side):
                    enemy.modifiers[4,sid]=(4,-10,ROUND_LIMIT)
            elif sid==21000717:
                for enemy in self.living(1-side)[:1]:
                    for stat in (2,4):
                        enemy.modifiers[stat,sid]=(stat,-25,ROUND_LIMIT)
            elif sid in OPENING_STATS:
                stat,amount,duration=OPENING_STATS[sid]
                buff=technique(sid).buffs
                for ally in self.living(side):
                    # A second copy of the same named team bonus renews the
                    # duration instead of multiplying the team twice.
                    existing=ally.modifiers.get((stat,'opening'),(stat,0,0))
                    ally.modifiers[stat,'opening']=(stat,max(amount,existing[1]),max(duration,existing[2]))
                    if buff:
                        meta.append(buff_action(ally,buff[0],4,6 if stat==3 else 4,amount))
            elif sid==21003407:
                for enemy in self.living(1-side)[:2]:
                    enemy.effect('blind',1)
        self.last_action=dict(role=unit.role,pos=unit.pos,passives=passives,turn=self.turn,tiny=self.tiny+1)
        # Emit a cast before the stat effects. Non-attacking skills target
        # their caster and must never schedule follow-ups or spend chakra.
        animations=[]
        for sid in passives:
            if self.can_play(unit,sid):
                cast=number(1,unit.pos)+blob(2,signed_number(1,sid))+number(4,1)+number(6,1)
                target=number(1,unit.pos)+number(11,1)
                normal=number(1,0)+blob(2,cast)+blob(4,target)+blob(7,health_change(unit,0))
                animations.append(number(1,1)+blob(2,normal))
        self.last_action['casts']=[sid for sid in passives if self.can_play(unit,sid)]
        meta=(animations or [bubble_action(unit,' · '.join(labels))])+meta
        return self.tiny_round(meta)

    @staticmethod
    def cleanse(unit,count):
        for effect in list(unit.effects)[:count]:
            del unit.effects[effect]

    def before_action(self,src,allies):
        result=[]
        for sid in src.skills[2:]:
            used=src.passive_uses.get(sid,0)
            if used>=2:
                continue
            if sid in (21001637,21000176):
                if sid==21000176 and used:
                    continue
                self.change_energy(int(src.pos>=100),30 if sid==21001637 else 20)
            elif sid==21006406:
                for ally in allies:
                    self.cleanse(ally,1)
            elif sid in (21010916,21020916):
                if sid==21020916:
                    self.cleanse(src,1)
                src.heal(src.stat(3)//10)
            elif sid in ALLY_RESTORE:
                amount,dispel=ALLY_RESTORE[sid]
                for ally in sorted(allies,key=lambda unit:unit.hp/unit.stats[0])[:amount]:
                    self.cleanse(ally,dispel)
                    ally.heal(src.stat(3)//5)
            elif sid in LOWEST_ALLY_HEAL:
                recipients=sorted(allies,key=lambda unit:unit.hp/unit.stats[0])[:LOWEST_ALLY_HEAL[sid]]
                for ally in recipients:
                    gain=ally.heal(src.stat(3)//5)
                    self.cleanse(ally,1)
                    if gain:
                        result.append((ally,gain))
            elif sid in PRE_ACTION_HEAL:
                gain=src.heal(src.stat(3)*PRE_ACTION_HEAL[sid]//100)
                if gain:
                    result.append((src,gain))
                # Senjutsu uses the local skill's ninja/jutsu class. Keep the
                # self-heal independent of which teammates can be cleansed.
                for ally in allies:
                    if not any('senjutsu' in (catalog_skills()[move].findtext('desc') or '').lower()
                               for move in ally.skills if move in catalog_skills()):
                        continue
                    self.cleanse(ally,len(ally.effects))
                    if sid==21043316:
                        for stat in (2,4):
                            key=(stat,'selo')
                            old=ally.modifiers.get(key,(stat,0,0))[1]
                            ally.modifiers[key]=(stat,old+5,ROUND_LIMIT)
            else:
                continue
            src.passive_uses[sid]=used+1
        return result

    def tiny_round(self,actions,last=0):
        if not last:
            actions=actions+self.effects_delta()
        self.tiny+=1
        self.wait=(self.turn,self.turn,self.tiny)
        self.sent_at=time.monotonic()
        state=(blob(10,self.team(0,False))+blob(10,self.team(1,False))+number(100,last))
        payload=b''.join(blob(1,action+(state if index==len(actions)-1 else b'')
                              +number(101,self.turn*10000+self.tiny*100+index))
                         for index,action in enumerate(actions))
        payload+=(number(2,last)+number(3,self.turn)+number(4,self.turn)
                  +number(5,self.tiny)+signed_number(6,ROUND_LIMIT-self.turn))
        return TINY,payload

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
        self.spend(src)
        delta=number(1,0)+signed_number(2,-src.cost)+signed_number(3,src.pos)+blob(4,chakra(self.energy))
        points=signed_number(1,src.pos)+signed_number(2,0)+blob(3,number(1,0))
        return status()+blob(2,delta)+blob(3,self.team(0,False))+blob(4,points)+number(5,dest.pos)

    def spend(self,src):
        if src.pos>=100:
            self.enemy_energy-=src.cost
        else:
            self.energy-=src.cost
        for enemy in self.living(int(src.pos<100)):
            for sid in set(enemy.skills)&CHAKRA_LEECH.keys():
                self.change_energy(int(enemy.pos>=100),src.cost*CHAKRA_LEECH[sid]//100)
        if src.skills[0]==21008507 and src.last_special!=self.turn-1:
            src.delay=1
        else:
            src.delay=max(1,src.cooldown)
        src.last_special=self.turn

    def eligible(self,unit,energy):
        return (unit.hp and not unit.delay and not unit.disabled and not unit.sealed
                and energy>=unit.cost and unit.last_special!=self.turn
                and catalog_skills().get(unit.skills[0]) is not None
                and catalog_skills()[unit.skills[0]].findtext('type')=='2')

    def enemy_target(self,src):
        if not self.eligible(src,self.enemy_energy):
            return None
        sid=src.skills[0]
        if sid in HEAL_TEAM or sid in HEAL_SINGLE:
            return min((u for u in self.living(1) if u.hp<u.stats[0] and 'burn' not in u.effects
                        and 21001946 not in u.skills),key=lambda u:u.hp/u.stats[0],default=None)
        if sid==EVADE_TURN:
            return src
        return min(self.living(0),key=lambda u:u.hp,default=None)

    def cast_enemy(self,src,dest):
        self.spend(src)
        self.enemy_cast_turn=self.turn
        return self.strike(src,dest,True)

    def schedule_chase(self,src,dest,spec):
        if not dest.hp or src.pos//100==dest.pos//100 or ANTI_CHASE.intersection(dest.skills):
            return
        self.combo_hits+=spec.hits
        states={CHASE_CONDITIONS[out] for out in spec.states if out in CHASE_CONDITIONS}
        for ally in sorted(self.living(int(src.pos>=100)),key=lambda unit:unit.key):
            if ally.disabled or ally.effects.keys() & {'palsy','confused'}:
                continue
            for index,sid in enumerate(ally.skills[2:],2):
                entry=technique(sid)
                limit=max(1,(ids(catalog_skills()[sid],'beHitState1Count') or (1,))[0]) if entry.trigger else 0
                if self.chases_used.get((ally.pos,sid),0)>=min(3,limit):
                    continue
                if entry.trigger in states or (entry.trigger==4 and self.combo_hits>=entry.threshold>0):
                    self.follow_up=(ally.pos,dest.pos,index)
                    return

    def damage(self,target,amount,source,*,final=False):
        amount=min(amount,target.hp)
        if not amount or (target.night_used and not final and any(pos==target.pos for pos,_ in self.night)):
            return 0
        if final and amount==target.hp:
            target.no_revive=True
        if source and source.pos//100!=target.pos//100 and {21001805,21001815}.intersection(source.skills):
            amount=min(amount,max(0,target.hp-1))
        if amount and amount==target.hp and 21001944 in target.skills and not target.night_used:
            target.night_used=True
            foe=source if source and source.pos//100!=target.pos//100 else None
            self.night.append((target.pos,foe.pos if foe else None))
            amount-=1
        if not amount:
            return 0
        target.hp-=amount
        target.effects.pop('sleep',None)
        if not target.hp and not target.no_revive and not target.night_used and not target.revived:
            rate=60 if 21001226 in target.skills else 0
            reaper=next((REAPER[s] for s in target.skills if s in REAPER),None)
            if reaper:
                rate=100
                target.skills=[reaper]
                target.__post_init__()
                target.last_special=-1
                self.order=[p for p in getattr(self,'order',()) if p!=target.pos]
            if (not rate and PERSISTENCE.intersection(target.skills)
                    and secrets.randbelow(100)<self.rules.get('combat',{}).get('persistenceChance',30)):
                rate=40
            if rate:
                target.revived=True
                target.hp=max(1,target.stats[0]*rate//100)
                target.effects.clear()
        if not target.hp:
            target.death_turn=self.turn
            for ally in self.living(int(target.pos>=100)):
                for sid in set(ally.skills)&FALLEN_ALLY.keys():
                    used=ally.passive_uses.get(sid,0)
                    if used<6:
                        ally.passive_uses[sid]=used+1
                        mp,pct=FALLEN_ALLY[sid]
                        self.change_energy(int(ally.pos>=100),mp)
                        ally.heal(ally.stats[0]*pct//100)
            self.party_deaths+=int(target.pos<100)
        return amount

    def chakra_notice(self,src):
        skill=signed_number(1,src.skills[0])+signed_number(2,0)
        use=(number(1,0)+number(2,0)+signed_number(3,-src.cost)
             +blob(4,number(1,src.pos)+blob(2,skill))+blob(5,chakra(self.energy)))
        return 196630,blob(1,use)+blob(2,self.team(0,False))

    def strike(self,src,dest,special,follow=None,night=False):
        # IDs and percentages from SkillCFG. Extra damage and chances without
        # numeric definitions follow the local rules and use integer HP.
        prior_hp={u.pos:u.hp for u in self.units.values()}
        side=int(src.pos>=100)
        allies=self.living(side)
        extras=b''
        recipients=[dest.pos]
        hints=[]
        energy_updates=[]
        self.before_action(src,allies)
        if not night:
            if 21001945 in src.skills:
                src.hp=max(1,src.hp-max(1,src.hp//10))
                src.stacks=min(3,src.stacks+1)
            if special and 21001946 in src.skills:
                src.hp=max(1,src.hp-max(1,src.hp//10))

        idx=0 if special or len(src.skills)==1 else 1
        revive=None
        if not special and not night and follow is None and REVIVE_ALLY.intersection(src.skills):
            revive=next((u for u in self.units.values() if not u.hp and not u.no_revive
                         and int(u.pos>=100)==side),None)
            if revive:
                idx=next(i for i,s in enumerate(src.skills) if s in REVIVE_ALLY)
                dest=revive
                recipients=[dest.pos]
        if follow is not None:
            idx=follow
            key=(src.pos,src.skills[idx])
            self.chases_used[key]=self.chases_used.get(key,0)+1
        else:
            self.combo_hits=0
        sid=21001948 if night else src.skills[idx]
        spec=technique(sid)
        if follow is not None and 21000726 in src.skills:
            self.change_energy(side,15)
        types=ids(catalog_skills()[sid],'type1') if sid in catalog_skills() else ()
        pure_nin=types==(1,)
        pure_tai=types==(0,)
        attack,guard=(3,4) if pure_nin or ((special or follow is not None) and not pure_tai) else (1,2)
        power=src.stat(attack)*(100+16*src.modes)//100
        if 21001805 in src.skills or 21001815 in src.skills:
            power=power*(140 if 21001805 in src.skills else 130)//100
        if 'marked' in dest.effects:
            power=power*120//100
        if 'weak' in src.effects:
            power=power*75//100
        if not special:
            power=power*(100+60*src.stacks)//100
        loss=max([100*(u.stats[0]-u.hp)//u.stats[0] for u in allies if 21001946 in u.skills] or [0])
        if not special:
            power=power*(100+2*loss)//100
        crit_bonus=30 if 21032317 in src.skills else 10 if 21022317 in src.skills else 0
        chance=min(100,loss+crit_bonus+WATER_CRIT.get(sid,0))
        critical=bool(chance and secrets.randbelow(100)<chance)
        damage=max(1,(3 if night else 2 if special else 1)*power-dest.stat(guard)//2)
        if critical:
            damage+=damage*3//2 if crit_bonus else damage//2
        damage=damage*DAMAGE_MODIFIERS.get(sid,100)//100
        if src.pos<100:
            damage+=int(damage*self.aid.get(6,0)/100)
            if self.aid.get(5,0) and secrets.randbelow(100)<self.aid[5]:
                damage+=damage//2
        selected_move=(src.techniques or {}).get(sid)
        rules=self.rules.get('combat',{})
        if selected_move and not night:
            self.notice=(sid,selected_move['icon_id'],selected_move['title'])
            if rules:
                key='special' if special else 'chase' if follow is not None else 'attack'
                damage=max(1,damage*rules.get(key,200 if special else 100)//(200 if special else 100))
        blocked=(pure_nin and (21033308 in dest.skills or ARMOR_NIN.intersection(dest.skills))
                 or pure_tai and ARMOR_TAI.intersection(dest.skills))
        immune=bool(blocked or dest.status_immune())
        dodge=False
        if not night and sid!=21001943:
            if follow is None and not special:
                dodge=('blind' in src.effects or 'evasion' in dest.effects
                       or (21001945 in dest.skills and secrets.randbelow(100)<40))
            for passive in dest.skills:
                if passive not in DODGE or dodge:
                    continue
                if passive==21005206 and (special or follow is not None):
                    continue
                if passive in (21001635,21005206,21000185) and dest.passive_uses.get(passive):
                    continue
                if secrets.randbelow(100)<DODGE[passive]:
                    dodge=True
                    dest.passive_uses[passive]=1
        if follow is not None and 21033407 in dest.skills:
            dodge=dodge or secrets.randbelow(100)<50
        reaper=special and sid in REAPER.values()
        if reaper:
            damage=src.stats[0] if sid==21002409 else src.hp
            dodge=immune=False
        elif night:
            damage=dest.hp
            immune=False
        elif dodge or blocked:
            damage=0
        healing=revive is not None or sid==29000603 or special and (sid in HEAL_TEAM or sid in HEAL_SINGLE or sid==EVADE_TURN)
        if healing:
            damage=0
            dodge=immune=False
            if revive:
                revive.hp=max(1,revive.stats[0]//10)
                revive.death_turn=0
                revive.effects.clear()
            elif sid==EVADE_TURN:
                src.effects['evasion']=1
            else:
                for unit in allies if sid in HEAL_TEAM else [dest]:
                    unit.heal(src.stat(3))
        caption=''
        evaded=False
        if self.guard and self.guard.due and not night and not healing and not reaper and follow is None:
            if special and side==0 and dest.pos>=100 and self.units[self.guard.leader].hp:
                damage,caption=self.guard.counter(dest.pos,damage)
            elif (src.pos==self.guard.leader and not special and dest.pos<100
                  and self.guard.due==self.turn):
                if self.guard.ritual:
                    src.heal(src.stats[0]//4)
                    self.guard.ritual=False
                damage,caption=self.guard.impact(dest.pos,damage)
                evaded=not damage
                dodge=dodge or evaded
        if self.guard and side==0 and dest.pos==self.guard.leader and not night and not reaper:
            damage,posture=self.guard.hit(damage,special,follow is not None)
            caption=posture or caption
        before_dead={unit.pos for unit in self.units.values() if not unit.hp}
        damage=self.damage(dest,damage,None if night else src,final=night or reaper and damage>=dest.hp)
        if reaper:
            self.damage(src,src.hp,None,final=True)
        if damage and not night:
            if 21000230 in dest.skills:
                dest.curse_stacks+=1
            if critical and 21001809 in src.skills:
                dest.effect('sealed',2)
            if pure_tai and 21007806 in dest.skills:
                src.effect('poison',3)
            if sid in COOLDOWN_ON_HIT and dest.hp:
                dest.delay+=1
            if sid in WOOD_DRAGON:
                drained,_=self.change_energy(1-side,-100)
                credit,_=self.change_energy(side,-drained)
                energy_updates.extend(((1-side,drained),(side,credit)))
            if critical and {21002317,21022317,21032317}.intersection(src.skills):
                if dest.effect('confused',2):
                    hints.append((dest.pos,18))
            scope_rules.apply(sid,dest,hints)
            if selected_move:
                for buff in selected_move['buffs']:
                    effect=self.rules.get('effects',{}).get(str(buff))
                    if effect:
                        dest.effect('palsy' if effect=='paralysis' else effect,
                                    min(5,rules.get('burn',3) if effect=='burn' else rules.get('control',2)))
            if sid==21001947:
                dest.effect('sealed',2)
            if sid==21002167:
                src.toxin_until=self.turn+1
            if dest.toxin_until and dest.toxin_until>=self.turn and (spec.body or not special):
                if src.effect('poison',3):
                    hints.append((src.pos,2))
        if not healing and not night and not evaded and side!=int(dest.pos>=100):
            for unit in scope_rules.others(sid,dest,self.living(1-side)):
                protected=bool((pure_nin and (21033308 in unit.skills or ARMOR_NIN.intersection(unit.skills)))
                               or (pure_tai and ARMOR_TAI.intersection(unit.skills)))
                if not protected:
                    amount=max(1,(2 if special else 1)*power*(120 if 'marked' in unit.effects else 100)//(120 if 'marked' in dest.effects else 100)-unit.stat(guard)//2)
                    amount=max(1,amount*DAMAGE_MODIFIERS.get(sid,100)//100)
                    if self.damage(unit,amount,src):
                        scope_rules.apply(sid,unit,hints,True)
                extras+=blob(4,number(1,unit.pos)+number(3,0)+number(4,0)+number(5,0)+number(11,1)
                             +number(13,int(protected or unit.status_immune())))
                recipients.append(unit.pos)
        recover=max((RECOVERY_ON_HIT.get(skill,0) for skill in dest.skills),default=0)
        if recover and damage:
            gained=dest.heal(dest.stats[0]*recover//100)
            damage-=gained
            if 21063316 in dest.skills:
                src.debuff_stacks=min(7,src.debuff_stacks+1)
        if night:
            # The final kick sweeps the opposing lane even when its first
            # member dies. Every victim needs both a target and an HP record.
            for unit in scope_rules.others(sid,dest,self.living(1-side)):
                self.damage(unit,unit.hp,None,final=True)
                extras+=blob(4,number(1,unit.pos)+number(3,0)+number(4,0)+number(5,0)+number(11,1))
                recipients.append(unit.pos)
            self.damage(src,src.hp,None,final=True)
        deaths=sum(not unit.hp and unit.pos not in before_dead for unit in self.units.values())
        if deaths:
            for unit in self.units.values():
                if not unit.hp or 21002035 not in unit.skills:
                    continue
                count=min(deaths,3-unit.modes_this_turn)
                unit.modes+=count
                unit.modes_this_turn+=count
                if 'burn' not in unit.effects:
                    heal=min(unit.stats[0]-unit.hp,unit.stats[0]*count//5)
                    if heal:
                        unit.hp+=heal
        if damage and not night and not reaper:
            self.schedule_chase(src,dest,spec)
        motion_index=2 if follow is not None and src.motions else idx
        motion=sid if (night and src.role==11001941) or self.can_play(src,sid) else src.displayed()[min(motion_index,len(src.displayed())-1)]
        self.last_action=dict(role=src.role,pos=src.pos,skill=sid,motion=motion,hp=dest.hp,special=special,
                              chakra=self.enemy_energy if src.pos>=100 else self.energy,
                              target=dest.pos,targets=list(recipients),turn=self.turn,tiny=self.tiny+1)
        self.sent_at=time.monotonic()
        # ProtoActiveSkillInfo.skillIndex signals an actual ultimate. A
        # regular attack or chase must not start an ultimate cooldown.
        skill=signed_number(1,motion)+(signed_number(2,0) if special else b'')
        attacker=number(1,src.pos)+blob(2,skill)+number(4,1)+number(6,1)
        victim=number(1,dest.pos)+number(3,0)+number(4,0)+number(5,0)+number(11,1)
        victim+=number(7,int(critical))+number(8,int(dodge))+number(13,int(immune))
        hit=number(1,int(follow is not None))+blob(2,attacker)+blob(4,victim)+extras
        recipients.extend(pos for pos,hint in hints)
        recipients.extend(pos for pos,u in self.units.items() if u.hp!=prior_hp[pos])
        for pos in dict.fromkeys(recipients):
            unit=self.units[pos]
            hit+=blob(7,health_change(unit,unit.hp-prior_hp[pos],(hint for who,hint in hints if who==pos)))
        if special:
            energy_updates.insert(0,(side,-src.cost if side else 0))
        for changed,delta in energy_updates:
            remaining=self.enemy_energy if changed else self.energy
            hit+=blob(6,number(1,changed)+signed_number(2,delta)
                      +signed_number(3,src.pos)+blob(4,chakra(remaining)))
        last=int(not self.living(0) or not self.living(1))
        # The stock body can still lack this donor's frames. Name the real
        # technique in the native battle as its compatible motion plays.
        actions=[number(1,1)+blob(2,hit)]
        if caption and src.hp and not last:
            actions.append(bubble_action(src,caption))
        return self.tiny_round(actions,last)

    def advance(self,request):
        received=(request.get(1),request.get(2),request.get(3))
        if self.wait!=received:
            print('[battle] unexpected_ack',received,'expected',self.wait,flush=True)
            return []
        self.wait=None
        if not self.living(0) or not self.living(1):
            return None
        if self.opening:
            return [self.open_next(*self.opening.pop(0))]
        while self.night:
            source,target=self.night.pop(0)
            source=self.units[source]
            if source.hp:
                dest=self.units.get(target)
                enemies=self.living(int(source.pos<100))
                lane=source.pos%100//3
                dest=next((u for u in enemies if u.pos%100//3==lane),
                          dest if dest and dest.hp else enemies[0])
                return [self.strike(source,dest,False,night=True)]
        if self.follow_up:
            source,target,index=self.follow_up
            self.follow_up=None
            if self.units[source].hp and self.units[target].hp and not self.units[source].disabled:
                return [self.strike(self.units[source],self.units[target],False,index)]
        # Never interrupt a chain (including a queued last stand) with a dialogue.
        if self.guard and self.guard.warning:
            guard=self.guard
            text,guard.warning=guard.warning,''
            if self.units[guard.leader].hp and self.units[guard.target].hp:
                return [self.tiny_round([bubble_action(self.units[guard.target],text,2)])]
        # One priority reaction per round, after manual inputs and combos.
        # Further casts still have to wait for the fighter's own action.
        if self.kind!=3 and not self.special and self.enemy_cast_turn!=self.turn:
            options=[(u,d) for u in self.living(1) if (d:=self.enemy_target(u)) is not None]
            if options:
                unit,dest=min(options,key=lambda pair:(pair[0].skills[0]==EVADE_TURN,
                              pair[0].pos not in self.order,pair[0].queue))
                if not self.auto or not any(u.queue<unit.queue and self.eligible(u,self.energy)
                                            for u in self.living(0)):
                    return [self.cast_enemy(unit,dest)]
        if self.auto and not self.special:
            eligible=[u for u in self.living(0) if self.eligible(u,self.energy)]
            if eligible:
                unit=min(eligible,key=lambda u:u.queue)
                dest=min(self.living(1),key=lambda u:u.hp)
                if self.guard and (self.guard.ritual or not self.guard.posture):
                    leader=self.units[self.guard.leader]
                    if leader.hp:
                        dest=leader
                elif self.guard and self.guard.due and not self.guard.response:
                    leader=self.units[self.guard.leader]
                    if leader.hp and self.guard.vigor>=2:
                        dest=leader
                    elif leader.hp and self.guard.vigor:
                        dest=min((u for u in self.living(1) if u is not leader),key=lambda u:u.hp,default=dest)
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
            src=self.units[self.order[0]]
            targets=self.living(int(src.pos<100))
            if src.pos>=100 and (dest:=self.enemy_target(src)) is not None:
                return [self.cast_enemy(src,dest)]
            self.order.pop(0)
            if src.hp and not src.disabled:
                if src.skills[0] in REAPER.values():
                    continue
                if src.pos>=100 and (len(src.skills)<2 or src.skills[1] not in catalog_skills()
                                     or catalog_skills()[src.skills[1]].findtext('type')!='0'):
                    # Some supports (e.g. the puppets on floor 476) only have armor.
                    continue
                if 'confused' in src.effects:
                    partners=[unit for unit in self.living(int(src.pos>=100)) if unit is not src]
                    if partners:
                        return [self.strike(src,partners[0],False)]
                    continue
                if self.guard and src.pos==self.guard.leader and self.guard.due==self.turn:
                    marked=self.units[self.guard.target]
                    if not marked.hp:
                        self.guard.due=0
                        continue
                    return [self.strike(src,marked,False)]
                if len(src.skills)>1 and src.skills[1]==29000603:
                    targets=sorted(self.living(int(src.pos>=100)),key=lambda u:u.hp/u.stats[0])
                return [self.strike(src,targets[0],False)]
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


WOLVES=2026
WOLF_GROUPS=((106,118),(107,119),(101,))
INN=2416
INN_ROOMS={2416001:(123,124,125),2416002:(100,112)}
ENTRY_VERSION=3


def wave_rows(world,instance):
    if instance['id']==INN:
        room=2416002 if instance.get('wave') else 2416001
        rows={int(n['id']):n for n in world.npcs(room) if n['npcType']=='2'}
        return [rows[i] for i in INN_ROOMS[room]]
    index=instance.get('wave',0)
    if not 0<=index<len(WOLF_GROUPS):
        raise ValueError('Etapa dos lobos inválida.')
    ids=WOLF_GROUPS[index]
    rows={int(n['id']):n for n in world.npcs(2026001) if n['npcType']=='2'}
    if any(i not in rows for i in ids):
        raise ValueError('Encontro ausente no mapa dos lobos.')
    return [rows[i] for i in ids]


def entry_point(world,stage):
    scene=stage['scene']
    nav=world.navigation(scene)
    if stage['id'] in chapter.ROUTES:
        return nearest(nav,chapter.start_point(world,scene))
    if 'landing' in stage:
        return stage['landing']
    rows=[n for n in world.npcs(scene) if n.get('destPixelPoint')]
    def at(row):
        return tuple(map(int,row['destPixelPoint'].split(',')))
    arrows=[at(n) for n in rows if n['npcType']=='12']
    triggers=[at(n) for n in rows if n['npcType']=='4' and n.get('newplot')
              and int(n['id'])!=stage.get('goal')]
    mobs=[n for n in rows if n['npcType']=='2' and n.get('roleId')!='91100057']
    hazards=[(at(n),max(320,int(n.get('sightRange') or 0)+80)
              if str(n.get('sightRange','')).isdecimal() else 320) for n in mobs]
    center=nav.width//2,nav.height//2
    goal=next((at(n) for n in rows if int(n['id'])==stage.get('goal')),None)
    if goal is None:
        goal=at(mobs[0]) if mobs else center
    if stage['id']==WOLVES:
        # Before arrow 133, outside the sight radius of both first wolves.
        approach=(2220,1400)
    elif triggers:
        approach=triggers[0]
    elif len(arrows)>1:
        x,y=arrows[0]
        approach=(2*x-arrows[1][0],2*y-arrows[1][1])
    elif arrows:
        approach=arrows[0]
    elif mobs:
        # Maps without plot markers enter on the approach side of the room.
        approach=(nav.width-goal[0],nav.height-goal[1])
    else:
        approach=center
    if stage.get('collect'):
        # The rabbits move. Starting within the catch radius skips the chase.
        hazards=[(at(n),200) for n in rows if n.get('roleId')=='19006301']
    stage['landing']=nav.landing(approach,goal,hazards)
    return stage['landing']


def recover_entry(game):
    # Older clients persisted a position next to the boss even on initial
    # entry. Move the active party once without charging a second entry fee.
    inst=game.world().get('dungeon')
    if (not inst or inst.get('won') or inst.get('route_version',0)>=ENTRY_VERSION
            or inst['id'] in chapter.ROUTES or inst.get('caught')):
        return
    stage=district(game,inst['id'])
    x,y=entry_point(game.world_data(),stage)
    with game.update_world() as (state,_):
        if state.get('dungeon')==inst:
            state.update(scene=stage['scene'],x=x,y=y)
            state['dungeon']['route_version']=ENTRY_VERSION
    if getattr(game.account,'checkpoint',None):
        game.account.checkpoint.set()


def enter(game,request):
    stage=district(game,request.get(1))
    scene=stage['scene']
    x,y=entry_point(game.world_data(),stage)
    with game.update_world() as (state,_):
        if not state.get('intro_route') and not game.content.get('freePlay'):
            raise ValueError('Ative a rota de introdução primeiro.')
        previous=state.get('dungeon')
        if previous and previous['id']!=stage['id']:
            raise ValueError('Saia da fase atual primeiro.')
        if not previous:
            cost=10 if stage['elite'] else 5
            if state['strength']<cost:
                raise ValueError(f'Saúde insuficiente. Esta fase custa {cost}.')
            state['strength']-=cost
            state['dungeon']=dict(id=stage['id'],route_version=ENTRY_VERSION,back={k:state[k] for k in ('scene','x','y')})
            state.update(scene=scene,x=x,y=y)
        else:
            scene,x,y=state['scene'],state['x'],state['y']
    return status()+number(2,stage['id'])+number(3,scene)+blob(4,point(x,y))


def leave(game):
    with game.update_world() as (state,db):
        if chapter.school_ready(state.get('dungeon')):
            chapter.close_route(game,state,db,{})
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
    if stage['id']==INN:
        inst=state['dungeon']
        if inst.get('won') or inst.get('portal_ready'):
            return []
        return wave_rows(game.world_data(),inst)
    if stage['scene']!=state['scene'] or state['dungeon'].get('won'):
        return []
    rows=game.world_data().npcs(stage['scene'])
    if stage['id']==WOLVES:
        return wave_rows(game.world_data(),state['dungeon'])
    from encounters import SQUADS
    if stage['id'] in SQUADS:
        team=SQUADS[stage['id']]
        enemies=[n for n in rows if n['npcType']=='2' and int(n.get('roleId') or 0) in team]
        if stage['id']!=2027:
            return [n for n in enemies if n['roleId']==str(team[0])][:1]
        # The first two actors also have duplicate dialogue variants.
        by_role={}
        for row in enemies:
            by_role.setdefault(int(row['roleId']),row)
        return [by_role[role] for role in team if role in by_role]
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


def online_balance(game,match,state,step,elite):
    from accounts import remote
    allies,rivals=match.living(0),match.living(1)
    data=dict(op='open',kind=match.kind,level=state['level'],step=step,elite=bool(elite),
              stage=district(game,match.target)['level'] if match.target else 0,
              boss=bool(match.boss),field=bool(match.field),
              party=[u.stats[:4] for u in allies],rivals=[[u.role,u.level] for u in rivals])
    result=remote(game.account.origin,'battle',data,game.account.token)
    stats=result.get('stats')
    if (not isinstance(result.get('ticket'),str) or not isinstance(stats,list)
            or len(stats)!=len(rivals) or any(not isinstance(row,list) or len(row)!=5
            or any(type(n) is not int or n<0 or n>2147483647 for n in row) or not row[0] for row in stats)):
        raise ValueError('Resposta de combate inválida do S1.')
    match.ticket=result['ticket']
    match.fighters=(allies,rivals)
    for u,values in zip(rivals,stats):
        u.stats=values
        u.hp=values[0]


def online_result(game,match):
    from accounts import remote
    allies,rivals=match.fighters
    data=dict(op='finish',ticket=match.ticket,turn=match.turn,
              allies=[u.hp for u in allies],enemies=[u.hp for u in rivals])
    result=remote(game.account.origin,'battle',data,game.account.token)
    if not all(type(result.get(k)) is int and 0<=result[k]<=1000000 for k in ('xp','money','runes')):
        raise ValueError('Recompensa inválida do S1.')
    return result


def begin(game,session,request,*,route=None):
    state=game.world()
    kind=request.get(1)
    capture=stage=trial=floor=boss=None
    field=False
    captain=False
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
        expected=2416002 if stage==INN and active.get('wave') else info['scene']
        if active.get('won') or kind not in (1,2,4,6,17,18) or (
                active and state['scene']!=expected):
            raise ValueError('A fase não está ativa.')
        if request.get(7) and decode(request[7])!=stage:
            raise ValueError('A fase solicitada diverge do mapa.')
        name=info['name']
        from encounters import SQUADS
        opponents=[(role,info['level']) for role in SQUADS.get(stage,(info['role'],))]
        npc=decode(request.get(3,0))
        if stage==2059:
            opponents.append((11001801,info['level']))
        if stage in (WOLVES,INN):
            if not active:
                raise ValueError('Entre na fase primeiro.')
            if active.get('portal_ready'):
                raise ValueError('Use o portal para seguir à próxima sala.')
            group=wave_rows(game.world_data(),active)
            if npc and not any(int(n['id'])==npc for n in group):
                raise ValueError('Esse grupo de inimigos não está ativo.')
            if npc:
                group.sort(key=lambda n:int(n['id'])!=npc)
            opponents=[(int(n['roleId']),int(n['level'])) for n in group]
        elif stage in chapter.ROUTES:
            opponents=chapter.encounter(game,state,kind,request)
        elif npc and active and stage in SQUADS:
            row=next((n for n in npcs(game,state) if int(n['id'])==npc),None)
            if row:
                opponents.sort(key=lambda pair:pair[0]!=int(row['roleId']))
        # The party can now outlevel the early route. Keep a margin for beginners.
        hero=state['level']
        level_floor=max(1,hero-2 if hero<10 else hero+min(6,hero//15))
        opponents=[(role,min(100,max(level,level_floor))) for role,level in opponents]
    elif kind in (1,2):
        npc=decode(request.get(3,0))
        target=game.world_data().enemies(state['scene']).get(npc)
        if not target:
            raise ValueError('Inimigo ausente nesta cena.')
        _,(x,y),level,role=target
        if (x-state['x'])**2+(y-state['y'])**2>400**2:
            raise ValueError('Aproxime-se do inimigo.')
        field=True
        boss,opponents=wild.field_party(state['scene'],role,level,state['level'])
        captain=state['scene']==wild.BRASA_FOREST and role==wild.BRASA_CAPTAIN
        name=game.ninja_definition(role)['name']
    else:
        raise ValueError('Tipo de encontro ainda indisponível.')
    match=Battle(game,kind,state,opponents,name,stage,capture)
    if stage in (WOLVES,INN):
        match.wave=active.get('wave',0)
    match.auto=bool(state.get('auto_battle',session.get('auto_battle',True)))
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
    if boss or captain:
        match.guard=wild.BossGuard(match.living(1)[0].pos,pattern='brasa' if captain else '')
    match.captain=captain
    match.field=field
    match.floor=floor
    match.trial=trial
    elite=survival.current(state)['mode']>=2 if trial else bool(stage and district(game,stage)['elite'])
    step=floor['id'] if floor else trial or 0
    if getattr(game,'online_battles',False):
        online_balance(game,match,state,step,elite)
    else:
        balance(match,step,elite)
    if trial:
        run=survival.current(state)
        match.trial_key=(run['day'],run['mode'])
    answer=match.resources()
    session['pve']=match
    if not session.get('expedition'):
        game.map_controls=False
    if match.guard:
        from guild import announcement
        announcement(session,'Golpe anunciado! Acerte uma esotérica no chefe para aparar (2 de vigor) ou em um aliado dele para esquivar (1).')
    return answer


def settle(game,session,match,won,*,unconfirmed=False):
    if won and (match.living(1) or not match.living(0)):
        raise ValueError('Vitória recusada enquanto houver inimigos vivos.')
    amount=reward=0
    receipt=None
    events=session.setdefault('native_events',[])
    payout=None
    if won and getattr(match,'ticket',None):
        try:
            payout=online_result(game,match)
        except (ValueError,OSError) as error:
            # Never leave Flash waiting for the next ACK or award an unconfirmed win.
            settle(game,session,match,False,unconfirmed=True)
            import guild
            guild.announcement(session,'O S1 não confirmou a vitória. '+str(error)[:100])
            return status()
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
            from hall import progress
            progress(state,'wins')
            if match.field:
                progress(state,'field')
            if match.kind in (71,72):
                from routines import record
                record(state,match.kind)
            from festival import point
            point(state)
            from village import frontier_progress, monthly_win
            if match.trial or match.floor or match.target or match.field or match.capture or match.kind in (71,72,73):
                monthly_win(state,game.content.get('freePlay'))
                from luna_menu import award_warehouse_currency
                award_warehouse_currency(state,session,moon=bool(match.trial or match.floor),
                                         boss=bool(match.boss))
            if match.field and match.boss:
                frontier_progress(state,match.boss)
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
            runes=add_item(state,10600009,payout['runes'] if payout else (5 if match.capture else 2))
            if runes or match.target:
                session['changed_bag']=True
            amount=10*sum(u.level for u in match.units.values() if u.pos>=100)
            if match.target:
                amount+=amount*game.benefits.current(state)[0]*5//100
            if match.floor:
                game.earn(state,match.floor['xp'],exam.ryos(match.floor))
            else:
                if payout:
                    amount,ryos=payout['xp'],payout['money']
                else:
                    ryos=amount*2
                    if match.target:
                        ryos+=50*district(game,match.target)['level']
                    elif match.field or match.trial:
                        ryos+=20*state['level']
                game.earn(state,amount,ryos)
                if match.field:
                    from guild import announcement
                    announcement(session,wild.hunt_win(state,match.scene,ryos))
                from journey import xp
                amount=xp(amount)
            if getattr(match,'expedition',None):
                from routines import finish_wave
                finish_wave(game,state,db,session,*match.expedition)
            elif match.target in (WOLVES,INN):
                inst=state['dungeon']
                if (inst.get('id')!=match.target or inst.get('won') or inst.get('portal_ready')
                        or inst.get('wave',0)!=match.wave):
                    raise ValueError('O encontro já foi resolvido.')
                old=wave_rows(game.world_data(),inst)
                for key,value in (('xp',amount),('ryos',ryos),('runes',runes),('deaths',match.party_deaths)):
                    inst[key]=inst.get(key,0)+value
                if match.wave+1<(len(WOLF_GROUPS) if match.target==WOLVES else len(INN_ROOMS)):
                    update=b''.join(blob(1,chapter.npc_wire(n,False)) for n in old)
                    if match.target==INN:
                        inst['portal_ready']=True
                        from guild import announcement
                        announcement(session,'Siga pelo portal à direita para chegar à segunda sala.')
                    else:
                        inst['wave']=match.wave+1
                        new=wave_rows(game.world_data(),inst)
                        update+=b''.join(blob(1,chapter.npc_wire(n)) for n in new)
                    events.append((chapter.NPC_UPDATE,update))
                else:
                    receipt=stage_receipt(state,match.target,inst['xp'],inst['ryos'],inst['runes'],inst['deaths'])
                    chapter.complete(game,state,match.target,db,session)
            elif match.target in chapter.ROUTES:
                chapter.victory(game,state,session,match,amount,ryos,runes)
            elif match.target:
                receipt=stage_receipt(state,match.target,amount,ryos,runes,match.party_deaths,
                                      district(game,match.target)['elite'])
                chapter.complete(game,state,match.target,db,session)
            elif match.capture:
                state['last_stage_win']=int(time.time())
        match.paid=True
        if reward:
            if game.account:
                game.account.pending_award.set()
            else:
                import market
                market.settle(game,reward=reward)
        session.update(changed_player=True,task_updated=True)
        if payout:
            game.account.checkpoint.set()
    elif match.field and not unconfirmed:
        with game.update_world() as (state,_):
            message=wild.hunt_loss(state,match.scene)
        if message:
            from guild import announcement
            announcement(session,message)
            if getattr(game.account,'checkpoint',None):
                game.account.checkpoint.set()
    session.pop('pve',None)
    if not session.get('expedition'):
        game.map_controls=False
    session.pop('capture_target',None)
    events.insert(0,match.over(won))
    if match.capture:
        award=blob(2,number(1,10600009)+number(2,runes)) if won and runes else b''
        events.append((214277,number(1,match.capture if won else 0)+award))
    if receipt is not None:
        session['income']=receipt
        session['pending_finish']=True
    return status()


def add_item(state,item,quantity):
    key=str(item)
    items=state.setdefault('items',{})
    current=items.get(key,0)
    if not current and len(state.get('gear_bag',{}))+sum(bool(n) for n in items.values())>=60:
        return 0
    added=min(quantity,999-current)
    if added>0:
        items[key]=current+added
    return max(0,added)


def stage_receipt(state,stage,xp,ryos,runes,deaths,elite=False):
    first=not state.get('cleared',{}).get(str(stage))
    rewards=[(10600009,runes),(10800036,add_item(state,10800036,2 if elite else 1))]
    if first:
        item=10800005 if elite else 12300006
        rewards.append((item,add_item(state,item,1)))
    if not elite:
        key=str(chapter.NARUTO_FRAGMENT)
        cards=state.setdefault('fragments',{})
        count=min(25 if first else 10,999-cards.get(key,0))
        cards[key]=cards.get(key,0)+count
        rewards.append((int(key),count))
    return dict(xp=xp,ryos=ryos,deaths=deaths,items=[row for row in rewards if row[1]])


def receipt_body(receipt,summary=False):
    items=receipt['items']
    groups=[[entry] for entry in items[:2]]
    if items[2:]:
        groups.append(items[2:])
    award=(number(1,receipt['ryos'])+number(2,0)+number(3,receipt['xp'])
           +number(4,int(len(groups)>2))+number(5,min(2,len(groups)))+number(10,receipt['deaths']))
    for index,group in enumerate(groups):
        encoded=b''.join(blob(2,number(1,item)+number(2,count)) for item,count in group)
        award+=blob(8,number(1,1 if index==2 else 2)+encoded)
    if summary:
        return status()+blob(2,award)
    results=number(1,1)+number(2,1)+number(3,int(receipt['deaths']<3))
    return status()+number(2,1)+blob(3,award)+blob(4,results)


def handle(game,cmd,request,session):
    match=session.get('pve')
    if cmd==CONFIRM:
        if session.pop('pending_finish',False):
            session['show_finish']=True
        return status()
    if cmd==AUTO:
        if not match:
            raise ValueError('Nenhum combate ativo.')
        enabled=not match.auto
        with game.update_world() as (state,_):
            state['auto_battle']=enabled
        match.auto=enabled
        session["auto_battle"]=match.auto
        if getattr(game.account,'checkpoint',None):
            game.account.checkpoint.set()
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
            session['changed_player']=True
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
