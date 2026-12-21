"""Persistent item identities across the formation, reserves and inventory."""
from local_protocol import STARTER_GEAR,number,blob,status


# GemItemCFG.xml, standard magatamas. The wire has five fixed sockets.
_LIFE=(15,45,69,106,162,251,384,592,912)
_OFFENSE=(10,30,46,71,109,168,258,397,611)
_DEFENSE=(6,18,30,46,71,110,169,259,399)
_VALUES=(_LIFE,_OFFENSE,_DEFENSE,_OFFENSE,_DEFENSE)
GEMS={40701101+slot*1000+grade*100:tuple(values[grade] if slot==i else 0 for i in range(5))
      for grade in range(9) for slot,values in enumerate(_VALUES)}
SOCKET={item:next(i for i,value in enumerate(bonus) if value) for item,bonus in GEMS.items()}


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


def normalize_gems(state):
    # The client filters all five slots by the equipment's attribute.
    pieces={str(uid):i for seq in state.get('gear',{}) for i,_,uid in equipped_items(state,int(seq))}
    pieces.update({str(uid):item//1000%10-1 for uid,item in state.get('gear_bag',{}).items()})
    bag=state.setdefault('items',{})
    for key,gems in state.get('inlays',{}).items():
        if key not in pieces:
            continue
        for gem in gems[:]:
            if SOCKET.get(gem)!=pieces[key] and bag.get(str(gem),0)<999:
                gems.remove(gem)
                bag[str(gem)]=bag.get(str(gem),0)+1


def insert(state,req,uid,attribute):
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
            if item is None and type(index.get(1)) is int and 0<=index[1]<len(items):
                item=int(sorted(items)[index[1]])
            if SOCKET.get(item)!=attribute or items.get(str(item),0)<=0:
                raise ValueError('Escolha uma magatama disponível do atributo desta peça.')
            selected=[item]
        else:
            selected=[]
            for item in sorted(GEMS,reverse=True):
                if SOCKET[item]==attribute:
                    selected.extend([item]*min(5,items.get(str(item),0)))
        changed=False
        for item in selected:
            if len(gems)>=5:
                worst=min(gems)
                if item<=worst or items.get(str(worst),0)>=999:
                    break
                items[str(worst)]=items.get(str(worst),0)+1
                gems.remove(worst)
            items[str(item)]-=1
            gems.append(item)
            changed=True
        if not changed:
            raise ValueError('Não há magatama compatível que melhore esta peça.')
    else:
        slot=req.get(4,0)
        if not gems or (cmd==1 and (type(slot) is not int or not 0<=slot<len(gems))):
            raise ValueError('Espaço vazio.')
        removed=[gems[slot]] if cmd==1 else gems[:]
        for gem in set(removed):
            if items.get(str(gem),0)+removed.count(gem)>999:
                raise ValueError('Libere espaço na pilha da mochila.')
        for gem in removed:
            items[str(gem)]=items.get(str(gem),0)+1
        if cmd==1:
            gems.pop(slot)
        else:
            gems.clear()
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
            operation=insert(w,req,uid,piece[0])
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


def slot_for(item):
    # EquipmentCalc uses digit 4 for the slot, digits 3/5 for the grade.
    s=str(item)
    if len(s)!=8 or not s.startswith('305') or s[4] not in '12345' or not s.endswith('01'):
        raise ValueError('Família de equipamento sem espaço compatível.')
    return int(s[4])-1


def evolve(game,uid,roster,session):
    game.gear_catalog()
    with game.update_world() as (state,_):
        selected=next(((r[0],i,item) for r in roster for i,item,key in equipped_items(state,r[0]) if key==uid),None)
        if not selected:
            raise ValueError('Equipe a peça antes de evoluir.')
        seq,slot,item=selected
        if item not in game.gear_recipes:
            raise ValueError('Não há outra evolução para esta peça.')
        target,required,price,level=game.gear_recipes[item]
        if state['level']<level or state['money']<price:
            raise ValueError(f'Requer nível {level} e {price} ryos.')
        bag=state.setdefault('items',{})
        if any(bag.get(str(mat),0)<qty for mat,qty in required.items()):
            raise ValueError('Faltam materiais para a evolução.')
        for mat,qty in required.items():
            bag[str(mat)]-=qty
            if not bag[str(mat)]:
                del bag[str(mat)]
        state['money']-=price
        state['gear'][str(seq)][slot]=target
        equip=packet(state,slot,target,uid)
    session.update(changed_bag=True,changed_ninja=seq,changed_player=True)
    materials=b''.join(blob(5,number(1,k)+number(2,v)) for k,v in required.items())
    return status()+blob(2,equip)+blob(3,b'')+number(4,price)+materials+number(6,1)


def equipped_items(state,seq):
    key=str(seq)
    ids=state.get('gear_ids',{}).get(key)
    for i,item in enumerate(state.get('gear',{}).get(key,[])):
        if item:
            yield i,item,ids[i] if ids else seq*len(STARTER_GEAR)+i+1


def add_stock(state,items):
    """Put complete, independently movable pieces in the existing bag."""
    items=tuple(items)
    bag=state.setdefault('gear_bag',{})
    if len(bag)+sum(bool(n) for n in state.get('items',{}).values())+len(items)>60:
        raise ValueError(f'Libere espaço para {len(items)} peças de equipamento na mochila.')
    used=[int(uid) for uid in bag]
    for seq in state.get('gear',{}):
        used.extend(uid for _,_,uid in equipped_items(state,int(seq)))
    uid=max(state.get('next_drop_gear',10000),max(used,default=0)+1)
    for offset,item in enumerate(items):
        bag[str(uid+offset)]=item
    state['next_drop_gear']=uid+len(items)


def packet(state,index,item,uid):
    level=state.get('gear_levels',{}).get(str(uid),1)
    key=str(uid)
    rank=state.get('forge',{}).get(key,0)
    # UpgradeEquipmentValueConf iterates GEM_NUM (five), even with no sockets filled.
    gems=state.get('inlays',{}).get(key,[])
    inlay=b''.join(blob(4,jade(gems[i]) if i<len(gems) else b'') for i in range(5))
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
    i=slot_for(item)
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
        i=slot_for(item)
        score=state.get('gear_levels',{}).get(str(uid),1)*sum(game.gear_catalog()[item])+sum(bonus(state,uid))
        pool[i].append((score,uid,owner,item))
    for k,item in bag.items():
        add(item,int(k),None)
    for key in list(state.get('gear',{})):
        seq=int(key)
        for _,item,uid in equipped_items(state,seq):
            add(item,uid,seq)
    seen=[uid for group in pool for _,uid,_,_ in group]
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
            items[i],ids[i]=entry[3],entry[1]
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
        for _,uid,_,item in pieces:
            bag[str(uid)]=item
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
                choices=[n for n,val in bag.items() if slot_for(val)==i]
                if not choices:
                    continue
                def score(key,item):
                    return levels.get(key,1)*sum(game.gear_catalog()[item])+sum(bonus(state,int(key)))
                best=max(choices,key=lambda n:score(n,bag[n]))
                if not gear[i] or score(best,bag[best])>score(str(ids[i]),gear[i]):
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
    if type(uid) is int and uid>0 and kind==1:
        return evolve(game,uid,roster,session)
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
    return status()+blob(2,equip)+blob(3,b'')+number(4,cost)+number(6,kind)
