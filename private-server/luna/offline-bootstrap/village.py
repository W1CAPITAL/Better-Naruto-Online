"""Luna activities and equipment, backed by the current profile."""
import time
from datetime import datetime, timezone
from local_protocol import number, blob, status, LIMIT_EVENTS, MONTHLY_EVENT


WELCOME_NINJA=11008561
WELCOME_PIECE=20400411
POWER_PACK=10191137
WELCOME_EXTRAS=((WELCOME_PIECE,40),(10800005,20),(12300009,40))
GARDEN_PRIZES={
    'banho':((10600009,10),(10800005,2),(12300006,5),(12300009,5)),
    'plantar':((10800036,3),(10800037,2),(10800038,1),(10600009,2)),
    'colher':((11000001,5000),(10800005,2),(12300009,5),(10600009,10)),
}
POWER_PACK_CHOICES={'refino':12300009,'polimento':12300006,'treino':10600009}
HEALTH_CAP=300
GARDEN_GROWTH=30*60


MILESTONE_NINJAS=(11000701,11000901,11001101,11001201,11001001,
                 11002031,11008531,11006531,11003341,11011741)
FRONTIER_BOSSES=(11002161,11002031)
FRONTIER_NINJAS=(11002161,11002061)


def frontier_progress(state,boss):
    if boss not in FRONTIER_BOSSES:
        return
    start,_,_=month(int(time.time()))
    if state.get('frontier',{}).get('start')!=start:
        state['frontier']=dict(start=start,wins={},claimed=[])
    wins=state['frontier']['wins']
    key=str(boss)
    wins[key]=min(3,wins.get(key,0)+1)


def progression(game,session,action,arg):
    from guild import announcement
    from native_fight import add_item
    from packs import reserve
    command=arg.strip().casefold()
    if command not in ('','resgatar'):
        raise ValueError(f'Use {action} ou {action} resgatar.')
    if action=='/fronteira':
        start,_,_=month(int(time.time()))
        with game.update_world() as (state,db):
            frontier=state.get('frontier',{})
            if frontier.get('start')!=start:
                frontier={}
            wins=frontier.get('wins',{})
            if not command:
                counts=[wins.get(str(boss),0) for boss in FRONTIER_BOSSES]
                announcement(session,f'Fronteira das Serpentes · Orochimaru {counts[0]}/3 · Kabuto {counts[1]}/3. Use /fronteira resgatar.')
                return
            claimed=frontier.get('claimed',[])
            count=0
            rows=[]
            for boss,ninja in zip(FRONTIER_BOSSES,FRONTIER_NINJAS):
                if wins.get(str(boss),0)<3 or ninja in claimed:
                    continue
                game.current_skills(ninja)
                if not db.execute('SELECT 1 FROM owned_ninja WHERE ninja_id=?',(ninja,)).fetchone():
                    seq=reserve(db,ninja)
                    if seq is None:
                        raise ValueError('Libere uma vaga no elenco para receber o ninja do evento.')
                    rows.append(seq)
                else:
                    piece=game.ninja_definition(ninja)['risingStarTatter']
                    cards=state.setdefault('fragments',{})
                    cards[piece]=min(999,cards.get(piece,0)+30)
                if add_item(state,10800005,5)!=5:
                    raise ValueError('Libere espaço para os Pergaminhos de Selamento.')
                state['money']+=12000
                claimed.append(ninja)
                count+=1
            if not count:
                raise ValueError('Vença o chefe correspondente três vezes neste mês. Cada prêmio pode ser resgatado uma vez.')
        session.setdefault('recruits',[]).extend(rows)
        session.update(changed_bag=True,changed_player=True)
        announcement(session,f'Fronteira das Serpentes · {count} prêmio(s) resgatado(s).')
        return
    with game.update_world() as (state,db):
        claimed=state.setdefault('luna_milestones',[])
        pending=[(idx*10,ninja) for idx,ninja in enumerate(MILESTONE_NINJAS,1)
                 if idx*10<=state['level'] and idx*10 not in claimed]
        if not command:
            label=', '.join(str(level) for level,_ in pending) or 'nenhum'
            upcoming=next((level for level in range(10,101,10) if level>state['level']),None)
            announcement(session,f'Marcos · prontos {label} · próximo {upcoming or "finalizado"}. Use /progresso resgatar.')
            return
        if not pending:
            raise ValueError('Nenhum marco para resgatar. Há um prêmio a cada dez níveis até o nível 100.')
        rows=[]
        for level,ninja in pending:
            game.current_skills(ninja)
            if not db.execute('SELECT 1 FROM owned_ninja WHERE ninja_id=?',(ninja,)).fetchone():
                seq=reserve(db,ninja)
                if seq is None:
                    raise ValueError('Libere espaço no elenco para resgatar os marcos.')
                rows.append(seq)
            scrolls=level//10
            if add_item(state,10800005,scrolls)!=scrolls:
                raise ValueError('Libere espaço na mochila para receber todos os pergaminhos.')
            state['money']+=100*level
            claimed.append(level)
    session.setdefault('recruits',[]).extend(rows)
    session.update(changed_bag=True,changed_player=True)
    announcement(session,f'{len(pending)} marco(s) resgatado(s). Veja os ninjas na reserva.')


