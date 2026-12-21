"""S1 prices and the receipt shared by purchases and daily combat awards."""
import time

PRICES={10600009:2,10800001:2,10800003:8,10800005:12,10800036:1,10800037:2,10800038:5,10830001:10,10840001:5,12300006:6,12300007:4,12300008:3,12300009:6,12300010:12,40701101:5,40702101:5,40703101:5,40704101:5,40705101:5}


def apply(state,balance):
    for key in range(1,9):
        if balance.get('claimed',0)&(1<<(key-1)):
            state.setdefault('drops_paid',{})[str(key)]=balance['day']
    seq=balance.get('seq',0)
    prev=state.get('market_seq',0)
    if seq==prev:
        return
    if seq!=prev+1:
        raise ValueError('Recibo da loja fora de sequência. Reabra o perfil.')
    item,qty=balance['item'],balance['qty']
    if item:
        items=state.setdefault('items',{})
        n=items.get(str(item),0)+qty
        if item not in PRICES or not 1<=qty<=999 or n>999:
            raise ValueError('Recibo de compra inválido.')
        items[str(item)]=n
    state['market_seq']=seq


def check(state,item,qty,currency,price=None):
    if item not in PRICES or type(qty) is not int or not 1<=qty<=999:
        raise ValueError('Item ou quantidade indisponível.')
    items=state.get('items',{})
    if items.get(str(item),0)+qty>999:
        raise ValueError('A pilha passaria de 999 unidades.')
    if not items.get(str(item)) and len(state.get('gear_bag',{}))+sum(bool(v) for v in items.values())>=60:
        raise ValueError('Mochila cheia.')
    cost=(PRICES[item] if price is None else price)*qty
    if state[currency]<cost:
        raise ValueError('Cupons insuficientes.' if currency=='dianquan' else 'Lingotes insuficientes.')
    return cost


def settle(game,item=0,qty=0,currency='drop',reward=0):
    account=game.account
    if account:
        from accounts import remote
        from benefits import apply as sync
        with account.lock:
            state=game.world()
            if currency=='guild':
                price=game.content.get('guildShop',{}).get(str(item))
                if not price or not 1<=qty<=game.content.get('batch',1):
                    raise ValueError('Oferta da guilda indisponível.')
                check(state,item,qty,'dianquan',price)
            elif item:
                check(state,item,qty,currency)
            account.flush()
            order=dict(seq=state.get('market_seq',0),rev=account.rev,item=item,qty=qty,
                       currency=currency,reward=reward)
            if currency=='guild':
                order['price']=price
            result=remote(account.origin,'market',order,account.token)
            sync(game,result['balance'])
            account.flush()
    elif currency=='guild':
        raise ValueError('Entre no S1 para comprar na guilda.')
    else:
        with game.update_world() as (w,_):
            if item:
                w[currency]-=check(w,item,qty,currency)
                items=w.setdefault('items',{})
                items[str(item)]=items.get(str(item),0)+qty
            elif 1<=reward<=8:
                day=int(time.time())//86400
                if w.setdefault('drops_paid',{}).get(str(reward))!=day:
                    w['drops_paid'][str(reward)]=day
                    w['dianquan']+=5 if reward==1 else 25
                    w['yuanbao']+=0 if reward==1 else 5
