"""Native card packs. Luna uses equal odds among the catalog's supported cards."""
import json
from pathlib import Path
import secrets
import time
from local_protocol import blob,number,status
from world_data import xml_file

LIST,DRAW,FILTER=204801,204802,204804
SCROLLS=(10800003,10800005,10830001)


def catalog(game):
    if getattr(game,'draw_catalog',None) is None:
        world=game.world_data()
        rows=xml_file(world.asset('config/cardPackage/CardPackageConfig.xml'))
        packs={int(row.get('id')):(row.attrib,[]) for row in rows
               if row.get('type') in ('1','2') and row.get('status')=='1'
               and row.get('methods') in {str(i) for i in SCROLLS} and int(row.get('openLevel'))<999}
        cfg=json.loads(Path(__file__).with_name('local_world.json').read_text('utf8'))
        pets={int(row.findtext('aquireCardId')):int(row.findtext('id'))
              for row in xml_file(Path(__file__).parent/cfg['summon_catalog'])
              if (row.findtext('aquireCardId') or '').isdigit()}
        for row in xml_file(world.asset('config/cardPackage/CardConfig.xml')):
            key=int(row.get('belong') or 0)
            if key not in packs or row.get('type')!='2':
                continue
            item=int(row.get('itemID'))
            if not (item in pets if key==10004 else str(item).startswith('204')):
                continue
            packs[key][1].append((int(row.get('index')),item))
        game.draw_catalog=({k:v for k,v in packs.items() if v[1]},pets)
    return game.draw_catalog


def info(row,state):
    remaining=max(0,state.get('next_draw',{}).get(row['id'],0)-int(time.time()))
    return (number(1,int(row['id']))+number(2,1)+number(3,0)+number(4,int(row['type']))
            +number(5,0)+number(6,int(not remaining))+number(7,remaining)+number(11,int(time.time())))


def pay(state):
    items=state.get('items',{})
    return (number(1,items.get('10800003',0))+number(2,items.get('10800005',0))
            +number(3,state.get('dianquan',0)))


def handle(game,cmd,req,session):
    packs,pets=catalog(game)
    if cmd in (LIST,FILTER):
        state=game.world()
        answer=status()
        for row,_ in packs.values():
            if state['level']>=int(row['openLevel']) and (cmd==LIST or req.get(1)==int(row['type'])):
                answer+=blob(2,info(row,state))
        if cmd==LIST:
            answer+=blob(3,pay(state))+number(5,state.get('draw_count',0))+number(6,int(not remaining))+number(7,remaining)
        return answer
    key,count=req.get(1),req.get(2)
    if key not in packs or count not in (1,10):
        raise ValueError('Escolha um baú e faça um ou dez sorteios.')
    row,choices=packs[key]
    scroll=row['methods']
    cost=int(row['prices10' if count==10 else 'prices'])
    with game.update_world() as (state,_):
        if state['level']<int(row['openLevel']):
            raise ValueError('O nível necessário para este baú ainda não foi atingido.')
        items=state.setdefault('items',{})
        now=int(time.time())
        free=state.setdefault('next_draw',{})
        if count==1 and free.get(str(key),0)<=now:
            cost=0
            free[str(key)]=now+int(row['freeInterval'] or '24')*3600
        if cost<0 or items.get(scroll,0)<cost:
            raise ValueError('Pergaminhos insuficientes. Disponíveis na loja do Luna.')
        items[scroll]=items.get(scroll,0)-cost
        state['draw_count']=state.get('draw_count',0)+count
        answer=status()+blob(2,info(row,state))
        for _ in range(count):
            index,item=secrets.choice(choices)
            cards=state.setdefault('summon_cards' if key==10004 else 'fragments',{})
            if key==10004:
                pet=str(pets[item])
                owned=state.setdefault('summons',{})
                if pet not in owned:
                    owned[pet]=max(owned.values(),default=0)+1
            if cards.get(str(item),0)>=999:
                raise ValueError('Limite de fragmentos. Sorteio cancelado sem gastar pergaminhos.')
            cards[str(item)]=cards.get(str(item),0)+1
            answer+=blob(3,number(1,index)+number(2,1)+number(3,1)+number(4,0))
        session['changed_bag']=True
        return answer+blob(4,pay(state))
