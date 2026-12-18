"""Clear only the recognized CEF block files of discovered game profiles."""
from pathlib import Path
import tempfile

from . import cosmetics
from .cache_export import CACHE_FILES, cache_locations


def clear_profile(folder):
    files = []
    for entry in folder.iterdir():
        if CACHE_FILES.fullmatch(entry.name):
            cosmetics.valid_file(entry)
            files.append(entry)
    with cosmetics.exclusive(folder/'index') as stream:
        if stream.read(4)!=b'\xc3\xca\x03\xc1':
            raise ValueError('Índice de cache inválido')
    with cosmetics.exclusive(folder/'data_1') as stream:
        if stream.read(4)!=b'\xc3\xca\x04\xc1':
            raise ValueError('Bloco de cache inválido')

    # Move the index first so this profile is no longer discoverable while
    # clearing it. Roll back if any cache body is still locked.
    cosmetics.ensure_idle()
    files.sort(key=lambda path:path.name!='index')
    staging = Path(tempfile.mkdtemp(prefix='bno-cache-',dir=folder.parent))
    moved = []
    try:
        for file in files:
            file.rename(staging/file.name)
            moved.append(file)
    except OSError:
        for file in reversed(moved):
            saved = staging/file.name
            if not file.exists():
                saved.rename(file)
        if not any(staging.iterdir()):
            staging.rmdir()
        raise

    for file in moved:
        (staging/file.name).unlink()
    staging.rmdir()


def clear(installation,preferred=None):
    cosmetics.ensure_idle()
    known = cache_locations(installation)
    roots = cache_locations(installation,preferred) if preferred else known
    if not roots:
        return 'Nenhum cache do jogo encontrado'
    cleared, failed, skipped = 0, 0, 0
    for folder in roots:
        try:
            # A manually selected parent can contain unrelated browsers.
            # Only include additional caches with recognised BR game media.
            if folder not in known and not cosmetics.scan(folder,profile_only=True):
                skipped += 1
                continue
            clear_profile(folder)
        except (OSError,ValueError):
            failed += 1
        else:
            cleared += 1
    if failed:
        return f'Limpeza do cache · {cleared} concluídos · {failed} indisponíveis · feche o jogo e tente novamente'
    if not cleared and skipped:
        return 'Nenhum cache com mídias do jogo identificado na pasta escolhida'
    return f'Cache limpo · {cleared} perfil(is) · abra o jogo, visite a área e feche pelo BNO para preparar a arte'
