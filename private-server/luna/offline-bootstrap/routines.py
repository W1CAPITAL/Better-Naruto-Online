"""Map expeditions. One command plays at most one encounter, using the normal engine."""
import time
import chapter
import exam
import festival
import native_fight as fight
import wild
from local_protocol import CLAIM_TASK,STORY_BEGIN,STORY_END


def daily(w):
    day=int(time.time())//86400
    row=w.get('expedition_day',{})
    return row if row.get('day')==day else {'day':day,'xp':0,'rich':0}


def record(w,kind):
    entry=w['expedition_day']=daily(w)
    entry['xp' if kind==71 else 'rich']+=1


def drive(match):
    match.auto=True
    match.sync()
    for _ in range(600):
        if match.wait is None:
            raise ValueError('Aguardando uma ação do combate.')
        ack={i:x for i,x in enumerate(match.wait,1) if x is not None}
        if match.advance(ack) is None:
            return bool(match.living(0) and not match.living(1))
    raise ValueError('Expedição interrompida sem resultado.')


def finish_wave(game,w,db,session,stage,index,total):
    task=game.active_task(w)
    if not task or task.get('dungeon')!=stage or w.get('expedition_waves',{}).get(str(stage),0)!=index:
        raise ValueError('A missão mudou durante a expedição.')
    progress=w.setdefault('expedition_waves',{})
    if index+1<total:
        progress[str(stage)]=index+1
    else:
        progress.pop(str(stage),None)
        chapter.complete(game,w,stage,db,session)


def waves(game,stage):
    from encounters import SQUADS
    sid=stage['id']
    world=game.world_data()
    if sid in (fight.WOLVES,fight.INN):
        groups=fight.WOLF_GROUPS if sid==fight.WOLVES else fight.INN_ROOMS
        return [[(int(n['roleId']),int(n['level'])) for n in
                 fight.wave_rows(world,dict(id=sid,wave=i))] for i in range(len(groups))]
    if sid in chapter.ROUTES:
        states=([dict(plot=108),dict(plot=116,introduced=True,opening_won=True)] if sid==chapter.SCHOOL
                else [dict(plot=chapter.INTRO),dict(opening_won=True,introduced=True)])
        return [chapter.encounter(game,dict(scene=stage['scene'],dungeon=dict(inst,id=sid)),4,
                                  {3:chapter.TEAM[0]}) for inst in states]
    roles=list(SQUADS.get(sid,(stage['role'],)))
    if sid==2059:
        roles.append(11001801)
    return [[(role,stage['level']) for role in roles]]


