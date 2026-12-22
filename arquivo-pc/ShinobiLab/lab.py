"""Independent offline simulation. No game memory, network or account integration."""
import argparse
import copy
from contextlib import closing
from datetime import datetime
import json
import logging
from pathlib import Path
import sqlite3
import sys
import time
import uuid

APP_ID = 0x4E4C4142
COINS = ('cupons', 'lingotes', 'ryos', 'sol', 'lua')
FLAGS = ('god', 'infinite_health', 'instakill', 'auto_win', 'free_shop', 'infinite_scrolls')
TRAINING = {'treino_defensor': 'Defensor', 'treino_atacante': 'Atacante', 'treino_medico': 'Médico'}
ROSTER = json.loads(Path(__file__).with_name('elenco.json').read_text(encoding='utf8'))
if not ROSTER or any(len(k) != 8 or not k.isdecimal() or not isinstance(v, str)
                     for k, v in ROSTER.items()):
    raise ValueError('Catálogo de treino inválido.')
NINJAS = (*TRAINING, *ROSTER)
ALLOWED = frozenset(NINJAS)
ITEMS = {'pocao': 25, 'pergaminho_selamento': 100, 'medalha_treino': 50}
CONTENT = ('loja', 'arena', 'teste_shinobi')
LIMIT = 1_000_000_000
LOG = logging.getLogger('local-lab')


def integer(value, low=0, high=LIMIT):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f'Esperado inteiro entre {low} e {high}.')
    return value


def initial():
    return dict(level=1, xp=0, strength=10, hp=100, max_hp=100,
                health=300, max_health=300, damage=10,
                coins=dict.fromkeys(COINS, 0), flags=dict.fromkeys(FLAGS, False),
                inventory=dict.fromkeys(ITEMS, 0), ninjas=[], content=[], rewards=[],
                shinobi=0, wins=0, battle=None)


def validate(s):
    template = initial()
    if not isinstance(s, dict) or set(s) != set(template):
        raise ValueError('Estado local incompativel.')
    for key in ('xp', 'strength', 'hp', 'max_hp', 'health', 'max_health', 'damage', 'wins'):
        integer(s[key])
    integer(s['level'], 1, 999)
    integer(s['max_hp'], 1)
    integer(s['hp'], 0, s['max_hp'])
    integer(s['max_health'], 1)
    integer(s['health'], 0, s['max_health'])
    integer(s['shinobi'], 0, 10)
    for key, catalog in (('coins', COINS), ('flags', FLAGS), ('inventory', ITEMS)):
        if not isinstance(s[key], dict) or set(s[key]) != set(catalog):
            raise ValueError('Catalogo local incompativel: ' + key)
        for value in s[key].values():
            if key == 'flags':
                if type(value) is not bool: raise ValueError('Flag invalida.')
            else: integer(value, 0, 999 if key == 'inventory' else LIMIT)
    for key, catalog in (('ninjas', ALLOWED), ('content', CONTENT), ('rewards', ('shinobi',))):
        if not isinstance(s[key], list) or any(type(x) is not str or x not in catalog for x in s[key]) or len(set(s[key])) != len(s[key]):
            raise ValueError('Lista invalida: ' + key)
    b = s['battle']
    if b is not None:
        if not isinstance(b, dict) or set(b) != {'enemy_hp', 'enemy_damage', 'status', 'round'}:
            raise ValueError('Batalha invalida.')
        for key in ('enemy_hp', 'enemy_damage', 'round'): integer(b[key])
        if b['status'] not in ('active', 'won', 'lost'): raise ValueError('Resultado invalido.')
        if (b['status'] == 'won') != (b['enemy_hp'] == 0) or (b['status'] == 'active' and not s['hp']):
            raise ValueError('Vida incompatível com o resultado da batalha.')
    return s


