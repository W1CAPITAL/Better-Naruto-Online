"""Persistent item identities across the formation, reserves and inventory."""
from local_protocol import STARTER_GEAR,number,blob,status


def equipped_items(state,seq):
    key=str(seq)
    ids=state.get('gear_ids',{}).get(key)
    for i,item in enumerate(state.get('gear',{}).get(key,[])):
        if item:
            yield i,item,ids[i] if ids else seq*len(STARTER_GEAR)+i+1


def packet(state,index,item,uid):
    level=state.get('gear_levels',{}).get(str(uid),1)
    return (number(1,item)+number(2,1)+number(3,level)+number(5,uid)
            +number(6,0)*5+number(7,index)+number(8,0)*5)


def operate(game,req,session):
    roster=game.roster()
    seq,uid,kind=req.get(2),req.get(3),req.get(1,0)
    if seq not in {r[0] for r in roster} or kind not in (0,1,2,3):
        raise ValueError('Escolha um ninja e uma operação válidos.')
    key=str(seq)
    with game.update_world() as (state,_):
        gear=state.setdefault('gear',{}).setdefault(key,[0]*len(STARTER_GEAR))
        ids=state.setdefault('gear_ids',{}).setdefault(key,[seq*len(STARTER_GEAR)+i+1 for i in range(len(gear))])
        bag=state.setdefault('gear_bag',{})
        levels=state.get('gear_levels',{})
        def put_on(ident):
            item=bag.pop(str(ident))
            slot=STARTER_GEAR.index(item)
            if gear[slot]:
                bag[str(ids[slot])]=gear[slot]
            gear[slot],ids[slot]=item,ident
        if kind==1:
            index=next((i for i,item,item_id in equipped_items(state,seq) if item_id==uid),None)
            if index is None:
                raise ValueError('Peça ausente deste ninja.')
            if len(bag)+sum(bool(n) for n in state.get('items',{}).values())>=60:
                raise ValueError('Mochila cheia.')
            bag[str(uid)]=gear[index]
            gear[index]=ids[index]=0
        elif kind==0:
            if str(uid) not in bag:
                raise ValueError('A peça não está na mochila.')
            put_on(uid)
        else:
            for i,item in enumerate(STARTER_GEAR):
                choices=[n for n,val in bag.items() if val==item]
                if not choices:
                    continue
                best=max(choices,key=lambda n:levels.get(n,1))
                if not gear[i] or levels.get(best,1)>levels.get(str(ids[i]),1):
                    put_on(int(best))
    session.update(changed_bag=True,changed_ninja=seq,changed_player=True)
    return formation(game,roster)


def formation(game,roster):
    state=game.world()
    data=b''
    for rec in roster:
        seq,role,level=rec[:3]
        gear=b''.join(blob(4,packet(state,*v)) for v in equipped_items(state,seq))
        data+=blob(1,number(1,seq)+number(2,game.effective_role(rec,state))+number(3,level)+gear)
    return status()+blob(2,data)


def handle(game,cmd,req,session):
    roster=game.roster()
    if cmd==198657:
        return formation(game,roster)
    if cmd==198658:
        return operate(game,req,session)
    if cmd in (198662,198665):
        uid=req.get(1)
        state=game.world()
        if not any(piece[2]==uid for r in roster for piece in equipped_items(state,r[0])):
            raise ValueError('Peça fora da equipe ou da reserva.')
        if cmd==198662:
            attrs=number(1,0)*5+number(2,1)*5
            return status()+blob(2,attrs)+number(3,0)+number(4,1)+number(5,0)+number(6,1)+number(7,0)+number(8,0)
        return status()+blob(2,number(1,0)+number(2,0)+number(3,0))*5+number(3,0)
    uid,kind=req.get(2),req.get(1,0)
    if type(uid) is not int or uid<1 or kind not in (0,2):
        raise ValueError('Selecione uma peça para fortalecer.')
    with game.update_world() as (state,_):
        choice=next(((r[0],v) for r in roster for v in equipped_items(state,r[0]) if v[2]==uid),None)
        if not choice:
            raise ValueError('Peça não equipada.')
        seq,piece=choice
        levels=state.setdefault('gear_levels',{})
        old=levels.get(str(uid),1)
        level=min(state['level'],old+(state['money']//100 if kind==2 else 1))
        cost=(level-old)*100
        if cost<=0 or state['money']<cost:
            raise ValueError('Confira o nível e o saldo. Cada nível custa 100 ryos.')
        levels[str(uid)]=level
        state['money']-=cost
        equip=packet(state,*piece)
    session.update(changed_ninja=seq,changed_player=True)
    return status()+blob(2,equip)+number(4,cost)+number(6,kind)
