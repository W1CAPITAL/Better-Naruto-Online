"""Apply the packaged festival once per changed resource, outside gameplay."""
from collections import Counter
from hashlib import sha256
import json
import re
from datetime import datetime
import sqlite3
import stat
from contextlib import closing
from time import sleep
from . import __version__, cosmetics as fx
from .cache_export import CACHE_FILES, cache_locations
from .core import SettingsStore, user_data_dir
from .wardrobe import WINTER, EXTENDED


class PreparationBlocked(RuntimeError):
    """An unfinished or failed preparation must stop the selected launch."""


def verify_edition(root):
    """Detect a partially extracted private update before modifying the cache."""
    directory=root/'Natal'/'Edicao85'
    if not directory.exists():
        return
    try:
        files=json.loads(fx.limited(directory/'pacote.json'))
        if not isinstance(files,dict) or not files or len(files)>12000:
            raise ValueError
        for name,digest in files.items():
            if not re.fullmatch(r'[A-Za-z0-9_()./-]+',name) or any(s in ('','.','..') for s in name.split('/')):
                raise ValueError
            path=root/'Natal'/name
            if not path.resolve().is_relative_to(root.resolve()) or sha256(fx.limited(path)).hexdigest()!=digest:
                raise ValueError
    except (OSError,ValueError,RuntimeError) as exc:
        raise PreparationBlocked('Pacote R8.6 misturado ou incompleto. Extraia todas as partes na mesma pasta. Confira '+locals().get('name','Edicao85/pacote.json')) from exc


def arena_preferences():
    return SettingsStore(user_data_dir()/'settings.json').load()['arena_preferences']


def arena_options(pack, preferences):
    available = set(pack.arenas) | {fx.NATAL,fx.SAME}
    if pack.arenas:
        available.add(fx.AUTO)
    default = preferences.get('arena')
    saved = preferences.get('arenas')
    choices = {key: value for key,value in saved.items()
               if re.fullmatch(r'[0-9]+',key) and isinstance(value,str) and value in available
               } if isinstance(saved,dict) else {}
    options = {'arenas':choices}
    if isinstance(default,str) and default in available:
        options['arena'] = default
    return options


def cache_stamp(installation,preferred=None,art_root=None):
    """Check cheaply whether a successfully prepared local cache is unchanged."""
    entries = []
    try:
        for root in cache_locations(installation,preferred):
            for item in root.iterdir():
                if CACHE_FILES.fullmatch(item.name):
                    info = item.lstat()
                    entries.append((str(item),info.st_size,info.st_mtime_ns))
        if art_root is not None:
            folders = [art_root]
            while folders:
                folder = folders.pop()
                try:
                    info = folder.lstat()
                except FileNotFoundError:
                    if folder == art_root:
                        continue
                    return None
                if (not stat.S_ISDIR(info.st_mode) or
                        getattr(info, 'st_reparse_tag', None) == stat.IO_REPARSE_TAG_MOUNT_POINT):
                    return None
                for item in folder.iterdir():
                    info = item.lstat()
                    if stat.S_ISDIR(info.st_mode):
                        folders.append(item)
                    elif stat.S_ISREG(info.st_mode):
                        entries.append((str(item), info.st_size, info.st_mtime_ns))
                    else:
                        return None
        preferences = json.dumps(arena_preferences(),sort_keys=True)
        entries.append(('preferências de arena',len(preferences),preferences))
        backup = user_data_dir()/'arte.sqlite3'
        if backup.exists():
            info = backup.stat()
            entries.append((str(backup),info.st_size,info.st_mtime_ns))
    except OSError:
        return None
    return tuple(sorted(entries))


def restore_for_play(installation,art_root,preferred=None,progress=lambda *_:None):
    fx.ensure_idle()
    backup = user_data_dir()/'arte.sqlite3'
    if not backup.exists():
        return 'Jogo sem mods · cache original'
    progress(0,0,'Procurando alterações para restaurar')
    profiles, failures = fx.scan_locations(cache_locations(installation,preferred))
    if failures:
        raise PreparationBlocked('Não foi possível conferir todos os perfis para abrir sem mods')
    restored = 0
    for folder,rows in profiles:
        stats,_ = fx.apply(folder,rows,backup,fx.Pack(art_root),{},restore=True,
                           progress=lambda done,total,stage:progress(done,total,'Restaurando o cache original'))
        if stats['Ignorados']:
            raise PreparationBlocked('A restauração deixou recursos pendentes no cache')
        restored += stats['Total']
    return f'Jogo sem mods · {restored} recursos restaurados'


