"""Authoritative state for an independent, local development world."""
import hashlib
import hmac
import json
import math
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

APP_ID = 0x424E4F44
SCHEMA_VERSION = 1
DEFAULT_DB = Path(__file__).resolve().parent / 'data' / 'world.sqlite3'
CURRENCIES = ('lingotes', 'cupons', 'ryos', 'lua', 'sol')
SYSTEMS = ('loja', 'eventos', 'vestes', 'correio', 'missoes', 'arena')
MAPS = {'vila': (100, 100), 'floresta': (200, 150), 'campo': (300, 300)}
DIRECTIONS = {'norte': (0,-1), 'sul': (0,1), 'leste': (1,0), 'oeste': (-1,0)}
ITEMS = {'pocao': ('ryos',25), 'traje_teste': ('cupons',10)}


class WorldError(ValueError):
    pass


def finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def digest(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


class World:
    def __init__(self, path=DEFAULT_DB):
        self.path = Path(path).resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._transaction() as db:
            aid = db.execute('PRAGMA application_id').fetchone()[0]
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
            version = db.execute('PRAGMA user_version').fetchone()[0]
            if (aid == 0 and tables) or aid not in (0, APP_ID) or (aid == APP_ID and version != SCHEMA_VERSION):
                raise WorldError('Banco externo ou versao incompativel. Use somente o banco proprio deste modulo.')
            if not tables:
                db.execute(f'PRAGMA application_id={APP_ID}')
                db.execute(f'PRAGMA user_version={SCHEMA_VERSION}')
                db.execute('CREATE TABLE characters (id TEXT PRIMARY KEY, token_hash TEXT NOT NULL, state TEXT NOT NULL)')
                db.execute('CREATE TABLE audit (seq INTEGER PRIMARY KEY, character_id TEXT NOT NULL REFERENCES characters(id), at TEXT NOT NULL, action TEXT NOT NULL, subject TEXT NOT NULL, before_value TEXT NOT NULL, after_value TEXT NOT NULL, reason TEXT NOT NULL)')
            elif tables != {'characters','audit'}:
                raise WorldError('Estrutura do banco incompativel.')

    @contextmanager
    def _transaction(self):
        db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        try:
            db.execute('PRAGMA foreign_keys=ON')
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def _load(db, player_id):
        row = db.execute('SELECT state FROM characters WHERE id=?', (player_id,)).fetchone()
        if row is None:
            raise WorldError('Personagem inexistente.')
        return json.loads(row[0])

    @staticmethod
    def _save(db, player):
        db.execute('UPDATE characters SET state=? WHERE id=?', (json.dumps(player, ensure_ascii=False, allow_nan=False), player['id']))

    @staticmethod
    def _reason(reason):
        if not isinstance(reason,str) or not 1 <= len(reason.strip()) <= 240:
            raise WorldError('Informe um motivo de 1 a 240 caracteres.')
        return reason.strip()

    @staticmethod
    def _record(db, player_id, action, subject, before, after, reason):
        db.execute('INSERT INTO audit(character_id,at,action,subject,before_value,after_value,reason) VALUES (?,?,?,?,?,?,?)',
                   (player_id,datetime.now(timezone.utc).isoformat(),action,subject,json.dumps(before,ensure_ascii=False),json.dumps(after,ensure_ascii=False),reason))

    def create(self, name):
        if not isinstance(name,str) or not 1 <= len(name.strip()) <= 64:
            raise WorldError('Nome invalido (1 a 64 caracteres).')
        token = secrets.token_urlsafe(32)
        player = {'id':secrets.token_hex(8),'name':name.strip(),'balances':dict.fromkeys(CURRENCIES,0),'speed':1.0,'level':1,'map':'vila','x':50.0,'y':50.0,'systems':dict.fromkeys(SYSTEMS,False),'visits':dict.fromkeys(SYSTEMS,0),'inventory':{}}
        with self._transaction() as db:
            db.execute('INSERT INTO characters(id,token_hash,state) VALUES (?,?,?)', (player['id'],digest(token),json.dumps(player,ensure_ascii=False)))
        return {**player,'token':token}

    def authenticate(self, player_id, token):
        if not isinstance(token,str) or len(token) > 256:
            return False
        with self._transaction() as db:
            row = db.execute('SELECT token_hash FROM characters WHERE id=?',(player_id,)).fetchone()
            return row is not None and hmac.compare_digest(row[0],digest(token))

    def get(self, player_id):
        with self._transaction() as db: return self._load(db,player_id)

    def list(self):
        with self._transaction() as db:
            return [json.loads(row[0]) for row in db.execute('SELECT state FROM characters ORDER BY id')]

    def rotate_token(self, player_id, reason):
        reason=self._reason(reason)
        token=secrets.token_urlsafe(32)
        with self._transaction() as db:
            self._load(db,player_id)
            db.execute('UPDATE characters SET token_hash=? WHERE id=?',(digest(token),player_id))
            self._record(db,player_id,'token_rotation','credential',None,None,reason)
        return token

    def _admin(self, player_id, action, subject, reason, change):
        reason=self._reason(reason)
        with self._transaction() as db:
            player=self._load(db,player_id)
            before,after=change(player)
            self._save(db,player)
            self._record(db,player_id,action,subject,before,after,reason)
            return player

    def set_balance(self, player_id, currency, value, reason):
        if currency not in CURRENCIES or type(value) is not int or not 0 <= value <= 1_000_000_000:
            raise WorldError('Moeda ou valor invalido.')
        def change(p):
            old=p['balances'][currency]; p['balances'][currency]=value
            return old,value
        return self._admin(player_id,'balance',currency,reason,change)

    def set_level(self, player_id, level, reason):
        if type(level) is not int or not 1 <= level <= 999:
            raise WorldError('Nível local deve ficar entre 1 e 999.')
        def change(p):
            old = p.get("level", 1)
            p["level"] = level
            return old, level
        return self._admin(player_id, 'level', 'training', reason, change)

    def set_speed(self, player_id, speed, reason):
        if not finite_number(speed) or not 0.5 <= speed <= 4:
            raise WorldError('Velocidade deve estar entre 0.5 e 4.')
        def change(p):
            old=p['speed']; p['speed']=float(speed)
            return old,p['speed']
        return self._admin(player_id,'speed','movement',reason,change)

    def teleport(self, player_id, map_name, x, y, reason):
        if map_name not in MAPS or not finite_number(x) or not finite_number(y):
            raise WorldError('Mapa ou coordenadas invalidas.')
        max_x,max_y=MAPS[map_name]
        if not (0<=x<=max_x and 0<=y<=max_y):
            raise WorldError('Coordenadas fora do mapa.')
        def change(p):
            old={k:p[k] for k in ('map','x','y')}
            p.update(map=map_name,x=float(x),y=float(y))
            return old,{k:p[k] for k in ('map','x','y')}
        return self._admin(player_id,'teleport','position',reason,change)

    def set_system(self, player_id, system, enabled, reason):
        if system not in SYSTEMS or type(enabled) is not bool:
            raise WorldError('Sistema ou estado invalido.')
        def change(p):
            old=p['systems'][system]; p['systems'][system]=enabled
            return old,enabled
        return self._admin(player_id,'system',system,reason,change)

    def move(self, player_id, direction):
        if direction not in DIRECTIONS: raise WorldError('Direcao invalida.')
        with self._transaction() as db:
            p=self._load(db,player_id)
            dx,dy=DIRECTIONS[direction]; mx,my=MAPS[p['map']]
            p['x']=min(mx,max(0,p['x']+dx*p['speed']))
            p['y']=min(my,max(0,p['y']+dy*p['speed']))
            self._save(db,p)
            return p

    def enter_system(self, player_id, system):
        if system not in SYSTEMS: raise WorldError('Sistema inexistente.')
        with self._transaction() as db:
            p=self._load(db,player_id)
            if not p['systems'][system]: raise WorldError('Sistema bloqueado.')
            p['visits'][system]+=1
            self._save(db,p)
            return {'system':system,'visits':p['visits'][system]}

    def buy(self, player_id, item):
        if item not in ITEMS: raise WorldError('Item inexistente.')
        with self._transaction() as db:
            p=self._load(db,player_id)
            if not p['systems']['loja']: raise WorldError('Loja bloqueada.')
            currency,price=ITEMS[item]
            if p['balances'][currency] < price: raise WorldError('Saldo insuficiente.')
            p['balances'][currency]-=price
            p['inventory'][item]=p['inventory'].get(item,0)+1
            self._save(db,p)
            return p

    def audit(self, player_id):
        with self._transaction() as db:
            self._load(db,player_id)
            rows=db.execute('SELECT seq,at,action,subject,before_value,after_value,reason FROM audit WHERE character_id=? ORDER BY seq',(player_id,))
            return [{'seq':r[0],'at':r[1],'action':r[2],'subject':r[3],'before':json.loads(r[4]),'after':json.loads(r[5]),'reason':r[6]} for r in rows]
