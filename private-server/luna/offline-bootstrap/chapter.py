"""Chapter one events from the installed NPC and newplot catalogs."""
from local_protocol import number, blob, status, STORY_BEGIN, STORY_END, TASK_TRIGGER
from world_data import xml_file

STAGE=2030
SCHOOL=2031
ROUTES=(STAGE,SCHOOL)
INTRO,ENDING=300,301
TEAM=(352,353,354)
NPC_UPDATE=196641


def start_point(world,scene):
    rows={int(n['id']):n for n in world.npcs(scene)}
    if scene==2031001:
        if [rows[i].get('newplot') for i in (108,116,117)]!=['10108','10109','10110']:
            raise ValueError('Roteiro da escola incompatível.')
        return tuple(map(int,rows[108]['destPixelPoint'].split(',')))
    if rows[INTRO].get('newplot')!='10105' or rows[ENDING].get('newplot')!='10107':
        raise ValueError('Roteiro de entrada da fase 2030 incompatível.')
    plot=xml_file(world.asset('config/newplot/10105.xml'))
    if not any(unit.get('battleId')=='30113001' for unit in plot.iter('plotUnit')):
        raise ValueError('Encontro inicial ausente da fase 2030.')
    return int(plot.get('toX')),int(plot.get('toY'))


def visible(instance):
    if instance.get('won'):
        return ()
    if instance['id']==SCHOOL:
        return (117,) if instance.get('second_dialog') else (116,) if instance.get('introduced') else (108,)
    if instance.get('team_won'):
        return (ENDING,)
    if instance.get('introduced'):
        return TEAM
    return (INTRO,)


def npc_wire(row,active=True):
    x,y=map(int,row['destPixelPoint'].split(','))
    return (number(1,int(row['id']))+number(2,int(row['npcType']))+blob(3,number(1,x)+number(2,y))
            +number(4,1 if active else 2)+number(5,int(row['listId']))+number(6,0))


def refresh(game,state,before,session):
    after=visible(state['dungeon'])
    payload=b''.join(blob(1,npc_wire(n,int(n['id']) in after))
                     for n in game.world_data().npcs(state['scene'])
                     if int(n['id']) in set(before)^set(after))
    if payload:
        session.setdefault('native_events',[]).append((NPC_UPDATE,payload))


def complete(game,state,stage,db,session):
    inst=state.get('dungeon')
    if inst:
        if inst['id']!=stage or inst.get('won'):
            raise ValueError('Resultado já computado ou fase alterada.')
        inst['won']=True
    key=str(stage)
    cleared=state.setdefault('cleared',{})
    cleared[key]=cleared.get(key,0)+1
    import time
    state['last_stage_win']=int(time.time())
    from hall import progress
    progress(state,'quests')
    if reconcile(game,state):
        session['changed_bag']=True
    from encounters import STORY,ELITE,BRIDGE
    from packs import reserve,recruits
    for label,group in (('story1',STORY),('story2',BRIDGE),('elite1',ELITE)):
        if stage not in group or not all(cleared.get(str(i)) for i in group):
            continue
        awards=state.setdefault('chapter_rewards',{})
        if label in awards:
            continue
        for i in group:
            rid=game.battles.catalog()[i]['role']
            card=game.ninja_definition(rid).get('risingStarTatter')
            role=recruits(game).get(int(card)) if (card or '').isdecimal() else None
            seq=reserve(db,role)
            if seq:
                awards[label]=role
                session.setdefault('recruits',[]).append(seq)
                break


NARUTO_INSCRIPTION=10006
NARUTO_FRAGMENT=20400002
NARUTO_INSCRIPTION_PIECES=60
def task_loot(game,state,task):
    from festival import point
    point(state)
    from journey import PRIZES,enqueue
    if task['id'] in PRIZES:
        enqueue(state,task['id'])
        return deliver_task_loot(state)
    reward=task.get('reward',0)
    if not reward:
        return False
    if not hasattr(game,'task_reward_catalog'):
        from world_data import xml_file
        table={}
        for row in xml_file(game.world_data().asset('config/reward/RewardItemTransferCFG.xml')):
            if row.findtext('sure')=='1':
                group=int(row.findtext('rewardId'))
                table.setdefault(group,[]).append((int(row.findtext('itemId')),int(row.findtext('num'))))
        game.task_reward_catalog=table
    loot=state.setdefault('pending_task_loot',{})
    configured=game.task_reward_catalog.get(reward,())
    for item,count in configured:
        key=str(item)
        loot[key]=loot.get(key,0)+count
    state.setdefault('task_loot_logged',[]).append(task['id'])
    return deliver_task_loot(state)


