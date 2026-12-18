"""Persistent item identities across the formation, reserves and inventory."""
from local_protocol import STARTER_GEAR,number,blob,status


# Level-one gems in GemItemCFG. The order follows STAT_NAMES in this build.
GEMS={40701101:(15,0,0,0,0),40702101:(0,10,0,0,0),40703101:(0,0,6,0,0),
      40704101:(0,0,0,10,0),40705101:(0,0,0,0,6)}


def jade(item,count=1):
    return number(1,item)+number(2,count)+number(3,0)


def bonus(state,uid):
    key=str(uid)
    level=state.get('forge',{}).get(key,0)
    polish=state.get('polish',{}).get(key,[0]*5)
    result=[level+p for p in polish]
    for gem in state.get('inlays',{}).get(key,[]):
        result=[a+b for a,b in zip(result,GEMS[gem])]
    return result


def attrs(level):
    return number(1,level)*5+number(2,min(10,level+1))*5


def quality(state,key):
    return b''.join(blob(2,number(1,n)+number(2,n)+number(3,0))
                    for n in state.get('polish',{}).get(key,[0]*5))


def insert(state,req,uid):
    from local_protocol import fields
    cmd=req.get(1,0)
    if req.get(5,0)!=0 or cmd not in range(4):
        raise ValueError('Selecione uma peça e uma operação de magatama.')
    items=state.setdefault('items',{})
    gems=state.setdefault('inlays',{}).setdefault(str(uid),[])
    if cmd in (0,2):
        if cmd==0:
            if not isinstance(req.get(3),bytes):
                raise ValueError('Escolha uma magatama.')
            index=fields(req[3])
            item=index.get(2)
            if item is None and type(index.get(1)) is int and index[1]<len(items):
                item=int(sorted(items)[index[1]])
            selected=[item]
        else:
            selected=[item for item in GEMS if items.get(str(item),0) and item not in gems]
        if not selected:
            raise ValueError('Sem magatamas disponíveis para esta peça.')
        for item in selected:
            if item not in GEMS or item in gems or not items.get(str(item),0):
                raise ValueError('Use uma magatama de cada atributo por peça.')
            items[str(item)]-=1
            gems.append(item)
    else:
        slot=req.get(4,0)
        if not gems or (cmd==1 and slot>=len(gems)):
            raise ValueError('Espaço vazio.')
        removed=[gems.pop(slot)] if cmd==1 else gems[:]
        if cmd==3:
            gems.clear()
        for gem in removed:
            if items.get(str(gem),0)>=999:
                raise ValueError('Libere espaço na pilha da mochila.')
            items[str(gem)]=items.get(str(gem),0)+1
    return cmd


def improve(game,roster,cmd,req,session):
    uid=req.get({198660:2,198663:4,198666:1}[cmd])
    key=str(uid)
    with game.update_world() as (w,_):
        owned=next(((r[0],piece) for r in roster for piece in equipped_items(w,r[0]) if piece[2]==uid),None)
        if owned is None:
            raise ValueError('Equipe a peça antes de modificá-la.')
        seq,piece=owned
        items=w.setdefault('items',{})
        if cmd==198660:
            operation=insert(w,req,uid)
            result=status()+blob(2,packet(w,*piece))+number(4,operation)
        else:
            if cmd==198663:
                level=w.setdefault('forge',{}).get(key,0)
                if level>=10:
                    raise ValueError('Refino máximo atingido.')
                costs={str(12300008 if level<4 else 12300009 if level<7 else 12300010):1}
                level+=1
                w['forge'][key]=level
                result=(status()+number(2,1)+number(3,level)+number(4,0)+number(5,10)
                        +number(6,1)+number(7,0)+blob(8,attrs(level))+number(9,0)+number(10,0))
            else:
                mask=req.get(2,0)
                if type(mask) is not int or not 0<=mask<31:
                    raise ValueError('Libere ao menos um atributo.')
                old=w.setdefault('polish',{}).get(key,[0]*5)
                values=[n if mask&(1<<i) else min(100,n+1) for i,n in enumerate(old)]
                if values==old:
                    raise ValueError('Polimento máximo atingido.')
                costs={'12300006':1,'12300007':mask.bit_count()}
                w['polish'][key]=values
                result=status()+quality(w,key)
            for item,count in costs.items():
                if count:
                    if items.get(item,0)<count:
                        raise ValueError('Faltam selos para a melhoria. Consulte a loja.')
                    items[item]-=count
    session.update(changed_bag=True,changed_ninja=seq,changed_player=True)
    return result


