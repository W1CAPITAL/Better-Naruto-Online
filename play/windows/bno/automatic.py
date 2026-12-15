"""Apply the packaged festival once per changed resource, outside gameplay."""
from collections import Counter
from datetime import datetime
import sqlite3
from . import __version__, cosmetics as fx
from .cache_export import CACHE_FILES, cache_locations
from .core import user_data_dir
from .wardrobe import WINTER, EXTENDED


class PreparationBlocked(RuntimeError):
    """An unfinished or failed preparation must stop the selected launch."""


def cache_stamp(installation,preferred=None):
    """Check cheaply whether a successfully prepared local cache is unchanged."""
    entries = []
    try:
        for root in cache_locations(installation,preferred):
            for item in root.iterdir():
                if CACHE_FILES.fullmatch(item.name):
                    info = item.lstat()
                    entries.append((str(item),info.st_size,info.st_mtime_ns))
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


def track_choices(pack,rows):
    """Use exact-name or explicitly reviewed source mappings; never guess a soundtrack."""
    targets = {s.key for s in rows if s.kind=='Música'}
    choices = {}
    for target in sorted(targets):
        source = pack.track_manifest.get(target)
        if source in pack.tracks:
            choices[target] = source
        elif target in pack.tracks:
            choices[target] = target
    # The original R7 choice remains a reviewed alias, not a blanket replacement.
    if 'stage01' in targets and 'stage01' not in choices and 'Combate 07' in pack.tracks:
        choices['stage01'] = 'Combate 07'
    return choices


def prepare(installation,art_root,preferred=None,progress=lambda *_:None,*,strict=False):
    progress(0,0,'Buscando o cache do jogo')
    mains_only = not (art_root/'Natal').is_dir()
    fx.ensure_idle()
    roots = cache_locations(installation,preferred)
    if not roots:
        message = 'Cache ainda não encontrado'
        if strict:
            raise PreparationBlocked(message)
        return message+' • o BNO tenta novamente ao fechar o cliente'
    progress(0,0,'Lendo o inventário dos perfis')
    failures = Counter()
    def failed(error):
        failures[cache_error(error)] += 1

    profiles,_ = fx.scan_locations(roots,failed)
    if not profiles:
        message = ('Falha na leitura · '+failure_summary(failures) if failures else
                   'Sem recursos compatíveis no cache • aguardando modelos e mídias')
        if strict:
            raise PreparationBlocked(message)
        return message
    pack = fx.Pack(art_root)
    stats = Counter()
    options = dict(theme=EXTENDED, effects=True, arena=fx.NATAL, map=WINTER, safe_visuals=True, progressive_maps=True,
                   tracks={},
                   automatic=__version__+'-compat8',mains_only=mains_only)
    backup = user_data_dir()/'arte.sqlite3'
    reports = [datetime.now().strftime('%d/%m/%Y %H:%M • preparo automático')]
    for i,(folder,rows) in enumerate(profiles,1):
        options['matching'] = Counter()
        options['tracks'] = track_choices(pack,rows)
        def update(done,total,stage):
            if stage=='Gravando':
                label='Gravando e conferindo'
            elif not done:
                label=stage
            else:
                label='Preparando '+stage.lower()
            progress(done,total,f'{label} · perfil {i}/{len(profiles)}')
        try:
            current,details = fx.apply(folder,rows,backup,pack,options,progress=update)
        except (OSError,ValueError,sqlite3.Error) as error:
            failed(error)
            continue
        stats.update(current)
        inventory = Counter(s.kind for s in rows)
        music_targets = {s.key for s in rows if s.kind=='Música'}
        reports.append(f"Trilhas • {len(options['tracks'])}/{len(music_targets)} com fonte identificada")
        reports.append(f'Perfil {i} • Gravados no cache / encontrados')
        reports.extend(f"{kind}   {current['Verificado · '+kind]}/{n}" for kind,n in sorted(inventory.items()))
        for kind,total in sorted(options['matching'].items()):
            reports.append(f'{kind} • {total} com poses e imagens iguais às do pacote antes do preparo')
        reports.extend(item for item in details if item.startswith('Mapa ') or 'ignorado (' in item or 'restaurado (' in item or 'sem modelo completo' in item)
    for key, character in fx.CROSS_GENERATION.items():
        if key in pack.portraits:
            reports.append(f'{character} ({key}) • retrato avulso preservado no pacote. '
                           'Troca integral do personagem pendente.')
    reports.append('Mapas por trechos usam os blocos disponíveis. Novas áreas entram no preparo após fechar o jogo.')
    reports.append('Veste indica acabamento na miniatura original. O modelo equipado é independente.')
    reports.append('Ícone inclui PNGs de eventos, avisos, títulos, itens, habilidades e atalhos. Os controles internos do HUD Flash ficam originais.')
    reports.append('Provador, vila, luta e capas de vestes usam arquivos separados. Os números não confirmam a renderização no jogo.')
    try:
        (user_data_dir()/'visual-br.txt').write_text('\n'.join(reports),encoding='utf-8')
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
                f"{stats['Mapas sem conjunto completo']} mapas em original")
    summary = (f"{stats['Gravações do tema']} aplicados · {stats['Em dia']} já ativos · "
               f"{stats['Verificado · Luta']} modelos de luta · {stats['Verificado · Vila']} de vila · "
               f"{stats['Verificado · Provador']} no provador · {stats['Verificado · Veste']} miniaturas · "
               f"{stats['Verificado · Retrato']} retratos · "
               f"{stats['Verificado · Ícone']} PNGs avulsos · {stats['Mapas completos']} mapas completos · "
               f"{stats['Mapas por trechos']} por trechos")
    incomplete = stats['Mapas sem conjunto completo']
    if incomplete:
        summary += f' · {incomplete} mapas em original'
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