class Store:
    def __init__(self, path):
        self.path = Path(path).resolve()

    def connect(self):
        if not self.path.is_file(): raise ValueError('Execute init primeiro.')
        db = sqlite3.connect(self.path, timeout=0.05, isolation_level=None)
        try:
            self.check(db)
            return db
        except BaseException:
            db.close()
            raise

    @staticmethod
    def check(db):
        if db.execute('PRAGMA application_id').fetchone()[0] != APP_ID or db.execute('PRAGMA user_version').fetchone()[0] != 1:
            raise ValueError('Banco externo ou versao incompativel.')
        if db.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
            raise ValueError('Banco corrompido; preserve-o e restaure um backup valido em outro caminho.')

    def init(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists(): return self.read()
        # Exclusive creation prevents overwriting an existing file.
        with self.path.open('xb'): pass
        db = sqlite3.connect(self.path)
        try:
            db.execute(f'PRAGMA application_id={APP_ID}')
            db.execute('PRAGMA user_version=1')
            db.execute('CREATE TABLE state (id INTEGER PRIMARY KEY CHECK(id=1), value TEXT NOT NULL)')
            db.execute('CREATE TABLE audit (seq INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP, action TEXT NOT NULL, before_value TEXT NOT NULL, after_value TEXT NOT NULL)')
            db.execute('INSERT INTO state VALUES (1, ?)', (json.dumps(initial()),))
            db.commit()
        finally: db.close()
        return self.read()

    @staticmethod
    def load(db):
        row = db.execute('SELECT value FROM state WHERE id=1').fetchone()
        if not row: raise ValueError('Estado ausente.')
        state = json.loads(row[0])
        # Existing profiles predate the independent mission-health resource.
        if isinstance(state, dict) and 'health' not in state and 'max_health' not in state:
            state['health'] = state['max_health'] = 300
        return validate(state)

    def read(self):
        db = self.connect()
        try: return self.load(db)
        finally: db.close()

    @property
    def folder(self):
        return self.path.with_name(self.path.name + '.backups')

    def backup(self, *, current=False):
        self.folder.mkdir(exist_ok=True)
        name = datetime.now().strftime('%Y%m%d-%H%M%S-%f-') + uuid.uuid4().hex
        temp = self.folder / (name + '.tmp')
        target = self.folder / (('atual' if current else name) + '.sqlite3')
        def progress(status, remaining, total):
            if status in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise sqlite3.OperationalError('Banco ocupado durante a cópia.')
        try:
            with closing(self.connect()) as source, closing(sqlite3.connect(temp)) as dest:
                source.backup(dest, progress=progress)
                self.check(dest)
                self.load(dest)
            temp.replace(target)
        finally:
            temp.unlink(missing_ok=True)
        return str(target)

    def recover(self):
        """Try three snapshots at most. Never replace the original or a previous recovery."""
        latest = self.folder / 'atual.sqlite3'
        candidates = sorted(self.folder.glob('[0-9]*.sqlite3'), reverse=True)
        if latest.is_file():
            candidates.insert(0, latest)
        for attempt, candidate in enumerate(candidates[:3], 1):
            try:
                recovered = Store(candidate).read()
            except (OSError, sqlite3.Error, ValueError) as exc:
                LOG.warning('Recuperação %d/3 falhou em %s • %s', attempt, candidate, exc)
                continue
            output = Store(self.path.with_name(f'{self.path.stem}-recuperado-{uuid.uuid4().hex[:10]}.sqlite3'))
            output.init()
            output.mutate('recover', lambda s: s.update(recovered))
            LOG.info('Recuperação %d/3 de %s em %s', attempt, candidate, output.path)
            return output
        raise ValueError('Nenhuma cópia válida encontrada em até três tentativas. Original preservado.')

    def mutate(self, action, change):
        db = self.connect()
        try:
            # Retry only acquisition. Never replay a transaction after an uncertain commit.
            for attempt in range(1, 4):
                try:
                    db.execute('BEGIN IMMEDIATE')
                    break
                except sqlite3.OperationalError as e:
                    if getattr(e, 'sqlite_errorcode', None) not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED): raise
                    LOG.warning('Banco ocupado; tentativa %d/3', attempt)
                    if attempt == 3: raise
                    time.sleep(0.05 * attempt)
            before = self.load(db)
            after = copy.deepcopy(before)
            change(after)
            validate(after)
            # Separate reader sees committed state while this writer owns the lock.
            backup = self.backup()
            db.execute('UPDATE state SET value=? WHERE id=1', (json.dumps(after, allow_nan=False),))
            db.execute('INSERT INTO audit(action,before_value,after_value) VALUES (?,?,?)',
                       (action, json.dumps(before), json.dumps(after)))
            db.commit()
            LOG.info('%s confirmado; backup=%s', action, backup)
        except BaseException:
            db.rollback()
            LOG.exception('Operacao abortada: %s; transacao revertida', action)
            raise
        finally: db.close()
        # A failed refresh cannot undo a successful commit. Do not replay the action.
        try:
            self.backup(current=True)
        except (ValueError, sqlite3.Error, OSError):
            LOG.exception('Alteração salva. Não foi possível atualizar a cópia de recuperação.')
        return after


