"""Daily survival rounds in the native expedition window. Reset at 00:00 UTC."""
import time
from local_protocol import number, signed_number, blob, status
from encounters import STORY, ELITE

OPEN,SELECT,TAKE,RESET,RECORD,CARRY,ROSTER,REFRESH=range(261392,261400)
COMMANDS=set(range(OPEN,REFRESH+1))
THRESHOLDS=(1,2,3,4,5,6)
RUNE=10600009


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
    raise ValueError('Escolha a dificuldade do Teste de Sobrevivência.')


def encounter(game,state,stage):
    run=current(state)
    if not 1<=stage<=5 or str(stage) in run['won']:
        raise ValueError('Etapa indisponível ou já vencida hoje.')
    role,level=targets(run['mode'])[stage-1]
    return [(role,level)],game.ninja_definition(role)['name']


def victory(game,state,match):
    run=current(state)
    if (run['day'],run['mode'])!=match.trial_key:
        raise ValueError('O período do teste mudou. Reabra o painel.')
    encounter(game,state,match.trial)
    run['won'][str(match.trial)]=int(time.time())
    run['score']+=2 if match.trial==5 else 1


def rival(game,role,level):
    cfg=game.ninja_definition(role)
    hp=int(cfg['baseLife'])+(level-1)*int(cfg['growthLife'])//10
    ninja=b''.join(signed_number(i,x) for i,x in enumerate((role,level,hp,hp,int(cfg['starLevel'] or 1),0,0),1))
    key=number(1,0)+number(2,1)+number(3,1)
    return blob(1,key)+blob(2,cfg['name'])+number(3,level)+blob(5,ninja)+number(6,0)+blob(7,b'')


def stages(game,run,field):
    result=b''
    for i,(role,level) in enumerate(targets(run['mode']),1):
        stage=(number(1,i)+number(2,2 if i==5 else 1)+number(3,str(i) not in run['won'])+number(4,1)
               +blob(5,rival(game,role,level))+signed_number(6,1)+number(7,i))
        result+=blob(field,stage)
    return result


def boxes(run,field):
    result=b''
    for i in THRESHOLDS:
        flag=2 if i in run['claimed'] else int(i<=run['score'])
        gift=number(1,RUNE)+number(2,10*run['mode'])
        result+=blob(field,number(1,i)+number(2,i)+number(3,RUNE)+number(4,flag)+blob(5,gift))
    return result


def handle(game,cmd,req,session):
    team=game.roster()
    with game.update_world() as (state,_):
        run=current(state)
        mode=run['mode']
        if cmd==OPEN:
            result=status()
            for i in (1,2,3):
                flag=3 if i==mode else 2 if mode or i==3 or (i==2 and state['level']<30) else 1
                result+=blob(2,number(1,i)+number(2,flag)+number(3,86400-int(time.time())%86400))
            return result
        if cmd==RESET:
            raise ValueError('Nova tentativa à meia-noite UTC.')
        if cmd==RECORD:
            result=status()
            for key,t in run['won'].items():
                role,level=targets(mode)[int(key)-1]
                result+=blob(2,number(1,t)+blob(2,rival(game,role,level))+number(3,1)+number(4,2 if key=='5' else 1))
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
            if chosen not in (1,2) or (chosen==2 and state['level']<30) or mode not in (0,chosen):
                raise ValueError('Dificuldade indisponível para hoje.')
            run['mode']=chosen
            data=(number(1,run['score'])+number(2,6)+boxes(run,3)+stages(game,run,4)
                  +number(5,0)+number(6,len(run.get('carry',team)))+number(7,0)+number(8,0))
            return status()+blob(2,data)
        if cmd==REFRESH:
            return status()+stages(game,run,2)
        prizes=[i for i in THRESHOLDS if i<=run['score'] and i not in run['claimed']
                and (req.get(2)==1 or req.get(1)==i)]
        if not prizes or not mode:
            raise ValueError('Vença uma etapa para abrir um baú ainda não retirado.')
        items=state.setdefault('items',{})
        total=items.get(str(RUNE),0)+10*mode*len(prizes)
        if total>999:
            raise ValueError('Abra espaço para as runas na mochila.')
        items[str(RUNE)]=total
        run['claimed'].extend(prizes)
        session['changed_bag']=True
        return status()+boxes(run,2)
