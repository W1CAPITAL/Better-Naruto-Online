"""Apply the packaged festival once per changed resource, outside gameplay."""
from collections import Counter
from . import __version__, cosmetics as fx
from .cache_export import cache_location
from .core import user_data_dir
from .wardrobe import WINTER, EXTENDED


def prepare(installation,art_root):
    mains_only = not (art_root/'Natal').is_dir()
    fx.ensure_idle()
    base = cache_location(installation)
    if not base:
        return 'Primeira visita • tema automático na próxima abertura'
    pack = fx.Pack(art_root)
    profiles = fx.scan(base)
    if not profiles:
        return 'Sem recursos em cache • o tema continua ativo'
    stats = Counter()
    options = dict(theme=EXTENDED, effects=True, arena=fx.NATAL, map=WINTER,
                   tracks={'stage01':'Combate 07'} if 'Combate 07' in pack.tracks else {},
                   automatic=__version__,mains_only=mains_only)
    backup = user_data_dir()/'arte.sqlite3'
    for folder,rows in profiles:
        current,_ = fx.apply(folder,rows,backup,pack,options)
        stats.update(current)
    mode='Visual BR' if mains_only else 'Natal'
    return (f"{mode} • {stats['Total']} aplicados • {stats['Em dia']} já ativos • "
            f"{stats['Ícone']} ícones • {stats['Ignorados']} incompatíveis • "
            f"{stats['Poses trocadas']} poses gravadas")


def before_play(installation,art_root):
    """A missing asset must never stop the user from opening the client."""
    try:
        return prepare(installation,art_root)
    except Exception as exc:
        return 'Natal adiado • confira o cache em Visual e música ('+type(exc).__name__+')'