def cache_error(error):
    """Show the reason without logging Windows paths or account names."""
    code = getattr(error,'winerror',None)
    if code in (32,33):
        return f'cache em uso (Windows {code})'
    if code == 5 or isinstance(error,PermissionError):
        return 'acesso negado ao cache ou à cópia de segurança'
    if isinstance(error,sqlite3.Error):
        return 'não foi possível gravar a cópia de segurança'+(
            f' ({error.sqlite_errorname})' if getattr(error,'sqlite_errorname',None) else '')
    if isinstance(error,ValueError):
        messages = (
            ('A lista mudou','o perfil mudou durante a leitura'),
            ('O cache mudou','o perfil mudou durante a leitura'),
            ('O cliente atualizou','o perfil mudou durante a leitura'),
            ('O conteúdo do cache mudou','o perfil mudou durante a gravação'),
            ('Cópia de segurança inválida','cópia de segurança inválida'),
            ('Blocos sobrepostos','blocos sobrepostos no cache'),
            ('Selecione menos grupos','perfil acima do limite de 200 MiB'),
            ('Arquivo redirecionado','arquivo de cache redirecionado ou compartilhado'),
            ('Feche o cliente','o jogo ainda está aberto'),
        )
        return next((label for prefix,label in messages if str(error).startswith(prefix)),
                    'dados incompatíveis no cache')
    number = code or getattr(error,'errno',None)
    return f'erro de leitura ou gravação ({number})' if number else type(error).__name__


def failure_summary(failures):
    return ' · '.join(f'{count}× {label}' for label,count in failures.items())


def clear_visual_cache(backup):
    """Retire the old replay payloads once. Never delete restore data or manual edits."""
    if not backup.is_file():
        return 0
    with closing(sqlite3.connect(backup)) as db, db:
        # Old replay caches are no longer used by the closed-game renderer.
        if not db.execute("select 1 from sqlite_master where type='table' and name='replay85'").fetchone():
            return 0
        return db.execute("delete from replay85").rowcount


def temporary_change(error):
    return (isinstance(error,(fx.ProfileChanged,FileNotFoundError)) or
            getattr(error,'winerror',None) in (32,33) or
            (isinstance(error,ValueError) and str(error).startswith((
                'O cache mudou','O cliente atualizou','O conteúdo do cache mudou'))))


def prepare_profile(folder,rows,backup,pack,defaults,update):
    # Only automatic preparation can discard an old preview. Manual edits
    # must never migrate to a new list without user review.
    delays=(0.4,1.2,2.4)
    for attempt in range(len(delays)+1):
        try:
            if attempt:
                update(0,0,f'Relendo o cache • tentativa {attempt+1}/4')
                sleep(delays[attempt-1])
                fx.ensure_idle()
                fresh=fx.scan(folder,profile_only=True)
                if len(fresh)!=1 or fresh[0][0]!=folder:
                    raise fx.ProfileChanged('A lista mudou durante a atualização.')
                rows=fresh[0][1]
            options=dict(defaults,matching=Counter(),dyed=set(),atlas87=set(),costume_source={})
            current,details=fx.apply(folder,rows,backup,pack,options,progress=update)
            return rows,options,current,details,attempt
        except (OSError,ValueError) as error:
            if not rows or attempt==len(delays) or not temporary_change(error):
                raise


