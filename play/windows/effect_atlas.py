"""Offline authoring tool for the four-row festival effect atlas."""
import argparse
import io
import json
import zipfile
from pathlib import Path
from PIL import Image

NAMES = ('01-Onda-de-agua', '02-Tubarao-de-agua', '03-Cura', '04-Veneno')


def split_atlas(image):
    """Split four rows of four frames, preserving cell registration and alpha."""
    if min(image.size) < 32 or max(image.size) > 4096:
        raise ValueError('Atlas fora dos limites de 32 a 4096 pixels')
    image = image.convert('RGBA')
    w, h = image.size
    size = ((w + 3)//4, (h + 3)//4)
    rows = []
    for row in range(4):
        frames = []
        for col in range(4):
            box = (round(col*w/4), round(row*h/4),
                   round((col+1)*w/4), round((row+1)*h/4))
            cell = image.crop(box)
            # Discard almost transparent RGB debris, not the soft visible edges.
            cell.paste((0,0,0,0), mask=cell.getchannel('A').point(lambda a: 255 if a <= 7 else 0))
            if not cell.getchannel('A').point(lambda a: 255 if a >= 64 else 0).getbbox():
                raise ValueError(f'Quadro vazio: linha {row+1}, coluna {col+1}')
            frame = Image.new('RGBA', size)
            frame.paste(cell, ((size[0]-cell.width)//2, size[1]-cell.height))
            frames.append(frame)
        rows.append(frames)
    return rows


def write_sequences(image, destination):
    """Write neutral art sequences, not target effect IDs or game timing."""
    rows = split_atlas(image)
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    paths = [destination/(name+'.zip') for name in NAMES]
    if any(p.exists() for p in paths):
        raise FileExistsError('Use uma pasta nova para preservar as sequencias existentes')
    for p, frames in zip(paths, rows):
        with zipfile.ZipFile(p, 'x', zipfile.ZIP_DEFLATED) as z:
            z.writestr('acoes.json', json.dumps({'effect': list(range(4))}))
            for i, frame in enumerate(frames):
                out = io.BytesIO()
                frame.save(out, 'PNG', optimize=True)
                z.writestr(f'{i}.png', out.getvalue())
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('atlas', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    with Image.open(args.atlas) as atlas:
        paths = write_sequences(atlas, args.destination)
    print(f'{len(paths)} sequencias criadas; nenhum arquivo do jogo alterado.')


if __name__ == '__main__':
    main()
