"""Hermes Ninja: local, read-only evidence coordinator. No game or network actions."""
from datetime import date, datetime, timezone
from hashlib import sha256
from pathlib import Path
import json
import sqlite3
from contextlib import contextmanager


def summarize_inventory(inv):
    if inv is None:
        return None
    reference = inv.source == 'Catálogo mobile' and not inv.found and inv.location is None
    return dict(state='reference_only' if reference else 'observed',
                catalogued=len(inv.index),
                observed=None if reference else len(inv.found),
                with_bytes=None if reference else sum(n > 0 for _, n in inv.found.values()),
                local_confirmed_in_index=None if reference else sum(inv.has_file(k) for k in inv.found),
                open_failures=None if reference else sum(s == 'Falha' for s, _ in inv.found.values()),
                recovered=None if reference else sum(s == 'Recuperado' for s, _ in inv.found.values()))


def read_catalog(path):
    """Read only embedded JSON from the existing Central BR companion, never JS."""
    try:
        with Path(path).open('rb') as stream:
            raw = stream.read(8_388_609)
        if len(raw) > 8_388_608:
            return {}
        marker = 'const D='
        payload = raw.decode('utf-8-sig').split(marker, 1)[1].lstrip()
        value, _ = json.JSONDecoder().raw_decode(payload)
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError, IndexError, UnicodeError, RecursionError):
        return {}


def read_announcement(path):
    value = read_catalog(path).get('announcement')
    return value if isinstance(value, dict) else None


def calendar_snapshot(announcement, today):
    if announcement is None:
        return dict(state='unknown', events=[])
    invalid = dict(state='invalid', events=[])
    try:
        if announcement['region'] != 'BR' or announcement['language'] != 'pt-BR':
            return invalid
        start = date.fromisoformat(announcement['from'])
        if announcement['fields'] != ['name', 'end_day_december_2026', 'minimum_level', 'server_day', 'note']:
            return invalid
        if (start.year, start.month) != (2026, 12):
            return invalid
        rows = announcement['events']
        if not isinstance(rows, list) or not 0 < len(rows) <= 200:
            return invalid
        events = []
        for name, end_day, level, server_day, note in rows:
            if not isinstance(name, str) or not name.strip() or type(end_day) is not int:
                return invalid
            if any(v is not None and (type(v) is not int or v < 0) for v in (level, server_day)):
                return invalid
            end = date(2026, 12, end_day)
            if end < start:
                return invalid
            events.append(dict(name=' '.join(name.split())[:120], ends=end.isoformat(),
                               days_left=(end-today).days, minimum_level=level,
                               server_day=server_day,
                               state='future' if today < start else 'expired' if today > end else 'announced_only'))
        events.sort(key=lambda e: (e['ends'], e['name']))
        state = 'future' if today < start else 'expired' if all(e['state']=='expired' for e in events) else 'announced'
        return dict(state=state, events=events, starts=start.isoformat())
    except (KeyError, TypeError, ValueError, OverflowError):
        return invalid


def analyze(installation, inventory, reminders, announcement, today):
    install = dict(state='unknown', missing_required=None) if installation is None else dict(
        state='valid' if installation['valid'] else 'incomplete',
        missing_required=installation['missing_required'])
    resources = inventory if inventory is not None else dict(state='unknown')
    calendar = calendar_snapshot(announcement, today)
    queue = []
    def add(key, priority, title):
        queue.append(dict(id=key, priority=priority, title=title, automatic_action=False))
    if install['state'] == 'incomplete':
        add('installation', 0, 'Verificar componentes obrigatórios da instalação')
    elif install['state'] == 'unknown':
        add('installation', 1, 'Verificar instalação na aba Instalação')
    if resources['state'] in ('unknown', 'reference_only'):
        add('resources', 1, 'Abrir uma fonte local na aba Recursos; catálogo não é coleta')
    elif resources.get('open_failures'):
        add('resources', 1, 'Conferir falhas observadas no inventário')
    if calendar['state'] in ('unknown', 'invalid', 'expired'):
        add('calendar', 1, 'Conferir anúncio oficial BR e atualizar Central BR')
    elif any(0 <= e['days_left'] <= 1 and e['state']=='announced_only' for e in calendar['events']):
        add('calendar', 1, 'Conferir eventos anunciados próximos do encerramento')
    add('visual', 2, 'Usar auditoria BR para verificar IDs e hashes antes de integrar arte')
    queue.sort(key=lambda x: (x['priority'], x['id']))
    return dict(installation=install, resources=resources, calendar=calendar,
                reminders=dict(count=len(reminders), state='manual'), queue=queue)


@contextmanager
def connection(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=3)
    try:
        yield con
    finally:
        con.close()


def remember(path, report, now):
    """Retain at most 100 changed observations; repeated snapshots are idempotent."""
    path = Path(path)
    payload = json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    digest = sha256(payload.encode('utf-8')).hexdigest()
    with connection(path) as con, con:
        con.execute('CREATE TABLE IF NOT EXISTS snapshots (id INTEGER PRIMARY KEY, at TEXT NOT NULL, digest TEXT NOT NULL, payload TEXT NOT NULL)')
        con.execute('BEGIN IMMEDIATE')
        row = con.execute('SELECT digest FROM snapshots ORDER BY id DESC LIMIT 1').fetchone()
        changed = row is None or row[0] != digest
        if changed:
            con.execute('INSERT INTO snapshots(at,digest,payload) VALUES (?,?,?)', (now.isoformat(), digest, payload))
            con.execute('DELETE FROM snapshots WHERE id NOT IN (SELECT id FROM snapshots ORDER BY id DESC LIMIT 100)')
        count = con.execute('SELECT count(*) FROM snapshots').fetchone()[0]
    return dict(changed=changed, count=count)


def format_report(report):
    labels = {'unknown':'Não verificado', 'valid':'Componentes presentes', 'incomplete':'Componentes faltantes',
              'reference_only':'Somente catálogo', 'observed':'Inventário observado', 'announced':'Anúncio BR',
              'invalid':'Fonte incompatível', 'expired':'Anúncio expirado', 'future':'Anúncio futuro'}
    i, r, c = (report[k] for k in ('installation','resources','calendar'))
    lines = ['HERMES NINJA | Diagnóstico local', '',
             'Instalação: '+labels[i['state']], 'Recursos: '+labels[r['state']],
             'Calendário: '+labels[c['state']], 'Lembretes manuais: '+str(report['reminders']['count'])]
    if i['missing_required'] is not None:
        lines.append('Componentes faltantes: '+str(i['missing_required']))
    for key, title in [('catalogued','Caminhos catalogados'), ('observed','Registros observados'),
                       ('local_confirmed_in_index','Arquivos locais indicados pelo índice'),
                       ('open_failures','Falhas atuais'), ('recovered','Recuperados')]:
        if r.get(key) is not None:
            lines.append(title+': '+str(r[key]))
    lines += ['', 'Prioridades:'] + [f"{x['priority']} • {x['title']}" for x in report['queue']]
    lines += ['', 'Eventos anunciados (não confirmados na conta):']
    for e in c['events']:
        lines.append(f"{e['ends']} | {e['name']} | {e['state']} | nível {e['minimum_level'] if e['minimum_level'] is not None else 'não informado'} | dia do servidor {e['server_day'] if e['server_day'] is not None else 'não informado'}")
    lines += ['', 'Sem leitura de conta, gastos, controle de combate ou alterações no cache.']
    return '\n'.join(lines)
