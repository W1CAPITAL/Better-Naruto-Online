"""Apply the packaged festival once per changed resource, outside gameplay."""
from collections import Counter
from . import __version__, cosmetics as fx
from .cache_export import cache_locations
from .core import user_data_dir
from .wardrobe import WINTER, EXTENDED


def prepare(installation,art_root,preferred=None):
    mains_only = not (art_root/'Natal').is_dir()
    fx.ensure_idle()
    roots = cache_locations(installation,preferred)
    if not roots:
        return 'Cache ainda não encontrado • o BNO tenta novamente ao fechar o cliente'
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
    for folder,rows in profiles:
        try:
            current,_ = fx.apply(folder,rows,backup,pack,options)
        except (OSError,ValueError):
            unreadable += 1
            continue
        stats.update(current)
    mode='Visual BR' if mains_only else 'Natal'
    return (f"{mode} • {stats['Total']} aplicados • {stats['Em dia']} já ativos • "
            f"{stats['Luta']+stats['Vila']+stats['Ficha']} modelos • {stats['Ícone']} ícones • "
            f"{stats['Mapas sem conjunto completo']} mapas com arte original • "
            f"{stats['Ignorados']} incompatíveis • {unreadable} cache(s) indisponíveis")


def before_play(installation,art_root,preferred=None):
    """A missing asset must never stop the user from opening the client."""
    try:
        return prepare(installation,art_root,preferred)
    except ValueError as exc:
        if str(exc).startswith('Feche o cliente'):
            return 'Cliente aberto • o Natal será preparado quando ele fechar'
        return 'Natal adiado • confira o cache em Visual e música (ValueError)'
    except Exception as exc:
        return 'Natal adiado • confira o cache em Visual e música ('+type(exc).__name__+')'

