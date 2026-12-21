"""Scene links from the downloaded SceneCFG.xml and PortalConfig.xml."""
from pathlib import Path
from functools import lru_cache
import xml.etree.ElementTree as ET
import zlib

from navigation import NavigationMap
from luna_resources import MARKER


@lru_cache(maxsize=1)
def installed_resources():
    from run import load_resources
    return load_resources()


def xml_file(path):
    data = Path(path).read_bytes()
    if data[:1] != b'<':
        data = zlib.decompress(data)
    return ET.fromstring(data)


OROCHIMARU_PERIMETER=2015007
FIRE_FOREST=2009001
# Keep the walkable locations and client IDs of two passive encounters.
PERIMETER_BOSSES={116:(11002161,'Orochimaru [Grande Guerra Ninja]',78),
                  118:(11002031,'Kabuto [Modo Sennin]',80)}


def populate_field(scene,root):
    forest_roles={19019201:(19002001,'Homem Forte',38),
                  19014201:(19002301,'Samurai Errante',40),
                  19000101:(19002101,'Líder Forte',42)}
    for row in root.findall('NPC'):
        npc=row.get('id')
        if not npc or not npc.isdecimal() or row.get('npcType')!='2':
            continue
        if scene==OROCHIMARU_PERIMETER:
            replacement=PERIMETER_BOSSES.get(int(npc))
            title='Chefe de campo'
        elif scene==FIRE_FOREST and row.get('defaultShow')=='1' and row.get('battleNpcType')=='1':
            replacement=forest_roles.get(int(row.get('roleId') or 0))
            title='Grupo da Brasa'
        else:
            continue
        if not replacement:
            continue
        role,name,level=replacement
        row.attrib.update(roleId=str(role),name=f'{name} · Nv. {level}',level=str(level),
                          res=f'assets/role/npc/scene/npcres/{role}_outdoor.swf',
                          idleActionName='idle_0',title=title)
    return root


@lru_cache(maxsize=4)
def field_xml(scene,data):
    compressed=not data.startswith(b'<')
    tree=populate_field(scene,ET.fromstring(zlib.decompress(data) if compressed else data))
    result=ET.tostring(tree,encoding='utf-8',xml_declaration=True)
    return zlib.compress(result) if compressed else result


