"""S1 community. Native fields follow the delivered serverProto/guild and sceneEscort classes."""
import json
import time
from local_protocol import MAIN_IDS,number as n,signed_number as sn,blob as b,status,fields

COMMANDS={199169,199170,199171,199174,199176,199177,199179,199180,199181,199182,
          199183,199184,199185,199186,199187,199188,199189,199190,199191,
          199193,199196,199197,199205,199207,199226,198935,198936}
ITEMS=(40701101,40702101,40703101,40704101,40705101,10600009)
LEVELS=('level','wheel','school','technology','tasks')


def query(account,op='view',**args):
    from accounts import remote
    if not account:
        raise ValueError('Entre com uma conta do S1 Luna.')
    with account.guild_lock:
        state=remote(account.origin,'guild',dict(op=op,**args),account.token)
        if not isinstance(state,dict) or 'me' not in state:
            raise ValueError('Resposta da guilda incompleta.')
        before=account.guild
        account.guild=state
        if not before or client_data(state)!=client_data(before):
            account.guild_changed=True
        account.guild_time=time.monotonic()
        return state


def client_data(data):
    me=data.get('me') or {}
    g=data.get('group') or {}
    return n(1,g.get('id',0))+b(2,g.get('name',''))+n(3,g.get('level',0))+n(4,me.get('rank',0))+n(5,1)+n(6,0)


def notify(data,reason=10):
    return (199168,n(1,reason)+b(2,client_data(data)))


def key(uid,mine):
    return n(1,1 if uid==mine else uid+1)+n(2,1)+n(3,1)


def text(req,num):
    s=req.get(num,b'')
    if not isinstance(s,bytes):
        raise ValueError('Texto inválido.')
    return s.decode('utf8').strip()


def info(data,mine):
    g=data['group']
    return (n(1,g['id'])+b(2,g['name'])+b(3,key(g['chief'],mine))+b(4,g['nickname'])+
            n(5,g['level'])+n(6,g['funds'])+n(7,len(data['members']))+n(8,20+g['level']*2)+
            n(9,0)+b(10,g['notice'])+n(11,g['wheel'])+n(12,g['school'])+n(13,data['now'])+
            n(14,sum(m['earned'] for m in data['members']))+n(15,1000)+n(23,g['technology'])+n(30,g['tasks']))


def hud(data,mine):
    g,me=data['group'],data['me']
    actions=n(1,me['spins'])+n(2,g['wheel']+1)+n(3,me['guards'])+n(4,3)+n(5,me['raids'])+n(6,3)
    return (status()+b(2,info(data,mine))+b(3,actions)+n(4,22+g['level']*2)+n(5,100*g['level'])+
            n(6,g['wheel']+2)+n(7,100*g['wheel'])+n(8,5*(g['school']+1))+n(9,100*g['school'])+
            n(10,data['now'])+n(11,0)+n(12,0)+n(13,100*g['technology'])+n(14,g['technology']+1)+n(30,100*g['tasks']))


def rob_times(data):
    return n(1,3)+n(2,max(0,3-data['me']['raids']))+n(3,3)+n(4,0)+n(5,0)


def announcement(session,msg):
    who=n(1,1)+n(2,1)+n(3,1)
    session.setdefault('native_events',[]).append((198402,n(1,1)+n(2,1)+b(3,msg)+b(4,'S1 Luna')+b(5,who)+b(8,b'')+n(9,0)+n(12,0)))