def launcher_ready(state):
    return bool(state.get('luna_launcher_gift') and state.get('luna_welcome_bonus'))


def starter_gear(state):
    """Count every piece once, including upgrades and equipment in reserve."""
    if state.get('luna_welcome_gear'):
        return
    from equipment import add_stock,slot_for
    from local_protocol import STARTER_GEAR
    counts=[0]*len(STARTER_GEAR)
    for pieces in [state.get('gear_bag',{}).values(),*state.get('gear',{}).values()]:
        for item in pieces:
            if item:
                counts[slot_for(item)]+=1
    missing=[item for i,item in enumerate(STARTER_GEAR) for _ in range(4-counts[i])]
    if missing:
        add_stock(state,missing)
    state['luna_welcome_gear']=True


def welcome_prizes(state):
    # Legacy accounts already received the ninja and the packs in the old claim.
    upgrade=state.get('luna_welcome_bonus')=='upgrade' or (
        state.get('luna_launcher_gift') and not state.get('luna_welcome_bonus'))
    return ((12300006,40) if upgrade else (POWER_PACK,200),)+WELCOME_EXTRAS


def credit_prizes(state,prizes):
    """Called only inside update_world, so a full stack cancels the whole claim."""
    from native_fight import add_item
    for item,count in prizes:
        if item==11000001:
            state['money']+=count
        elif item==WELCOME_PIECE:
            key=str(item)
            cards=state.setdefault('fragments',{})
            if cards.get(key,0)+count>999:
                raise ValueError('Libere espaço para os fragmentos de Itachi [Oriental].')
            cards[key]=cards.get(key,0)+count
        elif add_item(state,item,count)!=count:
            raise ValueError('Libere espaço na mochila para receber o prêmio inteiro.')


def launcher_gift(game):
    if not game.character() or launcher_ready(game.world()):
        return False
    from packs import reserve
    game.current_skills(WELCOME_NINJA)
    game.gear_catalog()
    with game.update_world() as (state,db):
        if launcher_ready(state):
            return False
        starter_gear(state)
        credit_prizes(state,welcome_prizes(state))
        if not db.execute('SELECT 1 FROM owned_ninja WHERE ninja_id=?',(WELCOME_NINJA,)).fetchone():
            if reserve(db,WELCOME_NINJA) is None:
                raise ValueError('Libere uma vaga no elenco para receber Itachi [Oriental].')
        state['luna_welcome_bonus']='upgrade' if state.get('luna_launcher_gift') else 'full'
        state['luna_launcher_gift']=True
    if getattr(game.account,'checkpoint',None):
        game.account.checkpoint.set()
    return True


