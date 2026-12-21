"""Shinobi exam. IDs, lineups, experience and ryos come from ExamConfCFG."""
from functools import lru_cache
import time
from local_protocol import number,blob,status
from world_data import xml_file

INFO,RESET,RAID,CANCEL,NOTIFY,REWARDS,REVIVE,COST=range(221186,221194)
RANK=221444
TEAM=221456
COMMANDS={INFO,RESET,RAID,CANCEL,REWARDS,REVIVE,COST,RANK,TEAM,221460}


@lru_cache(maxsize=2)
def levels(path):
    rows={}
    for r in xml_file(path):
        n=int(r.findtext('id'))
        opponents=[int(r.findtext(f'enemyId{i}')) for i in range(1,5) if r.findtext(f'enemyId{i}')]
        rows[n]=dict(id=n,battle=int(r.findtext('battleId')),opponents=opponents,
                     xp=int(r.findtext('earnExp')),money=int(r.findtext('earnMoney')))
    if set(rows)!=set(range(1,len(rows)+1)):
        raise ValueError('Sequência de andares incompatível com este catálogo.')
    return rows


def state_of(w):
    return w.setdefault('exam',dict(stage=1,best=0,xp=0,money=0,loot={},reset=-1))


def info(r,free=False):
    available=free or r['reset']!=int(time.time())//86400
    return (number(1,r['best'])+number(2,r['stage'])+number(3,r['xp'])+
            number(4,int(available))+number(5,0)+number(6,0)+number(7,r['money']))


def prize(n):
    # A rotating selection of level-one gems, one per win in this ruleset.
    from equipment import GEMS
    return tuple(GEMS)[(n-1)%len(GEMS)]


def floor_rewards(n):
    grants=[(prize(n),1+min(3,n//10))]
    if n%5==0:
        grants.extend(((10800005,1+int(n%10==0)),(10600009,min(30,n+5))))
    return grants


def reward(n,grants=None):
    grants=floor_rewards(n) if grants is None else grants
    return number(1,n)+b''.join(blob(2,number(1,item)+number(2,count)) for item,count in grants if count>0)


def handle(game,cmd,req,session):
    state=game.world()
    r=state_of(state)
    if cmd==INFO:
        n=r['stage']
        result=status()+blob(2,info(r,game.content.get('freePlay')))+number(5,0)
        if n in levels(game.world_data().asset('config/exam/conf/ExamConfCFG.xml')):
            result+=blob(3,reward(n))
        if n>1:
            result+=blob(4,reward(n-1))
        return result
    if cmd==REWARDS:
        return status()+b''.join(blob(2,number(1,int(i))+number(2,q)) for i,q in r['loot'].items())
    if cmd==RESET:
        if session.get('pve'):
            raise ValueError('Termine a luta antes de reiniciar.')
        with game.update_world() as (w,_):
            r=state_of(w)
            today=int(time.time())//86400
            if (r['reset']==today and not game.content.get('freePlay')) or r['stage']==1:
                raise ValueError('Reinício indisponível.')
            r.update(stage=1,reset=-1 if game.content.get('freePlay') else today,loot={},xp=0,money=0)
            return status()+blob(2,info(r,game.content.get('freePlay')))
    if cmd==TEAM:
        return status()+blob(2,group_info(game,state,req.get(1,1)))+number(3,1)
    if cmd==221460:
        return status()+number(2,req.get(1,1))+number(3,state.get('group_exam',1)-1)
    if cmd in (RANK,COST):
        return status()
    raise ValueError('Use o desafio individual. É possível tentar novamente após uma derrota.')


def encounter(game,state,target):
    n=state_of(state)['stage']
    row=levels(game.world_data().asset('config/exam/conf/ExamConfCFG.xml')).get(n)
    if not row or target not in (0,n,row['battle']):
        raise ValueError('Reabra o Teste Shinobi no andar atual.')
    level=min(200,max(state['level'],1+n//3))
    return row,[(rid,level) for rid in row['opponents']]


def ryos(row):
    return row['money']+250*row['id']


def finish(w,row,session):
    r=state_of(w)
    if r['stage']!=row['id']:
        raise ValueError('O andar mudou desde o começo da luta.')
    n=r['stage']
    bag=w.setdefault('items',{})
    grants=[]
    for item,count in floor_rewards(n):
        key=str(item)
        if not bag.get(key) and len(w.get('gear_bag',{}))+sum(bool(v) for v in bag.values())>=60:
            continue
        gain=min(count,999-bag.get(key,0))
        if gain:
            bag[key]=bag.get(key,0)+gain
            r['loot'][key]=r['loot'].get(key,0)+gain
            grants.append((item,gain))
            session['changed_bag']=True
    from journey import xp
    r.update(best=max(n,r['best']),stage=n+1,xp=r['xp']+xp(row['xp']),money=r['money']+ryos(row))
    session.setdefault('native_events',[]).append((NOTIFY,blob(1,info(r))+blob(2,reward(n,grants))))


def group_levels(game,kind):
    if kind not in (1,2):
        raise ValueError('Tipo de grupo inválido.')
    file=f'config/exam/conf/ExamConfTeam{kind+1}CFG.xml'
    return levels(game.world_data().asset(file))


def group_info(game,state,kind):
    from native_fight import player
    rows=group_levels(game,kind)
    current=state.get('group_exam',1)
    shown=min(current,len(rows))
    floor=rows[shown]
    name,category,_=game.character()
    team=game.formation(state,game.roster())
    power=sum(game.attributes(rec,state)[1] for rec in game.roster() if rec[0] in team['keys'])
    member=(blob(1,player(0))+number(2,category)+number(3,power)+blob(4,name)
            +number(6,shown)+number(7,1)+number(8,0)+number(9,floor['battle'])
            +number(10,1)+number(11,current-1)+number(13,power))
    return (blob(1,member)+number(2,0)+number(3,kind)+number(4,shown)+number(5,floor['battle'])
            +number(6,power)+number(7,int(current in rows))
            +blob(8,number(1,prize(current))+number(2,1))+number(9,power))


def group_finish(game,w,match,session):
    n=match.floor['id']
    if n!=w.get('group_exam',1):
        raise ValueError('O andar do grupo mudou. Reabra o teste.')
    item=prize(n)
    bag=w.setdefault('items',{})
    amount=int(bag.get(str(item),0)<999)
    bag[str(item)]=bag.get(str(item),0)+amount
    w['group_exam']=n+1
    session['changed_bag']=True
    kind=match.kind-64
    body=status()+blob(2,number(1,item)+number(2,amount))+blob(3,group_info(game,w,kind))+number(4,kind)+number(5,n)
    session.setdefault('native_events',[]).append((221457,body))


def guests(game,match,ids,state):
    from native_fight import Fighter
    if not ids:
        return
    level=state['level']
    leader=next(u for u in match.living(0) if u.role in __import__('local_protocol').MAIN_IDS)
    for unit in match.living(0):
        if unit!=leader:
            del match.units[unit.pos]
    leader.key=0
    slots=[s for s in (2,4,6,8,0) if s!=leader.pos]
    for i,rid in enumerate(ids):
        stats,_=game.attributes((5000+i,rid,level,None),state)
        skills=game.current_skills(rid)
        match.units[slots[i]]=Fighter(slots[i],rid,level,skills,stats,i+1,stats[0])