def handle(game,cmd,req,session):
    account=game.account
    if not account:
        raise ValueError('Conecte-se ao S1 Luna.')
    mine=account.row['id']
    op={199169:'create',199170:'list',199171:'join',199176:'leave',199177:'transfer',
        199180:'remove',199181:'rank',199182:'notice',199185:'donate',199186:'upgrade',199188:'spin',
        199190:'learn',199193:'escort',199196:'routes',199197:'raid',199205:'list',199207:'rename',
        198935:'routes',198936:'raid'}.get(cmd,'view')
    args={}
    if op in ('notice','rename','create'):
        args['name']=text(req,2 if op=='notice' else 1)
        if op=='create':
            import re
            if not re.fullmatch(r'[A-Za-zÀ-ÖØ-öø-ÿ0-9 _.-]{2,20}',args['name']):
                raise ValueError('Use de 2 a 20 letras, números, espaços, pontos, hífens ou _.')
    elif op=='join':
        args['target']=req.get(1)
    elif op in ('transfer','rank','remove') or cmd==198936:
        if not isinstance(req.get(1),bytes):
            raise ValueError('Selecione um membro.')
        target=fields(req[1]).get(1,0)-1
        args['target']=target
        if op=='rank':
            args['kind']=req.get(3,0)
        if cmd==198936:
            args['target']=next((r['id'] for r in account.guild.get('routes',[]) if r['player']==target),None)
    elif op=='raid':
        args['target']=req.get(1,0)>>1
    elif op=='learn':
        args['kind']=req.get(1,0)
    elif op=='upgrade':
        kind=req.get(1,1)
        args['kind']=max(0,kind-1)
    if op=='raid':
        if session.get('pve') or game.world().get('dungeon'):
            raise ValueError('Termine a batalha ou a fase antes de iniciar o saque.')
        data=query(account,'routes')
        target=next((r for r in data['routes'] if r['id']==args['target']),None)
        if not target or data['me']['raids']>=3:
            raise ValueError('A rota expirou ou o limite de saques foi atingido.')
        from native_fight import begin
        # FightStartType.GUILD_ROBBERY / SCENE_ESCORT. PVP_FIGHT_START_NOTIFY
        # expects the embedded ProtoFightResToLoad rather than a full response.
        kind=13 if cmd==199197 else 25
        payload=begin(game,session,{1:kind},route=target)
        session.setdefault('native_events',[]).append((196632,b(1,fields(payload)[2])+n(2,0)+sn(3,1)+sn(4,1)+n(5,1)+n(6,1)))
        return status()+(b(2,rob_times(data)) if cmd==198936 else n(2,0))
    if op=='donate':
        cost=req.get(1,0)
        if req.get(2) or type(cost) is not int or cost<100 or cost%100:
            raise ValueError('Doe ryos em múltiplos de 100. A guilda não cobra lingotes.')
        with game.update_world() as (state,_):
            if state['money']<cost:
                raise ValueError('Ryos insuficientes.')
            data=query(account,op,amount=cost//100)
            state['money']-=cost
        session['changed_player']=True
        return status()+n(2,cost//100)
    if op=='view' and account.guild and time.monotonic()-account.guild_time<3:
        data=account.guild
    else:
        data=query(account,op,**args)
    if op in ('create','join','leave','transfer','upgrade','rename'):
        session.setdefault('native_events',[]).append(notify(data,{'create':0,'join':1,'leave':2,'upgrade':4,'transfer':9}.get(op,10)))
        account.guild_changed=False
    if cmd==199169:
        announcement(session,'Guilda criada · '+data['group']['name'])
        return status()+b(2,client_data(data))
    if cmd in (199170,199205):
        result=status()
        query_name=text(req,2).casefold() if cmd==199170 else ''
        groups=[g for g in data['list'] if query_name in g['name'].casefold()]
        page=max(1,req.get(1,1)) if cmd==199170 else 1
        for pos,g in enumerate(groups,1):
            if cmd==199170:
                if (pos-1)//10!=page-1:
                    continue
                row=(n(1,g['id'])+b(2,g['name'])+b(3,key(g['chief'],mine))+b(4,g['nickname'])+n(5,g['level'])+
                     n(6,g['count'])+n(7,20+2*g['level'])+n(8,1)+n(9,0)+n(10,0)+n(11,0))
            else:
                row=(n(1,pos)+n(2,g['id'])+b(3,g['name'])+n(4,g['level'])+b(5,key(g['chief'],mine))+
                     b(6,g['nickname'])+n(7,g['funds'])+n(8,g['count'])+n(9,20+2*g['level'])+n(16,1))
            result+=b(2,row)
        return result+(n(4,max(1,(len(groups)+9)//10)) if cmd==199170 else b'')
    if op in ('leave','transfer','rank','remove','notice','join','rename'):
        return status()
    if not data['me']:
        raise ValueError('Crie uma guilda ou entre em uma no menu Guilda.')
    g,me=data['group'],data['me']
    if cmd==199183:
        return hud(data,mine)
    if cmd==199174:
        return status()+n(3,0)+n(4,1)+n(5,0)
    if cmd==199179:
        result=status()+n(2,0)
        for m in data['members']:
            row=(b(1,key(m['player'],mine))+b(2,m['nickname'])+n(3,m['level'])+n(4,0)+n(5,m['category'])+
                 n(6,m['rank'])+n(7,int(m['seen']>=data['now']-45 or m['player']==mine))+n(8,m['seen'])+
                 n(9,m['points'])+n(10,m['earned'])+n(11,0)+b(12,b''))
            result+=b(3,row)
        return result+n(4,10)+n(5,10)
    if cmd==199184:
        result=status()+n(2,me['points'])+n(3,g['funds'])+n(6,me['donated'])+n(7,1000)+n(8,0)+n(9,0)
        for m in data['members']:
            result+=b(5,b(1,key(m['player'],mine))+b(2,m['nickname'])+n(3,m['earned'])+n(4,m['rank'])+n(5,0)+b(6,b''))
        return result
    if cmd==199186:
        lvl=g[LEVELS[args['kind']]]
        return status()+n(2,kind)+n(3,lvl)+n(4,20+2*lvl if args['kind']==0 else 5*lvl)+n(5,lvl*100)
    if cmd==199187:
        return (status()+n(2,int(not me['spins']))+n(3,max(0,g['wheel']+1-me['spins']))+
                n(4,g['wheel']+1)+n(5,10)+n(6,me['points'])+
                b''.join(b(7,n(1,item)+n(2,1)+n(3,i)) for i,item in enumerate(ITEMS)))
    if cmd==199188:
        idx=data['prize']-1
        item=str(ITEMS[idx])
        with game.update_world() as (state,_):
            bag=state.setdefault('items',{})
            bag[item]=min(999,bag.get(item,0)+1)
        session['changed_bag']=True
        return status()+n(2,req.get(1,0))+n(3,idx)
    if cmd==199189:
        skills=json.loads(me['skills'])
        result=status()+n(2,me['points'])+n(3,g['school']*5)+sn(4,-1)+n(5,0)
        for i in range(12):
            lvl=skills.get(str(i),0)
            result+=b(6,n(1,int(lvl<g['school']*5))+n(2,0)+n(3,10)+n(4,5*(lvl+1))+n(5,lvl*5)+n(6,lvl))
        return result
    if cmd==199190:
        session['changed_player']=True
    if cmd==199193:
        trip=data.get('trip')
        remaining=max(0,trip['due']-data['now']) if trip else 0
        announcement(session,f'Transporte em andamento. Use /transporte em {remaining} s para receber a contribuição.' if trip else
                     f'Transporte entregue. Você tem {me["points"]} pontos de contribuição.')
        return status()+b(2,sn(1,3)+sn(2,me['guards'])+sn(3,remaining)+sn(4,80)+n(5,0))
    if cmd in (198935,199196):
        out=status()
        for r in data['routes']:
            role=MAIN_IDS[r['category']-1]
            actor=key(r['player'],mine)
            if cmd==198935:
                out+=b(2,b(1,b(1,actor)+b(2,r['nickname'])+n(3,1)+n(4,role)+n(50,r['guild']))+n(2,r['id']))
            else:
                user=b(1,actor)+b(2,r['nickname'])+sn(3,1)+sn(4,role)
                out+=b(4,sn(1,r['id'])+b(2,r['name'])+n(3,r['guild'])+b(4,user)+b(6,sn(1,30)+sn(2,0)+sn(3,30)))
        return out+(b(3,rob_times(data)) if cmd==198935 else sn(2,3)+sn(3,me['raids'])+sn(5,-1))
    return status()


def slash(game,request,session):
    msg=text(request,3)
    if not msg.startswith('/'):
        return False
    action,_,arg=msg.partition(' ')
    action=action.casefold()
    if action=='/recompensas':
        from chapter import recover_task_loot
        recover_task_loot(game,session)
        return True
    if action in ('/onsen','/jardim','/pacote','/progresso','/fronteira','/folha'):
        from village import activity
        activity(game,session,action,arg)
        return True
    if action in ('/comprar','/loja','/grupo','/aliados'):
        from luna_menu import dispatch
        return dispatch(game,session,action,arg)
    if action=='/limpar':
        from live_chat import clear
        clear(game.account)
        announcement(session,'Cache local limpo. Reabra o cliente para limpar as linhas já desenhadas.')
        return True
    if action in ('/online','/jogadores'):
        from presence import list_players
        list_players(game,session,action,arg.strip())
        return True
    if action=='/dupla':
        if session.get('pve') or game.world().get('dungeon'):
            raise ValueError('Use /dupla no mapa aberto.')
        if getattr(game,'online_battles',False) and game.content.get('liveParty')!=1:
            raise ValueError('Duplas indisponíveis neste servidor. Reconecte ao S1.')
        game.account.send_text({1:2,2:1,3:msg.encode()},game.world()['scene'])
        return True
    if action=='/privado':
        who,sep,body=arg.partition('|')
        if not sep:
            raise ValueError('Use /privado Nome | mensagem')
        game.account.send_text({1:6,2:1,3:body.strip().encode(),4:who.strip().encode()},game.world()['scene'])
        return True
    if action in ('/g','/mundo'):
        game.account.send_text({1:4 if action=='/g' else 2,2:1,3:arg.encode()},game.world()['scene'])
        return True
    if action in ('/transporte','/upar','/criar','/entrar','/doar','/giro'):
        if action in ('/entrar','/doar') and not arg.isdecimal():
            raise ValueError('Informe o ID da guilda ou o valor da doação.')
        cmd,data={'/criar':(199169,{1:arg.encode()}),'/entrar':(199171,{1:int(arg) if arg.isdecimal() else 0}),
                  '/doar':(199185,{1:int(arg) if arg.isdecimal() else 0}),'/upar':(199186,{1:1}),
                  '/transporte':(199193,{}),'/giro':(199188,{1:1})}[action]
        handle(game,cmd,data,session)
    elif action=='/saque':
        if arg.isdecimal():
            handle(game,199197,{1:int(arg)*2},session)
        else:
            routes=query(game.account,'routes')['routes']
            announcement(session,' · '.join(str(r['id'])+' '+r['nickname'] for r in routes[:6]) or 'Sem transportes de outras guildas agora.')
        return True
    elif action=='/guildas':
        groups=query(game.account,'list')['list']
        announcement(session,' · '.join(str(g['id'])+' '+g['name'] for g in groups[:7]) or 'Use /criar Nome para abrir a primeira guilda.')
        return True
    elif action!='/guilda':
        raise ValueError('Comando desconhecido. Use /guilda.')
    else:
        query(game.account)
    data=game.account.guild
    if data.get('group'):
        g=data['group']
        announcement(session,f'{g["name"]} · Nv. {g["level"]} · Fundos {g["funds"]} · Contribuição {data["me"]["points"]} · /doar 1000  /upar  /giro  /transporte  /saque')
    else:
        announcement(session,'/criar Nome  /guildas  /entrar ID  /privado Nome | mensagem  /limpar')
    return True
