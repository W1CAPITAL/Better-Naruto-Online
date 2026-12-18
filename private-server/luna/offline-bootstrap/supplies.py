"""Contracts, beast training and supply shops for the local Luna ruleset."""
import time

from local_protocol import blob, fields, number, signed_number, status
from world_data import xml_file

# ProtocolCmdDef.as, PT_NarutoAlpha9.44Build300
STORE, BUY, REFRESH = 213505, 213506, 213507
SUMMON_STORE=5
PACKS, LIMIT_BUTTON = 204804, 237574
CONTRACTS, CARRY, RUNE = 214274, 214275, 214278
PRACTICE, UNLOCK, SHOW, READY = 214281, 214282, 214284, 214289
COMMANDS = {204801,204802,STORE, BUY, REFRESH, PACKS, LIMIT_BUTTON, CONTRACTS, CARRY, RUNE, PRACTICE, UNLOCK, SHOW, READY}

# Local shop and slot rules. Item IDs from the compatible common item catalog.
GOODS = (10840001, 10600009, 10800036, 10800037, 10800038)
OPEN_LEVELS = (1, 30, 50)
ATTRIBUTES = ('hp','attack','defense','ninjaAttack','ninjaDefense','speed','crit',
              'critDamage','combo','control','bodyPenetrate','ninjaPenetrate',
              'damageReduce','hpRestore','followAttack')


def decode(value):
    if type(value) is not int or not 0 <= value <= 0xffffffff:
        raise ValueError('Valor de contrato inválido.')
    return (value >> 1) ^ -(value & 1)


def rune_packet(index, item):
    return number(1,item)+number(2,index)+number(3,1)+number(4,0)


