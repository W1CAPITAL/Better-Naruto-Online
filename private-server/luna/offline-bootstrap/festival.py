"""Limited-event tasks displayed by the installed TempTaskView."""
from local_protocol import blob,number,status
from journey import xp

QUERY,CLAIM=1056881,1056882
GIFT,TRAIL,GARDEN=820011,820012,820013
TITLES={GIFT:'Prêmio inicial',TRAIL:'Trilha dos Sapos',GARDEN:'Jardim Termal'}
# One point per mission hand-in or qualifying PvE win. Daily reset at midnight in Brasília.
MILESTONES=((1,60000,12000,3),(3,120000,24000,5),(6,180000,45000,8),(10,240000,80000,12))


def start_day(now):
    return (now-10800)//86400*86400+10800


def trail(w,now):
    saved=w.get('frog_trail',{})
    return saved if saved.get('start')==start_day(now) else dict(start=start_day(now),points=0,claimed=[])


def point(w,now=None):
    if now is None:
        import time
        now=int(time.time())
    day=w['frog_trail']=trail(w,now)
    day['points']=min(MILESTONES[-1][0],day['points']+1)


def rows(w,activity,now):
    from village import POWER_PACK,launcher_ready,welcome_prizes,GARDEN_PRIZES,HEALTH_CAP
    if activity==GIFT:
        prizes=welcome_prizes(w)
        desc='Itachi [Oriental] + prêmios iniciais' if prizes[0][0]==POWER_PACK else 'Complemento · Itachi [Oriental] e materiais'
        yield 1,desc,1,1,2 if launcher_ready(w) else 1,prizes
    elif activity==TRAIL:
        day=trail(w,now)
        for i,(goal,base,ryos,scrolls) in enumerate(MILESTONES,1):
            done=min(goal,day['points'])
            state=2 if i in day['claimed'] else int(done==goal)
            label=f'Missões ou vitórias {done}/{goal} · {xp(base)//1000} mil XP'
            yield i,label,done,goal,state,((11000001,ryos),(10800005,scrolls),(10600009,goal*5),(12300009,goal*2))
    else:
        ready=w.get('garden_ready_at',0)
        full=w['strength']>=HEALTH_CAP
        cooldown=max(0,w.get('onsen_ready_at',0)-now)
        text=f'Aguarde {(cooldown+59)//60} min' if cooldown else 'Saúde cheia · receber itens' if full else 'Recupere até 60 de Saúde'
        yield 1,'Onsen · '+text,int(not cooldown),1,2 if cooldown else 1,GARDEN_PRIZES['banho']
        yield 2,'Plantar uma muda · 150 ryos',int(not ready),1,2 if ready else int(w['money']>=150),GARDEN_PRIZES['plantar']
        minutes=max(0,(ready-now+59)//60)
        available=int(bool(ready and not minutes))
        yield 3,f'Colher em {minutes} min' if minutes else 'Colher no Jardim',available,1,available,GARDEN_PRIZES['colher']


def entries(w,now,start,end):
    payload=b''
    for activity,name in TITLES.items():
        if activity==GARDEN and w['level']<3:
            continue
        light=int(any(row[4]==1 for row in rows(w,activity,now)))
        a,b=(start_day(now),start_day(now)+86399) if activity==TRAIL else (start,end)
        entry=(number(1,activity)+blob(2,name)+number(3,a)+number(4,b)+number(5,1)
               +number(6,0)+number(7,light)+blob(8,b'')+blob(10,name)+blob(11,name)
               +number(12,now)+number(13,1)+number(14,820011)+number(15,1))
        payload+=blob(2,entry)
    return payload


def handle(game,session,cmd,req,now):
    import village
    from guild import announcement
    from native_fight import add_item
    aid=req.get(1)
    w=game.world()
    if aid not in TITLES or (aid==GARDEN and w['level']<3):
        raise ValueError('Atividade indisponível. Jardim e Onsen abrem no nível 3.')
    if cmd==QUERY:
        start,end,_=village.month(now)
        if aid==TRAIL:
            start=start_day(now)
            end=start+86399
            session['trail_opened']=start
        answer=status()+number(2,aid)+blob(3,TITLES[aid])+number(4,start)+number(5,end)
        for i,text,done,goal,state,items in rows(w,aid,now):
            prizes=b''.join(blob(6,number(1,item)+number(2,count)) for item,count in items)
            answer+=blob(6,number(1,i)+blob(2,text)+number(3,done)+number(4,goal)+number(5,state)+prizes)
        task=game.active_task(w)
        stage=task.get('dungeon',2030) if task else 2030
        return answer+number(7,0)+blob(8,f'openui,1,{stage}')
    task=req.get(2)
    if session.get('pve') or not any(r[0]==task and r[4]==1 for r in rows(w,aid,now)):
        raise ValueError('Recompensa indisponível. Confira o progresso e tente novamente.')
    if aid==GIFT:
        if not village.launcher_gift(game):
            raise ValueError('Presente já resgatado.')
        game.welcome_notice.set()
        announcement(session,'Prêmio entregue. Confira Itachi no elenco, os fragmentos e os itens na mochila.')
    elif aid==TRAIL:
        with game.update_world() as (w,_):
            day=trail(w,now)
            goal,base,ryos,scrolls=MILESTONES[task-1]
            if session.get('trail_opened')!=day['start'] or task in day['claimed'] or day['points']<goal:
                raise ValueError('Atualize a Trilha dos Sapos.')
            for item,count in ((10800005,scrolls),(10600009,goal*5),(12300009,goal*2)):
                if add_item(w,item,count)!=count:
                    raise ValueError('Libere espaço para receber o prêmio inteiro.')
            game.earn(w,base,ryos)
            day['claimed'].append(task)
        session.update(changed_player=True,changed_bag=True)
        announcement(session,f'Trilha dos Sapos · {xp(base)} XP e {ryos} ryos.')
    else:
        action,arg={1:('/onsen',''),2:('/jardim','plantar'),3:('/jardim','colher')}[task]
        village.activity(game,session,action,arg)
    return status()+number(2,aid)+number(3,task)+number(4,2)
