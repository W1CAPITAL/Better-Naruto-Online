"""Local handshake and character persistence for the downloaded Flash client.

Message IDs and fields come from the decompiled client serverProto classes
and SocketProtocol.as, with build comparisons recorded in CONTINUIDADE.md.
This implements world initialization queries; gameplay remains incomplete.
"""

from contextlib import closing
from contextlib import contextmanager
from functools import lru_cache
import json
from pathlib import Path
import secrets
import sqlite3
from threading import Event
import struct
import time

from world_data import WorldData, xml_file

PT_LOGIN = 327681
ENCRYPT_LIST = 65537
GET_ROLE = 212993
REGISTER_ROLE = 212995
ACCOUNT_STATUS = 1048619  # NarutoServer.reportGdprCheckHandler in downloaded item2.pkg
SYS_REPORT = 250881
RECOMMEND_NAME = 397313
LOGIN = 196609
HELLO = 198144
HONOR_SETTINGS = 252420
GET_USER_INFO = 196610
GET_PLAYER_VIEW = 196639
GET_NPC_LOCATION = 196640
FIGHT_RECONNECT = 196723
PING = 250882
GET_BAG = 196644
GET_FRIENDS = 458753
GET_TASKS = 197377
TASK_TRIGGER = 196656
STORY_BEGIN = 198913
STORY_END = 198914
RECEIVE_TASK = 197380
CLAIM_TASK = 197381
TASK_UPDATE = 197384
UPDATE_SELF = 198146
FIGHT_START = 196625
GET_SUMMONS = 214273
GET_CONTRACTS = 214274
OPEN_CAPTURE = 214276
GET_SUMMON = 214280
GET_RAIDS = 196886
GET_VIP = 250369
GET_ACTIVITIES = 251137
OPEN_ACTIVITIES = 251138
WISHING_LIGHT = 1050033
DAY_ACTIVITY = 251649  # Downloaded RSModel TaskProtoExecuter.reqDailyActivity
TASK_HISTORY = 197385
GET_BLACK_LIST = 458778
MAP_OBSTACLE = 196675
CREW_MOOD_GET_UPDATE_INFO = 197121
MOVE = 196611  # ProtocolCmdDef.REQ_MOVE_TO, ProtoPlayerMoveRequest.points field 2
GET_DUNGEON_LIST = 196865
SKEY_RELIVE = 196864
PLAYER_GOHOME = 217089
GET_FRIEND_APPLY_LIST = 458754
GET_MAIL_LIST = 589825
CMD_ZONE_GET_LIMIT_HOT_POINT = 199458
CMD_ACTIVITY_MONTH_QUERY = 1057048
CMD_ZONE_SECONDARY_PASSWORD = 217104
# ProtoSecondaryPasswordInfo for Luna accounts. Authentication is handled by
# the launcher and the per-launch loopback session.
SERVER_CMD_NOTIFY = 198155  # observado no cliente; sem proto mapeado aqui
HUD_NOTIFY = 198149  # CMD_ZONE_HUD_OPEN, ProtoHudNotify
GET_HUD = 198156
LIMIT_EVENTS = 199458
MONTHLY_EVENT = 1057048
GET_MAIL = 589825
CHANGE_SCENE = 196638
GO_HOME = 217089
GET_NINJA_PACKAGE = 196608
GET_NINJA_STORAGE = 196662
CARRY_NINJA, TAKE_BACK_NINJA = 201479, 201480
GET_NINJA_INFO = 201474  # ProtocolCmdDef.NINJA_GET_NINJA_INFO, observed payload 08 00.
GET_EAT_EXP_INFO = 217093
GET_TACTICS = 217600
GET_WOLF_TACTICS = 217605  # TacticProtocolExecuter.queryTactic requests both lists.
UPGRADE_NINJA_STAR = 202498
STRENGTHEN_NINJA = 202499
AWAKEN_NINJA = 201478
EAT_EXP = 217092
GET_NINJA_TROOP = 201473  # NinjaPlugin HomeExecuter, ProtoGetPlayerNinjaTroopResponse
GET_CLASSES = 250627
CHANGE_CLASS = 250628
SET_TALENTS = 196658
MAIN_IDS = (10000101, 10000201, 10000301, 10000401, 10000501)
GET_TALENT_PAGES = 196657  # MajorRoleProtoExecuter.requestGetTalent
GET_STRENGTHEN_LIST = 202497  # ProtoGetAllInOneNinjaListResponse
GET_TRANSFIGURATION = 250625  # ProtoGetTransfigurationInfoResponse
GET_FORMATION = 196616
NINJA_OPERATE_FORMATION = 201729
SWAP_HOTKEY = 201730
SWITCH_TEAM = 201733
CMD_NINJA_PROPS_GET_PROPS_LIST = 229376
GET_SCENE_TELEPORT_INFO = 217109
USE_SCENE_TELEPORT = 217110
GET_TITLES = 254209
GET_PROMOTION = 202241
GET_RANK_TOP3 = 259636
GET_RANK = 655362
GET_NINJA_COUNT_RANK = 254214
GET_ARENA_RANK = 254213
GET_BOSS_RANK = 254211
GET_DUNGEON_RANK = 254220
GET_TEST_RANK = 254221
GET_FLOWER_RANK = 199430
GET_TOWER_RANK = 261673
GET_EAT_COST = 217094
GET_SHOP = 237573
BUY_ITEM = 237569
BAG_CHANGED = 196648
NINJA_CHANGED = 201217
CHAT = 198401
# ItemIdDef and CommonItemCFG descriptions in the local Portuguese catalog.
FOODS = {10800036: 75000, 10800037: 150000, 10800038: 750000}
from market import PRICES as SHOP_PRICES
SHOP_ITEMS=tuple(SHOP_PRICES)
STARTER_GEAR = (30501101, 30502101, 30503101, 30504101, 30505101)
# NinjaInfoCFG.starIdArr on 11000101, with the fifth tier replaced by the requested Kurama mod.
NARUTO_FORMS = (11000111,11000101,11000141,11000141,11000181)
STAR_COSTS = (20, 40, 80, 100, 0)  # local costs for the five display tiers
GET_AID = 197168
SPRING_TALK = 1050981
GET_PROGRESS = 241921
BUY_VIP = 250370
APP_ID = 0x424E4F50
STAT_NAMES = ('Life', 'BodyAttack', 'BodyDefense', 'NinjaAttack', 'NinjaDefense')


def varint(value):
    value &= (1 << 64) - 1
    result = bytearray()
    while value > 127:
        result.append((value & 127) | 128)
        value >>= 7
    result.append(value)
    return bytes(result)


def number(field, value):
    return varint(field << 3) + varint(value)


def blob(field, value):
    if isinstance(value, str):
        value = value.encode('utf-8')
    return varint(field << 3 | 2) + varint(len(value)) + value


def signed_number(field, value):
    if not -(1 << 31) <= value < 1 << 31:
        raise ValueError('SINT32 fora do intervalo.')
    return number(field, (value << 1) ^ (value >> 31))


def secondary_password_info():
    return number(1,1)+number(2,0)+number(3,3)


def fields(data, repeated=()):
    position = 0

    def integer():
        nonlocal position
        value = 0
        for shift in range(0, 70, 7):
            if position >= len(data):
                raise ValueError('Truncated protobuf varint')
            byte = data[position]
            position += 1
            value |= (byte & 127) << shift
            if byte < 128:
                return value
        raise ValueError('Oversized protobuf varint')

    result = {}
    while position < len(data):
        key = integer()
        field, wire = key >> 3, key & 7
        if not field:
            raise ValueError('Invalid protobuf field')
        if wire == 0:
            value = integer()
        elif wire in (1, 2, 5):
            length = integer() if wire == 2 else (8 if wire == 1 else 4)
            if length > len(data) - position:
                raise ValueError('Truncated protobuf field')
            value = data[position:position + length]
            position += length
        else:
            raise ValueError('Unsupported protobuf wire type')
        if field in repeated:
            values = result.setdefault(field, [])
            if len(values) >= 2048:
                raise ValueError('Too many repeated protobuf values')
            values.append(value)
        else:
            result[field] = value
    return result


def status(code=0, message=''):
    return blob(1, number(1, code) + (blob(2, message) if message else b''))


@lru_cache(maxsize=4)
def compact_catalog(path, stamp, kind):
    # Share only extracted catalog values across profiles; no mutable player data.
    root = xml_file(path)
    if kind == 'ninja_skill_catalog':
        return {int(row.findtext('id')): tuple(e.text for key in ('specials', 'normals', 'skills')
                                               for e in row.findall(key) if e.text) for row in root}
    if kind == 'skill_catalog':
        return frozenset(int(row.findtext('id')) for row in root if row.findtext('showIcon') == '1')
    used = {'id', 'name', 'title', 'artisticId', 'levelType', 'starLevel', 'risingStarTatter'}
    used.update(prefix + name for name in STAT_NAMES for prefix in ('base','growth'))
    return {int(row.findtext('id')): {e.tag: e.text for e in row if e.tag in used} for row in root}


def catalog(config, kind):
    path = Path(__file__).parent / config[kind]
    return compact_catalog(path, path.stat().st_mtime_ns, kind)


BEGIN_DUNGEON = 196866


