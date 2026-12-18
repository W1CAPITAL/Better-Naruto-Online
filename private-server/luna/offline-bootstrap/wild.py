"""Encounters assigned to field NPCs and every fifth Shinobi floor on S1."""
import time
import secrets
from local_protocol import STARTER_GEAR
from packs import reserve

# NinjaInfoCFG records with a nonzero recruit fragment. In order: Pain, Guy,
# Madara, Hashirama, Indra, Ashura, Orochimaru (war).
BOSSES=(11006531,11001941,11011741,11003341,11014501,11014001,11002161)
KABUTO_SAGE=11002031
ALLIES=(11000801,11000701,11000901,11001101,11001201,11001001,11000201)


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
    items=w.setdefault('items',{})
    reward=secrets.choice((12300009,12300010,12300006,10800005,10830001) if boss else
                          (12300006,12300008,10600009,10800003))
    items[str(reward)]=min(999,items.get(str(reward),0)+(5 if boss else 1))
    if boss:
        # Award fragments even when the whole character cannot be added.
        piece=game.ninja_definition(boss)['risingStarTatter']
        cards=w.setdefault('fragments',{})
        cards[piece]=min(999,cards.get(piece,0)+3)
        if secrets.randbelow(10)==0:
            seq=reserve(db,boss)
            if seq:
                session.setdefault('recruits',[]).append(seq)
        bag=w.setdefault('gear_bag',{})
        if len(bag)+sum(bool(v) for v in items.values())<60 and secrets.randbelow(4)==0:
            uid=w.get('next_drop_gear',10000)
            bag[str(uid)]=secrets.choice(STARTER_GEAR)
            w.setdefault('gear_levels',{})[str(uid)]=max(1,w['level']*3//4)
            w['next_drop_gear']=uid+1
    session['changed_bag']=True
    day=int(time.time())//86400
    if w.get('drops_paid',{}).get(str(family))!=day:
        w['last_drop']=dict(family=family,day=day)
        return family
    return 0