def deliver_task_loot(state):
    from native_fight import add_item
    from equipment import add_stock
    loot=state.get('pending_task_loot',{})
    delivered=False
    for key,count in list(loot.items()):
        if key.startswith('204'):
            cards=state.setdefault('fragments',{})
            added=min(count,999-cards.get(key,0))
            if added:
                cards[key]=cards.get(key,0)+added
        elif key.startswith('305'):
            occupied=len(state.get('gear_bag',{}))+sum(bool(n) for n in state.get('items',{}).values())
            added=min(count,max(0,60-occupied))
            if added:
                add_stock(state,[int(key)]*added)
        else:
            added=add_item(state,int(key),count)
        if added:
            delivered=True
        if added==count:
            del loot[key]
        else:
            loot[key]=count-added
    return delivered


def recover_task_loot(game,session):
    from guild import announcement
    with game.update_world() as (state,_):
        from journey import catch_up
        delivered=catch_up(state)
        pending=bool(state.get('pending_task_loot'))
    if delivered:
        session['changed_bag']=True
        announcement(session,'Recompensas de missão entregues. Confira a mochila e a lista de ninjas.')
    elif pending:
        announcement(session,'Há recompensas pendentes. Libere espaço e tente de novo.')
    else:
        announcement(session,'Nenhuma recompensa de missão pendente.')


def reconcile(game,state):
    """Consume an earned story objective only once, even across old signed saves."""
    if not state.get('intro_route'):
        return
    task=game.active_task(state)
    if not task or 'dungeon' not in task:
        return
    if state.get('task_ready')==task['id']:
        state.pop('task_ready',None)
    if not state.get('cleared',{}).get(str(task['dungeon'])):
        return
    state.setdefault('task_history',[]).append(task['id'])
    state.pop('story_started',None)
    game.earn(state,task['xp'],task['money'])
    return task_loot(game,state,task)


def school_ready(inst):
    return bool(inst and inst.get('id')==SCHOOL and not inst.get('won')
                and all(inst.get(k) for k in ('introduced','opening_won','team_won','second_dialog')))


def close_route(game,state,db,session):
    from native_fight import stage_receipt
    inst=state['dungeon']
    receipt=stage_receipt(state,inst['id'],inst.get('xp',0),
                          inst.get('ryos',2*inst.get('xp',0)),inst.get('runes',0),inst.get('deaths',0))
    complete(game,state,inst['id'],db,session)
    session.update(income=receipt,task_updated=True,changed_player=True,changed_bag=True,
                   replace_mission=True,show_finish=True)


def resume(game):
    with game.update_world() as (state,db):
        inst=state.get('dungeon')
        if school_ready(inst):
            close_route(game,state,db,{})
        if inst and inst.get('won'):
            state.update(inst['back'])
            state.pop('dungeon')
        elif inst and inst['id'] in ROUTES and (not inst.get('route_version') or (inst['id']==SCHOOL and inst['route_version']<2)):
            state.update(inst['back'])
            state.pop('dungeon')
        reconcile(game,state)
        from journey import catch_up
        catch_up(state)


