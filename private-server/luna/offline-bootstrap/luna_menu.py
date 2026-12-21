"""Luna desktop actions. Only the authenticated game thread mutates a profile."""
from functools import lru_cache
from pathlib import Path
import json
import secrets
from queue import Full
import time
from xml.etree import ElementTree as ET
import zlib

from local_protocol import blob, fields, number, signed_number, status
from market import PRICES
from world_data import xml_file

# Item and tender IDs from CommonItemCFG and GemItemCFG.
CURRENCY={'money':(11000001,'ryos'),'dianquan':(11100002,'cupons'),'yuanbao':(11300003,'lingotes')}
GROUPS=(('money',(10800036,10800037,10800038,10600009,10800001,10840001)),
        ('dianquan',(12300008,12300009,12300006,12300007,40701101,40702101,40703101,40704101,40705101)),
        ('yuanbao',(10800003,10800005,10830001,12300010)))
VENDOR,TRADER=3,10
GEMS=('Vida','Ataque','Defesa','Ninjutsu','Resistência')


@lru_cache(maxsize=1)
def products():
    cfg=json.loads(Path(__file__).with_name('local_world.json').read_text('utf8'))
    rows={int(r.findtext('id')):r.findtext('name') for r in xml_file(Path(__file__).parent/cfg['item_catalog'])
          if (r.findtext('id') or '').isdigit() and int(r.findtext('id')) in PRICES}
    rows.update({40701101+i*1000:f'Magatama de {name} Nv. 1' for i,name in enumerate(GEMS)})
    return rows


def stock(hour=None):
    # Rotate the shelf by one place per hour, keeping a permanent price per SKU.
    hour=int(time.time())//3600 if hour is None else hour
    for group,(currency,items) in enumerate(GROUPS,1):
        for k in range(3):
            item=items[(hour+k)%len(items)]
            price=PRICES[item]*(250 if currency=='money' else 1)
            yield group,currency,item,price


def hourly_limit(item):
    price=PRICES[item]
    return 20 if price<=2 else 8 if price<=6 else 3


def purchased(state,hour,item):
    entry=state.get('merchant_orders',{})
    return entry.get('counts',{}).get(str(item),0) if entry.get('hour')==hour else 0


def record_order(state,hour,item,qty):
    used=purchased(state,hour,item)
    if used+qty>hourly_limit(item):
        raise ValueError('Limite de compras deste item nesta hora atingido.')
    if state.get('merchant_orders',{}).get('hour')!=hour:
        state['merchant_orders']={'hour':hour,'counts':{}}
    state['merchant_orders']['counts'][str(item)]=used+qty


def purchase(game,session,item,qty,offers=None):
    import market
    if session.get('pve'):
        raise ValueError('Termine o combate antes de comprar.')
    offer=next((row for row in (stock() if offers is None else offers) if row[2]==item),None)
    if not offer:
        raise ValueError('Oferta encerrada. Reabra o vendedor.')
    _,currency,item,price=offer
    if type(qty) is not int or not 1<=qty<=999:
        raise ValueError('Quantidade inválida.')
    hour=int(time.time())//3600
    if currency=='money':
        with game.update_world() as (w,_):
            record_order(w,hour,item,qty)
            if w['money']<price*qty:
                raise ValueError('Ryos insuficientes.')
            market.check(w,item,qty,currency)
            w['money']-=price*qty
            items=w.setdefault('items',{})
            items[str(item)]=items.get(str(item),0)+qty
    else:
        from contextlib import nullcontext
        with game.account.lock if game.account else nullcontext():
            if purchased(game.world(),hour,item)+qty>hourly_limit(item):
                raise ValueError('Limite de compras deste item nesta hora atingido.')
            market.settle(game,item,qty,currency)
            with game.update_world() as (w,_):
                record_order(w,hour,item,qty)
    session.update(changed_bag=True,changed_player=True)
    return f'{qty} × {products()[item]} por {price*qty} {CURRENCY[currency][1]}.'