def change(s, command, key=None, value=None):
    if command == 'complete':
        change(s, 'unlock')
        for flag in FLAGS:
            change(s, 'flag', flag, True)
        change(s, 'recruit', 'all')
        change(s, 'shinobi')
        if 'shinobi' not in s['rewards']:
            # The preset includes the medal within the cap, even if already full.
            if s['inventory']['medalha_treino'] == 999:
                s['rewards'].append('shinobi')
            else:
                change(s, 'reward')
        change(s, 'fill')
        if s['battle'] and s['battle']['status'] == 'active':
            change(s, 'step')
        else:
            change(s, 'battle', key if key is not None else 100, value if value is not None else 15)
    elif command == 'fill':
        for item in ITEMS:
            change(s, 'item', item, 999)
    elif command == 'set':
        if key in COINS: s['coins'][key] = integer(value)
        elif key in ('level', 'xp', 'strength', 'damage', 'max_hp', 'health', 'max_health'):
            s[key] = integer(value, 1 if key in ('level', 'max_hp', 'max_health') else 0, 999 if key == 'level' else LIMIT)
            if key == 'max_hp': s['hp'] = s['max_hp']
            if key == 'max_health': s['health'] = s['max_health']
        else: raise ValueError('Campo desconhecido.')
    elif command == 'flag':
        if key not in FLAGS or type(value) is not bool: raise ValueError('Flag invalida.')
        s['flags'][key] = value
        if value and key == 'god': s['hp'] = s['max_hp']
        if value and key == 'infinite_health': s['health'] = s['max_health']
    elif command == 'item':
        if key not in ITEMS: raise ValueError('Item fora do catalogo local.')
        s['inventory'][key] = integer(value, 0, 999)
    elif command == 'unlock': s['content'] = list(CONTENT)
    elif command == 'recruit':
        if key == 'all': s['ninjas'] = list(NINJAS)
        elif key not in NINJAS: raise ValueError('Ninja fora do catalogo local.')
        elif key not in s['ninjas']:
            if not s['flags']['infinite_scrolls']:
                if not s['inventory']['pergaminho_selamento']: raise ValueError('Sem pergaminhos.')
                s['inventory']['pergaminho_selamento'] -= 1
            s['ninjas'].append(key)
    elif command == 'buy':
        if 'loja' not in s['content']: raise ValueError('Loja bloqueada; use unlock.')
        if key not in ITEMS: raise ValueError('Item desconhecido.')
        integer(value, 1, 999)
        count = s['inventory'][key] + value
        integer(count, 0, 999)
        cost = 0 if s['flags']['free_shop'] else ITEMS[key] * value
        if s['coins']['ryos'] < cost: raise ValueError('Ryos insuficientes.')
        s['coins']['ryos'] -= cost
        s['inventory'][key] = count
    elif command == 'battle':
        if 'arena' not in s['content']: raise ValueError('Arena bloqueada; use unlock.')
        if s['battle'] and s['battle']['status'] == 'active': raise ValueError('Batalha em andamento.')
        s['hp'] = s['max_hp']
        s['battle'] = dict(enemy_hp=integer(key, 1), enemy_damage=integer(value), status='active', round=0)
        if s['flags']['auto_win']: win(s)
    elif command == 'step':
        b = s['battle']
        if not b or b['status'] != 'active': raise ValueError('Sem batalha ativa.')
        b['round'] += 1
        if s['flags']['auto_win'] or s['flags']['instakill']: win(s)
        else:
            b['enemy_hp'] = max(0, b['enemy_hp'] - s['damage'] - s['strength'])
            if not b['enemy_hp']: win(s)
            elif not s['flags']['god']:
                s['hp'] = max(0, s['hp'] - b['enemy_damage'])
                if not s['hp']: b['status'] = 'lost'
    elif command == 'mission':
        cost = integer(value, 0, LIMIT)
        if not s['flags']['infinite_health']:
            if cost > s['health']: raise ValueError('Saúde insuficiente.')
            s['health'] -= cost
    elif command == 'shinobi':
        if 'teste_shinobi' not in s['content']: raise ValueError('Teste bloqueado; use unlock.')
        # Explicit local administrative completion, ten synthetic stages.
        s['shinobi'] = 10
    elif command == 'reward':
        if s['shinobi'] != 10: raise ValueError('Conclua o teste local primeiro.')
        if 'shinobi' in s['rewards']: raise ValueError('Recompensa ja recebida.')
        integer(s['inventory']['medalha_treino'] + 1, 0, 999)
        s['inventory']['medalha_treino'] += 1
        s['rewards'].append('shinobi')
    else: raise ValueError('Comando desconhecido.')


