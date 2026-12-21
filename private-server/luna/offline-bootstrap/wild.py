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
