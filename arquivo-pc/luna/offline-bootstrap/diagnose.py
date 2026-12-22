import json, collections, sys, sqlite3
from pathlib import Path

log = Path(__file__).with_name('game.log.jsonl')
db_path = Path(__file__).with_name('data') / 'account.sqlite3'
if not log.exists():
    print('Sem game.log.jsonl ainda.')
    sys.exit(1)

lines = log.read_text(encoding='utf-8', errors='ignore').strip().splitlines()
listens = [i for i,l in enumerate(lines) if '"listen"' in l]
start = listens[-1] if listens else 0
client = collections.Counter()
replies = collections.Counter()
names = {}
errors = []
no_reply = collections.Counter()
unhandled = collections.Counter()
disconnects = 0
last_connect = None
for l in lines[start:]:
    try:
        o = json.loads(l)
    except Exception:
        continue
    t = o.get('t')
    if t == 'frame' and o.get('dir') == 'C->S':
        cmd = o.get('cmd')
        client[cmd] += 1
        names[cmd] = o.get('name','?')
    elif t == 'reply':
        replies[o.get('cmd')] += 1
    elif t == 'no_reply':
        cmd = o.get('cmd'); no_reply[cmd] += 1; names.setdefault(cmd, o.get('name','?'))
    elif t == 'unhandled':
        cmd = o.get('cmd'); unhandled[cmd] += 1; names.setdefault(cmd, o.get('name','?'))
    elif t == 'error':
        errors.append(o)
    elif t == 'disconnect':
        disconnects += 1
    elif t == 'connect':
        last_connect = o.get('ts')

missing = [(cmd, names.get(cmd,'?'), client[cmd], replies.get(cmd,0)) for cmd,n in client.most_common() if cmd not in replies]
print(f'Log: {log}')
print(f'Ultimo listen: linha {start} / {len(lines)} linhas totais')
print(f'Comandos C->S unicos: {len(client)} | Sem reply: {len(missing)} | Unhandled: {sum(unhandled.values())} | Erros: {len(errors)} | Disconnects: {disconnects}')
print()
if missing:
    print('== COMANDOS SEM RESPOSTA (pode travar tela/carregamento/acao) ==')
    for cmd,name,sent,rep in missing:
        extra = ' [UNHANDLED]' if unhandled.get(cmd) else (' [NO_REPLY_MARKER]' if no_reply.get(cmd) else '')
        print(f'- {cmd} {name}  enviado={sent} respondido={rep}{extra}')
else:
    print('Nenhum comando sem resposta na ultima sessao.')
print()
if errors:
    print('== ERROS (ultimos) ==')
    for e in errors[-10:]:
        print('-', e.get('err') or e)
    print()

# DB/task quick view
if db_path.exists():
    try:
        db=sqlite3.connect(str(db_path))
        row=db.execute('SELECT state FROM world WHERE id=1').fetchone()
        char=db.execute('SELECT name,category,portrait FROM character WHERE id=1').fetchone()
        if char:
            print('== PERFIL LOCAL ==')
            print(f'- personagem: {char[0]} cat={char[1]} portrait={char[2]}')
        if row:
            s=json.loads(row[0])
            print(f'- cena: {s.get("scene")} pos=({s.get("x")},{s.get("y")}) nivel={s.get("level")} exp={s.get("exp")}')
            print(f'- intro_route={s.get("intro_route")} patrol_started={s.get("patrol_started")}')
            print(f'- task_ready={s.get("task_ready")} story_started={s.get("story_started")}')
            hist=s.get('task_history',[])
            print(f'- task_history({len(hist)}): {hist[-10:]}')
            # show active task via local_protocol if possible
            try:
                from local_protocol import LocalProtocol
                p=LocalProtocol(db_path)
                task=p.active_task(s)
                if task:
                    print(f'- tarefa_ativa: id={task.get("id")} kind={task.get("kind")} scene={task.get("scene")} dungeon={task.get("dungeon")} next={task.get("next_id")}')
                else:
                    print('- tarefa_ativa: nenhuma')
            except Exception as e:
                print(f'- tarefa_ativa: erro ao calcular ({e})')
        db.close()
    except Exception as e:
        print(f'Erro lendo DB: {e}')