def trigger(game,cmd,req,session):
    ident=req.get(1)
    with game.update_world() as (state,db):
        inst=state['dungeon']
        # The final school cutscene may be replayed or omitted by the client.
        # Neither callback grants a second receipt.
        if inst.get('id')==SCHOOL and inst.get('won') and inst.get('team_won') and ident in (116,117):
            return status()
        before=visible(inst)
        if ident not in (INTRO,ENDING,108,116,117) or ident not in before:
            raise ValueError('Conclua a etapa atual antes de abrir este diálogo.')
        if cmd==TASK_TRIGGER:
            return status()
        if cmd==STORY_BEGIN:
            # First opening plays the complete dialog. On a repeated opening the
            # downloaded client accepts battleId as a direct recovery path.
            if inst.get('plot')==ident and ident in (108,116) and not session.get('pve'):
                won=inst.get('opening_won' if ident==108 else 'team_won')
                if not won:
                    plot=xml_file(game.world_data().asset('config/newplot/'+('10108' if ident==108 else '10109')+'.xml'))
                    battle=next((n.get('battleId') for n in plot.iter('plotUnit') if n.get('battleId') not in (None,'','0')),None)
                    if battle!=('30114001' if ident==108 else '30114002'):
                        raise ValueError('Encontro incompatível com o roteiro da escola.')
                    return status()+number(2,int(battle))
            inst['plot']=ident
            return status()
        if cmd!=STORY_END or inst.get('plot')!=ident:
            raise ValueError('Diálogo ainda não iniciado.')
        inst.pop('plot',None)
        if ident in (108,116):
            if not inst.get('opening_won' if ident==108 else 'team_won'):
                raise ValueError('Conclua a luta antes de avançar.')
            inst['introduced' if ident==108 else 'second_dialog']=True
        elif ident==INTRO:
            # A skipped dialog or an interrupted battle cannot count as a win.
            # In that case the first encounter remains available on the map.
            inst['introduced']=True
        elif ident==ENDING:
            close_route(game,state,db,session)
        if school_ready(inst):
            close_route(game,state,db,session)
        refresh(game,state,before,session)
        if ident==108:
            from native_fight import nearest,point
            nav=game.world_data().navigation(state['scene'])
            state['x'],state['y']=nearest(nav,(447,646))
            return status()+number(2,state['scene'])+blob(3,point(state['x'],state['y']))
        return status()


def encounter(game,state,kind,req):
    from supplies import decode
    inst=state['dungeon']
    npc=decode(req.get(3,0))
    battle=decode(req.get(4,0))
    if inst['id']==SCHOOL:
        rows={int(n['id']):n for n in game.world_data().npcs(state['scene'])}
        event=inst.get('plot')
        if event==108 and not inst.get('opening_won') and battle in (0,30114001):
            group=(113,)
        elif event==116 and inst.get('introduced') and not inst.get('team_won') and battle in (0,30114002):
            group=(114,115)
        else:
            raise ValueError('Continue o diálogo da escola.')
        return [(int(rows[n]['roleId']),game.battles.catalog()[SCHOOL]['level']) for n in group]
    if inst.get('won') or inst.get('team_won'):
        raise ValueError('Finalize o diálogo de saída.')
    rows={int(n['id']):n for n in game.world_data().npcs(state['scene'])}
    if not inst.get('opening_won'):
        if not ((inst.get('plot')==INTRO and kind in (4,6,1,2) and battle in (0,30113001))
                or (inst.get('introduced') and npc in TEAM)):
            raise ValueError('Inicie a conversa na entrada da fase.')
        group=TEAM[:1]
    else:
        if not inst.get('introduced') or npc not in (*TEAM,ENDING):
            raise ValueError('Encontre a equipe depois do diálogo inicial.')
        group=TEAM
    return [(int(rows[n]['roleId']),int(rows[n]['level'])) for n in group]


def victory(game,state,session,match,amount,ryos,runes):
    inst=state['dungeon']
    if inst['id']!=match.target or inst.get('team_won'):
        raise ValueError('Encontro já encerrado.')
    before=visible(inst)
    inst['ryos']=inst.get('ryos',2*inst.get('xp',0))+ryos
    inst['xp']=inst.get('xp',0)+amount
    inst['runes']=inst.get('runes',0)+runes
    inst['deaths']=inst.get('deaths',0)+match.party_deaths
    if not inst.get('opening_won'):
        inst['opening_won']=True
    else:
        inst['team_won']=True
    refresh(game,state,before,session)