def equipped_items(state,seq):
    key=str(seq)
    ids=state.get('gear_ids',{}).get(key)
    for i,item in enumerate(state.get('gear',{}).get(key,[])):
        if item:
            yield i,item,ids[i] if ids else seq*len(STARTER_GEAR)+i+1


def packet(state,index,item,uid):
    level=state.get('gear_levels',{}).get(str(uid),1)
    key=str(uid)
    rank=state.get('forge',{}).get(key,0)
    # UpgradeEquipmentValueConf iterates GEM_NUM (five), even with no sockets filled.
    gems=state.get('inlays',{}).get(key,[])
    inlay=b''.join(blob(4,jade(gem) if gem else b'') for gem in (gems+[0]*5)[:5])
    polish=b''.join(number(8,p) for p in state.get('polish',{}).get(key,[0]*5))
    return (number(1,item)+number(2,1)+number(3,level)+inlay+number(5,uid)
            +number(6,rank)*5+number(7,index)+polish+number(9,rank))


def slot_arrays(state,seq):
    key=str(seq)
    gear=state.setdefault('gear',{}).setdefault(key,[0]*5)
    ids=state.setdefault('gear_ids',{}).setdefault(key,[seq*5+i+1 if gear[i] else 0 for i in range(5)])
    return gear,ids


def swap_piece(state,seq,uid):
    bag=state.setdefault('gear_bag',{})
    dest,ids=slot_arrays(state,seq)
    for key in list(state.get('gear',{})):
        source,old=slot_arrays(state,int(key))
        if uid in old and uid>0:
            i=old.index(uid)
            if not source[i]:
                continue
            dest[i],source[i]=source[i],dest[i]
            ids[i],old[i]=old[i],ids[i]
            return int(key)
    if str(uid) not in bag:
        raise ValueError('Equipamento indisponível. Reabra a formação.')
    item=bag.pop(str(uid))
    i=STARTER_GEAR.index(item)
    if dest[i]:
        bag[str(ids[i])]=dest[i]
    dest[i],ids[i]=item,uid
    return None


def distribute(game,state,team):
    if not state.get('gear') and not state.get('gear_bag'):
        return
    # Order of the first action in Battle.sync. Slots and hotkey order are independent.
    keys=team['keys']
    bag=state.setdefault('gear_bag',{})
    pool=[[] for _ in STARTER_GEAR]
    def add(item,uid,owner):
        i=STARTER_GEAR.index(item)
        score=state.get('gear_levels',{}).get(str(uid),1)*sum(game.gear_catalog()[item])+sum(bonus(state,uid))
        pool[i].append((score,uid,owner))
    for k,item in bag.items():
        add(item,int(k),None)
    for key in list(state.get('gear',{})):
        seq=int(key)
        for _,item,uid in equipped_items(state,seq):
            add(item,uid,seq)
    seen=[uid for group in pool for _,uid,_ in group]
    if len(seen)!=len(set(seen)) or any(uid<1 for uid in seen):
        raise ValueError('Identidade de equipamento repetida. Formação anterior preservada.')
    order=state.get('gear_order',[])
    priority=sorted(keys,key=lambda n:order.index(n) if n in order else len(order)+keys.index(n))
    held=state.setdefault('manual_gear',{})
    for seq in set(map(int,state.get('gear',{})))|set(keys):
        items,ids=slot_arrays(state,seq)
        items[:]=ids[:]=[0]*5
        if seq not in keys:
            held.pop(str(seq),None)
    bag.clear()
    for i,pieces in enumerate(pool):
        def equip(seq,entry):
            items,ids=slot_arrays(state,seq)
            items[i],ids[i]=STARTER_GEAR[i],entry[1]
            pieces.remove(entry)
        for seq in priority:
            pin=held.get(str(seq),{}).get(str(i))
            pair=next((a for a in pieces if a[1]==pin),None)
            if pair:
                equip(seq,pair)
        for seq in priority:
            if pieces and not state['gear'][str(seq)][i]:
                best=max(pieces,key=lambda a:(a[0],a[2]==seq,-a[1]))
                equip(seq,best)
        for _,uid,_ in pieces:
            bag[str(uid)]=STARTER_GEAR[i]
    if len(bag)+sum(bool(v) for v in state.get('items',{}).values())>60:
        raise ValueError('Libere espaço na mochila antes de retirar o ninja.')