class WorldData:
    def __init__(self, base, config):
        self.map_root = (base / config['map_root']).resolve()
        self.scenes = {}
        self.scene_names = {}
        for row in xml_file(base / config['scene_catalog']):
            if row.findtext('mapId'):
                self.scenes[int(row.findtext('id'))] = int(row.findtext('mapId'))
                self.scene_names[int(row.findtext('id'))] = row.findtext('name') or ''
        self.portals = {}
        for row in xml_file(base / config['portal_catalog']).findall('PortalDefine'):
            if row.get('destination_type') != '1':
                continue
            portal = {key: int(row.get(key)) for key in
                      ('id', 'scene_id', 'destination_scene_id', 'require_level',
                       'location_x', 'location_y', 'point_x', 'point_y')}
            key = (portal['scene_id'], portal['id'])
            if key in self.portals:
                raise ValueError('ID de portal duplicado no catálogo local.')
            self.portals[key] = portal
        self._navigation = {}
        self._obstacles = {}
        self._npcs = {}
        self.resources = None
        self._enemies = {}
        self._introductions = None
        self._patrol = None
        self.task_binary = base / config['task_binary']
        self.task_catalog = base / config['task_catalog']

    def asset(self, name):
        # At runtime the HTTP server already validated the build's resource index.
        # CLI tools that do not load it can still resolve an unambiguous local file.
        if self.resources is None and self.map_root.parent == Path(__file__).resolve().parents[1] and (self.map_root.parent/MARKER).is_file():
            self.resources = installed_resources()
        if self.resources is not None:
            path = getattr(self.resources, 'fetch', self.resources.get)('/' + name)
            if path is None or not path.is_file():
                raise ValueError(f'Recurso ausente no catálogo local. {name}')
            return path
        paths = list(self.map_root.glob('*/' + name))
        if len(paths) != 1:
            raise ValueError(f'Recurso ausente ou ambíguo. {name}')
        return paths[0]

    def npcs(self, scene):
        if scene not in self._npcs:
            file = self.asset(f'config/role/npc/scene/npccfg_scene{scene}.xml')
            tree=xml_file(file)
            if scene in (FIRE_FOREST,OROCHIMARU_PERIMETER):
                tree=populate_field(scene,tree)
            self._npcs[scene] = [dict(e.attrib) for e in tree.findall('NPC')]
        return self._npcs[scene]

    def enemies(self, scene):
        if scene not in self._enemies:
            enemies = {}
            for row in self.npcs(scene):
                # Passive common encounters only. Story/event spawns have their own conditions.
                if (row.get('npcType') != '2' or row.get('battleNpcType') != '1'
                        or row.get('defaultShow') != '1' or row.get('initiativeAttack') != '0'):
                    continue
                point = tuple(map(int, row['destPixelPoint'].split(',')))
                try:
                    self.navigation(scene).validate_route([point])
                except ValueError:
                    continue
                enemies[int(row['id'])] = (int(row['listId']), point, int(row['level']), int(row['roleId']))
            self._enemies[scene] = enemies
        return self._enemies[scene]

    def introductions(self):
        if self._introductions is None:
            rows = {int(r.findtext('id')): r for r in xml_file(self.task_catalog)}
            compiled = zlib.decompress(self.task_binary.read_bytes())
            visits = []
            from encounters import CHAPTER,WAVES
            for task_id in (10001,10006,10011,10016,10021,10026,10031,10036,10041,10046,10051,*WAVES):
                row = rows[task_id]
                if task_id in CHAPTER:
                    stage=CHAPTER[task_id]
                    if (row.findtext('conditionType1')!='2' or row.findtext('conditionData1')!=f'openui,1,{stage}'
                            or row.findtext('state')!='1' or row.findtext('name').encode() not in compiled):
                        raise ValueError(f'Fase incompatível. Missão {task_id}.')
                    visits.append(dict(id=task_id,kind=1,dungeon=stage,next_id=int(row.findtext('nextId')),
                                       xp=int(row.findtext('rewardExp')),money=int(row.findtext('rewardMoney')), reward=int(row.findtext('reward') or 0)))
                    continue
                if (row.findtext('state') != '1' or row.findtext('name').encode() not in compiled
                        or any(e.text for e in row if e.tag.startswith('conditionType'))):
                    raise ValueError(f'Missão inicial incompatível. ID {task_id}.')
                scene = int(row.findtext('commitNpcSceneId'))
                target = row.findtext('commitNpcId')
                matches = [r for r in self.npcs(scene)
                           if r['npcType'] == '6' and r['listId'] == target]
                if len(matches) != 1:
                    raise ValueError(f'NPC de entrega ausente ou ambíguo. ID {task_id}.')
                npc = matches[0]
                point = tuple(map(int, npc['destPixelPoint'].split(',')))
                self.navigation(scene).validate_route([point])
                visits.append(dict(id=task_id, kind=int(row.findtext('type')), scene=scene,
                                   npc=int(npc['id']), list_id=int(target), point=point, radius=280,
                                   next_id=int(row.findtext('nextId') or 0),
                                   xp=int(row.findtext('rewardExp')), money=int(row.findtext('rewardMoney')), reward=int(row.findtext('reward') or 0)))
            self._introductions = visits
        return self._introductions

    def patrol(self):
        if self._patrol is None:
            # TaskTransferCFG XML and the binary catalog actually loaded by Flash
            # have different build labels. Match each objective in both.
            compiled = zlib.decompress(self.task_binary.read_bytes())
            rows = {int(r.findtext('id')): r for r in xml_file(self.task_catalog)}
            missions = []
            for task_id in (12121, 13501):
                row = rows[task_id]
                objective = row.findtext('conditionData1')
                action, scene, list_id = objective.split(',')
                if (action != 'goto' or row.findtext('conditionType1') != '6'
                        or objective.encode() not in compiled or row.findtext('name').encode() not in compiled):
                    raise ValueError(f'Objetivo local incompatível com o cliente para {task_id}.')
                triggers = [e for e in self.npcs(int(scene))
                            if e.get('listId') == list_id and e.get('npcType') == '4']
                if len(triggers) != 1 or triggers[0].get('fight'):
                    raise ValueError(f'Gatilho de missão inválido para {task_id}.')
                trigger = triggers[0]
                missions.append(dict(id=task_id, kind=int(row.findtext('type')), scene=int(scene),
                                     trigger=int(trigger['id']), radius=int(trigger['radius']),
                                     next_id=int(row.findtext('nextId') or 0),
                                     point=tuple(map(int,trigger['destPixelPoint'].split(','))),
                                     xp=int(row.findtext('rewardExp')), money=int(row.findtext('rewardMoney'))))
            self._patrol = missions
        return self._patrol

    def crossing(self, scene, npc_id, kind, origin, target):
        # RopeNpc.getTargetPoint chooses the far endpoint of the scene's rope.
        if kind != 7 or type(npc_id) is not int:
            raise ValueError('Obstáculo ainda não disponível nesta cena local.')
        if scene not in self._obstacles:
            ropes = {}
            for row in self.npcs(scene):
                if row.get('npcType') != '7':
                    continue
                key = int(row['id'])
                if key in ropes:
                    raise ValueError('Cipó duplicado na cena.')
                ropes[key] = tuple(tuple(map(int, row.get(k, '').split(',')))
                                   for k in ('pointOne', 'pointTwo'))
            self._obstacles[scene] = ropes
        ends = self._obstacles[scene].get(npc_id)
        if not ends or target not in ends or ends[0] == ends[1]:
            raise ValueError('O destino não pertence a este cipó.')
        nav = self.navigation(scene)
        source = ends[1 - ends.index(target)]
        # One tile of tolerance for the client's walk-to stop, not a free warp.
        if sum((a - b)**2 for a, b in zip(source, origin)) > max(nav.tile_width, nav.tile_height)**2:
            raise ValueError('Aproxime-se da outra ponta do cipó.')
        nav.validate_route([target])
        return target

    def teleport(self, scene, level):
        # Local rule: use a validated incoming portal landing in a world scene.
        if type(scene) is not int or scene not in self.scenes:
            raise ValueError('Cena de destino desconhecida.')
        for portal in self.portals.values():
            if (portal['destination_scene_id'] == scene and portal['require_level'] <= level
                    and portal['scene_id'] in self.scenes):
                point = portal['point_x'], portal['point_y']
                try:
                    self.navigation(scene).validate_route([point])
                except ValueError:
                    continue
                return point
        raise ValueError('Não há ponto de chegada liberado para este destino.')

    def navigation(self, scene):
        if scene not in self.scenes:
            raise ValueError('Cena sem mapa no catálogo local.')
        map_id = self.scenes[scene]
        if map_id not in self._navigation:
            path = self.asset(f'assets/scene/map/{map_id}/MapInfo.map')
            self._navigation[map_id] = NavigationMap(path)
        return self._navigation[map_id]

    def scene_portals(self, scene, level):
        return [portal for portal in self.portals.values()
                if portal['scene_id'] == scene and portal['require_level'] <= level
                and portal['destination_scene_id'] in self.scenes]

    def destination(self, portal_id, scene, level):
        portal = self.portals.get((scene, portal_id))
        if portal is None or portal not in self.scene_portals(scene, level):
            raise ValueError('Portal indisponível para esta cena ou nível.')
        target_scene = portal['destination_scene_id']
        point = (portal['point_x'], portal['point_y'])
        self.navigation(target_scene).validate_route([point])
        return target_scene, point