def mission(game,session,w):
    task=game.active_task(w)
    if not task:
        raise ValueError('Não há missão ativa na rota.')
    sid=task.get('dungeon')
    if not sid or w.get('cleared',{}).get(str(sid)):
        # The dispatched team visits the catalogued objective. It must not
        # change the actual player's scene or relax normal NPC interactions.
        if not sid:
            game.world_data().navigation(task['scene']).validate_route([task['point']])
        if 'trigger' in task:
            for cmd in (STORY_BEGIN,STORY_END):
                game.task_action(cmd,{1:task['trigger']},session,expedition=True)
        game.task_action(CLAIM_TASK,{1:task['id']},session,expedition=True)
        session.update(task_updated=True,changed_player=True)
        return None,f"Missão {task['id']} entregue"
    stage=fight.district(game,sid)
    if stage.get('collect'):
        raise ValueError('Capture os três coelhos na fase antes de continuar a rota.')
    groups=waves(game,stage)
    i=w.get('expedition_waves',{}).get(str(sid),0)
    cost=0 if i else 10 if stage['elite'] else 5
    if w['strength']<cost:
        raise ValueError('Saúde insuficiente para entrar na missão.')
    level=w['level']
    minimum=max(1,level-2 if level<10 else level+min(6,level//15))
    team=[(role,min(100,max(lv,minimum))) for role,lv in groups[i]]
    match=fight.Battle(game,17,w,team,stage['name'],sid)
    match.expedition=(sid,i,len(groups))
    match.cost_health=cost
    match.elite=stage['elite']
    return match,f"{stage['name']} · grupo {i+1}/{len(groups)}"


def prizes(game,session):
    import village
    now=int(time.time())
    w=game.world()
    day=festival.trail(w,now)
    session['trail_opened']=day['start']
    for i,(goal,*_) in enumerate(festival.MILESTONES,1):
        if day['points']>=goal and i not in day['claimed']:
            festival.handle(game,session,festival.CLAIM,{1:festival.TRAIL,2:i},now)
            return f'Trilha dos Sapos · meta {goal} resgatada'
    monthly=w.get('monthly',{})
    if (monthly.get('day')==now//86400 and monthly.get('daily_wins',0)>=3
            and w.get('leaf_paid')!=now//86400):
        village.leaf_daily(game,session,'resgatar')
        return 'Desafio da Folha resgatado'
    if len(day['claimed'])>=len(festival.MILESTONES):
        raise ValueError('Metas de hoje concluídas.')


def run_one(game,session,mode):
    w=game.world()
    scratch={'authenticated':True,'in_world':True,'expedition':True}
    if mode=='events':
        result=prizes(game,session)
        if result:
            return result,True
    if mode=='exam':
        fight.begin(game,scratch,{1:5})
        match=scratch['pve']
        title='Teste Shinobi · andar '+str(match.floor['id'])
    else:
        if mode=='mission':
            match,title=mission(game,session,w)
            if match is None:
                return title,True
        else:
            kind={'farm':73,'events':73,'xp':71,'rich':72}[mode]
            if mode in ('xp','rich') and daily(w)[mode]>=3:
                raise ValueError('Você já venceu as três tentativas de hoje.')
            seed=w.get('expedition_count',0)
            _,team=wild.squad(seed,w['level'],wild.ALLIES[seed%len(wild.ALLIES)])
            title={71:'Tesouro de Experiência',72:'Sala da Abundância',73:'Patrulha'}[kind]
            match=fight.Battle(game,kind,w,team,title)
        if game.online_battles:
            fight.online_balance(game,match,w,0,getattr(match,'elite',False))
        else:
            fight.balance(match)
        if getattr(match,'cost_health',0):
            with game.update_world() as (state,_):
                if state['strength']<match.cost_health:
                    raise ValueError('Saúde insuficiente.')
                state['strength']-=match.cost_health
            session['changed_player']=True
    won=drive(match)
    fight.settle(game,scratch,match,won)
    if won and not getattr(match,'paid',False):
        raise ValueError('O S1 não confirmou a vitória. Fila interrompida.')
    if won:
        with game.update_world() as (state,_):
            state['expedition_count']=state.get('expedition_count',0)+1
        session.update(changed_player=True,changed_bag=True,task_updated=True)
        session.setdefault('recruits',[]).extend(scratch.get('recruits',[]))
    return f"{title} · {'vitória' if won else 'derrota'} em {match.turn} rodadas",won


def handle(game,session,parts):
    if session.get('pve') or session.get('income') or game.world().get('dungeon') or not session.get('in_world'):
        raise ValueError('Volte ao mapa aberto antes de iniciar uma expedição.')
    w=game.world()
    data=dict(day=daily(w),level=w['level'],health=w['strength'],money=w['money'],
              floor=exam.state_of(w)['stage'],coupons=w['dianquan'],gold=w['yuanbao'])
    if len(parts)==1:
        return data
    if not game.account or not game.online_battles:
        raise ValueError('As expedições precisam de uma conta conectada ao S1.')
    if time.monotonic()<session.get('next_expedition',0):
        raise ValueError('Aguarde a expedição anterior.')
    session['next_expedition']=time.monotonic()+4
    try:
        message,won=run_one(game,session,parts[1])
        new=game.world()
        delta=new['money']-w['money']
        seals=new.get('items',{}).get('10600009',0)-w.get('items',{}).get('10600009',0)
        earned=new['exp']-w['exp']
        for lv in range(w['level'],new['level']):
            earned+=game.level_definition(lv)['upgradeExp'+game.ninja_definition()['levelType']]
        game.account.flush()
        return dict(message=f'{message} · +{delta} ryos · +{earned} XP · +{seals} runas',won=won,
                    money=new['money'],health=new['strength'],level=new['level'])
    finally:
        game.map_controls=True
