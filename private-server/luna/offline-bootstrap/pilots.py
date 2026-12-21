"""Local S1 sparring parties. Never authenticate artificial players in the shared service."""
from local_protocol import LocalProtocol, MAIN_IDS
import clan
import native_fight
import exam
import wild

PARTIES=(
    ('Airi',3,56,'Hyuga',(11000801,11000901,11001201)),
    ('Ren',4,63,'Uchiha',(11000201,11001941,11000701)),
    ('Sora',1,58,'Senju',(11000301,11001001,11001101)),
    ('Nao',5,57,'Nara',(11000701,11001201,11000901)),
    ('Akio',2,61,'Uzumaki',(11000101,11000301,11000801)),
)


def create(folder,index,resources):
    name,category,level,family,team=PARTIES[index]
    game=LocalProtocol(folder/f'rival-{index}.db')
    game.world_data().resources=resources
    if not game.character():
        game.register({1:category,2:name.encode(),3:1})
        game.set_player_level(level)
    if not game.world().get('rival_ready'):
        for role in team:
            game.grant_ninja(role,level)
        game.grant_supplies()
        cards=clan.options(game)[family]
        selected=[]
        for kind in clan.SLOTS:
            valid=[s for s in cards.values() if s['kind']==kind and
                   (len(selected)!=4 or not clan.overlaps(s,cards[selected[3]]))]
            selected.append(valid[index%len(valid)]['id'] if valid else 0)
        clan.configure(game,category,dict(clan=family,skills=selected))
        with game.update_world() as (w,_):
            w.update(rival_ready=True,aid=index+1)
    return game


def play(game,index):
    state=game.world()
    cycle=state.get('runs',0)
    if cycle%2==0 and state.get('exam',{}).get('stage',1)<=540:
        floor,team=exam.encounter(game,state,0)
        boss=None
        if floor['id']%5==0:
            boss,team=wild.squad(floor['id']//5-1,state['level'])
        fight=native_fight.Battle(game,5,state,team,'Teste Shinobi')
        fight.floor=floor
        fight.boss=boss
    else:
        _,team=wild.squad(index+cycle,state['level'],wild.ALLIES[index])
        fight=native_fight.Battle(game,1,state,team,'Patrulha')
        fight.field=True
    native_fight.balance(fight,fight.floor['id'] if fight.floor else 0)
    fight.sync()
    for _ in range(1100):
        rivals=fight.living(1)
        if not fight.wait:
            break
        if rivals and not fight.special:
            target=min(rivals,key=lambda u:u.hp) if index%2 else max(rivals,key=lambda u:u.stats[1])
            order=sorted(fight.living(0),key=lambda u:(u.key-index)%4)
            for u in order:
                if fight.turn and not (u.delay or u.disabled or u.sealed) and u.cost<=fight.energy:
                    fight.choose({1:u.pos,2:target.pos})
                    break
        fight.advance(dict(enumerate(fight.wait,1)))
    else:
        raise ValueError('Limite de ações da patrulha.')
    won=not fight.living(1) and bool(fight.living(0))
    native_fight.settle(game,{},fight,won)
    with game.update_world() as (w,_):
        w['rival_roster']=[r[1] for r in game.roster()]
        w.update(runs=cycle+1,wins=w.get('wins',0)+int(won))
        if won and w['level']<200:
            # Rival training bonus. Each win earns at least 1/12 of a level.
            key='upgradeExp'+game.ninja_definition()['levelType']
            game.earn(w,max(1,game.level_definition(w['level'])[key]//12),0)
        if w['money']>=100:
            levels=w.setdefault('gear_levels',{})
            slot=str((cycle+index)%5+1)
            if levels.get(slot,1)<w['level']:
                levels[slot]=levels.get(slot,1)+1
                w['money']-=100
    return won


def tick(presence):
    index=presence.next_party
    presence.next_party=(index+1)%len(PARTIES)
    game=presence.parties.get(index)
    if game is None:
        game=create(presence.game.path.parent/'patrulha',index,presence.game.world_data().resources)
        presence.parties[index]=game
    arrival=getattr(presence,'arrivals',{}).pop(index,None)
    if arrival:
        scene,x,y,job=arrival
        with game.update_world() as (w,_):
            w.update(route_visits=w.get('route_visits',0)+1,last_job=job,scene=scene,x=x,y=y)
            if job in ('Vendedor','Comerciante','Comerciante Andarilho') and w['money']>=500:
                food=w.setdefault('items',{})
                if food.get('10800037',0)<999:
                    w['money']-=500
                    food['10800037']=food.get('10800037',0)+1
    previous=game.world()
    won=play(game,index)
    state=game.world()
    me=game.character()
    roster=game.roster()
    presence.sheets[index]=dict(name=me[0],category=me[1],level=state['level'],
         power=sum(game.attributes(row,state)[1] for row in roster if row[3] is not None),
         scene=state['scene'],x=state['x'],y=state['y'],id=2147483647-index)
    previous_ids=set(previous.get('rival_roster',[]))
    if won and previous_ids:
        for row in roster:
            if row[1] in wild.BOSSES and row[1] not in previous_ids:
                newest=game.ninja_definition(row[1])['name']
                presence.bulletins.append((index,f'Recrutei {newest}!'))