def win(s):
    s['battle']['enemy_hp'] = 0
    s['battle']['status'] = 'won'
    s['wins'] += 1
    s['xp'] = min(LIMIT, s['xp'] + 10)


def parser():
    p = argparse.ArgumentParser(description='Laboratório independente. Somente perfil local.')
    p.add_argument('--db', type=Path, default=Path(__file__).resolve().parent / 'data' / 'lab.sqlite3', help='Banco proprio (padrao: data/lab.sqlite3 ao lado do script)')
    p.add_argument('--verbose', action='store_true')
    sub = p.add_subparsers(dest='command', required=True)
    for name in ('init', 'show', 'catalog', 'unlock', 'step', 'shinobi', 'reward', 'backup', 'audit', 'complete', 'fill', 'recover'):
        sub.add_parser(name)
    q = sub.add_parser('set'); q.add_argument('key', choices=COINS + ('level', 'xp', 'strength', 'damage', 'max_hp', 'health', 'max_health')); q.add_argument('value', type=int)
    q = sub.add_parser('mission'); q.add_argument('value', type=int, metavar='HEALTH_COST')
    q = sub.add_parser('flag'); q.add_argument('key', choices=FLAGS); q.add_argument('value', choices=('on', 'off'))
    for name in ('item', 'buy'):
        q = sub.add_parser(name); q.add_argument('key', choices=ITEMS); q.add_argument('value', type=int)
    q = sub.add_parser('recruit'); q.add_argument('key', help='ID, nome de treino ou all')
    q = sub.add_parser('battle'); q.add_argument('key', type=int, metavar='ENEMY_HP'); q.add_argument('value', type=int, metavar='ENEMY_DAMAGE')
    q = sub.add_parser('restore'); q.add_argument('source', type=Path, help='Backup valido; destino deve ser banco local inicializado')
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    store = Store(args.db)
    log_dir = Path(__file__).resolve().parent / 'logs'
    log_dir.mkdir(exist_ok=True)
    from logging.handlers import RotatingFileHandler
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format='%(asctime)s %(levelname)s %(message)s',
                        handlers=[RotatingFileHandler(log_dir / 'lab.log', maxBytes=1_000_000, backupCount=3, encoding='utf-8'), logging.StreamHandler()])
    try:
        cmd = args.command
        if cmd == 'init': result = store.init()
        elif cmd == 'show': result = store.read()
        elif cmd == 'catalog': result = dict(ninjas=NINJAS, labels={**TRAINING, **ROSTER}, items=ITEMS, content=CONTENT, source='Treino e IDs de elenco do BNO')
        elif cmd == 'recover': result = {'db': str(store.recover().path)}
        elif cmd == 'backup': result = {'backup': store.backup()}
        elif cmd == 'audit':
            db = store.connect()
            try: result = [dict(seq=r[0], at=r[1], action=r[2]) for r in db.execute('SELECT seq,at,action FROM audit ORDER BY seq')]
            finally: db.close()
        elif cmd == 'restore':
            restored = Store(args.source).read()
            result = store.mutate('restore', lambda s: (s.clear(), s.update(restored)))
        else:
            key, value = getattr(args, 'key', None), getattr(args, 'value', None)
            if cmd == 'flag': value = value == 'on'
            result = store.mutate(cmd, lambda s: change(s, cmd, key, value))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, sqlite3.Error) as e:
        LOG.error('%s: %s', type(e).__name__, e)
        return 1


if __name__ == '__main__': sys.exit(main())
