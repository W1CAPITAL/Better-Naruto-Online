"""Daily survival rounds in the native expedition window. Reset at 00:00 UTC."""
import time
from local_protocol import number, signed_number, blob, status
from encounters import STORY, ELITE

OPEN,SELECT,TAKE,RESET,RECORD,CARRY,ROSTER,REFRESH=range(261392,261400)
COMMANDS=set(range(OPEN,REFRESH+1))
THRESHOLDS=(1,2,3,4,5,6)
RUNE=10600009
EXTREME_SCROLL=10190201
SEAL_SCROLL=10800005


def current(state):
    day=int(time.time())//86400
    run=state.get('survival',{})
    if run.get('day')!=day:
        run=dict(day=day,mode=0,won={},claimed=[],score=0)
        state['survival']=run
    return run


def targets(mode):
    if mode==1:
        return tuple(STORY.values())
    if mode==2:
        return tuple((role,30+5*i) for i,role in enumerate(list(ELITE.values())[:5]))
    if mode==3:
        from wild import BOSSES
        return tuple((role,60+8*i) for i,role in enumerate(BOSSES[:5]))
    raise ValueError('Escolha a dificuldade do Teste de Sobrevivência.')


def encounter(game,state,stage):
    run=current(state)
    if not 1<=stage<=5 or (str(stage) in run['won'] and not game.content.get('freePlay')):
        raise ValueError('Etapa indisponível ou já vencida hoje.')
    party=opponents(run['mode'],stage,state['level'])
    return party,game.ninja_definition(party[0][0])['name']


def opponents(mode,stage,player_level):
    role,level=targets(mode)[stage-1]
    # Seed each team with the face shown on this stage and rotate the other slots.
    team=[role]
    pool=tuple(ELITE.values())+tuple(rid for rid,_ in STORY.values())
    if mode==3:
        from wild import BOSSES
        pool=BOSSES+pool
    for i in range(len(pool)):
        candidate=pool[(i+2*stage+mode)%len(pool)]
        if candidate not in team:
            team.append(candidate)
        if len(team)==4:
            break
    return [(rid,min(200,max(player_level,level)+(mode-1)*3)) for rid in team]


def victory(game,state,match):
    run=current(state)
    if (run['day'],run['mode'])!=match.trial_key:
        raise ValueError('O período do teste mudou. Reabra o painel.')
    encounter(game,state,match.trial)
    if str(match.trial) not in run['won']:
        run['score']+=2 if match.trial==5 else 1
    run['won'][str(match.trial)]=int(time.time())


def rival(game,party):
    role,level=party[0]
    key=number(1,0)+number(2,1)+number(3,1)
    data=blob(1,key)+blob(2,game.ninja_definition(role)['name'])+number(3,level)
    for role,level in party:
        cfg=game.ninja_definition(role)
        hp=int(cfg['baseLife'])+(level-1)*int(cfg['growthLife'])//10
        stats=(role,level,hp,hp,int(cfg['starLevel'] or 1),0,0)
        data+=blob(5,b''.join(signed_number(i,x) for i,x in enumerate(stats,1)))
    return data+number(6,0)+blob(7,b'')


def stages(game,run,field,level):
    result=b''
    for i in range(1,len(targets(run['mode']))+1):
        party=opponents(run['mode'],i,level)
        stage=(number(1,i)+number(2,2 if i==5 else 1)+number(3,game.content.get('freePlay',False) or str(i) not in run['won'])+number(4,1)
               +blob(5,rival(game,party))+signed_number(6,1)+number(7,i))
        result+=blob(field,stage)
    return result


