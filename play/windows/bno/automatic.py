"""Apply the packaged festival once per changed resource, outside gameplay."""
from collections import Counter
import sqlite3
from . import __version__, cosmetics as fx
from .cache_export import cache_locations
from .core import user_data_dir
from .wardrobe import WINTER, EXTENDED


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


def prepare(installation,art_root,preferred=None,progress=lambda *_:None):
    progress(0,0,'Buscando o cache do jogo')
    mains_only = not (art_root/'Natal').is_dir()
    fx.ensure_idle()
    roots = cache_locations(installation,preferred)
    if not roots:
        return 'Cache ainda não encontrado • o BNO tenta novamente ao fechar o cliente'
    progress(0,0,'Lendo o inventário dos perfis')
    failures = Counter()
    def failed(error):
        failures[cache_error(error)] += 1

    profiles,_ = fx.scan_locations(roots,failed)
    if not profiles:
        return ('Falha na leitura · '+failure_summary(failures) if failures else
                'Sem recursos compatíveis no cache • aguardando modelos e mídias')
    pack = fx.Pack(art_root)
    stats = Counter()
    options = dict(theme=EXTENDED, effects=True, arena=fx.NATAL, map=WINTER,
                   tracks={'stage01':'Combate 07'} if 'Combate 07' in pack.tracks else {},
                   automatic=__version__,mains_only=mains_only)
    backup = user_data_dir()/'arte.sqlite3'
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
            current,_ = fx.apply(folder,rows,backup,pack,options,progress=update)
        except (OSError,ValueError,sqlite3.Error) as error:
            failed(error)
            continue
        stats.update(current)
    confirmed = stats['Em dia']+stats['Gravações do tema']
    if not confirmed and not stats['Restaurados pela preparação']:
        if failures:
            return 'Nenhuma alteração confirmada · '+failure_summary(failures)
        if stats['Manuais']:
            return f"0 aplicados · {stats['Manuais']} edições manuais preservadas"
        return ('0 aplicados · '
                f"{stats['Ignorados']} incompatíveis · {stats['Mapas sem conjunto completo']} mapas em original")
    models = sum(stats['Verificado · '+kind] for kind in fx.ACTORS)
    icons = stats['Verificado · Ícone']
    summary = (f"{stats['Gravações do tema']} aplicados · {stats['Em dia']} já ativos · "
               f"{models} modelos · {icons} ícones")
    incomplete = stats['Mapas sem conjunto completo']
    if incomplete:
        summary += f' · {incomplete} mapas em original'
    if stats['Restaurados pela preparação']:
        summary += f" · {stats['Restaurados pela preparação']} restaurados"
    if stats['Ignorados']:
        summary += f" · {stats['Ignorados']} incompatíveis"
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