# The four positions are the fixed tab order in VarietyShopView.
# Currency IDs are from CommonItemCFG. Prices and rewards are Luna rules.
SUN,MOON,STONE,CHECK_IN=13102001,13103001,13104001,13107001
WAREHOUSE_TABS=(
    (SUN,'Selos do Sol',(10800036,10800037,10800038,10600009,12300008,12300009)),
    (MOON,'Selos da Lua',(40701101,40702101,40703101,40704101,40705101,10830001)),
    (STONE,'Pedras Estranhas',(12300006,12300007,12300010,10840001)),
    (CHECK_IN,'Fichas de check-in',(10800005,10800003,10800001,10830001)),
)
PLAYER_WALLET_KEYS={SUN:'shadow_sun',MOON:'shadow_moon'}


def warehouse_balance(state,currency):
    key=PLAYER_WALLET_KEYS.get(currency)
    if key:
        return state.get(key,0)
    return state.get('items',{}).get(str(currency),0)


def warehouse_offers(hour):
    for shop,(currency,label,items) in enumerate(WAREHOUSE_TABS,1):
        for order in range(3):
            item=items[(hour+order)%len(items)]
            cost=PRICES[item]*(2 if currency in PLAYER_WALLET_KEYS else 1)
            # 10830001 appears in two tabs. Include the shop in the offer ID.
            offer_id=shop*100_000_000+item
            yield shop,currency,order,offer_id,item,cost


def warehouse_purchases(state,hour):
    orders=state.get('warehouse_orders',{})
    return orders.get('qty',{}) if orders.get('hour')==hour else {}


def store(game,session,cmd,req):
    now=int(time.time())
    hour=now//3600
    offers=tuple(warehouse_offers(hour))
    if cmd==262129:
        offer_id,qty=req.get(1),req.get(2,1)
        if session.get('pve'):
            raise ValueError('Termine o combate antes de comprar.')
        if session.get('warehouse_hour')!=hour:
            raise ValueError('A oferta mudou. Reabra o Armazém.')
        product=next((offer for offer in offers if offer[3]==offer_id),None)
        if not product or type(qty) is not int or qty<1:
            raise ValueError('Verifique o pedido do Armazém.')
        _,currency,_,_,item,cost=product
        key,currency_key=str(item),str(currency)
        with game.update_world() as (state,_):
            receipts=dict(warehouse_purchases(state,hour))
            already=receipts.get(str(offer_id),0)
            if already+qty>hourly_limit(item):
                raise ValueError('Limite horário deste item atingido.')
            balance=warehouse_balance(state,currency)
            if cost*qty>balance:
                raise ValueError('Saldo insuficiente nesta aba.')
            items=state.setdefault('items',{})
            total=items.get(key,0)+qty
            if total>999:
                raise ValueError('Este item passa de 999 unidades.')
            if currency in PLAYER_WALLET_KEYS:
                state[PLAYER_WALLET_KEYS[currency]]=balance-cost*qty
            else:
                items[currency_key]=balance-cost*qty
            items[key]=total
            if sum(bool(n) for n in items.values())+len(state.get('gear_bag',{}))>60:
                raise ValueError('Mochila cheia.')
            receipts[str(offer_id)]=already+qty
            state['warehouse_orders']=dict(hour=hour,qty=receipts)
        session.update(changed_bag=True,changed_player=True)
        return status()
    state=game.world()
    receipts=warehouse_purchases(state,hour)
    result=status()
    for shop,(currency,label,_) in enumerate(WAREHOUSE_TABS,1):
        row=number(1,shop)+blob(2,label)+number(3,1)+number(4,1)+number(5,currency)
        for shop_id,_,order,offer_id,item,cost in offers:
            if shop_id!=shop:
                continue
            limit=hourly_limit(item)
            left=max(0,limit-receipts.get(str(offer_id),0))
            row+=blob(6,number(1,offer_id)+number(2,item)+number(3,left)+number(4,limit)
                      +number(5,limit)+number(6,cost)+number(7,1)+number(8,(hour+1)*3600)
                      +number(9,3600)+number(10,order))
        result+=blob(2,row)
    session['warehouse_hour']=hour
    return result