class LocalProtocol:
    def __init__(self, path):
        self.path = path
        self.map_controls = False
        from encounters import Encounters
        self.battles = Encounters(self)
        import native_fight,exam
        self.exam=exam
        self.native=native_fight
        import benefits
        self.benefits=benefits
        import supplies
        self.supplies = supplies.Supplies(self)
        self.supply_commands = supplies.COMMANDS
        self.account = None
        self.content = {}
        self.creator_enabled = False
        self.welcome_notice = Event()
        self.presence = None
        self._summons = None
        path.parent.mkdir(parents=True, exist_ok=True)
        self.token = secrets.token_hex(32)
        self._world_data = None
        self._ninja_catalog = None
        self._visible_skills = None
        self._ninja_skills = None
        self._levels = None
        self._gear = None
        self._aid = None
        exists = path.exists()
        with closing(sqlite3.connect(path, timeout=10)) as db:
            db.execute('PRAGMA busy_timeout=10000')
            if exists and db.execute('PRAGMA application_id').fetchone()[0] != APP_ID:
                raise ValueError('Foreign account database')
            db.execute(f'PRAGMA application_id={APP_ID}')
            db.execute('CREATE TABLE IF NOT EXISTS character (id INTEGER PRIMARY KEY CHECK(id=1), name TEXT NOT NULL, category INTEGER NOT NULL, portrait INTEGER NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS world (id INTEGER PRIMARY KEY CHECK(id=1), state TEXT NOT NULL)')
            db.execute('''CREATE TABLE IF NOT EXISTS owned_ninja (
                sequence INTEGER PRIMARY KEY CHECK(sequence > 0),
                ninja_id INTEGER NOT NULL UNIQUE,
                level INTEGER NOT NULL CHECK(level BETWEEN 1 AND 200),
                formation_slot INTEGER UNIQUE CHECK(formation_slot BETWEEN 0 AND 8))''')
            db.commit()

    def character(self):
        with closing(sqlite3.connect(self.path, timeout=10)) as db:
            db.execute('PRAGMA busy_timeout=10000')
            return db.execute('SELECT name,category,portrait FROM character WHERE id=1').fetchone()

    def register(self, request):
        name = request.get(2, b'').decode('utf-8').strip()
        category, portrait = request.get(1), request.get(3)
        if not 1 <= len(name) <= 24 or any(ord(c) < 32 for c in name):
            raise ValueError('Nome local deve ter de 1 a 24 caracteres.')
        if type(category) is not int or not 1 <= category <= 5:
            raise ValueError('Categoria de personagem inválida.')
        if type(portrait) is not int or not 0 <= portrait <= 0x7fffffff:
            raise ValueError('Retrato inválido.')
        with closing(sqlite3.connect(self.path, timeout=10)) as db:
            db.execute('PRAGMA busy_timeout=10000')
            existing = db.execute('SELECT name,category,portrait FROM character WHERE id=1').fetchone()
            if existing and existing != (name, category, portrait):
                raise ValueError('Este perfil local já possui personagem.')
            db.execute('INSERT OR IGNORE INTO character VALUES (1,?,?,?)', (name, category, portrait))
            db.commit()

    def world(self):
        with closing(sqlite3.connect(self.path, timeout=10)) as db:
            db.execute('PRAGMA busy_timeout=10000')
            row = db.execute('SELECT state FROM world WHERE id=1').fetchone()
            if row:
                return json.loads(row[0])
            config = json.loads(Path(__file__).with_name('local_world.json').read_text(encoding='utf-8'))
            state = {key: config[key] for key in ('scene', 'x', 'y', 'direction', 'level', 'exp', 'strength', 'money', 'yuanbao', 'dianquan')}
            db.execute('INSERT OR IGNORE INTO world VALUES (1,?)', (json.dumps(state),))
            db.commit()
            return json.loads(db.execute('SELECT state FROM world WHERE id=1').fetchone()[0])

    @contextmanager
    def update_world(self):
        if not self.character():
            raise ValueError('Crie o personagem primeiro.')
        self.world()
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            db.execute('PRAGMA busy_timeout=10000')
            db.execute('BEGIN IMMEDIATE')
            state = json.loads(db.execute('SELECT state FROM world WHERE id=1').fetchone()[0])
            progress=(len(state.get('task_history',())),sum(state.get('cleared',{}).values()))
            yield state, db
            db.execute('UPDATE world SET state=? WHERE id=1', (json.dumps(state),))
        if getattr(self.account,'checkpoint',None) and progress!=(
                len(state.get('task_history',())),sum(state.get('cleared',{}).values())):
            self.account.checkpoint.set()

    def cross_obstacle(self, request):
        if request.get(2) == 11 and 3 not in request:
            # This action reveals a delayed portal. Unlike a rope, it sends no endpoint.
            with self.update_world() as (state, _):
                world = self.world_data()
                scene = state['scene']
                gate = next((n for n in world.npcs(scene) if n.get('npcType') == '11'
                             and int(n['id']) == request.get(1) and n.get('appearPortalId')), None)
                if not gate:
                    raise ValueError('Barreira desconhecida nesta cena.')
                portal = int(gate['appearPortalId'])
                world.destination(portal, scene, state['level'])
                position = state['x'], state['y']
                # Scene 2015007 uses the visual anchor without a separate
                # seek point. Validate the player's tile, not the cliff sprite.
                anchor=gate.get('seekPoint') or gate.get('destPixelPoint')
                try:
                    tx,ty=map(int,(anchor or '').split(','))
                except ValueError as error:
                    raise ValueError('Barreira sem coordenadas válidas nesta cena.') from error
                target=(tx,ty)
                if sum((a-b)**2 for a,b in zip(target,position)) > 160**2:
                    raise ValueError('Aproxime-se da barreira.')
                world.navigation(scene).validate_route([position])
                state.setdefault('revealed',{}).setdefault(str(scene),{})[gate['id']] = portal
                # NpcProtoExecuter reads destination unconditionally on success.
                return status() + blob(2,number(1,position[0]) + number(2,position[1]))
        if not isinstance(request.get(3), bytes):
            raise ValueError('Este obstáculo ainda não possui travessia local.')
        point = fields(request[3])
        if set(point) != {1, 2} or not all(type(v) is int for v in point.values()):
            raise ValueError('Ponto de chegada inválido.')
        with self.update_world() as (state, _):
            x, y = self.world_data().crossing(state['scene'], request.get(1), request.get(2),
                                              (state['x'], state['y']), (point[1], point[2]))
            state.update(x=x, y=y)
            return status() + blob(2, number(1, x) + number(2, y))

    def move(self, payload):
        if self.character() is None:
            raise ValueError('Crie o personagem antes de movimentá-lo.')
        request = fields(payload, repeated=(2,))
        points = []
        for encoded in request.get(2, []):
            if not isinstance(encoded, bytes):
                raise ValueError('Ponto de movimento deve ser uma mensagem ProtoPoint.')
            point = fields(encoded)
            if set(point) != {1, 2}:
                raise ValueError('Ponto de movimento incompleto.')
            points.append((point[1], point[2]))
        # Resolve the map and validate geometry without holding SQLite's writer lock.
        # Re-read the latest profile after taking the lock. Never save a stale copy.
        snapshot=self.world()
        self.world_data().navigation(snapshot['scene']).validate_route(points)
        self.active_task(snapshot)
        for attempt in range(3):
            try:
                with closing(sqlite3.connect(self.path,timeout=.12)) as db,db:
                    db.execute('BEGIN IMMEDIATE')
                    state=json.loads(db.execute('SELECT state FROM world WHERE id=1').fetchone()[0])
                    if state['scene']!=snapshot['scene']:
                        raise ValueError('O mapa mudou durante o movimento.')
                    state.update(x=points[-1][0],y=points[-1][1])
                    visited=self.visit_target(state)
                    db.execute('UPDATE world SET state=? WHERE id=1',(json.dumps(state),))
                return visited
            except sqlite3.OperationalError as error:
                if getattr(error,'sqlite_errorcode',0)&255 not in (sqlite3.SQLITE_BUSY,sqlite3.SQLITE_LOCKED):
                    raise
                if attempt==2:
                    raise ValueError('Perfil em gravação. Repita o movimento.') from error
                time.sleep(.025*(attempt+1))

    def world_data(self):
        if self._world_data is None:
            config = json.loads(Path(__file__).with_name('local_world.json').read_text(encoding='utf-8'))
            self._world_data = WorldData(Path(__file__).parent, config)
        return self._world_data

    def relocate(self, portal_id=None,session=None):
        self.world()
        with closing(sqlite3.connect(self.path, timeout=10)) as db:
            db.execute('PRAGMA busy_timeout=10000')
            db.execute('BEGIN IMMEDIATE')
            state = json.loads(db.execute('SELECT state FROM world WHERE id=1').fetchone()[0])
            if portal_id is not None:
                scene, (x, y) = self.world_data().destination(portal_id, state['scene'], state['level'])
            else:
                home = json.loads(Path(__file__).with_name('local_world.json').read_text(encoding='utf-8'))
                scene, x, y = home['scene'], home['x'], home['y']
                self.world_data().navigation(scene).validate_route([(x, y)])
            inst=state.get('dungeon',{})
            if (inst.get('id')==self.native.INN and state['scene']==2416001
                    and portal_id==126 and scene==2416002):
                if not inst.pop('portal_ready',False):
                    raise ValueError('Vença os guardas antes de atravessar o portal.')
                inst['wave']=1
            else:
                state.pop('dungeon',None)
            prize=0
            if portal_id is None:
                from wild import bank_hunt
                prize=bank_hunt(state)
            state.update(scene=scene, x=x, y=y)
            db.execute('UPDATE world SET state=? WHERE id=1', (json.dumps(state),))
            db.commit()
            if prize and session is not None:
                from guild import announcement
                session['changed_player']=True
                announcement(session,f'Bônus de caça guardado na Folha · {prize} ryos.')
                if getattr(self.account,'checkpoint',None):
                    self.account.checkpoint.set()
            return state

    def formation_power(self,state=None,roster=None):
        state=self.world() if state is None else state
        roster=self.roster() if roster is None else roster
        slots=self.formation(state,roster)['slots']
        return sum(self.attributes(row,state)[1] for row in roster if str(row[0]) in slots)

    def player_info(self):
        name, category, _ = self.character()
        state = self.world()
        roster = self.roster()
        ninja = roster[0][1]
        hp = self.attributes(roster[0], state)[0][0]
        power = self.formation_power(state,roster)
        key = number(1, 1) + number(2, 1) + number(3, 1)
        point = number(1, state['x']) + number(2, state['y'])
        values = {2: 1, 4: ninja, 6: state['direction'], 7: state['money'] * 2,
                  8: state['yuanbao'], 9: state['dianquan'], 10: state['level'],
                  11: hp, 12: hp, 13: 20, 14: power, 15: state['exp'], 16: category,
                  17: state['strength'], 18: 300, 19: 300, 20: 0, 21: 0,
                  22: 0, 23: 0, 24: ninja, 25: 0, 27: 0, 28: 0, 29: 0,
                  32: state.get('shadow_sun',0), 33: state.get('shadow_moon',0)}
        values[21],values[22],values[23]=self.benefits.current(state)
        body=state.get('visual_body',category)
        values[24]=MAIN_IDS[body-1]
        values[29]=self.benefits.costume(self,state,body)
        if self.benefits.has_own_outfit(self,state):
            values[24]=ninja
        if state.get('appearance_until',0)>time.time():
            values[24]=state.get('appearance',ninja)
        return (blob(1, key) + blob(3, name) + blob(5, point) + blob(26, b'')
                + b''.join(number(field, value) for field, value in values.items()))

    def ranking(self, command, request):
        me = fields(self.player_info())
        name, category, key = me[3], me[16], me[1]
        # Wire ID 1 always means "me". Break ties by stable S1 ID instead.
        account_row=getattr(self.account,'row',None)
        my_id=account_row.get('id',0)+1 if isinstance(account_row,dict) else 1
        def tie(uid):
            return my_id if uid==1 else uid
        def wire(uid):
            return number(1,uid)+number(2,1)+number(3,1)
        people={}
        if command in (GET_RANK,GET_NINJA_COUNT_RANK):
            snapshot=getattr(self.presence,'directory',None)
            if isinstance(snapshot,dict):
                people=snapshot.copy()
                people.pop(my_id,None)
            people[1]=dict(name=name,category=category,level=me[10],power=me[14],exp=me[15])
        if command == GET_RANK:
            mode = request.get(1, 1)
            category_filter = request.get(2,0)
            first, count = request.get(3,1), request.get(4,100)
            if (mode not in (1,2) or category_filter not in range(6)
                    or type(first) is not int or type(count) is not int):
                return status(-1,'Filtro de classificação inválido.')
            if self.presence and getattr(self,'patrol_enabled',False):
                for peer in self.presence.sheets.copy().values():
                    people.setdefault(peer['id'],peer)
            visible=getattr(self.presence,'visible',None)
            if visible:
                for uid,peer in visible(self.world()['scene']).items():
                    if uid not in (1,my_id):
                        people[uid]={**people.get(uid,{}),**peer}
            def order(uid):
                p=people[uid]
                score=(p.get('power') or 0,0) if mode==1 else (p['level'],p.get('exp',0))
                return -score[0],-score[1],tie(uid)
            rows=sorted((uid for uid,p in people.items()
                         if not category_filter or p['category']==category_filter),key=order)
            start = max(0,first-1)
            result = status()
            own = None
            for index,pid in enumerate(rows):
                p=people[pid]
                entry = (blob(1,wire(pid)) + number(2,index+1) + blob(3,p['name'])
                         + number(4,p['category']) + number(5,p['level'])
                         + number(6,p.get('power') or 0) + number(7,p.get('exp',0))
                         + number(8,0) + number(9,0) + blob(10,b''))
                if pid == 1:
                    own = entry
                if start <= index < start+min(100,count or 100):
                    result += blob(2,entry)
            if own:
                result += blob(3,own)
            return result + number(4,0)
        common = (blob(2,key) + blob(3,name) + number(4,category) + number(5,me[10]))
        if command == GET_NINJA_COUNT_RANK:
            people[1]['ninjas']=len(self.roster())
            result=status()
            for index,uid in enumerate(sorted(people,key=lambda u:(-people[u]['ninjas'],tie(u))),1):
                if index>100 and uid!=1:
                    continue
                p=people[uid]
                rank=(number(1,index)+blob(2,wire(uid))+blob(3,p['name'])+number(4,p['category'])
                      +number(5,p['level'])+number(6,p['ninjas'])+number(7,0)+number(8,0)+blob(9,b''))
                if index<=100:
                    result+=blob(2,rank)
                if uid==1:
                    result+=blob(3,rank)
            return result
        if command == GET_FLOWER_RANK:
            return status()  # two empty repeated lists
        # A zero placement and no entries mean that no event score exists.
        own = number(1,0) + common
        if command in (GET_TOWER_RANK,GET_DUNGEON_RANK,GET_TEST_RANK):
            own += number(6,me[14])
        else:
            own += number(6,0)
        last = {GET_TOWER_RANK:11,GET_BOSS_RANK:9}.get(command,10)
        own += b''.join(number(i,0) for i in range(7,last)) + blob(last,b'')
        return status() + blob(2,own)

    def level_definition(self, level):
        if self._levels is None:
            config = json.loads(Path(__file__).with_name('local_world.json').read_text(encoding='utf-8'))
            catalog = xml_file(Path(__file__).parent / config['level_catalog'])
            used = {'level', 'maxLeaderShip', 'maxNinjaOnFormation'} | {f'upgradeExp{i}' for i in range(1, 5)}
            self._levels = {int(row.findtext('level')): {e.tag: int(e.text) for e in row if e.tag in used} for row in catalog}
        if type(level) is not int or level not in self._levels:
            raise ValueError('Nível ausente do catálogo desta build.')
        return self._levels[level]

    def set_player_level(self, level):
        if self.character() is None:
            raise ValueError('Crie o personagem antes de alterar seu nível.')
        self.level_definition(level)
        self.world()
        with closing(sqlite3.connect(self.path, timeout=10)) as db:
            db.execute('PRAGMA busy_timeout=10000')
            db.execute('BEGIN IMMEDIATE')
            state = json.loads(db.execute('SELECT state FROM world WHERE id=1').fetchone()[0])
            state.update(level=level, exp=0)
            db.execute('UPDATE world SET state=? WHERE id=1', (json.dumps(state),))
            db.commit()
            return state

    def hud_types(self):
        config = json.loads(Path(__file__).with_name('local_world.json').read_text(encoding='utf-8'))
        opened = list(config.get('hud_open', []))
        opened.append(11)  # PROTO_HUD_TYPE_EXAM
        if self.account:
            opened.extend((5,67))
            opened.extend(self.content.get('hud',(40,26)))
        if self.world().get('starter_kit'):
            opened.extend((3,7,8,13,19,20,21,31,33,35,36,82,136,211))
        if self.world()['level'] >= config['local_talent_unlock_levels']['passive'][0]:
            opened.append(10)  # ProtoHudType.PROTO_HUD_TYPE_TALENT
        if self.world()["level"] >= 53:
            opened.append(52)  # Summon monster
        if self.world()['level']>=3:
            if 26 not in opened:
                opened.append(26)
        else:
            opened=[kind for kind in opened if kind!=26]
        return opened

    def ninja_definition(self, ninja_id=None):
        if ninja_id is None:
            ninja_id = MAIN_IDS[self.character()[1] - 1]
        if self._ninja_catalog is None:
            config = json.loads(Path(__file__).with_name('local_world.json').read_text(encoding='utf-8'))
            self._ninja_catalog = catalog(config,'ninja_catalog')
        if ninja_id not in self._ninja_catalog:
            raise ValueError('Ninja ausente do catálogo local.')
        return self._ninja_catalog[ninja_id]

    def preload(self):
        if not self.character():
            return
        if self.world().get('inlays'):
            from equipment import normalize_gems
            with self.update_world() as (state,_):
                normalize_gems(state)
        if self.world().get('garden_origin'):
            from garden import restore
            with self.update_world() as (state,_):
                restore(state)
        if not self.world().get('luna_welcome_gear'):
            from village import starter_gear
            with self.update_world() as (state,_):
                try:
                    starter_gear(state)
                except ValueError as exc:
                    # A full legacy inventory must still be able to log in.
                    self.gear_pending=str(exc)
        if self.world().get('dungeon'):
            self.native.recover_entry(self)
        if self.content.get('freePlay') and not self.world().get('intro_route'):
            self.world_data().introductions()
            with self.update_world() as (state,_):
                state.update(patrol_started=True,intro_route=True)
        for seq, ninja, *_ in self.roster():
            self.current_skills(ninja, main=seq == 0)
        state = self.world()
        self.level_definition(state['level'])
        self.player_info()
        if state.get('patrol_started'):
            self.active_task(state)
            self.world_data().enemies(state['scene'])
        if state['level'] >= 53:
            self.summon_definitions()

    def current_skills(self, ninja_id, main=False, state=None):
        if main:
            # The main role's active set is selected by the local talent page.
            page = fields(self.talent_page(ninja_id,state), repeated=(5,))
            result = []
            for group in [page[3], page[4]] + page.get(5, []):
                for encoded in fields(group, repeated=(1,)).get(1, []):
                    info = fields(encoded)
                    if info.get(2):
                        result.append(info[1])
            return result
        if self._ninja_skills is None:
            config = json.loads(Path(__file__).with_name('local_world.json').read_text(encoding='utf-8'))
            self._visible_skills = catalog(config,'skill_catalog')
            self._ninja_skills = catalog(config,'ninja_skill_catalog')
        values = self._ninja_skills.get(ninja_id)
        if values is None:
            raise ValueError(f'Habilidades ausentes para o ninja {ninja_id}.')
        # The granted test ninjas use simple IDs. Complex breakthrough variants
        # need a resolver before being granted; do not reinterpret their syntax.
        if any(not value.isdecimal() for value in values):
            raise ValueError(f'Variantes de habilidades ainda não resolvidas para {ninja_id}.')
        result = list(dict.fromkeys(int(value) for value in values if int(value) in self._visible_skills))
        if not result or len(result) > 7:  # TuPoView and SkillIntro have seven icon slots.
            raise ValueError(f'Quantidade de habilidades incompatível para {ninja_id}.')
        return result

    def grant_ninja(self, ninja_id, level=1):
        """Idempotent local administration; companions use sequences above zero."""
        if self.character() is None:
            raise ValueError('Crie o personagem antes de liberar ninjas.')
        data = self.ninja_definition(ninja_id)
        if ninja_id == int(self.ninja_definition()['id']):
            return 0
        if not 1 <= level <= 200 or not data.get('starLevel'):
            raise ValueError('Informe um ninja recrutável do catálogo e nível local entre 1 e 200.')
        self.level_definition(level)
        for key in ('risingStarTatter', 'baseLife', 'baseBodyAttack', 'baseBodyDefense', 'baseNinjaAttack', 'baseNinjaDefense'):
            if not (data.get(key) or '').isdecimal():
                raise ValueError(f'Campo {key} inválido para o ninja {ninja_id}.')
        self.current_skills(ninja_id)  # Validate this build's skill syntax before mutating ownership.
        config = json.loads(Path(__file__).with_name('local_world.json').read_text(encoding='utf-8'))
        with closing(sqlite3.connect(self.path, timeout=10)) as db:
            db.execute('PRAGMA busy_timeout=10000')
            db.execute('BEGIN IMMEDIATE')
            existing = db.execute('SELECT sequence FROM owned_ninja WHERE ninja_id=?', (ninja_id,)).fetchone()
            if existing:
                return existing[0]
            rows = db.execute('SELECT sequence,formation_slot FROM owned_ninja').fetchall()
            if len(rows)>=128:
                raise ValueError('Capacidade do elenco atingida.')
            sequence = max([0] + [r[0] for r in rows]) + 1
            used = {config['main_formation_slot']} | {r[1] for r in rows}
            slot = next(index for index in range(9) if index not in used) if len(rows)<3 else None
            db.execute('INSERT INTO owned_ninja VALUES (?,?,?,?)', (sequence, ninja_id, level, slot))
            db.commit()
            return sequence

    def roster(self):
        state = self.world()
        config = json.loads(Path(__file__).with_name('local_world.json').read_text(encoding='utf-8'))
        result = [(0, int(self.ninja_definition()['id']), state['level'], config['main_formation_slot'])]
        with closing(sqlite3.connect(self.path, timeout=10)) as db:
            db.execute('PRAGMA busy_timeout=10000')
            result.extend(db.execute('SELECT sequence,ninja_id,level,formation_slot FROM owned_ninja ORDER BY sequence'))
        return result

    def effective_role(self, record, state):
        if record[1] == 11000101:
            return NARUTO_FORMS[self.star_index(record,state)]
        return record[1]

    def ninja_package(self, storage=False, request=None):
        state=self.world()
        roster=self.roster()
        reserved=set(state.get('reserve',[]))
        rows=[r for r in roster if (r[0] in reserved)==storage]
        if storage and request:
            start,count=request.get(2,0),request.get(3,0)
            if type(start) is not int or type(count) is not int or max(start,count)>2**31-1:
                raise ValueError('Página de ninjas inválida.')
            rows=rows[start:start+count if count else None]
        return (b''.join(blob(1,self.ninja_info(r,state)) for r in rows)
                +(b'' if storage else number(2,max(4,len(roster)))+number(3,0)))

    def move_reserve(self,command,request):
        from equipment import distribute
        seq=request.get(1)
        replace=request.get(2,0)
        roster=self.roster()
        valid={r[0] for r in roster if r[0]}
        with self.update_world() as (state,_):
            team=self.formation(state,roster)
            slots,keys=team['slots'],team['keys']
            reserve=set(state.get('reserve',[]))
            if seq not in valid:
                raise ValueError('Escolha um acompanhante.')
            if command==TAKE_BACK_NINJA:
                reserve.add(seq)
                if str(seq) in slots:
                    del slots[str(seq)]
                    keys.remove(seq)
            else:
                if replace and (replace not in valid or replace==seq or replace in reserve):
                    raise ValueError('A substituição não está disponível.')
                reserve.discard(seq)
                if replace:
                    reserve.add(replace)
                    if str(replace) in slots:
                        if str(seq) in slots:
                            raise ValueError('Ninja já está na formação.')
                        slots[str(seq)]=slots.pop(str(replace))
                        keys[keys.index(replace)]=seq
            state['reserve']=sorted(reserve)
            state.setdefault('teams',{})[str(state.get('active_team',0))]=team
            distribute(self,state,team)
            return status()+(blob(2,self.formation_info(0,state,roster)) if command==TAKE_BACK_NINJA else b'')

    def star_index(self, record, state):
        seq, ninja, _, _ = record
        profile = self.ninja_definition(ninja)
        base = int(profile['starLevel'] or 1) - 1
        return state.get('stars', {}).get(str(seq), base)

    def stock_training(self):
        # Admin grant, independent of food. Do not refill on restart.
        with self.update_world() as (state, db):
            if state.get('training_kit'):
                return False
            cards = state.setdefault('fragments',{})
            for record in self.roster():
                piece = self.ninja_definition(record[1])['risingStarTatter']
                cards.setdefault(piece, 300)
            state.setdefault('items',{}).setdefault('10600009',999)
            state['training_kit'] = True
            return True

    def full_training(self,command,request,session):
        # The preview and the actual spend must use exactly the same plan.
        roster=sorted(self.roster(),key=lambda r:(-r[2],r[0]))
        def plan(w,target):
            remaining=w.get('items',{}).get('10600009',0)
            result={}
            for seq,_,level,_ in roster:
                before=w.get('practice',{}).get(str(seq),[0]*5)
                after=[max(n,min(level,target)) for n in before]
                cost=sum(after)-sum(before)
                if cost and cost<=remaining:
                    result[seq]=(after,cost)
                    remaining-=cost
            return result
        if command==202500:
            w=self.world()
            body=status()
            for level in range(1,roster[0][2]+1):
                moves=plan(w,level)
                cost=sum(n for _,n in moves.values())
                if moves:
                    body+=blob(2,number(1,level)+number(2,cost)+number(3,len(moves)))
            return body
        target=request.get(1)
        if session.get('pve') or type(target) is not int or not 1<=target<=roster[0][2]:
            raise ValueError('Escolha um nível de treino disponível fora da batalha.')
        with self.update_world() as (w,_):
            moves=plan(w,target)
            if not moves:
                raise ValueError('Sem runas suficientes ou treino já concluído.')
            for seq,(levels,cost) in moves.items():
                w.setdefault('practice',{})[str(seq)]=levels
                w['items']['10600009']-=cost
        session.update(changed_player=True,changed_bag=True,refresh_gear=list(moves))
        return status()

    def develop(self, command, request):
        seq = request.get(1)
        with self.update_world() as (state, db):
            record = next((r for r in self.roster() if r[0] == seq), None)
            if record is None:
                raise ValueError('Ninja fora do elenco.')
            key = str(seq)
            stars = self.star_index(record,state)
            if command == UPGRADE_NINJA_STAR:
                if stars >= 4:
                    raise ValueError('Este ninja já alcançou cinco estrelas.')
                piece = self.ninja_definition(record[1])['risingStarTatter']
                cost = STAR_COSTS[stars]
                cards = state.get('fragments',{})
                if cards.get(piece,0) < cost:
                    raise ValueError('Fragmentos insuficientes para esta estrela.')
                cards[piece] -= cost
                state.setdefault('stars',{})[key] = stars + 1
            elif command == AWAKEN_NINJA:
                if stars < 2:
                    raise ValueError('O despertar exige três estrelas.')
                awake = state.setdefault('awaken',{})
                rank = awake.get(key,0)
                if rank >= 20 or record[2] < 3*(rank+1):
                    raise ValueError('Limite de despertar para este nível atingido.')
                awake[key] = rank + 1
            else:
                stat = request.get(2)
                if type(stat) is not int or not 1 <= stat <= 5 or request.get(3,0) not in (0,2):
                    raise ValueError('Escolha um dos cinco atributos.')
                levels = state.setdefault('practice',{}).setdefault(key,[0]*5)
                items = state.get('items',{})
                max_gain = min(record[2] - levels[stat-1],items.get('10600009',0))
                if max_gain <= 0:
                    raise ValueError('Faltam selos de treino ou o atributo atingiu o limite de nível.')
                gain = max_gain if request.get(3) == 2 else 1
                levels[stat-1] += gain
                items['10600009'] -= gain
                return status()
            return status() + blob(2,self.ninja_info(record,state)) + number(3,0)

    def aid_catalog(self):
        if self._aid is None:
            cfg=json.loads(Path(__file__).with_name('local_world.json').read_text('utf8'))
            data=xml_file(Path(__file__).parent/cfg['aid_skills'])
            self._aid={int(row.findtext('id')[1:4]):row for row in data if row.findtext('level')=='1'}
        return self._aid

    def aid_info(self):
        selected=self.world().get('aid',0)
        result=status()
        for i,row in sorted(self.aid_catalog().items()):
            skill=signed_number(1,1)+signed_number(2,int(row.findtext('skillId')))
            result+=blob(2,signed_number(1,i)+number(2,1)+number(3,int(selected==i))
                         +blob(4,signed_number(1,1))+blob(5,skill))
        return result+blob(3,b'')+number(4,1)

    def choose_aid(self,req):
        from supplies import decode
        action,aid=decode(req.get(1,0)),decode(req.get(2,0))
        if action!=1 or (aid not in (0,-1) and aid not in self.aid_catalog()):
            raise ValueError('Selecione um ninja de ajuda disponível.')
        with self.update_world() as (state,_):
            state['aid']=max(0,aid)
        return status()

    def aid_bonus(self,state):
        data=self.aid_catalog().get(state['aid']) if state.get('aid') else None
        if data is None:
            return {}
        kinds=data.findtext('addClass').split(';')
        values=data.findtext('curIncrement').split(';')
        return {int(k):float(v.rstrip('%')) for k,v in zip(kinds,values)}

    def visit_target(self, state):
        task = self.active_task(state)
        if task and 'trigger' in task and state['scene'] == task['scene'] and state.get('task_ready') != task['id']:
            x, y = task['point']
            if (state['x']-x)**2 + (state['y']-y)**2 <= task['radius']**2:
                state['task_ready'] = task['id']
                return True
        return False

    def grant_supplies(self):
        # Explicit one-time grant. Reopening, retries and class changes never refill it.
        config = json.loads(Path(__file__).with_name('local_world.json').read_text(encoding='utf-8'))
        common = xml_file(Path(__file__).parent / config['item_catalog'])
        gems = xml_file(self.world_data().asset('config/bag/conf/GemItemCFG.xml'))
        needed = {str(i) for i in SHOP_ITEMS}
        limits = {int(r.findtext('id')): int(r.findtext('tile'))
                  for rows in (common,gems) for r in rows if r.findtext('id') in needed}
        if any(limits.get(i, 0) < 999 for i in SHOP_ITEMS):
            raise ValueError('Limite de pilha incompatível com o catálogo de itens.')
        self.gear_catalog()
        with self.update_world() as (state, db):
            if state.get('starter_kit'):
                return False
            inventory = state.setdefault('items', {})
            for item in FOODS:
                inventory[str(item)] = max(99, inventory.get(str(item), 0))
            gear = state.setdefault('gear', {})
            for seq, *_ in self.roster():
                gear.setdefault(str(seq), list(STARTER_GEAR))
            self.world_data().patrol()
            state['patrol_started'] = True
            state['starter_kit'] = True
            return True

    def gear_catalog(self):
        if self._gear is None:
            cfg = json.loads(Path(__file__).with_name('local_world.json').read_text(encoding='utf-8'))
            rows = xml_file(Path(__file__).parent / cfg['gear_catalog'])
            from equipment import slot_for
            catalog={}
            grades={}
            for row in rows:
                ref=row.findtext('id') or ''
                if not (len(ref)==8 and ref.startswith('305') and ref[4] in '12345' and ref.endswith('01') and row.findtext('name')):
                    continue
                item=int(ref)
                slot=slot_for(item)
                grade=int(ref[3]+ref[5])
                grades[slot,grade]=(item,row)
                catalog[item]=[int(row.findtext(f'val{i}') or 0) for i in range(1,6)]
            recipes={}
            for (slot,grade),(item,row) in grades.items():
                if (slot,grade+1) not in grades:
                    continue
                target,destination=grades[slot,grade+1]
                required={}
                for i in range(6):
                    mat=int(row.findtext(f'mat{i}Id') or 0)
                    qty=int(row.findtext(f'mat{i}Num') or 0)
                    if mat and qty:
                        required[mat]=required.get(mat,0)+qty
                if required:
                    recipes[item]=(target,required,int(row.findtext('evolveMoney') or 0),
                                   int(destination.findtext('useLevel') or 1))
            self.gear_recipes=recipes
            if not set(STARTER_GEAR)<=catalog.keys():
                raise ValueError('Conjunto Genin ausente no catálogo desta instalação.')
            self._gear = catalog
        return self._gear

    @staticmethod
    def bag(state):
        from equipment import GEMS,jade
        bag = number(1, 60)
        for i, (item, count) in enumerate(sorted(state.get('items', {}).items())):
            if count:
                common = number(1, int(item)) + number(2, count)
                payload=blob(2,jade(int(item),count)) if int(item) in GEMS else blob(1,common)
                bag += blob(2,payload+number(3,i))
        for i,(piece,count) in enumerate(sorted(state.get('fragments',{}).items())):
            if count:
                bag += blob(5, number(1,int(piece)) + number(2,count) + number(4,i) + number(5,3))
        for item,count in state.get('summon_cards',{}).items():
            bag+=blob(6,number(1,int(item))+number(2,count))
        from equipment import packet
        offset=len(state.get('items',{}))
        for pos,(uid,item) in enumerate(state.get('gear_bag',{}).items(),offset):
            bag+=blob(4,packet(state,pos,item,int(uid)))
        from supplies import rune_packet
        for index,item in state.get('runes',{}).items():
            bag+=blob(7,rune_packet(int(index),item))
        return bag

    @staticmethod
    def equipped(seq, state):
        from equipment import equipped_items,packet
        return b''.join(blob(6,packet(state,*entry)) for entry in equipped_items(state,seq))

    def buy(self, request):
        item, count = request.get(1), request.get(2)
        from market import settle
        if type(item) is not int or item not in SHOP_PRICES:
            raise ValueError('Item indisponível na loja.')
        cash=request.get(3,1)
        if cash not in (0,1):
            raise ValueError('Escolha cupons ou lingotes.')
        settle(self,item,count,'dianquan' if cash else 'yuanbao')
        return status()+blob(2,number(1,item)+number(2,count))

    def feeding(self, cmd, request):
        seq = request.get(3 if cmd == EAT_EXP else 1)
        if type(seq) is not int or seq < 0:
            raise ValueError('Sequência de ninja inválida.')
        with self.update_world() as (state, db):
            record = next((r for r in self.roster() if r[0] == seq), None)
            if not record:
                raise ValueError('Ninja ausente da conta.')
            _, ninja, level, slot = record
            cap = state['level']
            xp = state.get('companion_xp', {}).get(str(seq), 0) if seq else state['exp']
            storage = state.get('items', {})
            xp_key = 'upgradeExp' + self.ninja_definition(ninja)['levelType']

            def threshold(lvl):
                return max(1, self.level_definition(lvl)[xp_key])

            def simulate(count, food):
                lv, amount = level, xp + count * FOODS[food]
                while lv < cap and amount >= threshold(lv):
                    amount -= threshold(lv)
                    lv += 1
                return lv, min(amount, threshold(lv) - 1)

            if cmd == GET_EAT_EXP_INFO:
                result = status()
                for tag, lv in ((2,level), (3,min(cap,level + 1))):
                    stats, _ = self.attributes((seq,ninja,lv,slot), state)
                    result += blob(tag, b''.join(signed_number(i,x) for i,x in enumerate(stats,1)))
                result += number(4,xp) + number(5,threshold(level))
                for tag, (food, value) in enumerate(FOODS.items(),6):
                    count = storage.get(str(food),0) if seq else 0
                    result += blob(tag, number(1,count) + number(2,simulate(count,food)[0]) + number(3,value))
                return result
            if not seq:
                raise ValueError('O personagem principal não pode receber comida.')
            food = request.get(2)
            if food not in FOODS:
                raise ValueError('Alimento desconhecido.')
            available = storage.get(str(food),0)
            mode = 2 if cmd == GET_EAT_COST else request.get(1)
            if mode == 2:
                target = request.get(3 if cmd == GET_EAT_COST else 5)
                if type(target) is not int or not level < target <= cap:
                    raise ValueError('O nível alvo deve estar entre o atual e o do principal.')
                needed = sum(threshold(lv) for lv in range(level,target)) - xp
                count = (needed + FOODS[food] - 1) // FOODS[food]
                if cmd == GET_EAT_COST:
                    return status() + number(2,count) + number(3,simulate(min(available,count),food)[0])
            elif mode in (1,3):
                count = request.get(4,1)
                if mode == 1 and count != 1:
                    raise ValueError('A alimentação individual usa uma unidade.')
            else:
                raise ValueError('Modo de alimentação desconhecido.')
            if type(count) is not int or not 1 <= count <= available:
                raise ValueError('Quantidade de comida insuficiente.')
            new_level, new_xp = simulate(count,food)
            if (new_level,new_xp) == (level,xp) or simulate(count-1,food) == (new_level,new_xp):
                raise ValueError('A quantidade ultrapassa o limite de experiência.')
            storage[str(food)] -= count
            state.setdefault('companion_xp', {})[str(seq)] = new_xp
            db.execute('UPDATE owned_ninja SET level=? WHERE sequence=?', (new_level,seq))
            return status()

    def attributes(self, record, state=None):
        # Explicit offline balance, not an inferred official level or power formula.
        seq, ninja, level, _ = record
        state = self.world() if state is None else state
        data = self.ninja_definition(self.effective_role(record,state))
        stats = [int(data['base' + name]) + (level - 1) * int(data['growth' + name]) // 10
                 for name in STAT_NAMES]
        state = self.world() if state is None else state
        from equipment import equipped_items,bonus as piece_bonus
        for index,item,uid in equipped_items(state,seq):
            rank=state.get('gear_levels',{}).get(str(uid),1)
            stats=[base+value*rank+extra for base,value,extra in zip(stats,self.gear_catalog()[item],piece_bonus(state,uid))]
        if seq >= 0:
            extra = self.star_index(record,state) - (int(self.ninja_definition(ninja)['starLevel'] or 1) - 1)
            bonus = 5 * extra + 2 * state.get('awaken',{}).get(str(seq),0)
            practice = state.get('practice',{}).get(str(seq),[0]*5)
            stats = [v * (100 + bonus) // 100 + rank * scale
                     for v,rank,scale in zip(stats,practice,(5,2,2,2,2))]
        if self.account:
            skills=json.loads((getattr(self.account,'guild',{}).get('me') or {}).get('skills','{}'))
            for idx,level in skills.items():
                stats[int(idx)%len(stats)]+=5*level
        if seq==0 and state.get('main_builds'):
            import clan
            stats=[x+y for x,y in zip(stats,clan.bonus(self,state,ninja))]
        if seq==0:
            medal=self.benefits.current(state)[0]
            stats=[val+medal*bonus for val,bonus in zip(stats,(100,20,15,20,15))]
        if seq==0 and state.get('contracts'):
            stats=[a+b for a,b in zip(stats,self.supplies.bonus(state))]
        if str(seq) in state.get('moods',{}):
            from luna_menu import traits
            changes=traits(self)[state['moods'][str(seq)]]
            rank=state.get('mood_rank',{}).get(str(seq),1)
            stats=[max(1,v*(100+delta+(rank-1 if delta>0 else 0))//100) for v,delta in zip(stats,changes)]
        return stats, stats[0] // 5 + sum(stats[1:])

    def ninja_info(self, record=None, state=None):
        record = self.roster()[0] if record is None else record
        sequence, owned, level, slot = record
        state = self.world() if state is None else state
        ninja_id = self.effective_role(record,state)
        data = self.ninja_definition(ninja_id)
        root = self.ninja_definition(owned)
        full_exp = self.level_definition(level)[f"upgradeExp{int(data['levelType'])}"]
        stats, power = self.attributes(record, state)
        properties = number(1, stats[0])
        for tag, value in enumerate(stats, 2):
            properties += blob(tag, number(1, value) + number(2, 0) + number(3, 0))
        for tag, key in enumerate(STAT_NAMES, 7):
            properties += signed_number(tag, int(data['growth' + key]))
        properties += blob(12, b''.join(signed_number(i, v) for i, v in enumerate(stats, 1)))
        detail = number(2, 0) + number(3, 0) + number(4, 1) + blob(5, properties)
        # Sequence zero identifies the main role in CrewNinjaModule and TroopNinja.
        stars = self.star_index(record,state)
        base = int(root['starLevel']) - 1
        piece = root['risingStarTatter']
        count = state.get('fragments',{}).get(piece,0)
        awake = state.get('awaken',{}).get(str(sequence),0)
        variants = NARUTO_FORMS if owned==11000101 else (owned,)*5
        star_details = b''.join(blob(3,number(1,role)+number(2,5*max(0,i-base)))
                                for i,role in enumerate(variants))
        star_info = number(1,int(piece)) + number(2,base) + star_details
        training = b''
        for i,rank in enumerate(state.get('practice',{}).get(str(sequence),[0]*5),1):
            scale = 5 if i == 1 else 2
            entry = (number(1,rank) + number(2,level) + number(3,1) + number(4,rank*scale)
                     + number(5,(rank+1)*scale) + number(6,rank+1) + number(7,level-rank))
            training += blob(i,entry)
        skills = b''.join(blob(11, number(4, skill_id) + number(5, 0))
                          for skill_id in self.current_skills(ninja_id, main=sequence == 0,state=state))
        return (number(1, sequence) + number(2, int(data['id'])) + number(3, level)
                + number(4, 1 if sequence in state.get('reserve',[]) else 2) + blob(5, detail) + self.equipped(sequence, state) + number(7, awake) + blob(8,b'')  # NinjaInfo.isPackage tests state == 2.
                + number(9, state['exp'] if sequence == 0 else state.get('companion_xp', {}).get(str(sequence), 0)) + number(10, full_exp)
                + number(11, power) + number(12, state.get('moods',{}).get(str(sequence),0)) + signed_number(13, 0)
                + signed_number(14, 0) + signed_number(15, stars) + blob(16, star_info) + number(17, 3*(awake+1))
                + number(19,count) + number(20,STAR_COSTS[stars]) + number(21,0) + blob(22,training)
                + blob(29, skills))

    def formation(self, state, roster):
        index = state.get('active_team', 0)
        team = state.get('teams', {}).get(str(index))
        if team is None:
            # Existing accounts only had one layout. Keep all valid placements.
            legacy = state.get('formation', {}).get('slots', {}) if index == 0 else {}
            slots = {}
            for seq, _, _, default in roster:
                if default is None or len(slots)>=4:
                    continue
                loc = legacy.get(str(seq), default)
                if type(loc) is not int or not 0 <= loc <= 8 or loc in slots.values():
                    loc = next(i for i in range(9) if i not in slots.values())
                slots[str(seq)] = loc
            team = {'slots': slots, 'keys': [r[0] for r in roster if str(r[0]) in slots]}
        slots, keys = team['slots'], team['keys']
        if ('0' not in slots or not set(slots) <= {str(r[0]) for r in roster}
                or not all(type(v) is int and 0 <= v <= 8 for v in slots.values())
                or len(set(slots.values())) != len(slots) or len(slots) > 4
                or len(keys) != len(slots) or {str(k) for k in keys} != set(slots)):
            raise ValueError('Formação local inválida. A última gravação foi preservada.')
        return team

    @staticmethod
    def hotkeys(team):
        # The key order is independent of the nine map cells.
        keys = team['keys'] + [-1] * (5 - len(team['keys']))
        return b''.join(number(tag, seq) for tag, seq in enumerate(keys, 1))

    def formation_info(self, kind, state=None, roster=None):
        state = self.world() if state is None else state
        roster = self.roster() if roster is None else roster
        team = self.formation(state, roster)
        arranges = b''
        power = 0
        for record in roster:
            seq, ninja_id, level, _ = record
            if str(seq) not in team['slots']:
                continue
            slot = team['slots'][str(seq)]
            ninja_id = self.effective_role(record,state)
            stars = self.star_index(record,state)
            stats, individual = self.attributes(record, state)
            hp = stats[0]
            power += individual
            arrange = (number(1, seq) + signed_number(2, slot)
                       + signed_number(3, ninja_id) + signed_number(4, hp)
                       + signed_number(5, hp) + signed_number(6, team['keys'].index(seq))
                       + signed_number(7, stars) + signed_number(8, level))
            arranges += blob(4, arrange)
        return (number(1, kind) + number(2, 1) + number(3, 1) + arranges
                + blob(5, self.hotkeys(team)) + number(6, len(team['slots']))
                + number(7, 4) + number(8, 4) + signed_number(9, power))

    def change_formation(self, command, request):
        from equipment import distribute
        with self.update_world() as (state, db):
            roster = self.roster()
            if command == SWITCH_TEAM:
                index = request.get(1)
                if type(index) is not int or not 0 <= index < 8:
                    raise ValueError('Equipe local inválida.')
                state['active_team'] = index
                target=self.formation(state,roster)
                state['reserve']=[n for n in state.get('reserve',[]) if n not in target['keys']]
                distribute(self,state,target)
                return status()
            team = self.formation(state, roster)
            slots, keys = team['slots'], team['keys']
            state.setdefault('teams', {})[str(state.get('active_team', 0))] = team
            if command == SWAP_HOTKEY:
                source, dest = request.get(2), request.get(3)
                if (request.get(1) != 0 or any(type(k) is not int or not 0 <= k < len(keys)
                                              for k in (source, dest))):
                    raise ValueError('Escolha dois atalhos de ninjas ativos.')
                keys[source], keys[dest] = keys[dest], keys[source]
                distribute(self,state,team)
                return status() + blob(2, self.hotkeys(team))
            op, seq, kind = request.get(1), request.get(2), request.get(3)
            if kind != 0 or op not in (0, 1) or seq not in {r[0] for r in roster}:
                raise ValueError('Operação ou ninja inválido para esta formação.')
            key = str(seq)
            if op == 1:
                if seq == 0 or key not in slots:
                    raise ValueError('O principal permanece na equipe. Selecione um acompanhante ativo.')
                del slots[key]
                keys.remove(seq)
            else:
                raw = request.get(4)
                if type(raw) is not int or not 0 <= raw <= 16 or raw & 1:
                    raise ValueError('Escolha uma das nove casas da formação.')
                loc = raw >> 1  # ProtoOperateFormationNinjaRequest.location is SINT32.
                occupant = next((k for k, v in slots.items() if v == loc), None)
                if occupant is not None and occupant != key:
                    if key in slots:
                        slots[occupant] = slots[key]
                    elif occupant != '0':
                        del slots[occupant]
                        keys[keys.index(int(occupant))] = seq
                    else:
                        raise ValueError('O ninja principal não pode sair da equipe.')
                if seq not in keys and len(keys)>=4:
                    raise ValueError('Escolha uma das quatro posições ocupadas para substituir.')
                state['reserve']=[n for n in state.get('reserve',[]) if n!=seq]
                slots[key] = loc
                if seq not in keys:
                    keys.append(seq)
            distribute(self,state,team)
            updated = self.formation_info(kind, state, roster)
            return status() + blob(2, updated) + signed_number(3, 0) + signed_number(4, 0)

    def transfer_role(self, cmd, request):
        if self.world()['level'] < 60:
            raise ValueError('A troca de classe exige nível 60.')
        if cmd == GET_CLASSES:
            category = self.character()[1]
            options = b''.join(blob(2, number(1, i) + number(2, i + 1) + number(3, 1) + number(4, 60))
                               for i in range(5))
            return status() + options + number(3, category - 1) + number(4, 0) + number(5, 0) + number(6, 1)
        index = request.get(1)
        if type(index) is not int or not 0 <= index < 5 or request.get(2, 0) != 0:
            raise ValueError('Escolha uma das cinco classes gratuitas.')
        with self.update_world() as (state, db):
            if state['level'] < 60:
                raise ValueError('A troca de classe exige nível 60.')
            self.ninja_definition(MAIN_IDS[index])
            self.talent_page(MAIN_IDS[index], state)
            db.execute('UPDATE character SET category=? WHERE id=1', (index + 1,))
        return status()

    def save_talents(self, payload):
        pages = fields(payload, repeated=(1,)).get(1, [])
        if len(pages) != 1 or not isinstance(pages[0], bytes):
            raise ValueError('Selecione uma única página de talentos.')
        page = fields(pages[0], repeated=(5,))
        if page.get(1) != 0:
            raise ValueError('Selecione a página de talentos local.')
        from supplies import decode
        existing=self.world().get('talents',{}).get(str(MAIN_IDS[self.character()[1]-1]),{})
        prev=existing.get('pets',[0,0])
        pets=[max(0,decode(page[i])) if i in page else prev[i-6] for i in (6,7)]
        owned=self.world().get('summons',{})
        if any(p>0 and str(p) not in owned for p in pets):
            raise ValueError('Selecione uma invocação adquirida.')
        name = page.get(2, b'Local')
        if not isinstance(name, bytes) or not 1 <= len(name.decode().strip()) <= 24:
            raise ValueError('Nome da página inválido.')
        selected = [page.get(3, 0), page.get(4, 0), 0, 0, 0]
        supplied = set()
        for encoded in page.get(5, []):
            if not isinstance(encoded, bytes):
                raise ValueError('Grupo de talentos inválido.')
            group = fields(encoded)
            i = group.get(1)
            if i not in (0,1,2) or i in supplied:
                raise ValueError('Grupo de talentos inválido ou repetido.')
            supplied.add(i)
            selected[2 + i] = group.get(2)
        with self.update_world() as (state, db):
            category = db.execute('SELECT category FROM character WHERE id=1').fetchone()[0]
            ninja = MAIN_IDS[category - 1]
            raw = page.get(8,existing.get('mask',0)*2)
            if type(raw) is not int or raw % 2 or raw > 40:
                raise ValueError('Seleção de máscara inválida.')
            mask = raw // 2
            if mask:
                cfg = json.loads(Path(__file__).with_name('local_world.json').read_text(encoding='utf-8'))
                masks = xml_file(Path(__file__).parent / cfg['mask_catalog'])
                if not any(r.findtext('id') == str(mask) and r.findtext('ninjaId') == str(ninja) for r in masks):
                    raise ValueError('A máscara não pertence à classe atual.')
            if str(ninja) in state.get('main_builds',{}):
                from clan import choose_in_grid
                choose_in_grid(self,state,ninja,selected,supplied)
                entry=state.setdefault('talents',{}).setdefault(str(ninja),{})
                entry.update(mask=mask,pets=pets)
                return status()
            current = fields(self.talent_page(ninja, state), repeated=(5,))
            for i, row in enumerate([current[3], current[4]] + current[5]):
                choices = fields(row, repeated=(1,))[1]
                index = selected[i]
                if (type(index) is not int or not 0 <= index < len(choices)
                        or ((i < 2 or i - 2 in supplied) and fields(choices[index])[3] > state['level'])):
                    raise ValueError('Esse talento não está liberado neste nível.')
            state.setdefault('talents', {})[str(ninja)] = dict(name=name.decode().strip(), selected=selected, mask=mask,pets=pets)
        return status()

    def talent_page(self, ninja=None, state=None):
        config = json.loads(Path(__file__).with_name('local_world.json').read_text(encoding='utf-8'))
        ninja_id = self.ninja_definition(ninja)['id']
        state = self.world() if state is None else state
        saved = state.get('talents', {}).get(ninja_id, {})
        choices = iter(saved.get('selected', [0] * 5))
        root = xml_file(Path(__file__).parent / config['talent_catalog'])
        row = next((row for row in root if row.findtext('ninjaId') == ninja_id), None)
        if row is None:
            raise ValueError('Talentos do personagem ausentes do catálogo local.')
        level = state['level']

        custom=None
        if ninja_id in state.get('main_builds',{}):
            import clan
            custom=iter(zip(clan.active(self,state,ninja_id),clan.talent_grid(self,state,ninja_id)))
        def group(skills, levels):
            selected = next(choices)
            if custom is not None:
                (skill,unlock),row_ids=next(custom)
                book=clan.options(self)[state['main_builds'][ninja_id]['clan']]
                base=levels[0] if len(set(levels))==1 else 1
                return b''.join(blob(1,number(1,sid)+number(2,int(bool(skill) and skill['id']==sid and level>=unlock))
                                      +number(3,max(base,book[sid]['unlock']))) for sid in row_ids)
            if level < levels[selected]:
                selected = 0
            if len(skills) != len(levels):
                raise ValueError('Catálogo de talentos incompatível com as regras locais.')
            result = b''
            for index, (skill, unlock) in enumerate(zip(skills, levels)):
                info = number(1, int(skill)) + number(2, int(index == selected and level >= unlock)) + number(3, unlock)
                result += blob(1, info)
            return result

        rules = config['local_talent_unlock_levels']
        label=state.get('main_builds',{}).get(ninja_id,{}).get('clan',saved.get('name','Local'))
        page = (number(1, 0) + blob(2, label)
                + blob(3, group([s.text for s in row.findall('specialSkill')], rules['special']))
                + blob(4, group([s.text for s in row.findall('normalSkill')], rules['normal'])))
        skills = [s.text for s in row.findall('skill')]
        if len(skills) != 12:
            raise ValueError('O catálogo local deve ter três grupos de quatro talentos.')
        for index, unlock in enumerate(rules['passive']):
            page += blob(5, group(skills[index * 4:index * 4 + 4], [unlock] * 4))
        pets=saved.get('pets',[0,0])
        for j,pet in enumerate(pets):
            if pet>0:
                row=self.supplies.table('SummonMonster')[pet]
                values=row.findall('majorSkill')
                if j==0:
                    values=row.findall('majorKathaSkill')
                category=self.character()[1]
                value=values[category-1].text if len(values)>=category else None
                if value and value.isdecimal():
                    page+=signed_number(j+6,int(value))
        return page + signed_number(8,state.get('aid',0)) + signed_number(9,saved.get('mask',0))

    def active_task(self, state):
        if not state.get('patrol_started'):
            return None
        route = self.world_data().patrol()
        if state.get('intro_route'):
            route = self.world_data().introductions() + route
        history = state.get('task_history', [])
        pending = [q for q in route if q['id'] not in history]
        current = state.get('task_ready') or state.get('story_started')
        return next((q for q in pending if q['id'] == current), pending[0] if pending else None)

    def enable_intro(self):
        self.world_data().introductions()
        with self.update_world() as (state, _):
            if not state.get('patrol_started'):
                raise ValueError('Ative o kit inicial primeiro.')
            if state.get('intro_route'):
                return False
            state['intro_route'] = True
            return True

    @staticmethod
    def task_info(task, state):
        if 'npc' in task:
            # With no condition the client can route directly to commitNpcId.
            return (number(1,task['id']) + number(2,task['kind']) + number(3,2)
                    + number(4,1) + number(7,1))
        done = int(bool(state.get('cleared',{}).get(str(task['dungeon']))) if 'dungeon' in task
                   else state.get('task_ready') == task['id'])
        # TaskStateDef.RECEIVED/COMMIT_ABLE and TaskConditionStateDef.UNFINISH/FINISHED.
        condition = number(1,1) + number(2,2 if 'dungeon' in task else 6) + number(3,done) + number(4,done)
        return (number(1, task['id']) + number(2, task['kind']) + number(3, 1 + done)
                + number(4, 1) + blob(5,condition) + number(7,done))

    def earn(self, state, xp, money):
        key = 'upgradeExp' + self.ninja_definition()['levelType']
        state['money'] += money
        from journey import xp as boosted
        state['exp'] += boosted(xp)
        while True:
            threshold = self.level_definition(state['level'])[key]
            if threshold <= 0 or state['level'] + 1 not in self._levels:
                state['exp'] = min(state['exp'], max(0, threshold - 1))
                return
            if state['exp'] < threshold:
                return
            state['exp'] -= threshold
            state['level'] += 1

    def task_action(self, command, request, session, *, expedition=False):
        with self.update_world() as (state, db):
            task = self.active_task(state)
            if not task:
                raise ValueError('Nenhuma missão de exploração ativa.')
            if command == CLAIM_TASK:
                if request.get(1) != task['id']:
                    raise ValueError('Esta missão não está ativa ou já foi entregue.')
                if 'dungeon' in task:
                    if not state.get('cleared',{}).get(str(task['dungeon'])):
                        raise ValueError('Abra Fases, conclua o combate e o diálogo final para receber a missão.')
                elif 'npc' in task:
                    x, y = task['point']
                    if not expedition and (state['scene'] != task['scene']
                            or (state['x']-x)**2 + (state['y']-y)**2 > task['radius']**2):
                        raise ValueError('Aproxime-se do NPC indicado na missão para entregá-la.')
                elif state.get('task_ready') != task['id']:
                    raise ValueError('Missão pendente ou recompensa já recebida.')
                state.setdefault('task_history', []).append(task['id'])
                from hall import progress
                progress(state,'quests')
                state.pop('task_ready', None)
                state.pop('story_started', None)
                self.earn(state, task['xp'], task['money'])
                from chapter import task_loot
                if task_loot(self,state,task):
                    session['changed_bag']=True
                if task['id']==10006:
                    from guild import announcement
                    announcement(session,'Inscrição Ninja · 60 fragmentos do Naruto. Veja em Ninjas → Desenvolver.')
                following = self.active_task(state)
                return status() + (blob(3, self.task_info(following,state)) if following else b'')
            if 'trigger' not in task or (not expedition and state['scene'] != task['scene']) or request.get(1) != task['trigger']:
                raise ValueError('O ponto de missão não pertence à cena atual.')
            if command in (TASK_TRIGGER, STORY_BEGIN):
                # Movement saves the final path point. A trigger can interrupt a
                # longer path inside its radius, before the stored destination.
                pos = (state['x'],state['y'])
                if not expedition and sum((a-b)**2 for a,b in zip(pos,task['point'])) > task['radius']**2:
                    raise ValueError('Aproxime-se do objetivo da missão.')
                state['story_started'] = task['id']
            elif state.get('story_started') != task['id']:
                raise ValueError('Entre primeiro na área da missão.')
            else:
                state['task_ready'] = task['id']
            return status()

    def summon_definitions(self):
        if self._summons is None:
            cfg = json.loads(Path(__file__).with_name('local_world.json').read_text('utf-8'))
            result = {}
            for row in xml_file(Path(__file__).parent / cfg['summon_catalog']):
                monster = int(row.findtext('id'))
                stats = tuple(int(row.findtext(k) or 0) for k in
                              ('baseLife','baseAttack','baseDefense','baseNinjaAttack','baseResist'))
                result[monster] = dict(name=row.findtext('name'), level=int(row.findtext('openLevel') or 0),
                                       stats=stats)
            self._summons = result
        return self._summons

    def capture_budget(self,state, monster):
        if self.content.get('freePlay'):
            return 999,999
        # Local daily rules, UTC day. Reconnecting never resets the counters.
        used = state.get('capture', {})
        if used.get('day') != int(time.time()) // 86400:
            used = {}
        remaining = max(0, 10 - used.get('total',0))
        return remaining, min(remaining, max(0, 3 - used.get(str(monster),0)))

    def summon_info(self, state, monster):
        info = self.summon_definitions().get(monster)
        if not info:
            raise ValueError('Invocação ausente no catálogo.')
        index = state.get('summons',{}).get(str(monster),0)
        stats = b''.join(signed_number(i,v) for i,v in enumerate(info['stats'],1))
        entry=self.supplies.table('SummonMonster').get(monster)
        values=entry.findall('majorKathaSkill') if index and entry is not None else []
        special=int(values[self.character()[1]-1].text or 0) if len(values)>=5 else 0
        return (signed_number(1,monster) + signed_number(2,int(index != 0)) + signed_number(3,index)
                + signed_number(4,self.capture_budget(state,monster)[1]) + blob(5,stats)
                + signed_number(6,int(monster in state.get('contracts',{}).values()))
                + signed_number(7,0) + number(8,3 if special else 1) + signed_number(9,special))

    def capture_target(self, state, monster):
        definition = self.summon_definitions().get(monster)
        if not definition:
            raise ValueError('Invocação desconhecida.')
        menu = f'openui,39,{monster}'
        for npc in self.world_data().npcs(state['scene']):
            if npc.get('npcType') != '6' or menu not in (npc.get(f'menuParam{i}') for i in (1,2,3)):
                continue
            x, y = map(int,npc['destPixelPoint'].split(','))
            if (state['x']-x)**2 + (state['y']-y)**2 <= 320**2:
                return definition, int(npc['roleId'])
        raise ValueError('Aproxime-se da invocação no mapa.')

    def open_capture(self, monster, session):
        session.pop('capture_target',None)
        state = self.world()
        info, _ = self.capture_target(state,monster)
        total, individual = self.capture_budget(state,monster)
        session['capture_target'] = (monster,state['scene'],time.monotonic())
        return (status() + number(2,info['level']) + number(3,10) + number(4,total)
                + number(5,3) + number(6,individual))

    def notifications(self, frame, session):
        if not session.get('authenticated'):
            return []
        command = struct.unpack_from('>I', frame, 6)[0]
        if session.get('creator_queue') and not session.get('pve'):
            from creator_dialog import collect
            collect(self,session)
        if command in (PING,HELLO) and session.get('pve'):
            self.native.check_pending(self,session)
        if session.get('in_world') and getattr(self,'menu_requests',None) and not self.menu_requests.empty():
            from luna_menu import process
            process(self,session)
        events = session.pop("native_events",[])
        if self.account and session.get('in_world') and getattr(self.account,'guild_changed',False):
            from guild import notify
            self.account.guild_changed=False
            g = getattr(self.account,'guild',None)
            if isinstance(g,dict) and (g.get('group') or g.get('me')):
                try:
                    events.append(notify(g))
                except Exception:
                    pass
        if self.account and session.get('in_world') and (command in (PING,HELLO,MOVE,CHAT) or getattr(self.account,'messages',None)):
            events.extend((198402,item) for item in self.account.inbox(self.world()['scene']))
        revision = self.battles.reward_revision
        if revision and session.get('battle_revision') != revision:
            session.update(battle_revision=revision,changed_player=True,task_updated=True)
        if session.get('in_world') and not session.get('journey_checked') and not session.get('pve'):
            from journey import PRIZES,catch_up
            w=self.world()
            if w.get('pending_task_loot') or set(w.get('task_history',())).intersection(PRIZES).difference(w.get('journey_awards_v2',())):
                with self.update_world() as (w,_):
                    if catch_up(w):
                        session['changed_bag']=True
            session['journey_checked']=True
        if session.get('in_world') and not session.get('pve') and self.welcome_notice.is_set():
            from village import WELCOME_NINJA
            self.welcome_notice.clear()
            session['changed_bag']=True
            session.setdefault('recruits',[]).extend(row[0] for row in self.roster() if row[1]==WELCOME_NINJA)
        if session.pop('changed_bag', False):
            events.append((BAG_CHANGED, blob(1, self.bag(self.world())) + number(2, 1)))
        new=set(session.pop('recruits',[]))
        if new:
            for row in self.roster():
                if row[0] in new:
                    events.append((NINJA_CHANGED,blob(1,self.ninja_info(row))))
        refreshed=session.pop('refresh_gear',None)
        if refreshed:
            state=self.world()
            for row in self.roster():
                if row[0] in refreshed:
                    events.append((NINJA_CHANGED,blob(1,self.ninja_info(row,state))))
        seq = session.pop('changed_ninja', None)
        if seq is not None:
            record = next(r for r in self.roster() if r[0] == seq)
            events.append((NINJA_CHANGED, blob(1, self.ninja_info(record))))
        if self.account and getattr(self.account,'wallet_changed',None) and self.account.wallet_changed.is_set():
            self.account.wallet_changed.clear()
            session['changed_player']=True
        if session.pop('changed_player', False):
            info = fields(self.player_info())
            payload = (number(2,info[17]) + number(3, info[14]) + number(4,info[12]) + number(5,info[11])
                       + number(6,info[10]) + number(7,info[7]) + number(11,info[15])
                       + number(8,info[9]) + number(9,info[8]) + number(15,info[21])
                       + number(16,info[22]) + number(17,info[24]) + number(21,info[29])
                       + number(24,info[32]) + number(25,info[33]))
            events.append((UPDATE_SELF, payload))
            last=session.get('luna_level_notice',info[10])
            session['luna_level_notice']=info[10]
            if session.get('in_world') and last<3<=info[10]:
                events.append((HUD_NOTIFY,number(1,1)+blob(2,number(1,26)+number(2,0)+number(3,1))))
            if session.get('in_world') and last//10<min(10,info[10]//10):
                from guild import announcement
                announcement(session,'Marco de nível alcançado. Digite /progresso resgatar para receber seu prêmio.')
        if session.pop('task_updated', False):
            state = self.world()
            task = self.active_task(state)
            if task:
                if session.pop('replace_mission',False):
                    events.append((197389,number(1,1)+blob(2,self.task_info(task,state))))
                else:
                    events.append((TASK_UPDATE, blob(1,self.task_info(task,state))))
        if command in (GET_NPC_LOCATION,GET_PLAYER_VIEW) and not session.get('hud_sent'):
            body = number(1,1)
            for kind in self.hud_types():
                body += blob(2, number(1,kind) + number(2,0) + number(3,1))
            events.append((HUD_NOTIFY, body))
            session['hud_sent'] = True
            current=self.world()
            session['luna_level_notice']=current['level']
            if self.account and self.content.get('liveParty')==1:
                from guild import announcement
                announcement(session,'/jogadores lista os personagens do S1. Use /online para localizar outros jogadores. No mesmo mapa, use /dupla Nome e /dupla aceitar para enfrentar o Guardião.')
            if getattr(self,'gear_pending',None) and not current.get('luna_welcome_gear'):
                from guild import announcement
                announcement(session,self.gear_pending+' Entre novamente para receber as peças restantes.')
            if current['level']==1:
                from guild import announcement
                from village import launcher_ready
                if launcher_ready(current):
                    announcement(session,'Nível 1 · Consulte /pacote e /progresso no chat.')
                elif self.creator_enabled:
                    announcement(session,'Nível 1 · Use Prêmio inicial em Eventos Limitados para liberar Itachi Oriental e 200 pacotes.')
        # OVER precedes the results screen. Only the map can restore its shortcuts.
        current_fight=session.get('pve')
        self.battle_hud=current_fight.hud() if hasattr(current_fight,'hud') else None
        if session.get('hud_sent'):
            if session.get('pve') or session.get('income') or session.get('pending_finish'):
                self.map_controls = False
            elif command in (GET_PLAYER_VIEW, GET_NPC_LOCATION, MOVE):
                self.map_controls = True
        if self.presence and session.get('in_world') and not session.get('pve') and (
                command in (PING, HELLO, MOVE) or getattr(self.presence,'changed',None) and self.presence.changed.is_set()):
            scene = self.world()['scene']
            changes = self.presence.update(session, scene)
            if getattr(self.presence,'bulletins',None):
                from presence import messages
                events.extend((198402,item) for item in messages(self.presence))
            if changes:
                events.append((196612, b''.join(blob(1, p) for p in changes) + number(3, scene)))
        if session.pop('show_finish',False) and session.get('income'):
            events.append((self.native.FINISH,self.native.receipt_body(session['income'])))
        packets = []
        for event, payload in events:
            header = bytearray(frame[:38])
            struct.pack_into('>IIII', header, 2, len(payload), event, 0, 3)
            packets.append(bytes(header) + payload)
        return packets

    def reply(self, frame, session):
        import guild,garden
        command, index = struct.unpack_from('>II', frame, 6)
        uid = struct.unpack_from('>I', frame, 26)[0]
        request = {} if command == MOVE else fields(frame[38:])
        if command == PT_LOGIN:
            token = request.get(1, b'')
            session['authenticated'] = uid == 1 and isinstance(token, bytes) and secrets.compare_digest(token, self.token.encode())
            body = status(0 if session['authenticated'] else -1, '' if session['authenticated'] else 'Sessão local inválida.') + number(2, int(time.time()))
        elif not session.get('authenticated'):
            body = status(-1, 'Autentique a sessão local primeiro.')
        elif command == ENCRYPT_LIST:
            body = status() + number(2, 0)
        elif command == ACCOUNT_STATUS:
            body = status() + b''.join(number(field, 0) for field in range(2, 7))
        elif command == SYS_REPORT:
            body = b''
        elif command == RECOMMEND_NAME:
            body = blob(1, 'JogadorLocal')
        elif command == HELLO:
            body = number(1, int(time.time()))
        elif command == HONOR_SETTINGS:
            body = status() + blob(2, number(1, 0) + number(2, 0))
        elif command == PING:
            body = status()
        elif command == GET_HUD:
            kind = request.get(1, 0)
            body = status() + blob(2, number(1, kind) + number(2, 0 if kind in self.hud_types() else 2) + number(3, 1))
        elif command == 1048960:  # WELFARE_ANNOUNCEMENT_CHECKED
            body=status()
        elif command in (LIMIT_EVENTS, MONTHLY_EVENT,1056881,1056882,1057049,1057050,198657,198658,198659,198660,198662,198663,198665,198666,250626,197649):
            from village import handle
            try:
                body=handle(self,command,request,session)
            except (ValueError,KeyError,TypeError) as error:
                body=status(-1,str(error)[:140])
        elif command == GET_MAIL:
            body = status() + number(4, 0)
        elif command == GET_NINJA_PACKAGE:
            body = status() + blob(2, self.ninja_package())
        elif command == GET_NINJA_INFO:
            sequences = fields(frame[38:], repeated=(1,)).get(1, [])
            owned = {record[0]: record for record in self.roster()}
            if len(sequences) > 4 or any(type(seq) is not int or seq not in owned for seq in sequences):
                body = status(-1, 'A consulta contém um ninja ausente do elenco local.')
            else:
                body = (status() + b''.join(blob(2, self.ninja_info(owned[seq])) for seq in sequences)
                        + number(3, self.world().get('items',{}).get('10600009',0)))
        elif command in (GET_EAT_EXP_INFO, GET_EAT_COST, EAT_EXP, BUY_ITEM):
            try:
                body = self.buy(request) if command == BUY_ITEM else self.feeding(command, request)
                if command==BUY_ITEM and request.get(1) in SHOP_PRICES:
                    session['changed_player']=True
                if command in (EAT_EXP, BUY_ITEM):
                    session['changed_bag'] = True
                    if command == EAT_EXP:
                        session['changed_ninja'] = request[3]
                        session['changed_player'] = True
            except (ValueError,OSError) as error:
                body = status(-1, str(error)[:140])
        elif command in (202500,202501):
            try:
                body=self.full_training(command,request,session)
            except ValueError as error:
                body=status(-1,str(error))
        elif command in (AWAKEN_NINJA, UPGRADE_NINJA_STAR, STRENGTHEN_NINJA):
            try:
                body = self.develop(command,request)
                session['changed_ninja'] = request[1]
                session['changed_player'] = True
                if command != AWAKEN_NINJA:
                    session['changed_bag'] = True
            except ValueError as error:
                body = status(-1,str(error))
        elif command in (262128,262129):
            from luna_menu import store
            try:
                body=store(self,session,command,request)
            except (ValueError,OSError) as error:
                body=status(-1,str(error)[:120])
        elif command == GET_SHOP:
            body = status()
            for i, item in enumerate(SHOP_ITEMS, 1):
                body += blob(2, number(1, item) + number(2, SHOP_PRICES[item]) + number(3, SHOP_PRICES[item])
                             + number(4, 0) + number(5, 1) + number(6, i))
        elif command in garden.COMMANDS:
            try:
                body=garden.handle(self,session,command,request)
            except (OSError,ValueError) as error:
                body=status(-1,str(error)[:120])
        elif command in guild.COMMANDS:
            try:
                body=guild.handle(self,command,request,session)
            except (OSError,ValueError,TypeError) as error:
                body=status(-1,str(error)[:120])
        elif command == CHAT:
            try:
                if not self.account:
                    raise ValueError('O chat requer uma conta online do Luna.')
                if not guild.slash(self,request,session):
                    self.account.send_text(request,self.world()['scene'])
                body = status()
            except (ValueError,OSError,UnicodeError) as error:
                body = status(-1,str(error)[:100])
        elif command in (GET_TACTICS, GET_WOLF_TACTICS):
            # Both replies are necessary for TacticProtocolExecuter.finishQueryCmd.
            # This profile owns no strategies yet; no active index is selected.
            body = status() + signed_number(2, -1)
        elif command == GET_NINJA_STORAGE:
            try:
                body=status()+blob(2,self.ninja_package(True,request))
            except ValueError as error:
                body=status(-1,str(error))
        elif command in (GET_CLASSES, CHANGE_CLASS, SET_TALENTS):
            try:
                if command==GET_CLASSES and self.creator_enabled and not session.get('pve'):
                    from creator_dialog import setup
                    setup(self,session)
                body = (self.save_talents(frame[38:]) if command == SET_TALENTS
                        else self.transfer_role(command, request))
                if command in (CHANGE_CLASS,SET_TALENTS):
                    session.update(changed_player=True,changed_ninja=0)
            except ValueError as error:
                body = status(-1, str(error))
        elif command == GET_TALENT_PAGES:
            body = status() + blob(2, self.talent_page()) + number(3, 0)
        elif command == 196647:  # USE_ITEM / ProtoUseItemReq
            from packs import recruit_with_fragments
            try:
                body=recruit_with_fragments(self,session,frame[38:])
            except (ValueError,KeyError,TypeError) as error:
                body=status(-1,str(error)[:140])
        elif command == GET_STRENGTHEN_LIST:
            from packs import recruit_cost,recruits
            state=self.world()
            roster=self.roster()
            collection=b''.join(blob(1,number(1,1)+blob(2,self.ninja_info(record,state))) for record in roster)
            owned={record[1] for record in roster}
            fragments=state.get('fragments',{})
            for card,role in recruits(self).items():
                if role in owned:
                    continue
                cost=recruit_cost(self,card)
                if not cost:
                    continue
                entry=number(1,role)+number(2,card)+number(3,fragments.get(str(card),0))+number(4,cost)
                collection+=blob(1,number(1,0)+blob(3,entry))
            body=status()+blob(2,collection)
        elif command == GET_TRANSFIGURATION:
            from village import transformation
            body=transformation(self.world())
        elif command == GET_NINJA_TROOP:
            # NinjaSystemWindow waits for this command before rendering its tabs.
            package = self.ninja_package()
            body = (status() + blob(2, package) + blob(3, self.ninja_package(True))
                    + blob(4, self.formation_info(0))
                    + signed_number(5, 0) + signed_number(7, 0) + signed_number(8, 0))
        elif command == GET_FORMATION:
            state = self.world()
            active = state.get('active_team', 0)
            name = 'Local' if active == 0 else f'Equipe {active + 1}'
            body = (status() + blob(2, self.formation_info(request.get(1, 0), state))
                    + number(3, active) + blob(4, name))
        elif command in (NINJA_OPERATE_FORMATION, SWAP_HOTKEY, SWITCH_TEAM, CARRY_NINJA, TAKE_BACK_NINJA):
            try:
                before=self.world()
                if session.get('pve'):
                    raise ValueError('Termine o combate antes de mudar a equipe.')
                body = (self.move_reserve(command,request) if command in (CARRY_NINJA,TAKE_BACK_NINJA)
                        else self.change_formation(command,request))
                after=self.world()
                session['changed_player'] = True
                if before.get('gear_bag',{})!=after.get('gear_bag',{}):
                    session['changed_bag']=True
                if before.get('reserve')!=after.get('reserve'):
                    session.setdefault('refresh_gear',set()).update(set(before.get('reserve',[]))^set(after.get('reserve',[])))
                for key in after.get('gear',{}):
                    if any(before.get(field,{}).get(key)!=after.get(field,{}).get(key) for field in ('gear','gear_ids')):
                        session.setdefault('refresh_gear',set()).add(int(key))
            except ValueError as error:
                body = status(-1, str(error))
        elif command == CMD_NINJA_PROPS_GET_PROPS_LIST:
            body = status() + blob(2, number(1,1))*10
        elif command == 197169:
            try:
                body=self.choose_aid(request)
                session.update(changed_player=True,changed_ninja=0)
            except (ValueError,TypeError) as error:
                body=status(-1,str(error))
        elif command == GET_AID:
            body = self.aid_info()
        elif command == SPRING_TALK:
            body = status(-999)
        elif command in self.benefits.COMMANDS:
            try:
                body=self.benefits.handle(self,command,request,session)
            except (ValueError,KeyError,TypeError,OSError) as error:
                body=status(-1,str(error)[:140])
        elif command == GET_PROGRESS:
            body = status(-1, 'O resumo de progresso ainda não está disponível.')
        elif command in (GET_SCENE_TELEPORT_INFO, USE_SCENE_TELEPORT):
            # Local travel is free. Report one available trip, no fictitious items.
            times = number(1, 0) + number(2, 1) + number(3, 0)
            if command == GET_SCENE_TELEPORT_INFO:
                body = status() + blob(2, times)
            else:
                try:
                    with self.update_world() as (state, _):
                        scene = request.get(1)
                        x, y = self.world_data().teleport(scene, state['level'])
                        state.update(scene=scene, x=x, y=y)
                        loc = number(1, scene) + number(2, x) + number(3, y) + number(4, state['direction'])
                        body = status() + blob(2, loc) + blob(3, times)
                except ValueError as error:
                    body = status(-1, str(error))
        elif command == GET_TITLES:
            body = status() + number(2, 0)
        elif command == GET_PROMOTION:
            # PromoteModel.prevStart looks up grade * 100. First catalog ID is 100.
            attr = signed_number(4,1) + signed_number(11,1)
            body = status() + signed_number(2,0) + signed_number(3,100) + blob(4,attr)
        elif command in (GET_RANK, GET_NINJA_COUNT_RANK, GET_ARENA_RANK, GET_BOSS_RANK,
                         GET_DUNGEON_RANK, GET_TEST_RANK, GET_FLOWER_RANK, GET_TOWER_RANK):
            body = self.ranking(command,request)
        elif command == GET_RANK_TOP3:
            body = status() + number(2, 0) + number(3, 0)
        elif command in (CHANGE_SCENE, GO_HOME):
            try:
                if session.get('pve'):
                    raise ValueError('Termine a luta ou recue antes de viajar.')
                if command == CHANGE_SCENE:
                    if request.get(1) != 1 or type(request.get(2)) is not int:
                        raise ValueError('Informe um portal válido para mudar de cena.')
                    state = self.relocate(request[2])
                    body = status() + number(2, state['scene']) + blob(3, number(1, state['x']) + number(2, state['y']))
                else:
                    state = self.relocate(session=session)
                    body = status() + blob(2, number(1, state['scene']) + number(2, state['x'])
                                           + number(3, state['y']) + number(4, state['direction']))
            except ValueError as error:
                body = status(-1, str(error))
        elif command == MOVE:
            try:
                if self.move(frame[38:]):
                    session['task_updated'] = True
                if self.world().get('dungeon',{}).get('id')==2001:
                    self.native.collect_rabbit(self,session)
                body = status()
            except ValueError as error:
                body = status(-1, str(error))
        elif command == FIGHT_RECONNECT:
            # Startup LogicExecuter treats -8037 as no battle to reconnect.
            # Success would start RequestReFightCommand even without an address.
            body = status(-8037)
        elif command == GET_USER_INFO:
            body = status() + blob(2, self.player_info()) if self.character() else status(-14001)
        elif command == 217090:
            from presence import inspect_actor
            try:
                body=inspect_actor(self,session,request)
            except (ValueError,TypeError,KeyError) as error:
                body=status(-1,str(error)[:100])
        elif command == GET_PLAYER_VIEW:
            scene = self.world()['scene']
            body = status()
            session['in_world'] = True
            if self.presence:
                body += b''.join(blob(2, p) for p in self.presence.update(session, scene, initial=True))
            body += number(5, scene)
        elif command == GET_NPC_LOCATION:
            state = self.world()
            instance=state.get('dungeon',{})
            if instance and not instance.get('won') and not session.get('pve') and not session.get('arena_attempted'):
                from guild import announcement
                phase=self.native.district(self,instance['id'])
                if phase.get('collect'):
                    announcement(session,'Aproxime-se de três coelhos brancos para capturá-los.')
                elif phase.get('direct') and not phase.get('npc'):
                    fight=self.native.begin(self,session,{1:18 if phase['elite'] else 17})
                    session.setdefault('native_events',[]).append((196632,blob(1,fields(fight)[2])+number(2,0)
                        +signed_number(3,1)+signed_number(4,1)+number(5,1)+number(6,1)))
                    session['arena_attempted']=True
            body = status() + number(3, state['scene'])
            for portal in self.world_data().scene_portals(state['scene'], state['level']):
                point = number(1, portal['location_x']) + number(2, portal['location_y'])
                npc = number(1, portal['id']) + number(2, 5) + blob(3, point) + number(4, 1)
                body += blob(2, npc)
            if state.get('dungeon'):
                # Two bridge maps contain plot triggers only. Start their local
                # squad once the client has entered and asked for this scene.
                inst=state['dungeon']
                if (inst['id'] in (2053,2002) and not inst.get('won') and not session.get('pve')
                        and state['scene']==self.battles.catalog()[inst['id']]['scene']):
                    answer=self.native.begin(self,session,{1:17})
                    payload=blob(1,fields(answer)[2])+number(2,0)+signed_number(3,1)+signed_number(4,1)+number(5,1)+number(6,1)
                    session.setdefault('native_events',[]).append((196632,payload))
                for row in self.native.npcs(self,state):
                    x,y=map(int,row['destPixelPoint'].split(','))
                    npc=(number(1,int(row['id']))+number(2,int(row['npcType']))+blob(3,self.native.point(x,y))
                         +number(4,1)+number(5,int(row['listId']))+number(6,0))
                    body+=blob(2,npc)
            elif state.get('patrol_started'):
                task = self.active_task(state)
                if task and 'npc' in task and task['scene'] == state['scene']:
                    x, y = task['point']
                    point = number(1,x) + number(2,y)
                    body += blob(2, number(1,task['npc']) + number(2,6) + blob(3,point)
                                 + number(4,1) + number(5,task['list_id']) + number(6,0))
                for npc_id, (list_id, (x, y), _, _) in self.world_data().enemies(state['scene']).items():
                    point = number(1, x) + number(2, y)
                    npc = (number(1, npc_id) + number(2, 2) + blob(3, point)
                           + number(4, 1) + number(5, list_id) + number(6, 0))
                    body += blob(2, npc)
        elif command == GET_BAG:
            kinds = fields(frame[38:], repeated=(1,)).get(1, [1])
            if not all(type(k) is int and 1 <= k <= 17 for k in kinds):
                body = status(-1, 'Tipo de mochila inválido.')
            else:
                if 2 in kinds and 10 not in kinds:
                    kinds.append(10)
                body = status() + blob(2, self.bag(self.world())) + b''.join(number(3,k) for k in kinds)
        elif command in (GET_FRIENDS,458755,458759):
            from presence import contacts
            try:
                body=contacts(self,command,request,session)
            except (ValueError,TypeError) as error:
                body=status(-1,str(error))
        elif command == GET_TASKS:
            state = self.world()
            task = self.active_task(state)
            body = status() + (blob(2, self.task_info(task,state)) if task else b'') + blob(3, b'')
        elif command == RECEIVE_TASK:
            # The route already owns the next task. A retry must never award it twice.
            state = self.world()
            task = self.active_task(state)
            wanted = request.get(1)
            allowed = {task['id']} if task else set()
            if task and state.get('intro_route') and state.get('task_history'):
                # The client also asks to receive the XML nextId. Return the
                # local route's actual successor without crediting omitted stages.
                last = state['task_history'][-1]
                route = self.world_data().introductions() + self.world_data().patrol()
                allowed.update(q['next_id'] for q in route if q['id'] == last and q['next_id'])
            if type(wanted) is int and wanted in allowed:
                body = status() + blob(2,self.task_info(task,state))
            else:
                current = task['id'] if task else 'nenhuma'
                body = status(-1,f'Missão {wanted if type(wanted) is int else 0} fora da rota. Missão ativa no Luna: {current}.')
        elif command == TASK_HISTORY:
            body = status() + b''.join(number(2,i) for i in self.world().get('task_history', []))
        elif command in (TASK_TRIGGER, STORY_BEGIN, STORY_END, CLAIM_TASK):
            try:
                if command!=CLAIM_TASK and self.world().get('dungeon',{}).get('id') in (2030,2031):
                    from chapter import trigger
                    body=trigger(self,command,request,session)
                else:
                    body = self.task_action(command,request,session)
                if command == STORY_END:
                    session['task_updated'] = True
                if command == CLAIM_TASK:
                    session['changed_player'] = True
            except ValueError as error:
                body = status(-1,str(error))
        elif 261392<=command<=261399:
            import survival
            try:
                if command==survival.CARRY:
                    request=fields(frame[38:],repeated=(1,))
                body=survival.handle(self,command,request,session)
            except (ValueError,KeyError,TypeError) as error:
                body=status(-1,str(error)[:140])
        elif command in self.supply_commands:
            try:
                body=self.supplies.handle(command,request,session)
            except (ValueError,KeyError,OSError,TypeError) as error:
                body=status(-1,str(error)[:140])
        elif command in (OPEN_CAPTURE, GET_SUMMONS, GET_SUMMON):
            try:
                if command == OPEN_CAPTURE:
                    body = self.open_capture(request.get(1), session)
                elif command == GET_SUMMON:
                    body = status() + blob(2,self.summon_info(self.world(),request.get(1)))
                else:
                    state = self.world()
                    owned = b''.join(blob(1,self.summon_info(state,int(k))) for k in state.get('summons',{}))
                    body = status() + blob(2,owned)
            except ValueError as error:
                body = status(-1,str(error))
        elif command in self.exam.COMMANDS:
            try:
                body=self.exam.handle(self,command,request,session)
            except (ValueError,KeyError,TypeError,OSError) as error:
                body=status(-1,str(error)[:140])
        elif command in self.native.COMMANDS:
            try:
                body=self.native.handle(self,command,request,session)
                if command in self.native.ACKS:
                    return b''
            except (ValueError,KeyError,TypeError,OSError) as error:
                body=status(-1,str(error)[:140])
        elif command == DAY_ACTIVITY:
            body = status()
        elif command == GET_RAIDS:
            body = status() + number(2, 1)  # ProtoRaidsType.PROTO_RAIDS_NONE_STATE
        elif command == GET_ACTIVITIES:
            body = status() + blob(2, number(1, 0) + blob(2, '') + number(3, 0))
        elif command == OPEN_ACTIVITIES:
            body = status() + number(4, 0) + blob(5, b'')
        elif command == WISHING_LIGHT:
            body = status() + number(2, 0) + number(3, 0) + number(4, int(time.time()))
        elif command == GET_DUNGEON_LIST:
            state = self.world()
            body = status()
            if state.get('intro_route') or self.content.get('freePlay'):
                for stage in self.battles.catalog().values():
                    count = state.get('cleared',{}).get(str(stage['id']),0)
                    info = number(1,stage['id']) + number(2,0) + number(3,1)
                    if stage['elite']:
                        info += (number(4,count)+number(5,max(3,count+1))+number(6,3 if count else 0)
                                 +number(7,0)+number(8,0)+number(9,0)+number(10,0))
                        body += blob(3,info)
                    else:
                        body += blob(2,info+number(4,3 if count else 0))
            body += number(4,0) + number(5,0)
        elif command == GET_FRIEND_APPLY_LIST:
            # ProtoGetFriendApplicationlistResponse has only retInfo(1) and
            # repeated applicationList(2). An extra field 3 raises #1069 in
            # this client while decoding and leaves the stream on this packet.
            body = status()
        elif command == SKEY_RELIVE:
            body = status()
        elif command == CMD_ZONE_SECONDARY_PASSWORD:
            if request.get(1)==1:
                body=status()+blob(2,secondary_password_info())
            else:
                body=status(-1,'O S1 usa a senha da conta Luna, gerenciada no lançador.')
        elif command == SERVER_CMD_NOTIFY:
            body = status()
        elif command == GET_BLACK_LIST:
            body = status()  # blackList(2) is a repeated message, never a counter.
        elif command == MAP_OBSTACLE:
            try:
                body = self.cross_obstacle(request)
            except ValueError as error:
                body = status(-1, str(error))
        elif command in (852225, 1050723, 1050817, 261382):
            # Stubs seguros para eventos/consultas não implementadas no servidor local.
            # 852225 CMD_GUILD_GVG_MAIN_UI_QUERY
            # 1050723 CMD_ACTIVITY_SUNNER_WATER_QUERY / 261382 CMD_ACTIVITY_SUNNER_WATER_USE
            # 1050817 definição ambígua no cliente (AI_SETTING_QUERY / WEIDUAN_SIGN_IN_AWARD_ONE_KEY)
            if command == 1050723:
                body = status()
            elif command == 261382:
                body = status(-1, 'Evento indisponível no servidor local.')
            else:
                body = status(-1, 'Sistema indisponível no servidor local.')
        elif command==201476:
            state=self.world()
            body=status()+blob(2,b''.join(blob(1,self.ninja_info(rec,state)) for rec in self.roster()
                                         if self.star_index(rec,state)>=2))
        elif command in (CREW_MOOD_GET_UPDATE_INFO,197122,197123,197124,197125,197375):
            from luna_menu import mood
            try:
                body=mood(self,command,request,session)
            except (ValueError,OSError) as error:
                body=status(-1,str(error))
        elif command == LOGIN:
            if self.character():
                body = (status() + number(3, 1) + number(4, self.world()['scene'])
                        + blob(5, self.player_info()) + number(6, 0) + blob(7, secondary_password_info())
                        + number(10, 1) + number(16, 1) + number(61, -10800))
            else:
                body = status(-14001, 'Crie o personagem local primeiro.')
        elif command == GET_ROLE:
            body = status(0 if self.character() else -14001)
        elif command == REGISTER_ROLE:
            try:
                self.register(request)
                body = status()
            except (ValueError, UnicodeError) as error:
                body = status(-1, str(error))
        else:
            return None
        header = bytearray(frame[:38])
        struct.pack_into('>I', header, 2, len(body))
        struct.pack_into('>I', header, 14, 2)
        return bytes(header) + body