def box_rewards(level,mode,box):
    result=[(RUNE,(10+level//5+3*(box-1))*mode)]
    if box in (3,6):
        result.append((SEAL_SCROLL,mode))
    if box==6 and mode==2:
        result.append((EXTREME_SCROLL,1))
    if box==6 and mode==3:
        from exam import prize
        result.append((prize(level),3))
    return result


def boxes(run,field,level):
    result=b''
    for i in THRESHOLDS:
        flag=2 if i in run['claimed'] else int(i<=run['score'])
        rewards=box_rewards(level,run['mode'],i)
        gifts=b''.join(number(3,item)+blob(5,number(1,item)+number(2,count)) for item,count in rewards)
        result+=blob(field,number(1,i)+number(2,i)+number(4,flag)+gifts)
    return result


def eligible(state,mode):
    if mode==3:
        return state['level']>=60 and state.get('items',{}).get(str(EXTREME_SCROLL),0)>0
    return mode==1 or (mode==2 and state['level']>=30)


def handle(game,cmd,req,session):
    team=game.roster()
    with game.update_world() as (state,_):
        run=current(state)
        mode=run['mode']
        if cmd==OPEN:
            result=status()
            for i in (1,2,3):
                flag=3 if i==mode else 2 if mode or (not game.content.get('freePlay') and not eligible(state,i)) else 1
                result+=blob(2,number(1,i)+number(2,flag)+number(3,86400-int(time.time())%86400))
            return result
        if cmd==RESET:
            if game.content.get('freePlay') and not session.get('pve'):
                run.update(mode=0,won={},score=0)
                return status()
            raise ValueError('Nova tentativa à meia-noite UTC.')
        if cmd==RECORD:
            result=status()
            for key,t in run['won'].items():
                party=opponents(mode,int(key),state['level'])
                result+=blob(2,number(1,t)+blob(2,rival(game,party))+number(3,1)+number(4,2 if key=='5' else 1))
            return result
        if cmd in (CARRY,ROSTER):
            active=[r[0] for r in team if str(r[0]) in game.formation(state,team)['slots']]
            if cmd==CARRY:
                from supplies import decode
                seqs=[decode(x) for x in req.get(1,[])]
                if (len(set(seqs))!=len(seqs) or len(seqs)>12 or not set(active)<=set(seqs)
                        or not set(seqs)<={r[0] for r in team}):
                    raise ValueError('Inclua os ninjas da equipe ativa e até 12 no total.')
                run['carry']=seqs
            selected=run.get('carry',active)
            data=b''.join(blob(2 if r[0] in selected else 3,game.ninja_info(r,state)) for r in team)
            return status()+blob(2,data+signed_number(4,12))
        if cmd==SELECT:
            chosen=req.get(1) or mode
            if chosen not in (1,2,3) or mode not in (0,chosen) or (not mode and not game.content.get('freePlay') and not eligible(state,chosen)):
                raise ValueError('Dificuldade indisponível. O modo Máxima exige nível 60 e um Pergaminho Extremo.')
            if not mode and chosen==3 and not game.content.get('freePlay'):
                state['items'][str(EXTREME_SCROLL)]-=1
                session['changed_bag']=True
            run['mode']=chosen
            data=(number(1,run['score'])+number(2,6)+boxes(run,3,state['level'])+stages(game,run,4,state['level'])
                  +number(5,0)+number(6,len(run.get('carry',team)))+number(7,0)+number(8,0))
            return status()+blob(2,data)
        if cmd==REFRESH:
            return status()+stages(game,run,2,state['level'])
        prizes=[i for i in THRESHOLDS if i<=run['score'] and i not in run['claimed']
                and (req.get(2)==1 or req.get(1)==i)]
        if not prizes or not mode:
            raise ValueError('Vença uma etapa para abrir um baú ainda não retirado.')
        items=state.setdefault('items',{})
        grants=dict(items)
        for box in prizes:
            for item,count in box_rewards(state['level'],mode,box):
                key=str(item)
                grants[key]=grants.get(key,0)+count
                if grants[key]>999:
                    raise ValueError('Abra espaço para receber todas as recompensas.')
        if len(state.get('gear_bag',{}))+sum(bool(n) for n in grants.values())>60:
            raise ValueError('Mochila cheia.')
        items.update(grants)
        run['claimed'].extend(prizes)
        session['changed_bag']=True
        return status()+boxes(run,2,state['level'])