class Supplies:
    def __init__(self,game):
        self.game=game
        self.tables={}

    def table(self,kind):
        if kind not in self.tables:
            path=self.game.world_data().asset('config/throughTheBeast/'+kind+'CFG.xml')
            self.tables[kind]={int(r.findtext('id')):r for r in xml_file(path)}
        return self.tables[kind]

    def graph(self,monster):
        graph=self.table('BeastDevelop').get(monster)
        if graph is None or not graph.findtext('level0'):
            raise ValueError('Prática sem configuração para esta invocação.')
        page=self.table('BeastDevelopGraph')[int(graph.findtext('level0'))]
        grid=self.table('BeastDevelopGrid')
        return [grid[int(i)] for i in page.findtext('grids').split(';') if i]

    @staticmethod
    def costs(state,row):
        task=int(row.findtext('taskId') or 0)
        if task and task not in state.get('task_history',[]):
            return None
        values={}
        for n in range(2):
            item=row.findtext('costItem'+str(n))
            if item:
                values[item]=values.get(item,0)+int(row.findtext('costItemNum'+str(n)))
        for item,cost in values.items():
            amount=state['money'] if item=='11000001' else state.get('items',{}).get(item,0)
            if amount<cost:
                return None
        return values

    def practice(self,state,monster,cmd,request):
        key=str(monster)
        if monster==0 and cmd==PRACTICE:
            # BeastManagerTabPage.calcAttrsDevelop dereferences trainInfo even for the overview.
            props=[0]*len(ATTRIBUTES)
            progress=sum(map(len,state.get('beast_training',{}).values()))
            for equipped in state.get('contracts',{}).values():
                for block in state.get('beast_training',{}).get(str(equipped),[]):
                    row=self.table('BeastDevelopGrid')[block]
                    for i,attr in enumerate(ATTRIBUTES):
                        props[i]+=int(row.findtext(attr) or 0)
            extra=b''.join(signed_number(i,v) for i,v in enumerate(props,1))
            info=number(1,0)+number(2,0)+blob(3,b'')+blob(4,extra)+number(6,progress)+number(7,progress)
            level=number(1,1+progress//100)+number(2,progress%100)+number(3,100)
            return status()+blob(2,info)+blob(3,level)+number(4,state.get('show_summon',0))
        rows=self.graph(monster)
        owned=bool(state.get('summons',{}).get(key))
        opened=state.get('beast_training',{}).get(key,[])
        if cmd==UNLOCK:
            if not owned or request.get(3) or request.get(4):
                raise ValueError('Selecione um único bloco e use materiais de prática.')
            chosen=next((r for r in rows if int(r.findtext('id'))==request.get(2)),None)
            if chosen is None or request[2] in opened:
                raise ValueError('Bloco ausente ou já liberado.')
            costs=self.costs(state,chosen)
            if costs is None:
                raise ValueError('Verifique a missão, os materiais e os ryos exigidos pelo bloco.')
            for item,n in costs.items():
                if item=='11000001':
                    state['money']-=n
                else:
                    state['items'][item]-=n
            opened=[*opened,request[2]]
            state.setdefault('beast_training',{})[key]=opened
        props=[0]*len(ATTRIBUTES)
        blocks=b''
        for row in rows:
            block=int(row.findtext('id'))
            done=block in opened
            can=owned and not done and self.costs(state,row) is not None
            blocks+=blob(1,number(1,block)+number(2,1)+number(3,int(done))+number(4,int(can))+number(5,0))
            if done:
                for i,attr in enumerate(ATTRIBUTES):
                    props[i]+=int(row.findtext(attr) or 0)
        extra=b''.join(signed_number(i,v) for i,v in enumerate(props,1))
        info=(number(1,monster)+number(2,0)+blob(3,blocks)+blob(4,extra)
              +number(5,int(state.get('show_summon')==monster))+number(6,len(rows))+number(7,len(opened)))
        # Each local block contributes one point of practice.
        progress=sum(map(len,state.get('beast_training',{}).values()))
        level=number(1,1+progress//100)+number(2,progress%100)+number(3,100)
        return status()+blob(2,info)+blob(3,level)+number(4,1 if cmd==UNLOCK else state.get('show_summon',0))

    def bonus(self,state):
        values=[0]*5
        for pos,monster in state.get('contracts',{}).items():
            stats=self.game.summon_definitions()[monster]['stats']
            for i,v in enumerate(stats):
                values[i]+=v
            for block in state.get('beast_training',{}).get(str(monster),[]):
                row=self.table('BeastDevelopGrid')[block]
                for i,k in enumerate(ATTRIBUTES[:5]):
                    values[i]+=int(row.findtext(k) or 0)
            for item in state.get('socketed',{}).get(pos,{}).values():
                row=self.table('Runes')[item]
                for i,k in enumerate((*ATTRIBUTES[:4],'resist')):
                    values[i]+=int(row.findtext(k) or 0)
        return values

    def contracts(self,state,carry):
        slots=b''
        for pos,level in enumerate(OPEN_LEVELS):
            monster=state.get('contracts',{}).get(str(pos))
            entry=signed_number(1,pos)+signed_number(4,int(state['level']>=level))+signed_number(5,level)
            if monster:
                entry+=blob(3,self.game.summon_info(state,monster))
            for index,rune in state.get('socketed',{}).get(str(pos),{}).items():
                entry+=blob(2,rune_packet(int(index),rune))
            slots+=blob(1,entry)
        answer=status()+blob(2,slots)
        if not carry:
            vals=self.bonus(state)
            props=b''.join(blob(i,signed_number(1,v)+signed_number(2,0)) for i,v in enumerate(vals,1))
            answer+=blob(3,props+signed_number(6,vals[0]//5+sum(vals[1:])))
        return answer

    def carry(self,state,request):
        pos,index=decode(request.get(1)),decode(request.get(2))
        if not 0<=pos<len(OPEN_LEVELS) or state['level']<OPEN_LEVELS[pos]:
            raise ValueError('Posição de contrato bloqueada.')
        slots=state.setdefault('contracts',{})
        if index in (-1,0):
            slots.pop(str(pos),None)
        else:
            monster=next((int(k) for k,v in state.get('summons',{}).items() if v==index),None)
            if monster is None:
                raise ValueError('Invocação não adquirida.')
            for key in list(slots):
                if slots[key]==monster:
                    del slots[key]
            slots[str(pos)]=monster
        return self.contracts(state,True)

    def rune(self,state,request):
        pos=str(request.get(2))
        if pos not in state.get('contracts',{}):
            raise ValueError('Equipe a invocação primeiro.')
        bag=state.setdefault('runes',{})
        equipped=state.setdefault('socketed',{}).setdefault(pos,{})
        kind=request.get(1)
        raw=request.get(3 if kind==1 else 4)
        if kind not in (1,2) or not isinstance(raw,bytes):
            raise ValueError('Escolha a runa.')
        info=fields(raw)
        idx=str(info.get(1))
        if kind==1:
            item=bag.get(idx)
            if item is None or info.get(2,item)!=item:
                raise ValueError('Runa ausente na mochila.')
            slot=self.table('Runes')[item].findtext('pos')
            if slot in equipped:
                raise ValueError('Retire a runa equipada antes de substituir.')
            equipped[slot]=bag.pop(idx)
        else:
            if idx not in equipped or info.get(2,equipped[idx])!=equipped[idx]:
                raise ValueError('Runa ausente no contrato.')
            free=next((str(i) for i in range(60) if str(i) not in bag),None)
            if free is None:
                raise ValueError('Mochila de runas cheia.')
            bag[free]=equipped.pop(idx)
        return status()

    def store(self,state,request,buy,quote=None):
        kind=request.get(1)
        if type(kind) is not int or not 0<=kind<=255:
            raise ValueError('Tipo de loja desconhecido.')
        goods=(*GOODS,72701011)
        hour=int(time.time())//3600
        if kind==SUMMON_STORE:
            runes=tuple(sorted(self.table('Runes')))
            start=(hour*7)%len(runes)
            goods=tuple(runes[(start+i)%len(runes)] for i in range(8))
        def cost(item):
            return 500*int(self.table('Runes')[item].findtext('color') or 1) if kind==SUMMON_STORE else 0
        if buy:
            index,count=request.get(2),request.get(4,1)
            if type(index) is not int or not 1<=index<=len(goods) or type(count) is not int or not 1<=count<=999:
                raise ValueError('Verifique o item e a quantidade.')
            item=goods[index-1]
            if kind==SUMMON_STORE:
                if quote!=hour:
                    raise ValueError('O catálogo de runas mudou. Reabra a loja.')
                price=cost(item)*count
                if state['money']<price:
                    raise ValueError('Ryos insuficientes.')
                state['money']-=price
            if item in GOODS:
                bag=state.setdefault('items',{})
                total=bag.get(str(item),0)+count
                if total>999:
                    raise ValueError('A pilha comporta até 999 unidades.')
                bag[str(item)]=total
            else:
                bag=state.setdefault('runes',{})
                if count>60-len(bag) or item not in self.table('Runes'):
                    raise ValueError('Verifique o catálogo e o espaço para runas.')
                for i in range(60):
                    if str(i) not in bag:
                        bag[str(i)]=item
                        count-=1
                        if count==0:
                            break
        shop=number(1,kind)+b''.join(number(i,0) for i in (2,3,4,5,6,7,8,10,11))
        for i,item in enumerate(goods,1):
            shop+=blob(9,number(1,i)+number(2,item)+number(3,1)+number(4,cost(item))+number(5,0)
                       +number(6,1)+number(7,11000001)+number(9,0)+number(10,100))
        return status()+blob(2,shop)

    def handle(self,cmd,request,session):
        if cmd in (STORE,BUY,REFRESH):
            from luna_menu import VENDOR,TRADER,ranking_store
            if request.get(1) in (VENDOR,TRADER):
                return ranking_store(self.game,session,cmd,request)
        if cmd in (204801,204802,PACKS):
            from packs import handle
            return handle(self.game,cmd,request,session)
        if cmd==LIMIT_BUTTON:
            return status()+number(2,0)
        if cmd in (STORE,REFRESH,CONTRACTS,PRACTICE,READY):
            state=self.game.world()
            if cmd in (STORE,REFRESH):
                result=self.store(state,request,False)
                if request.get(1)==SUMMON_STORE:
                    session['rune_store_hour']=int(time.time())//3600
                return result
            if cmd==CONTRACTS:
                return self.contracts(state,False)
            if cmd==READY:
                result=status()
                for k in state.get('summons',{}):
                    opened=state.get('beast_training',{}).get(k,[])
                    if any(int(r.findtext('id')) not in opened and self.costs(state,r) is not None for r in self.graph(int(k))):
                        result+=number(2,int(k))
                return result
            return self.practice(state,request.get(1,0),cmd,request)
        with self.game.update_world() as (state,_):
            if cmd==BUY:
                result=self.store(state,request,True,session.get('rune_store_hour'))
            elif cmd==CARRY:
                result=self.carry(state,request)
            elif cmd==RUNE:
                result=self.rune(state,request)
            elif cmd==SHOW:
                monster=request.get(1,0)
                if monster and str(monster) not in state.get('summons',{}):
                    raise ValueError('Invocação não adquirida.')
                state['show_summon']=monster
                result=status()
            else:
                result=self.practice(state,request.get(1),cmd,request)
        session.update(changed_bag=True,changed_player=True)
        return result
