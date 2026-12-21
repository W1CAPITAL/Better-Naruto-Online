"""S1 benefits. Only the server determines online balances and purchase counts."""
import time
from local_protocol import number, signed_number, blob, status
from world_data import xml_file

INFO, BUY, REWARD=250369,250370,250371
LOOKS, SET_LOOK, SHOW_LOOK=217360,217363,217364
COMMANDS={INFO,BUY,REWARD,LOOKS,SET_LOOK,SHOW_LOOK}
SASUKE=11000251
PRICES=(500,1500,1500)
TIER_KEYS=('g','c','j')
UNTIL=('genin','chunin','jonin')
DAYS=30


def current(state):
    now=int(time.time())
    for tier in (3,2,1):
        expiry=state.get('medals',{}).get(UNTIL[tier-1],0)
        if expiry>now:
            return tier,expiry,(expiry-now+86399)//86400
    return 0,0,0


def apply(game,balance):
    for name in ('yuanbao','dianquan',*TIER_KEYS,*UNTIL):
        if type(balance.get(name)) is not int or balance[name]<0:
            raise ValueError('Saldo de medalhas inválido.')
    with game.update_world() as (state,db):
        import market
        market.apply(state,balance)
        state.update(yuanbao=balance['yuanbao'],dianquan=balance['dianquan'],
                     wardrobe_all=bool(balance.get('wardrobe',0)),
                     medals={k:balance[k] for k in (*TIER_KEYS,*UNTIL)})
        if any(balance[k] for k in TIER_KEYS):
            # A reserve companion has no formation position. Never displace an active ninja.
            if not db.execute('SELECT 1 FROM owned_ninja WHERE ninja_id=?',(SASUKE,)).fetchone():
                seq=db.execute('SELECT COALESCE(MAX(sequence),0)+1 FROM owned_ninja').fetchone()[0]
                db.execute('INSERT INTO owned_ninja VALUES(?,?,1,NULL)',(seq,SASUKE))
                pieces=state.setdefault('fragments',{})
                pieces['20400142']=min(999,pieces.get('20400142',0)+1)


def price(state,tier):
    if tier not in (1,2,3):
        raise ValueError('Medalha desconhecida.')
    return PRICES[tier-1] if tier==3 or state.get('medals',{}).get(TIER_KEYS[tier-1],0) else 0


def detail(state):
    tier,until,days=current(state)
    data=status()+number(2,tier)+number(3,until)+number(4,days)
    for k in (1,2,3):
        p=price(state,k)
        fields={1:k,2:p,3:p,4:DAYS,8:0,10:k*5,20:0,30:p}
        privilege=b''.join(number(i,fields.get(i,0)) for i in (*range(1,17),18,20,21,30))
        privilege+=blob(17,number(1,20400142)+number(2,1)+number(3,0))
        privilege+=blob(19,b''.join(signed_number(i,k*v) for i,v in enumerate((100,20,15,20,15),1)))
        data+=blob(k+4,privilege)
    return data+number(8,0)+number(9,state.get('medals',{}).get('j',0))


