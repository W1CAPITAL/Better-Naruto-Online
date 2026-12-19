"""Native dungeon menu. Read identifiers from the matching build catalogs."""
import json
from pathlib import Path
import zlib
from world_data import xml_file


# Local encounter choices. IDs are checked against DungeonInfoCFG and NinjaInfoCFG.
# The normal stages use the opponents in the chapter. Elite opponents are
# identified by the first fragment in the stage catalog.
STORY = {2030:(11004501,3),2031:(11000201,5),2026:(19000801,6),
         2027:(11000801,7),2023:(11001601,10)}
ELITE = {4061:11000801,4062:11000701,4063:11000901,
         4064:11001001,4065:11001101,4066:11001201}
CHAPTER = {10011:2030,10021:2031,10031:2026,10041:2027,10051:2023}


class Encounters:
    def __init__(self, game):
        self.game=game
        self.stages=None
        self.revision=0
        self.reward_revision=0

    def catalog(self):
        free=bool(self.game.content.get('freePlay'))
        if self.stages is not None and free==self.free:
            return self.stages
        cfg=json.loads(Path(__file__).with_name('local_world.json').read_text('utf8'))
        rows={int(r.findtext('id')):r for r in xml_file(Path(__file__).parent/cfg['dungeon_catalog'])}
        compiled=zlib.decompress((Path(__file__).parent/cfg['dungeon_binary']).read_bytes())
        stages={}
        for i in [*STORY,*ELITE]:
            row=rows[i]
            elite=i in ELITE
            if elite:
                role,level=ELITE[i],8+2*(i-4061)
                if self.game.ninja_definition(role)['risingStarTatter']!=row.findtext('gifts'):
                    raise ValueError(f'Fragmento de elite incompatível. Fase {i}.')
            else:
                role,level=STORY[i]
                self.game.ninja_definition(role)
            title=row.findtext('name')
            if int(row.findtext('type')) != (3 if elite else 1) or title.encode() not in compiled:
                raise ValueError(f'Catálogo de fases divergente. Fase {i}.')
            stages[i]=dict(id=i,scene=int(row.findtext("subSceneId").split(";")[0]),name=title,elite=elite,role=role,level=level)
        if free:
            world=self.game.world_data()
            resources=world.resources
            for i,row in rows.items():
                if i in stages or row.findtext('type') not in ('1','3'):
                    continue
                title=row.findtext('name')
                if not title or title.encode() not in compiled:
                    continue
                parts=(row.findtext('clearanceParam') or '').split(';')
                scenes=[int(n) for n in row.findtext('subSceneId').split(';') if n.isdecimal()]
                scene=int(parts[0]) if parts[0].isdecimal() and int(parts[0]) in scenes else scenes[0]
                terrain=world.scenes.get(scene)
                if not terrain or (resources is not None and (
                    f'/config/role/npc/scene/npccfg_scene{scene}.xml' not in resources or
                    f'/assets/scene/map/{terrain}/MapInfo.map' not in resources)):
                    continue
                stages[i]=dict(id=i,scene=scene,name=title,elite=row.findtext('type')=='3',
                    goal=int(parts[1]) if len(parts)>1 and parts[1].isdecimal() else None,
                    fragment=row.findtext('gifts'),direct=True)
        self.free=free
        self.stages=stages
        return stages

    def resolve(self,stage):
        if 'role' in stage:
            return stage
        rows=self.game.world_data().npcs(stage['scene'])
        if stage['id']==2001:
            stage.update(collect=True,role=None,npc=None)
            return stage
        targets=sorted((r for r in rows if r.get('npcType') in ('2','4') and r.get('destPixelPoint')),
                       key=lambda r:(r.get('id')!=str(stage['goal']),r.get('npcType')!='2'))
        # Elite stages use a shared arena, not a scene NPC. For plot-only
        # scenes select the battle form named in the objective.
        forms={2441:11002101,2466:11003001,2486:11000201,4501:11000801,
               4502:11002031,4503:11001941,4504:11002161,2058:19000801,2059:11001701,2062:11001701}
        candidates=[forms[stage['id']]] if stage['id'] in forms else []
        if stage['elite']:
            self.game.ninja_definition()
            candidates.extend(k for k,d in self.game._ninja_catalog.items()
                              if stage['fragment'] and d.get('risingStarTatter')==stage['fragment'])
        candidates.extend(int(r['roleId']) for r in targets if r.get('roleId','').isdecimal())
        for role in candidates:
            try:
                self.game.ninja_definition(role)
                if not self.game.current_skills(role):
                    continue
            except ValueError:
                continue
            target=targets[0] if targets else {}
            default=max(8,min(100,8+(stage['id']-4061)//2)) if stage['elite'] else 40
            stage.update(role=role,level=max(1,min(120,int(target.get('level') or default))),npc=target.get('id'))
            return stage
        raise ValueError('O chefe desta fase não possui técnicas compatíveis.')
