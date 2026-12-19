"""Luna activities and equipment, backed by the current profile."""
import time
from datetime import datetime, timezone
from local_protocol import number, blob, status, LIMIT_EVENTS, MONTHLY_EVENT


def transformation(state):
    seconds=max(0,state.get('appearance_until',0)-int(time.time()))
    ninja=state.get('appearance',0) if seconds else 0
    return status()+blob(2,number(1,bool(ninja))+number(2,ninja)+number(3,seconds)+number(4,0))


def month(now):
    start=datetime.fromtimestamp(now,timezone.utc).replace(day=1,hour=0,minute=0,second=0,microsecond=0)
    end=start.replace(year=start.year+(start.month==12),month=start.month%12+1)
    return int(start.timestamp()),int(end.timestamp())-1,start.month


def monthly_win(state,free=False):
    now=int(time.time())
    start,_,_=month(now)
    event=state.get('monthly',{})
    if event.get('start')!=start:
        event=state['monthly']=dict(start=start)
    today=now//86400
    if event.get('day')!=today:
        event.update(day=today,daily_wins=0)
    if free and event.get('trade'):
        event.update(daily_wins=0,wins=0,cycle=True)
        event.pop('taken',None)
        event.pop('trade',None)
    if free or event['daily_wins']<3:
        event['daily_wins']+=1
        event['wins']=event.get('wins',0)+1


def handle(game,cmd,req,session):
    if cmd in (198657,198658,198659,198660,198662,198663,198665,198666):
        import equipment
        return equipment.handle(game,cmd,req,session)
    if cmd==197649:
        return status()+blob(2,b''.join(number(i,0) for i in (1,2,3,5)))
    now=int(time.time())
    if cmd==250626:
        with game.update_world() as (state,_):
            if req.get(1)==3:
                rec=next((r for r in game.roster() if r[0]==req.get(2)),None)
                if not rec:
                    raise ValueError('Ninja ausente da equipe e da reserva.')
                state.update(appearance=game.effective_role(rec,state),appearance_until=now+3600)
            elif req.get(1) in (1,2):
                state.update(appearance=0,appearance_until=0)
            else:
                raise ValueError('Transformação desconhecida.')
        session['changed_player']=True
        return transformation(state)
    if not game.world().get('starter_kit') and not game.content.get('freePlay'):
        raise ValueError('Ative o kit para participar do evento local.')
    start,end,m=month(now)
    title='Desafio da Folha'
    desc='Vença três desafios do Luna para trocar pontos por Pergaminhos de Selamento.'
    if cmd==LIMIT_EVENTS:
        def entry(identifier,name,details,link):
            return blob(2,number(1,identifier)+blob(2,name)+number(3,start)+number(4,end)
                +number(5,1)+number(6,0)+number(7,0)+blob(8,b'')+blob(9,link)
                +blob(10,name)+blob(11,details)+number(12,now)+number(13,1)+number(14,0)+number(15,0))
        return (status()+entry(1,title,desc,'openui,1,2030')
                +entry(2,'Trilha da Sobrevivência',
                       'Abra os baús de 3 e 6 pontos para ganhar Pergaminhos de Selamento.','openui,26'))
    task_reward=number(1,10600009)+number(2,10)
    shop_reward=number(1,10800005)+number(2,2)
    with game.update_world() as (state,_):
        if state.get('monthly',{}).get('start')!=start:
            state['monthly']=dict(start=start)
        event=state['monthly']
        earned=int(event.get('wins',0)>=3 or (not event.get('cycle') and start<=state.get('last_stage_win',0)<=end))
        taken=int(bool(event.get('taken')))
        trade=int(bool(event.get('trade')))
        if cmd==MONTHLY_EVENT:
            gift=number(1,1)+number(2,trade)+number(3,0)+number(4,10)+number(5,1)+number(6,0)+blob(7,shop_reward)
            task=(number(1,1)+number(2,earned)+number(3,state.get('last_stage_win',0))+blob(4,desc)
                  +number(5,1)+number(6,1)+number(7,taken)+blob(8,task_reward)+number(9,10))
            day=(now-start)//86400+1
            return (status()+number(2,start)+number(3,end)+number(4,m)+number(5,(taken-trade)*10)
                    +blob(6,gift)+blob(7,number(1,(day-1)//7+1)+blob(2,task))+number(8,day))
        if req.get(1)!=1 or (cmd==1057050 and (taken or not earned)) or (cmd==1057049 and (trade or not taken)):
            raise ValueError('Recompensa indisponível ou já retirada.')
        items=state.setdefault('items',{})
        item,count=('10600009',10) if cmd==1057050 else ('10800005',2)
        total=items.get(item,0)+count
        if (total>999 or (not items.get(item) and
                len(state.get('gear_bag',{}))+sum(bool(n) for n in items.values())>=60)):
            raise ValueError('Libere espaço na mochila para retirar o prêmio.')
        items[item]=total
        session['changed_bag']=True
        if cmd==1057050:
            event['taken']=now
            return status()+number(2,10)+blob(3,task_reward)
        event['trade']=now
        return status()+number(2,start)+number(3,end)+blob(4,shop_reward)
