"""Apply the packaged festival once per changed resource, outside gameplay."""
from collections import Counter
from . import __version__, cosmetics as fx
from .cache_export import cache_locations
from .core import user_data_dir
from .wardrobe import WINTER, EXTENDED


def prepare(installation,art_root,preferred=None,progress=lambda *_:None):
    progress(0,0,'Buscando o cache do jogo')
    mains_only = not (art_root/'Natal').is_dir()
    fx.ensure_idle()
    roots = cache_locations(installation,preferred)
    if not roots:
        return 'Cache ainda não encontrado • o BNO tenta novamente ao fechar o cliente'
    progress(0,0,'Lendo o inventário dos perfis')
    profiles,unreadable = fx.scan_locations(roots)
    if not profiles:
        return ('Cache em uso ou inacessível • tente com o cliente fechado' if unreadable else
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
        except (OSError,ValueError):
            unreadable += 1
            continue
        stats.update(current)
    confirmed = stats['Em dia']+stats['Gravações do tema']
    if not confirmed and not stats['Restaurados pela preparação']:
        if unreadable:
            return f'Nenhuma alteração confirmada · {unreadable} cache(s) indisponíveis'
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
    if stats['Ignorados'] or unreadable:
        summary += f" · {stats['Ignorados']} incompatíveis · {unreadable} cache(s) indisponíveis"
    return summary


def before_play(installation,art_root,preferred=None,progress=lambda *_:None):
    """A missing asset must never stop the user from opening the client."""
    try:
        return prepare(installation,art_root,preferred,progress)
    except ValueError as exc:
        if str(exc).startswith('Feche o cliente'):
            return 'Cliente aberto • o Natal será preparado quando ele fechar'
        return 'Natal adiado • confira o cache em Visual e música (ValueError)'
    except Exception as exc:
        return 'Natal adiado • confira o cache em Visual e música ('+type(exc).__name__+')'

