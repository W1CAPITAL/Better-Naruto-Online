"""S1 rules for the installed HomePlugin and its world scene."""
import time
import zlib

from festival import start_day
from local_protocol import blob, number, status
from village import activity, credit_prizes

SCENE=2015099
TRAVEL=199451
INFO,TREE,WATER,WISH=199442,199445,199446,199447
BATH_INFO,BATH,BATH_LEAVE=200193,200199,200200
VISITORS,TALK=260864,260865
# A missing response to a busy command can strand the map behind the loading mask.
UNAVAILABLE={199424,199426,199427,199428,199429,199440,199441,199444,199448,
             200194,200195,260866,260868,260869,260871,260872,260873}
COMMANDS={TRAVEL,INFO,TREE,WATER,WISH,199443,199450,199425,199428,199430,
          BATH_INFO,BATH,BATH_LEAVE,200196,VISITORS,TALK,260870,261910}|UNAVAILABLE
VISITS={1:(1250,830,1),3:(1720,930,8),5:(1360,720,15)}
PRIZES=((11000001,10000),(10800005,3),(10600009,15),(12300009,12),
        (12300006,12),(10800038,10))
LEVEL=3


def bath_config(data,packed):
    # SpringBathEffectConfigCFG, row 2. The .cfg is a compressed AMF object.
    raw=zlib.decompress(data)
    if packed:
        signature=b'buyHelpCost\x04\x81\x34\x04\x02\x04\x02\x04\x28\x04\x0a\x01'
        if not raw.endswith(signature):
            return data
        raw=raw[:-4]+bytes([LEVEL])+raw[-3:]
    else:
        raw=raw.replace(b'<openLevel>40</openLevel>',f'<openLevel>{LEVEL}</openLevel>'.encode())
    return zlib.compress(raw)


def restore(state):
    point=state.pop('garden_origin',None)
    if state['scene']==SCENE and point:
        state.update(zip(('scene','x','y','direction'),point))


def travel(game,session,op):
    if op not in (1,2) or session.get('pve'):
        raise ValueError('Saia da batalha ou use a entrada do Jardim.')
    with game.update_world() as (w,_):
        if w.get('dungeon'):
            raise ValueError('Saia da fase antes de entrar no Jardim.')
        if op==1:
            if w['level']<LEVEL:
                raise ValueError('O Jardim abre no nível 3.')
            if w['scene']!=SCENE:
                game.world_data().navigation(SCENE).validate_route([(1400,950)])
                w['garden_origin']=[w[k] for k in ('scene','x','y','direction')]
                w.update(scene=SCENE,x=1400,y=950,direction=1)
        else:
            if w['scene']!=SCENE or not w.get('garden_origin'):
                raise ValueError('Você já saiu do Jardim.')
            restore(w)
        point=b''.join(number(i,w[k]) for i,k in enumerate(('scene','x','y','direction'),1))
    return status()+blob(2,point)


def tree(w,today):
    garden=w.get('wish_tree',{})
    total=garden.get('wishes',0)
    pending=garden.get('water')==today and garden.get('claimed')!=today
    available=garden.get('water')!=today
    level=min(10,1+total//3)
    values=(level,total%3,int(pending),1,int(available),0,3)
    return int(pending),b''.join(number(i,v) for i,v in enumerate(values,1))


def gift(item,count):
    return number(1,item)+number(2,count)


def wish(game,session,cmd,req,today):
    with game.update_world() as (w,_):
        garden=w.setdefault('wish_tree',{})
        if cmd==WATER:
            if garden.get('water')==today:
                raise ValueError('A árvore já foi regada hoje.')
            garden['water']=today
            ready,body=tree(w,today)
            return status()+number(2,ready)+number(3,0)+blob(4,body)
        index=req.get(1,0)
        if type(index)!=int or not 0<=index<len(PRIZES) or not tree(w,today)[0]:
            raise ValueError('Regue a árvore e escolha um prêmio por dia.')
        credit_prizes(w,[PRIZES[index]])
        garden.update(claimed=today,wishes=garden.get('wishes',0)+1)
    session.update(changed_bag=True,changed_player=True)
    return status()+blob(2,gift(*PRIZES[index]))


def visitors(w,today):
    body=b''
    total=0
    for visitor,(x,y,_) in VISITS.items():
        bond=w.get('garden_bonds',{}).get(str(visitor),{})
        level=1+min(8,bond.get('talks',0)//3)
        total+=level
        values=(visitor,level,bond.get('talks',0)%3*3,0,1,int(bond.get('day')==today),x,y)
        info=b''.join(number(i,v) for i,v in enumerate(values,1))
        body+=blob(1,info+blob(9,number(6,0)+number(7,0)))
    return status()+number(2,total)+blob(3,body)+number(4,0)+blob(5,number(1,total)+number(2,0)+number(3,len(VISITS)))


def handle(game,session,cmd,req):
    if cmd in UNAVAILABLE:
        return status(-1,'Esta ação do Jardim ainda não está disponível no S1.')
    if cmd==TRAVEL:
        return travel(game,session,req.get(1))
    now=int(time.time())
    today=start_day(now)
    w=game.world()
    ready=w['level']>=LEVEL and w.get('onsen_ready_at',0)<=now
    if cmd==BATH_INFO:
        return (status()+number(2,180 if ready else 0)+number(3,w['strength'])
                +number(4,0)+number(5,0)+number(6,game.character()[1]))
    if cmd==INFO:
        pending,_=tree(w,today)
        growth=2 if pending else int(w.get('wish_tree',{}).get('water')!=today)
        return status()+number(2,growth)+number(3,pending)+number(4,1)+number(5,0)+number(6,int(not ready))+number(7,0)
    if cmd==VISITORS:
        return visitors(w,today)
    if cmd==199425:
        return status()+number(3,0)
    if cmd==260870:
        return status()+blob(2,number(2,0)+number(3,0)+number(4,0))
    if cmd in (199443,199450,199430,200196,BATH_LEAVE,261910):
        return status()
    if w['scene']!=SCENE or w['level']<LEVEL or session.get('pve'):
        raise ValueError('Entre no Jardim para usar esta função.')
    if cmd==TREE:
        pending,body=tree(w,today)
        items=b''.join(blob(2,gift(*p)) for p in PRIZES)
        return status()+number(2,pending)+blob(3,body)+b''.join(blob(4,number(1,i)+items) for i in range(1,11))
    if cmd in (WATER,WISH):
        return wish(game,session,cmd,req,today)
    if cmd==BATH:
        activity(game,session,'/onsen','')
        return status()+number(2,0)+number(3,game.world()['strength'])+number(4,0)+number(5,0)
    if cmd==TALK:
        visitor=req.get(1)
        choice=req.get(2,0)
        if visitor not in VISITS or choice not in (0,1,2):
            raise ValueError('Conversa inválida.')
        gain=0
        if choice:
            with game.update_world() as (w,_):
                bond=w.setdefault('garden_bonds',{}).setdefault(str(visitor),{})
                if bond.get('day')!=today:
                    bond.update(talks=bond.get('talks',0)+1,day=today)
                    gain=3
        return status()+number(2,visitor)+number(3,VISITS[visitor][2])+number(4,gain)
    raise ValueError('Função ainda indisponível no Jardim.')
