"""Desktop panel requests are executed on the authenticated game thread."""
import time


def visit(game,session,action):
    if action not in ('open','talk','tea','rest','spring','back'):
        raise ValueError('Ação indisponível.')
    if action=='open':
        session['spring']=False
    if action=='spring':
        session['spring']=True
    if action=='back':
        session['spring']=False
    spring=session.get('spring',False)
    if (spring and action=='tea') or (not spring and action=='rest'):
        raise ValueError('Essa ação pertence a outro lugar.')
    place='spring' if spring else 'garden'
    conversations={
        'garden':['Deixei uma xícara à sua espera. Quer ficar um pouco sob as cerejeiras?',
                  'Quando o vento vira, as pétalas desenham a corrente do lago. Foi aqui que aprendi a ler uma emboscada.',
                  'Viu os alvos lá atrás? Acertei o do meio de olhos fechados. Agora é sua vez.'],
        'spring':['A água está na temperatura certa. Deixe o treino do lado de fora.',
                  'Lá da ponte só se vê a névoa. Aqui dá para ouvir a cachoeira atrás das rochas.',
                  'Na próxima missão, você cuida da frente e eu cubro a retaguarda. Combinado?']}
    dialogs=getattr(game,'content',{}).get('dialog',{}).get(place) or conversations[place]
    with game.update_world() as (state,_):
        progress=state.setdefault('garden',{})
        step=progress.get(place,0)
        if action in ('talk','tea','rest'):
            progress['bond']=min(100,progress.get('bond',0)+(1 if action=='talk' else 2))
        if action=='talk':
            step=progress[place]=(step+1)%len(dialogs)
        if action=='rest':
            state['strength']=max(300,state['strength'])
            session['changed_player']=True
        line={'tea':'Chá de jasmim! Você lembrou. Vamos dividir a última bolinha de arroz?',
              'rest':'Respire fundo. Recuperamos o vigor para a próxima missão.'}.get(action,dialogs[step%len(dialogs)])
        return dict(spring=spring,dialog=line,bond=progress.get('bond',0),
                    column=0 if state.get('current_look')==13100201 and state.get('show_look',True) else 1)


def progress(state, name):
    day=int(time.time())//86400
    if state.get('hall_today',{}).get('day')!=day:
        state['hall_today']={'day':day}
    entry=state['hall_today']
    entry[name]=min(99,entry.get(name,0)+1)


def techniques(game,session,parts):
    import clan
    role=clan.MAIN_IDS[game.character()[1]-1]
    state=game.world()
    books=clan.options(game)
    profile=state.get('main_builds',{}).get(str(role),{})
    names=list(books)
    if len(parts)==7:
        index=int(parts[1])
        if not 0<=index<len(names):
            raise ValueError('Clã inválido.')
        choice=dict(clan=names[index],skills=list(map(int,parts[2:])))
        setup=clan.validate(game,choice)
        if any(skill and state['level']<skill['unlock'] for skill in setup):
            raise ValueError('Nível insuficiente para a técnica.')
        clan.configure(game,game.character()[1],choice)
        if game.account:
            game.account.flush()
        session.update(changed_ninja=0,changed_player=True)
        state=game.world()
        profile=choice
    active=profile.get('clan',names[0])
    pos=int(parts[1]) if len(parts)==2 else names.index(active)
    if not 0<=pos<len(names):
        raise ValueError('Clã inválido.')
    return dict(clans=names,index=pos,level=state['level'],equipped=game.current_skills(role,True,state),
        selected=profile.get('skills',[]) if names[pos]==active else [],
        message='Técnicas equipadas para o próximo combate.' if len(parts)==7 else '',
        rows=[{k:v for k,v in s.items() if k in ('id','title','desc','kind','icon_id','cost','cd','unlock','source')}
              for s in books[names[pos]].values()])


def handle(game,session,message):
    from accounts import remote
    from benefits import apply
    from luna_menu import CURRENCY,products,purchase,stock,hourly_limit,purchased
    if not session.get('in_world') or session.get('pve'):
        raise ValueError('Entre no mapa e termine o combate primeiro.')
    parts=message.split()
    if parts[0]=='runs':
        from routines import handle as expeditions
        return expeditions(game,session,parts)
    if parts[0]=='vigilia':
        if not game.account:
            raise ValueError('Entre no S1 para jogar a Vigília da Brasa.')
        account=game.account
        data={'op':'view'} if len(parts)==1 else {'op':'act','rev':int(parts[1]),'move':parts[2]}
        result=remote(account.origin,'vigilia',data,account.token)
        wallet=result.pop('balance',None)
        if wallet is not None:
            apply(game,wallet)
            session['changed_player']=True
        return result
    if parts[0]=='skills':
        return techniques(game,session,parts)
    if parts[0]=='guild':
        import guild,market
        if not guild.query(game.account).get('me'):
            raise ValueError('Entre em uma guilda para acessar os descontos.')
        note=''
        prices=game.content.get('guildShop',{})
        if len(parts)==3:
            item,qty=map(int,parts[1:])
            market.settle(game,item,qty,'guild')
            session.update(changed_bag=True,changed_player=True)
            note=f'{qty} × {products()[item]} enviado à mochila.'
        state=game.world()
        return dict(message=note,money=state['money'],coupons=state['dianquan'],gold=state['yuanbao'],
                    rows=[dict(id=item,title=products()[int(item)],cost='1 cupom' if price==1 else f'{price} cupons',
                               count=min(game.content['batch'],999-state.get('items',{}).get(item,0),state['dianquan']//price))
                          for item,price in prices.items()])
    if parts[0]=='garden':
        return visit(game,session,parts[1] if len(parts)>1 else 'open')
    if parts[0]=='loja':
        note=''
        if len(parts) in (2,3) and parts[1].isdecimal():
            note=purchase(game,session,int(parts[1]),int(parts[2]) if len(parts)==3 else 1)
        state=game.world()
        hour=int(time.time())//3600
        return dict(message=note,money=state['money'],coupons=state['dianquan'],gold=state['yuanbao'],
                    rows=[dict(id=str(item),title=products()[item],cost=f'{price} {CURRENCY[currency][1]}',
                               count=hourly_limit(item)-purchased(state,hour,item),total=hourly_limit(item))
                          for _,currency,item,price in stock(hour)])
    if not game.account:
        raise ValueError('Entre no S1 online para resgatar benefícios da conta.')
    account=game.account
    with account.lock:
        account.flush()
        data={'rev':account.rev}
        if len(parts)==3:
            data.update(claim=parts[1],day=int(parts[2]))
        result=remote(account.origin,'hall',data,account.token)
        wallet=result.pop('balance')
        apply(game,wallet)
        account.flush()
        session.update(changed_player=True)
        result.update(coupons=wallet['dianquan'],gold=wallet['yuanbao'],money=game.world()['money'])
        if result.get('credited'):
            result['message']=f"+{result['credited']} cupons recebidos."
        return result
