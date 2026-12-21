"""Encounters assigned to field NPCs and every fifth Shinobi floor on S1."""
import time
import secrets
from dataclasses import dataclass
from local_protocol import STARTER_GEAR
from packs import reserve

# NinjaInfoCFG records with a nonzero recruit fragment. In order: Pain, Guy,
# Madara, Hashirama, Indra, Ashura, Orochimaru (war).
BOSSES=(11006531,11001941,11011741,11003341,11014501,11014001,11002161)
KABUTO_SAGE=11002031
ALLIES=(11000801,11000701,11000901,11001101,11001201,11001001,11000201)


@dataclass
class BossGuard:
    """One telegraphed basic attack every two rounds. Positions are formation cells."""
    leader: int
    vigor: int = 3
    phase: int = 1
    due: int = 0
    target: int = -1
    response: str = ''
    warning: str = ''
    posture: int = 60
    ritual: bool = False

    def hit(self,damage,special,chase):
        if not damage:
            return damage,''
        if not self.posture:
            if special:
                self.posture=60
                return damage*2,'Execução · dano dobrado'
            return damage,''
        self.posture=max(0,self.posture-(20 if special else 10 if chase else 5))
        if not self.posture:
            return damage,'Postura quebrada! Use uma esotérica.'
        return damage,''

    def start_round(self, turn, boss, team):
        self.warning = ''
        if not boss.hp or not team:
            self.due = 0
            return
        if (getattr(boss,'role',0)==BOSSES[-1] and self.phase<3 and 4*boss.hp<=boss.stats[0]):
            self.phase=3
            self.ritual=True
            self.target=min(team,key=lambda u:u.hp).pos
            self.response=''
            self.due=turn+1
            self.warning='Transferência de corpo! Acerte uma esotérica no chefe para interromper.'
            return
        if turn % 2 == 0 or self.due==turn:
            return
        self.ritual=False
        threshold=65 if getattr(boss,'role',0)==BOSSES[-1] else 50
        self.phase=max(self.phase,2 if boss.hp*100<=threshold*boss.stats[0] else 1)
        self.vigor = min(3, self.vigor + 1)
        # In phase two the leader hunts the weakest flank. The target locks
        # when the warning plays, never after the player has answered it.
        lane = (boss.pos % 100) // 3
        def priority(u):
            distance = abs(u.pos // 3 - lane)
            return (distance if self.phase == 1 else u.hp/u.stats[0], u.key)
        self.target = min(team, key=priority).pos
        self.response = ''
        self.due = turn+1
        self.warning = f'Fase {self.phase} · Golpe na rodada {self.due} · Vigor {self.vigor}/3 · Postura {self.posture}/60'

    def counter(self, target, damage):
        if self.ritual and target==self.leader and damage>0:
            self.response='parry'
            self.ritual=False
            return damage,'Transferência interrompida!'
        if not self.due or self.response or damage <= 0:
            return damage, ''
        if target == self.leader and self.vigor >= 2:
            self.vigor -= 2
            self.response = 'parry'
            return damage*3//2, f'Aparou! Contra-ataque +50% · Vigor {self.vigor}/3'
        if target != self.leader and self.vigor:
            self.vigor -= 1
            self.response = 'dodge'
            return damage, f'Esquiva preparada · Vigor {self.vigor}/3'
        return damage, ''

    def impact(self, target, damage):
        self.due = 0
        if self.response == 'dodge' or target != self.target:
            return 0, 'Esquiva'
        if self.response == 'parry':
            return 0, 'Guarda quebrada'
        scale = (175,225,250)[self.phase-1]
        return damage*scale//100, 'Golpe pesado' if self.phase == 1 else 'Golpe furioso'


def hunt_win(state,scene,ryos):
    # Only this additional bounty is at risk. The ordinary payout is already earned.
    run=state.setdefault('hunt',{})
    recovered=0
    if run.get('lost_scene')==scene:
        recovered=run.pop('lost',0)
        run.pop('lost_scene',None)
    streak=min(5,run.get('streak',0)+1)
    bonus=ryos*streak//10
    carried=run.get('carried',0)+bonus+recovered
    run.update(streak=streak,carried=carried)
    note=f'Recuperou {recovered} ryos. ' if recovered else ''
    return note+f'Caça +{bonus} ({10*streak}%). Leve {carried} ryos à Folha ou ao Onsen.'


def hunt_loss(state,scene):
    run=state.pop('hunt',{})
    lost=run.get('carried',0)
    if lost:
        state['hunt']=dict(lost=lost,lost_scene=scene)
        return f'Bônus de {lost} ryos no chão. Vença uma caça nesta região antes de outra derrota para recuperar.'
    if run.get('lost'):
        return 'Segunda derrota. O bônus de caça anterior foi perdido.'


def bank_hunt(state):
    run=state.get('hunt',{})
    prize=run.pop('carried',0)
    run.pop('streak',None)
    if prize:
        state['money']+=prize
    if not run:
        state.pop('hunt',None)
    return prize


def squad(seed,level,role=None):
    boss=BOSSES[seed%len(BOSSES)] if role is None else role if role in (*BOSSES,KABUTO_SAGE) else None
    squad=[boss or role]
    for i in range(len(ALLIES)):
        ally=ALLIES[(seed+3*i)%len(ALLIES)]
        if ally not in squad:
            squad.append(ally)
        if len(squad)==4:
            break
    return boss,[(r,min(200,level+(3 if boss else 0))) for r in squad]


def drops(game,w,db,match,session):
    boss=match.boss
    family=8 if boss==KABUTO_SAGE else 2+BOSSES.index(boss) if boss else 1
    from native_fight import add_item
    day=int(time.time())//86400
    if boss:
        first=w.setdefault('boss_supplies',{}).get(str(boss))!=day
        w['boss_supplies'][str(boss)]=day
        rank=max(1,min(4,w['level']//20))
        add_item(w,10600009,(8 if first else 3)*rank)
        if first:
            add_item(w,10800005,rank)
            add_item(w,10830001,rank)
        add_item(w,12300010 if rank>=3 else 12300009,2*rank if first else rank)
        piece=game.ninja_definition(boss)['risingStarTatter']
        cards=w.setdefault('fragments',{})
        cards[piece]=min(999,cards.get(piece,0)+(5 if first else 2)*rank)
        if first and secrets.randbelow(10)==0:
            seq=reserve(db,boss)
            if seq:
                session.setdefault('recruits',[]).append(seq)
        bag=w.setdefault('gear_bag',{})
        items=w.get('items',{})
        if len(bag)+sum(bool(v) for v in items.values())<60 and (first or secrets.randbelow(4)==0):
            uid=max(w.get('next_drop_gear',10000),max((int(key) for key in bag),default=0)+1)
            bag[str(uid)]=secrets.choice(STARTER_GEAR)
            w.setdefault('gear_levels',{})[str(uid)]=max(1,w['level']*3//4)
            w['next_drop_gear']=uid+1
    else:
        add_item(w,secrets.choice((12300006,12300008,10600009,10800003)),1)
    session['changed_bag']=True
    if w.get('drops_paid',{}).get(str(family))!=day:
        w['last_drop']=dict(family=family,day=day)
        return family
    return 0