def prepare(installation,art_root,preferred=None,progress=lambda *_:None,*,strict=False):
    report_path = user_data_dir()/'visual-br.txt'
    report_path.unlink(missing_ok=True)
    progress(0,0,'Buscando o cache do jogo')
    mains_only = not (art_root/'Natal').is_dir()
    fx.ensure_idle()
    backup = user_data_dir()/'arte.sqlite3'
    cleaned = clear_visual_cache(backup)
    roots = cache_locations(installation,preferred)
    if not roots:
        message = 'Cache ainda não encontrado'
        verify_edition(art_root)
        return message+' • aguardando o primeiro download do cliente'
    progress(0,0,'Lendo o inventário dos perfis')
    failures = Counter()
    def failed(error):
        failures[cache_error(error)] += 1

    for attempt,delay in enumerate((0,0.4,1.2,2.4)):
        if attempt:
            progress(0,0,f'Aguardando o cache • tentativa {attempt+1}/4')
            sleep(delay)
            fx.ensure_idle()
        errors=[]
        profiles,_ = fx.scan_locations(roots,errors.append)
        if not any(temporary_change(error) for error in errors):
            break
    for error in errors:
        failed(error)
    if not profiles:
        message = ('Falha na leitura · '+failure_summary(failures) if failures else
                   'Sem recursos compatíveis no cache • aguardando modelos e mídias')
        if strict and failures:
            raise PreparationBlocked(message)
        verify_edition(art_root)
        return message
    progress(0,0,"Conferindo os arquivos da edição")
    verify_edition(art_root)
    pack = fx.Pack(art_root)
    stats = Counter()
    defaults = dict(theme=EXTENDED, effects=True, arena=fx.NATAL, map=WINTER, safe_visuals=True, consistent_maps=True,
                   complete_maps_only=True, resident_art=True,
                   tracks={},
                   adaptive=not mains_only,automatic=__version__+'-winter885',mains_only=mains_only)
    defaults.update(arena_options(pack,arena_preferences()))
    inventory_total = Counter()
    reports = [datetime.now().strftime('%d/%m/%Y %H:%M • preparo automático')]
    reports.append('BNO R8.8.7 • Pastas de arte em uso')
    reports.append(f'Arte/Modelos • {len(pack.models)} ZIPs')
    for directory in fx.POSE_FOLDERS:
        count = (len(pack.costumes) if directory=='Modelos' else
                 sum(len(files) for (_,group),files in pack.actor_sources.items() if group==directory))
        reports.append(f'Arte/Natal/{directory} • {count} ZIPs')
    total = len(pack.models)+len(pack.costumes)+sum(len(g) for g in pack.actor_sources.values())
    reports.append(f'{total} ZIPs de poses no catálogo. Cada arquivo de personagem usa uma única fonte compatível.')
    if not total:
        reports.append('Sem ZIPs de poses. Confira se Arte contém Modelos e Natal ao lado do executável. Mantenha os ZIPs internos fechados.')
    reports.append(f'Cache visual antigo • {cleaned} mídias temporárias removidas • originais preservados')
    for i,(folder,rows) in enumerate(profiles,1):
        def update(done,total,stage):
            if stage=='Gravando':
                label='Gravando e conferindo'
            elif not done:
                label=stage
            else:
                label='Preparando '+stage.lower()
            progress(done,total,f'{label} · perfil {i}/{len(profiles)}')
        try:
            rows,options,current,details,attempts = prepare_profile(folder,rows,backup,pack,defaults,update)
            if attempts:
                reports.append(f'Perfil {i} • estabilizado após {attempts} nova(s) leitura(s)')
        except (OSError,ValueError,sqlite3.Error) as error:
            failed(error)
            reports.append(f'Perfil {i} • preparo interrompido • {cache_error(error)}')
            continue
        stats.update(current)
        stats["Cenas presentes"]+=options["matching"]["Cena"]
        stats["Iguais"]+=sum(options["matching"].values())
        inventory = Counter(s.kind for s in rows)
        inventory_total.update(inventory)
        reports.append(f'Perfil {i} • Gravados no cache / encontrados')
        reports.extend(f"{kind}   {current['Verificado · '+kind]}/{n}" for kind,n in sorted(inventory.items()))
        for kind,total in sorted(options['matching'].items()):
            reports.append(f'{kind} • {total} com conteúdo já igual ao pacote antes do preparo')
        reports.extend(item for item in details if item.startswith(('Mapa ','Personagem ')) or 'ignorado (' in item or 'restaurado (' in item or 'sem modelo completo' in item or 'camada transparente' in item)
        reports.extend(line for line in details if any(' • '+v+' • ' in line for v in ('Atlas R8.7','Elenco','Variantes','Acabamento','Movimento','Costura','Tecido local','Prancha por sequência')))
        for kind in ('Provador','Cena','Luta','Missão','Efeito'):
            if not inventory[kind]:
                reports.append(kind+' • sem arquivo próprio detectado neste perfil')
    reports.append(f"Modelos • {stats['Aparência Atlas']+stats['Aparência Silhueta']} com silhueta nova • {stats['Aparência Acabamento']} com acabamento • {stats['Aparência Pacote']} já iguais ao ZIP de traje • {stats['Sem modelo completo']} sem troca completa")
    reports.append('R8.8.7 • O relatório conta blocos de mapa gravados e verificados. O filtro de neve está desligado.')
    if mains_only:
        reports.append('Pasta Arte/Natal ausente. Use o pacote completo para incluir as mídias externas.')
    reports.append('Atlas R8.7 identifica quadros vinculados ao modelo BR. As poses podem se repetir entre ações.')
    reports.append('Cada URL usa a versão pedida pelo cliente. O catálogo Mobile serve para comparação de tamanho. A assinatura de cada animação determina a prancha compatível.')
    reports.append('Prancha por sequência vincula a arte aos eventos da animação. Tecido local indica a personalização das poses existentes. Costura usa poses validadas do mesmo personagem.')
    reports.append('Movimento identifica os ciclos disponíveis de repouso e corrida conferidos no arquivo. A alteração pode ser de desenho, tecido ou cor.')
    reports.append('Elenco substitui desenhos compatíveis. Variantes têm bordados. Acabamento preserva a roupa e trata a paleta.')
    reports.append('O BNO só aplica panoramas de mapas com a grade completa disponível. Novos downloads entram no próximo preparo com o jogo fechado. Edições manuais são preservadas.')
    reports.append('Boruto, Mitsuki e Sarada • os retratos dos personagens originais ficam vinculados aos respectivos modelos até haver conjuntos completos revisados.')
    reports.append('Veste inclui ilustrações vinculadas pelo código exato e acabamento nas demais miniaturas. O modelo equipado é independente.')
    reports.append('Ícone inclui PNGs que o cliente carrega separadamente. O total inclui arte substituída e acabamento. Botões internos da interface exigem recursos próprios.')
    reports.append('Provador, vila, luta e capas de vestes usam arquivos separados. Os números não confirmam a renderização no jogo.')
    if failures:
        reports.insert(0, 'Preparo incompleto · '+failure_summary(failures))
    try:
        report_path.write_text('\n'.join(reports),encoding='utf-8')
    except OSError:
        pass
    if failures and strict:
        raise PreparationBlocked('Preparo incompleto · '+failure_summary(failures))
    confirmed = stats['Em dia']+stats['Gravações do tema']
    if not confirmed and not stats['Restaurados pela preparação']:
        if failures:
            return 'Nenhuma alteração confirmada · '+failure_summary(failures)
        if stats['Manuais']:
            return f"0 aplicados · {stats['Manuais']} edições manuais preservadas"
        return ('0 aplicados · '
                f"{stats['Ignorados']} incompatíveis · {stats['Sem modelo completo']} sem modelo completo · "
                f"{stats['Mapas sem conjunto completo']} mapas sem troca")
    rubi = [kind.lower() for kind in ('Vila','Luta','Ficha') if stats['Rubi '+kind]]
    garras = 'Garras Rubi em '+', '.join(rubi) if rubi else 'Rubi não confirmada'
    summary = (f"{stats['Gravações do tema']} aplicados · {stats['Em dia']} já ativos · "
               f"{garras} · {stats['Aparência Atlas']+stats['Aparência Silhueta']} modelos com nova silhueta · "
               f"{stats['Aparência Acabamento']} com acabamento · "
               f"{stats['Blocos aplicados']}/{stats['Blocos presentes']} blocos disponíveis com arte · "
               f"{stats['Mapas completos']} mapas completos · {stats['Mapas por trechos']} {'parcial' if stats['Mapas por trechos']==1 else 'parciais'} · "
               f"{stats['Verificado · Música']} músicas")
    summary += f" · {stats['Verificado · Efeito']} efeitos"
    for kind,label in (('Arena','arenas no cache'),('Veste','miniaturas'),('Cena','cenas'),('Evento','painéis e carregamentos')):
        if inventory_total[kind]:
            summary += f" · {stats['Verificado · '+kind]}/{inventory_total[kind]} {label}"
    if mains_only:
        summary += ' · pacote compacto, falta Arte/Natal'
    if stats['Aparência Pacote']:
        summary += f" · trajes iguais ao ZIP {stats['Aparência Pacote']}"
    if stats['Cenas presentes']:
        summary += f" · {stats['Cenas presentes']} cenas já iguais"
    if stats['Iguais']:
        summary += f" · {stats['Iguais']} arquivos já iguais ao pacote"
    incomplete = stats['Mapas sem conjunto completo']
    if cleaned:
        summary += f' · {cleaned} mídias antigas removidas do cache visual'
    if incomplete:
        summary += f' · {incomplete} mapas sem troca'
    if stats['Restaurados pela preparação']:
        summary += f" · {stats['Restaurados pela preparação']} restaurados"
    if stats['Ignorados']:
        summary += f" · {stats['Ignorados']} incompatíveis"
    if stats['Trajes sem preparo']:
        summary += f" · {stats['Trajes sem preparo']} sem poses de jutsu"
    if stats['Sem modelo completo']:
        summary += f" · {stats['Sem modelo completo']} sem modelo completo"
    if failures:
        summary += ' · '+failure_summary(failures)
    return summary


def before_play(installation,art_root,preferred=None,progress=lambda *_:None):
    """A missing asset must never stop the user from opening the client."""
    try:
        return prepare(installation,art_root,preferred,progress)
    except ValueError as exc:
        if str(exc).startswith('Feche o cliente'):
            return 'Cliente aberto • o Natal será preparado quando ele fechar'
        return 'Tema adiado · '+cache_error(exc)
    except Exception as exc:
        return 'Tema adiado · '+cache_error(exc)