def pin(state,seq,index):
    if seq is None:
        return
    lock=state.setdefault('manual_gear',{}).setdefault(str(seq),{})
    uid=slot_arrays(state,seq)[1][index]
    if uid:
        lock[str(index)]=uid
    else:
        lock.pop(str(index),None)


def apply_drag(state,team,moves):
    if not isinstance(moves,list) or len(moves)>100:
        raise ValueError('Lista de equipamentos inválida.')
    for move in moves:
        if (not isinstance(move,list) or len(move)!=2 or any(type(n) is not int for n in move)
                or move[0] not in team['keys'] or move[1]<1):
            raise ValueError('A equipe mudou. Reabra o editor.')
        seq,uid=move
        other=swap_piece(state,seq,uid)
        i=slot_arrays(state,seq)[1].index(uid)
        pin(state,seq,i)
        pin(state,other,i)


def unpack_ids(value):
    # ProtoOperateEquipmentRequest.equipmentSequence is packed repeated UINT64.
    if type(value) is int:
        value=[value]
    elif isinstance(value,bytes):
        if len(value)>50:
            raise ValueError('Lista de peças grande demais.')
        result=[]
        n=shift=0
        for byte in value:
            n|=(byte&127)<<shift
            if byte&128:
                shift+=7
                if shift>=70:
                    raise ValueError('Identificador de peça inválido.')
            else:
                result.append(n)
                n=shift=0
        if shift:
            raise ValueError('Identificador de peça incompleto.')
        value=result
    if (not isinstance(value,list) or not 1<=len(value)<=5 or
        any(type(uid) is not int or not 0<uid<2**64 for uid in value) or len(set(value))!=len(value)):
        raise ValueError('Escolha peças distintas.')
    return value


def operate(game,req,session):
    roster=game.roster()
    seq,kind=req.get(2),req.get(1,0)
    if seq not in {r[0] for r in roster} or kind not in (0,1,2,3):
        raise ValueError('Escolha um ninja e uma operação válidos.')
    with game.update_world() as (state,_):
        gear,ids=slot_arrays(state,seq)
        bag=state.setdefault('gear_bag',{})
        levels=state.get('gear_levels',{})
        changed=set()
        def put_on(ident):
            other=swap_piece(state,seq,ident)
            i=ids.index(ident)
            pin(state,seq,i)
            pin(state,other,i)
            if other is not None and other!=seq:
                changed.add(other)
        if kind in (0,1):
            for uid in unpack_ids(req.get(3)):
                if kind==0:
                    put_on(uid)
                    continue
                index=next((i for i,item,item_id in equipped_items(state,seq) if item_id==uid),None)
                if index is None:
                    raise ValueError('Peça ausente deste ninja.')
                if len(bag)+sum(bool(n) for n in state.get('items',{}).values())>=60:
                    raise ValueError('Mochila cheia.')
                bag[str(uid)]=gear[index]
                gear[index]=ids[index]=0
                pin(state,seq,index)
        else:
            for i,item in enumerate(STARTER_GEAR):
                choices=[n for n,val in bag.items() if val==item]
                if not choices:
                    continue
                best=max(choices,key=lambda n:levels.get(n,1))
                if not gear[i] or levels.get(best,1)>levels.get(str(ids[i]),1):
                    put_on(int(best))
    session.update(changed_bag=True,changed_ninja=seq,changed_player=True)
    if changed:
        session.setdefault('refresh_gear',set()).update(changed)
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
    if cmd in (198660,198663,198666):
        return improve(game,roster,cmd,req,session)
    if cmd in (198662,198665):
        uid=req.get(1)
        state=game.world()
        if not any(piece[2]==uid for r in roster for piece in equipped_items(state,r[0])):
            raise ValueError('Peça fora da equipe ou da reserva.')
        if cmd==198662:
            level=state.get('forge',{}).get(str(uid),0)
            return status()+blob(2,attrs(level))+number(3,0)+number(4,1)+number(5,level)+number(6,10)+number(7,0)+number(8,0)
        return status()+quality(state,str(uid))+number(3,0)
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