def event_notice(state):
    now=int(time.time())
    today=now//86400
    monthly=state.get('monthly',{})
    daily=monthly.get('daily_wins',0) if monthly.get('day')==today else 0
    frontier=state.get('frontier',{})
    wins=frontier.get('wins',{}) if frontier.get('start')==month(now)[0] else {}
    return (
        '<font face="Arial" size="15"><b>EVENTOS DO LUNA</b><br><br>'
        f'<b>Desafio diário da Folha · {daily}/3</b><br>'
        'Vença três desafios e digite <b>/folha resgatar</b> no chat. '
        'O prêmio diário é de 2 Pergaminhos de Selamento e ryos.<br><br>'
        '<b>Fronteira das Serpentes</b><br>'
        f'Orochimaru {wins.get(str(FRONTIER_BOSSES[0]),0)}/3 · '
        f'Kabuto {wins.get(str(FRONTIER_BOSSES[1]),0)}/3.<br>'
        'Procure os dois chefes no entorno da Base do Orochimaru. '
        'Vença cada um três vezes no mês para receber sua versão Grande Guerra Ninja. '
        'Digite <b>/fronteira resgatar</b> para retirar o prêmio.<br><br>'
        '<b>Trilha da Sobrevivência</b><br>'
        'Abra os baús de 3 e 6 pontos para ganhar Pergaminhos de Selamento.<br><br>'
        '<b>Marcos de nível 10 a 100</b><br>'
        'A cada dez níveis há um ninja, pergaminhos e ryos. Consulte <b>/progresso</b> no chat.'
        '</font>'
    ).encode('utf8')


def leaf_daily(game,session,arg):
    from guild import announcement
    from native_fight import add_item
    today=int(time.time())//86400
    action=arg.strip().casefold()
    if action not in ('','resgatar'):
        raise ValueError('Use /folha ou /folha resgatar.')
    if not action:
        state=game.world()
        progress=state.get('monthly',{})
        count=progress.get('daily_wins',0) if progress.get('day')==today else 0
        announcement(session,f'Desafio diário da Folha · {count}/3 vitórias. Use /folha resgatar.')
        return
    with game.update_world() as (state,_):
        progress=state.get('monthly',{})
        if progress.get('day')!=today or progress.get('daily_wins',0)<3 or state.get('leaf_paid')==today:
            raise ValueError('Vença três desafios hoje ou volte após a próxima renovação diária.')
        if add_item(state,10800005,2)!=2:
            raise ValueError('Libere espaço para os Pergaminhos de Selamento.')
        ryos=1200+30*state['level']
        state['money']+=ryos
        state['leaf_paid']=today
    session.update(changed_bag=True,changed_player=True)
    announcement(session,f'Desafio diário da Folha · 2 Pergaminhos de Selamento e {ryos} ryos.')


