"""Desktop panel requests are executed on the authenticated game thread."""
import time


def progress(state, name):
    day=int(time.time())//86400
    if state.get('hall_today',{}).get('day')!=day:
        state['hall_today']={'day':day}
    entry=state['hall_today']
    entry[name]=min(99,entry.get(name,0)+1)


def handle(game,session,message):
    from accounts import remote
    from benefits import apply
    from luna_menu import CURRENCY,products,purchase,stock,hourly_limit,purchased
    if not session.get('in_world') or session.get('pve'):
        raise ValueError('Entre no mapa e termine o combate primeiro.')
    parts=message.split()
    if parts[0]=='loja':
        note=''
        if len(parts)==2 and parts[1].isdecimal():
            note=purchase(game,session,int(parts[1]),1)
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