def buy(game,tier,session):
    state=game.world()
    amount=price(state,tier)
    if state.get('medals',{}).get(UNTIL[tier-1],0)>int(time.time()):
        raise ValueError('Medalha ativa. Renove após o vencimento.')
    currency='yuanbao' if tier==3 else 'dianquan'
    if state[currency]<amount:
        raise ValueError('Lingotes insuficientes.' if tier==3 else 'Cupons insuficientes.')
    game.current_skills(SASUKE)
    key=TIER_KEYS[tier-1]
    previous=state.get('medals',{}).get(key,0)
    if game.account:
        from accounts import remote
        account=game.account
        with account.lock:
            response=remote(account.origin,'medal',dict(tier=tier,previous=previous),account.token)
            apply(game,response['balance'])
    else:
        old=state.get('medals',{})
        balance={k:old.get(k,0) for k in (*TIER_KEYS,*UNTIL)}
        balance.update(yuanbao=state['yuanbao'],dianquan=state['dianquan'],wardrobe=state.get('wardrobe_all',False))
        balance[currency]-=amount
        if tier==3 and not previous:
            balance['dianquan']+=3600
        balance[key]+=1
        expiry=UNTIL[tier-1]
        balance[expiry]=max(int(time.time()),balance[expiry])+DAYS*86400
        apply(game,balance)
    state=game.world()
    seq=next(row[0] for row in game.roster() if row[1]==SASUKE)
    session.update(changed_player=True,changed_ninja=seq)
    until=state['medals'][UNTIL[tier-1]]
    return status()+number(2,tier)+number(3,until)+number(4,(until-int(time.time())+86399)//86400)+number(5,0)


def wardrobe(game):
    if getattr(game,'looks',None) is None:
        source=game.world_data().asset('config/tabard/FashionConfigCFG.xml')
        game.looks={int(row.findtext('id')):[int(x.text) for x in row.findall('swfname') if x.text and x.text.isdecimal()]
                    for row in xml_file(source)}
    return game.looks


def has_own_outfit(game,state):
    from local_protocol import MAIN_IDS
    category=game.character()[1]
    return state.get('avatar_slot',{}).get(str(MAIN_IDS[category-1]))=='Zero Four'


def costume(game,state,category):
    selected=state.get('current_look',0)
    if not selected or not state.get('show_look',True):
        return 0
    if has_own_outfit(game,state):
        from avatars import RESORT,ONSEN
        if selected==ONSEN or selected not in RESORT:
            return 0
    elif not state.get('wardrobe_all'):
        return 0
    variants=wardrobe(game).get(selected,[])
    return variants[category-1] if len(variants)>=category else 0


def handle(game,cmd,request,session):
    if cmd==INFO:
        return detail(game.world())
    if cmd==BUY:
        return buy(game,request.get(1),session)
    if cmd==REWARD:
        return status(-1,'O Sasuke [Susano’o] é entregue uma única vez, na ativação.')
    import avatars
    def choices(state):
        if has_own_outfit(game,state):
            return {k:v for k,v in avatars.RESORT.items() if k!=avatars.ONSEN}
        return wardrobe(game) if state.get('wardrobe_all') else {}
    if cmd!=LOOKS:
        value=request.get(1)
        with game.update_world() as (state,_):
            if cmd==SET_LOOK:
                if type(value) is not int or (value!=0 and value not in choices(state)):
                    raise ValueError('Veste não disponível nesta conta.')
                state.update(current_look=value,show_look=True)
                if has_own_outfit(game,state):
                    state['zero_swim']=False
            elif value in (0,1):
                state['show_look']=bool(value)
            else:
                raise ValueError('Opção de exibição inválida.')
        session.update(changed_player=True,changed_ninja=0)
        if getattr(game.account,'checkpoint',None):
            game.account.checkpoint.set()
    state=game.world()
    outfits=choices(state)
    visible=state.get('show_look',True)
    look=state.get('current_look',0)
    if has_own_outfit(game,state) and look and look not in outfits:
        visible=False
    data=status()+number(2,int(visible))+number(3,look if visible and look in outfits else 0)
    for item in outfits:
        data+=blob(4,number(1,item)+number(2,1)+number(3,-1))
    return data+blob(5,b''.join(number(i,0) for i in range(1,11)))


def reward_art(panel, sprite):
    """Rebind only the verified Luna panel's reward symbol to the local ninja portrait."""
    import hashlib
    import struct
    from local_protocol import varint
    if (hashlib.sha256(panel).hexdigest()!='0509d87ce5ba0a66ee42aa50df040b162d0762a24eee9d4d75d8ea8f4614b954'
            or hashlib.sha256(sprite).hexdigest()!='0b5feddf783c6a107ac7624d73d1dd098d8dca3dd3655d5cf3f5c99aa3109deb'):
        return panel
    # VIPPrivilegeWindow, RewardNinjaImage -> shape 200 -> bitmap 199.
    i=8+(5+4*(panel[8]>>3)+7)//8+4
    out=bytearray(panel[:i])
    changed=set()
    while i<len(panel):
        start=i
        header=struct.unpack_from('<H',panel,i)[0]
        kind,n=header>>6,header&63
        i+=2
        if n==63:
            n=struct.unpack_from('<I',panel,i)[0]
            i+=4
        chunk=panel[i:i+n]
        i+=n
        if kind==35 and chunk[:2]==struct.pack('<H',199):
            # DefineBitsJPEG2 accepts PNG data including its own alpha channel.
            kind=21
            chunk=chunk[:2]+sprite
        elif kind==2 and chunk[:2]==struct.pack('<H',200):
            at=chunk.index(struct.pack('<BH',0x43,199))+3
            # The bitmap matrix uses twips and 16.16 scale. Center the face in the existing frame.
            bits='1'+format(22,'05b')+format(20<<16,'022b')*2+'0'+format(15,'05b')
            bits+=''.join(format(t & 32767,'015b') for t in (-2120-340*20,-620))
            bits+='0'*(-len(bits)%8)
            chunk=chunk[:at]+int(bits,2).to_bytes(len(bits)//8,'big')+chunk[at+11:]
        elif kind==82 and chunk.count(varint(11000131))==1:
            chunk=chunk.replace(varint(11000131),varint(SASUKE))
        else:
            out.extend(panel[start:i])
            continue
        changed.add(kind)
        out+=struct.pack('<HI',(kind<<6)|63,len(chunk))+chunk
    if changed!={2,21,82}:
        return panel
    struct.pack_into('<I',out,4,len(out))
    return bytes(out)