def activity(game,session,action,arg):
    from guild import announcement
    from native_fight import add_item
    if session.get('pve'):
        raise ValueError('Encerre a luta primeiro.')
    now=int(time.time())
    if action in ('/fronteira','/progresso'):
        progression(game,session,action,arg)
        return
    if action=='/folha':
        leaf_daily(game,session,arg)
        return
    if action in ('/onsen','/jardim') and game.world()['level']<3:
        raise ValueError('O Jardim e o Onsen abrem no nível 3.')
    if action=='/onsen':
        with game.update_world() as (state,_):
            if state.get('dungeon'):
                raise ValueError('Saia da fase para descansar no Onsen.')
            recovered=min(60,max(0,HEALTH_CAP-state['strength']))
            if now<state.get('onsen_ready_at',0):
                raise ValueError('O próximo banho estará disponível em 6 horas após o último.')
            credit_prizes(state,GARDEN_PRIZES['banho'])
            state['strength']+=recovered
            state['onsen_ready_at']=now+6*3600
            from wild import bank_hunt
            banked=bank_hunt(state)
        if banked:
            announcement(session,f'Bônus de caça guardado no Onsen · {banked} ryos.')
            if getattr(game.account,'checkpoint',None):
                game.account.checkpoint.set()
        session.update(changed_player=True,changed_bag=True)
        import clan
        main=str(clan.MAIN_IDS[game.character()[1]-1])
        if state.get('avatar_slot',{}).get(main)=='Zero Four':
            announcement(session,'Zero Four · Deixei a lâmina na margem. Se a água começar a borbulhar, a culpa é dos meus sensores.')
            announcement(session,'Zero Four · Ah… agora sim. Mais cinco minutos e eu encaro outra missão.')
        announcement(session,f'Onsen · {recovered} de Saúde recuperados. Prêmios na mochila.')
        return
    if action=='/jardim':
        operation=arg.strip().casefold()
        with game.update_world() as (state,_):
            ready=state.get('garden_ready_at',0)
            if not operation:
                if not ready:
                    message='Jardim · Use /jardim plantar. Uma muda custa 150 ryos.'
                elif ready>now:
                    message=f'Jardim · A muda fica pronta em {(ready-now+59)//60} min.'
                else:
                    message='Jardim · Use /jardim colher.'
            elif operation=='plantar':
                if ready:
                    raise ValueError('Colha a muda atual antes de plantar outra.')
                if state['money']<150:
                    raise ValueError('São necessários 150 ryos para plantar.')
                state['money']-=150
                credit_prizes(state,GARDEN_PRIZES['plantar'])
                state['garden_ready_at']=now+GARDEN_GROWTH
                message='Jardim · Muda plantada. Colha em 30 minutos.'
                session.update(changed_player=True,changed_bag=True)
            elif operation=='colher':
                if not ready or now<ready:
                    raise ValueError('A muda ainda não está pronta para colher.')
                credit_prizes(state,GARDEN_PRIZES['colher'])
                state.pop('garden_ready_at')
                message='Jardim · Colheita de 5.000 ryos, pergaminhos, refino e runas de treino.'
                session.update(changed_player=True,changed_bag=True)
            else:
                raise ValueError('Use /jardim, /jardim plantar ou /jardim colher.')
        announcement(session,message)
        return
    parts=arg.casefold().split()
    if len(parts)!=2 or parts[0] not in POWER_PACK_CHOICES or not parts[1].isascii() or not parts[1].isdecimal() or len(parts[1])>3:
        raise ValueError('Use /pacote refino 1, /pacote polimento 1 ou /pacote treino 1.')
    kind,quantity=parts[0],int(parts[1])
    with game.update_world() as (state,_):
        items=state.setdefault('items',{})
        key=str(POWER_PACK)
        if not 1<=quantity<=items.get(key,0):
            raise ValueError('Quantidade indisponível.')
        items[key]-=quantity
        if add_item(state,POWER_PACK_CHOICES[kind],quantity)!=quantity:
            raise ValueError('Libere espaço na mochila para abrir os pacotes.')
    session['changed_bag']=True
    announcement(session,f'Pacote de Força · {quantity} de {kind}.')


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
    import festival
    if cmd in (festival.QUERY,festival.CLAIM):
        return festival.handle(game,session,cmd,req,now)
    if cmd==LIMIT_EVENTS:
        name='Eventos do Luna'
        # OperatingActivityPlugin uses the ID to select its HTML notice reader.
        # A nonzero template selects a different dispatch table.
        entry=(number(1,800036)+blob(2,name)+number(3,start)+number(4,end)
               +number(5,1)+number(6,0)+number(7,0)+blob(8,b'')
               +blob(10,name)+blob(11,desc)+number(12,now)+number(13,1)+number(14,0)+number(15,1))
        return status()+festival.entries(game.world(),now,start,end)+blob(2,entry)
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
