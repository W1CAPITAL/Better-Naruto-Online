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


# Local squads use roles from each scene. Separate chapters keep the first
# chapter bonus independent of subsequently added content.
WAVES={
    1022:(2051,11,(19000301,19000701)),
    1023:(2052,12,(19002101,19002001)),
    1024:(2053,13,(11001711,)),
    1025:(2054,14,(19001501,19002101,19002301)),
    1996:(2060,15,(19004901,19002501)),
    1027:(2056,16,(19002201,19000401)),
    1026:(2055,17,(11000101,11000211,11000311)),
    1028:(2057,18,(11001631,)),
    1030:(2061,19,(19001701,19001801)),
    1031:(2002,20,(11001701,11001811)),
}
BRIDGE={stage:(team[0],level) for stage,level,team in WAVES.values()}
SQUADS={stage:team for stage,level,team in WAVES.values()}
CHAPTER.update({task:stage for task,(stage,_,_) in WAVES.items()})


class Encounters:
    def __init__(self, game):
        self.game=game
        self.stages=None
        self.revision=0
        self.reward_revision=0

    def catalog(self):
        if self.stages is not None:
            return self.stages
        cfg=json.loads(Path(__file__).with_name('local_world.json').read_text('utf8'))
        rows={int(r.findtext('id')):r for r in xml_file(Path(__file__).parent/cfg['dungeon_catalog'])}
        compiled=zlib.decompress((Path(__file__).parent/cfg['dungeon_binary']).read_bytes())
        stages={}
        for i in [*STORY,*BRIDGE,*ELITE]:
            row=rows[i]
            elite=i in ELITE
            if elite:
                role,level=ELITE[i],8+2*(i-4061)
                if self.game.ninja_definition(role)['risingStarTatter']!=row.findtext('gifts'):
                    raise ValueError(f'Fragmento de elite incompatível. Fase {i}.')
            else:
                role,level=(BRIDGE if i in BRIDGE else STORY)[i]
                self.game.ninja_definition(role)
            title=row.findtext('name')
            if int(row.findtext('type')) != (3 if elite else 1) or title.encode() not in compiled:
                raise ValueError(f'Catálogo de fases divergente. Fase {i}.')
            stages[i]=dict(id=i,scene=int(row.findtext("subSceneId").split(";")[0]),name=title,elite=elite,role=role,level=level)
        self.stages=stages
        return stages