def award_warehouse_currency(state,session,*,moon=False,boss=False,now=None):
    day=int(time.time() if now is None else now)//86400
    daily=state.get('warehouse_rewards',{})
    if daily.get('day')!=day:
        daily=state['warehouse_rewards']=dict(day=day)
    key='shadow_moon' if moon else 'shadow_sun'
    previous=daily.get(key,0)
    earned=min(100-previous,9999-state.get(key,0),4+state['level']//10)
    if earned>0:
        state[key]=state.get(key,0)+earned
        daily[key]=previous+earned
    inventory=state.setdefault('items',{})
    for item,cap in ((STONE,3 if boss else 0),(CHECK_IN,1)):
        item_key=str(item)
        received=daily.get(item_key,0)
        quantity=inventory.get(item_key,0)
        if received>=cap or quantity>=999:
            continue
        if not quantity and sum(bool(n) for n in inventory.values())+len(state.get('gear_bag',{}))>=60:
            continue
        inventory[item_key]=quantity+1
        daily[item_key]=received+1
        session['changed_bag']=True


def ranking_store(game,session,cmd,req):
    from supplies import BUY
    kind=req[1]
    now=int(time.time())
    rotating=kind==VENDOR
    hour=now//3600
    currencies=('money','dianquan') if rotating else ('money','yuanbao')
    offset=0 if rotating else 2
    offers=tuple(row for row in stock(hour+offset) if row[1] in currencies)
    if cmd==BUY:
        item=req.get(2)
        quote=session.get('merchant_quote',{}).get(kind)
        if not quote or item not in quote or all(row[2]!=item for row in offers):
            raise ValueError('Oferta encerrada. Reabra o vendedor.')
        purchase(game,session,item,req.get(4,1),offers)
    session.setdefault('merchant_quote',{})[kind]={row[2] for row in offers}
    state=game.world()
    data=number(1,kind)+number(2,state['money'])
    data+=number(3,3600-now%3600)
    data+=b''.join(number(i,0) for i in (4,5,6,8,10,11))+number(7,int(rotating))
    for _,currency,item,price in offers:
        # Index is a stable product ID. A stale click cannot buy a different item.
        remaining=hourly_limit(item)-purchased(state,hour,item)
        row=(number(1,item)+number(2,item)+number(3,1)+number(4,price)+number(5,int(not remaining))+number(6,remaining)
             +number(7,CURRENCY[currency][0])+number(9,0)+number(10,100)+number(12,10)
             +number(13,int(currency=='yuanbao')))
        data+=blob(9,row)
    return status()+blob(2,data)


@lru_cache(maxsize=2)
def merchant_links(data):
    compressed=not data.lstrip().startswith(b'<')
    root=ET.fromstring(zlib.decompress(data) if compressed else data)
    # Native NPC 55 originally opened a war store. Reuse the existing
    # trader command configured under 99, which supports ryos and ingots.
    old=root.find("./hrefCfg[@id='55']")
    trader=root.find("./hrefCfg[@id='99']")
    if old is None or trader is None or not trader.get('cmd'):
        return data
    old.set('cmd',trader.attrib['cmd'])
    old.attrib.pop('protoHudType',None)
    patched=ET.tostring(root,encoding='utf-8',xml_declaration=True)
    return zlib.compress(patched) if compressed else patched


def catalog(game):
    game.ninja_definition()
    if game._ninja_skills is None:
        game.current_skills(11001941)
    for rid,row in game._ninja_catalog.items():
        if (11000000<=rid<12000000 and row.get('name') and (row.get('risingStarTatter') or '').isdigit()
            and int(row['risingStarTatter'])>0 and (row.get('starLevel') or '').isdigit()
            and rid in game._ninja_skills and all(s.isdecimal() for s in game._ninja_skills[rid])
            and 1<=len({int(s) for s in game._ninja_skills[rid] if int(s) in game._visible_skills})<=7):
            yield rid,(row['name']+' '+(row.get('title') or '')).strip()


def text_menu(game,action):
    if action=='stock':
        return '\n'.join(f'{item}|{products()[item]}  ·  {price} {CURRENCY[currency][1]}  ·  limite {hourly_limit(item)} por hora' for _,currency,item,price in stock())
    raise ValueError('Menu desconhecido.')


def dispatch(game,session,action,arg):
    import guild
    if session.get('pve'):
        raise ValueError('Termine a luta para usar este menu.')
    if action=='/comprar':
        parts=arg.split()
        if len(parts) not in (1,2) or not all(s.isdecimal() for s in parts):
            raise ValueError('Use /comprar ID quantidade.')
        guild.announcement(session,purchase(game,session,int(parts[0]),int(parts[1]) if len(parts)==2 else 1))
    elif action=='/loja':
        for row in text_menu(game,'stock').splitlines():
            guild.announcement(session,row.replace('|',' · '))
        guild.announcement(session,'Use /comprar ID quantidade.')
    elif action=='/aliados':
        terms=arg.casefold().strip()
        rows=[f'{rid} · {name}' for rid,name in catalog(game) if terms in name.casefold() or terms in str(rid)]
        for label in rows[:10]:
            guild.announcement(session,label)
        guild.announcement(session,f'{len(rows)} opções. Use /aliados nome ou /grupo ID ID ID.')
    elif action=='/grupo':
        import native_fight as fight
        ids=[int(x) for x in arg.split() if x.isdecimal()]
        if len(ids)!=len(arg.split()) or len(ids)>3 or len(set(ids))!=len(ids) or not set(ids)<=dict(catalog(game)).keys():
            raise ValueError('Escolha até três aliados distintos do acervo de treino.')
        session['trial_guests']=ids
        try:
            answer=fight.begin(game,session,{1:65})
        finally:
            session.pop('trial_guests',None)
        session.setdefault('native_events',[]).append((196632,blob(1,fields(answer)[2])+number(2,0)
                +signed_number(3,1)+signed_number(4,1)+number(5,1)+number(6,1)))
    else:
        return False
    return True


def process(game,session):
    import guild
    from queue import Empty
    try:
        message=game.menu_requests.get_nowait()
    except Empty:
        return
    if isinstance(message,tuple):
        command,expires,reply=message
        if time.monotonic()>expires:
            return
        from hall import handle
        try:
            reply.put_nowait(handle(game,session,command))
        except (OSError,ValueError,TypeError,KeyError) as exc:
            reply.put_nowait(dict(error=str(exc)[:140]))
        return
    try:
        if session.get('pve'):
            raise ValueError('Encerre a batalha antes de usar o menu.')
        guild.slash(game,{3:message.encode('utf8')},session)
    except (OSError,ValueError,TypeError,KeyError) as exc:
        guild.announcement(session,str(exc)[:125])


def post(handler,game):
    # Separate capabilities for the local game page and the desktop fallback.
    headers=handler.headers
    try:
        size=int(headers.get('Content-Length','0'))
        if not 1<=size<=300:
            raise ValueError('Tamanho inválido.')
        # Consume the bounded request before replying. Closing a Windows
        # socket with unread bytes can reset an otherwise valid 403 response.
        raw=handler.rfile.read(size)
        if len(raw)!=size:
            raise ValueError('Pedido incompleto.')
    except (ValueError,OSError):
        handler.send_error(400)
        return
    origin=f'http://127.0.0.1:{handler.server.server_port}'
    panel=(handler.path=='/panel' and headers.get('Origin')==origin and headers.get('Host')==origin[7:]
           and getattr(handler.server,'panel_key','') and
           secrets.compare_digest(headers.get('X-Luna-Panel','').encode(),handler.server.panel_key.encode()))
    desktop=(handler.path=='/desktop' and not headers.get('Origin') and getattr(handler.server,'menu_key','')
             and secrets.compare_digest(headers.get('X-Luna-Desktop','').encode(),handler.server.menu_key.encode()))
    if not game or not (panel or desktop):
        handler.send_error(403)
        return
    try:
        message=raw.decode('utf8').strip()
        import re
        if re.fullmatch(r'vigilia(?: \d{1,9} (?:attack|technique|parry|dodge|execute|continue|retry))?|runs(?: (?:farm|mission|exam|xp|rich|events))?|hall(?: (?:launcher|login|win|quest|patrol|event) \d{1,6})?|loja(?: \d{1,9}(?: \d{1,2})?)?|guild(?: \d{1,9} \d{1,2})?|skills(?: \d{1,2}(?: \d{1,9}){0,5})?|garden(?: (?:talk|tea|spring|rest|back))?',message) and (not message.startswith('skills') or len(message.split()) in (1,2,7)):
            from queue import Queue,Empty
            ticket=Queue(maxsize=1)
            game.protocol.menu_requests.put_nowait((message,time.monotonic()+7,ticket))
            try:
                answer=ticket.get(timeout=38)
            except Empty:
                answer=dict(error='Não houve confirmação. Reabra o painel para conferir o saldo.')
            payload=json.dumps(answer,ensure_ascii=False).encode('utf8')
        elif desktop and message=='/limpar':
            game.protocol.menu_requests.put_nowait(message)
            payload=b'OK'
        elif desktop and message=='/presente':
            protocol=game.protocol
            from village import launcher_gift
            if not protocol.character():
                payload='Entre com seu personagem antes de resgatar o prêmio.'.encode('utf8')
            else:
                try:
                    granted=launcher_gift(protocol)
                except ValueError as exc:
                    payload=str(exc).encode('utf8')
                else:
                    if granted:
                        protocol.welcome_notice.set()
                    payload=b'CLAIMED' if granted else b'REDEEMED'
        else:
            raise ValueError('Ação inválida.')
    except (ValueError,OSError):
        handler.send_error(400)
        return
    except Full:
        handler.send_error(429)
        return
    handler.send_response(200)
    handler.send_header('Content-Type','text/plain; charset=utf-8')
    handler.send_header('Cache-Control','no-store')
    handler.send_header('Content-Length',str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)


@lru_cache(maxsize=2)
def moods(path):
    return {int(r.findtext('id')):tuple(int(r.findtext(f) or 0) for f in ('hp','attack','defence','ninjaAttack','ninjaDefence'))
            for r in xml_file(path)}


def traits(game):
    return moods(game.world_data().asset('config/baseInfo/MoodInfoCFG.xml'))


def mood(game,cmd,req,session):
    seq=req.get(1,0) if cmd not in (197124,197125) else 0
    if seq not in {r[0] for r in game.roster()}:
        raise ValueError('Escolha um ninja do elenco.')
    table=traits(game)
    key=str(seq)
    with game.update_world() as (w,_):
        active=w.setdefault('moods',{})
        pending=w.setdefault('mood_offer',{})
        ranks=w.setdefault('mood_rank',{})
        current=active.get(key,1)
        if cmd in (197124,197125):
            ids=list(table)
            if cmd==197125:
                idx=req.get(1)
                if type(idx) is not int or not 0<=idx<len(ids):
                    raise ValueError('Humor inválido.')
                current=active[key]=ids[idx]
                session.update(changed_ninja=0,changed_player=True)
            return status()+blob(2,b''.join(number(1,n) for n in ids)+number(2,ids.index(current)))
        if cmd==197122:
            wish=req.get(3)
            pending[key]=wish if wish in table else secrets.choice([i for i in table if i!=current])
        elif cmd==197123:
            choice=req.get(2,1)
            if choice not in (0,1,2) or key not in pending:
                raise ValueError('Escolha um novo humor antes de confirmar.')
            proposal=pending.pop(key)
            if choice==1:
                current=active[key]=proposal
                session.update(changed_ninja=seq,changed_player=True)
        elif cmd==197375:
            if ranks.get(key,1)>=16:
                raise ValueError('Limite de humor atingido.')
            ranks[key]=ranks.get(key,1)+1
            session.update(changed_ninja=seq,changed_player=True)
        detail=(number(1,int(key in pending))+number(2,current)+number(3,pending.get(key,0))
                +number(4,1)+number(5,w.get('items',{}).get('10800037',0))
                +number(6,0)+number(7,w['dianquan'])+number(8,0)+number(9,w['yuanbao'])
                +number(60,ranks.get(key,1))+number(61,0))
        return status()+blob(2,detail)
