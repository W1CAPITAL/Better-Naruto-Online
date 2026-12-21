"""The same guaranteed items drive NPC previews, delivery and catch-up."""
from functools import lru_cache
import zlib
from xml.etree import ElementTree as ET

# Don't reassign shared reward groups. These IDs only exist in the served copy.
GROUP_BASE=91000000
from encounters import WAVES
SASUKE=20400005
NARUTO=20400002
PRIZES={
    10001:((10800005,5),(10600009,12),(10600101,8),(10600102,8),(10600103,8),
           (10600104,8),(10600105,4),(10600106,4)),
    10006:((NARUTO,60),(10800005,10),(10600009,20)),
    10011:((10800005,8),(12300008,20),(40701101,3)),
    10016:((10830001,8),(12300006,15),(40702101,3)),
    10021:((SASUKE,80),(10800038,20),(10800005,15),(10600009,40)),
    10026:((10800057,10),(12300009,12),(40704101,3)),
    10031:((10800005,10),(12300009,16),(40705101,3)),
    10036:((10800005,12),(10600009,40),(10800038,10)),
    10041:((10830001,10),(12300010,8),(40703101,3)),
    10046:((10800005,15),(12300009,20),(10600009,60)),
    10051:((10800005,20),(10830001,10),(10600009,80),(40701101,8)),
}


for index,task in enumerate(WAVES,1):
    PRIZES[task]=((10800005,10+index),(10600009,20+index*5),
                  (12300009,8+index),(NARUTO if index%2 else SASUKE,20+2*index))
TASKS=tuple(PRIZES)


def xp(amount):
    return amount*3//2


def enqueue(state,task):
    done=state.setdefault('journey_awards_v2',[])
    if task not in PRIZES or task in done:
        return False
    pending=state.setdefault('pending_task_loot',{})
    # v1 recorded the mission even if some items were awaiting inventory space.
    prior={}
    if task in state.get('task_loot_logged',()):
        if task==10006:
            prior={NARUTO:60}
        elif task==10021:
            prior={SASUKE:5}
        elif task in (10001,10011,10016,10026,10031,10041):
            prior=dict(PRIZES[task])
    for item,quantity in PRIZES[task]:
        diff=quantity-prior.get(item,0)
        if diff>0:
            key=str(item)
            pending[key]=pending.get(key,0)+diff
    done.append(task)
    return True


def catch_up(state):
    from chapter import deliver_task_loot
    for task in state.get('task_history',()):
        enqueue(state,task)
    return bool(state.get('pending_task_loot')) and deliver_task_loot(state)


def rewrite(rows,is_tasks):
    if is_tasks:
        for row in rows.values():
            if row['id'] in PRIZES:
                row['reward']=GROUP_BASE+row['id']
            if row['id'] in PRIZES or row['id'] in (12121,13501):
                row['rewardExp']=xp(row['rewardExp'])
        return
    from copy import copy
    names={r['itemId']:r['name'] for r in rows.values() if r['name']}
    template=next(iter(rows.values()))
    last=max(max(r['id'] for r in rows.values()),max(map(int,rows)))
    if any(r['rewardId']-GROUP_BASE in PRIZES for r in rows.values()):
        raise ValueError('Identificador de recompensa local em uso.')
    for task,items in PRIZES.items():
        for item,num in items:
            last+=1
            row=copy(template)
            row.update(id=last,num=num,itemId=item,sure=True,name=names.get(item,''),rewardId=GROUP_BASE+task)
            rows[str(last)]=row


@lru_cache(maxsize=4)
def served(filename,raw):
    import mme_data
    tasks=filename.startswith('Task')
    binary=filename.endswith('.cfg')
    compressed=raw[:1]!=b'<'
    body=zlib.decompress(raw) if compressed else raw
    if binary:
        rows=mme_data.read(body,catalog=True)
        rewrite(rows,tasks)
        body=mme_data.write(rows)
    else:
        root=ET.fromstring(body)
        rows={r.findtext('id'):{c.tag:(c.text or '') if c.tag=='name' else int(c.text or 0)
                                for c in r if c.tag in ('id','rewardId','num','name','itemId','rewardExp','reward')}
              for r in root}
        rewrite(rows,tasks)
        if tasks:
            for r in root:
                item=rows[r.findtext('id')]
                for key in ('rewardExp','reward'):
                    if key in item and (r.findtext('id') in {str(q) for q in (*TASKS,12121,13501)}):
                        node=r.find(key)
                        if node is None:
                            node=ET.SubElement(r,key)
                        node.text=str(item[key])
        else:
            for item in rows.values():
                if item['rewardId']-GROUP_BASE in PRIZES:
                    row=ET.SubElement(root,'row')
                    for key in ('id','rewardId','itemId','sure','num','name'):
                        ET.SubElement(row,key).text='1' if key=='sure' else str(item[key])
        body=ET.tostring(root,encoding='utf-8')
    return zlib.compress(body,3) if compressed else body

