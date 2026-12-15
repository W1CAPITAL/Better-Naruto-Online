"""Prepare one local costume against its BR target. Never execute or copy donor code."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import zipfile

from bno import cosmetics, motion, outfit, wardrobe


def prepare(target, donor, destination):
    """Only use candidates whose visible BR poses can all be bound unambiguously."""
    original = cosmetics.limited(target)
    exchange = cosmetics.limited(donor)
    mapping = outfit.matching_poses(original, exchange)
    frames, actions = wardrobe.sprites(original)
    source, _ = wardrobe.sprites(exchange)
    if source == frames:
        raise ValueError('Mesmo conjunto de imagens')
    for colors in [96, 56, 40, 32, 24, 18]:
        images = dict(frames)
        for tag, other in mapping.items():
            if frames[tag] != source[other]:
                size = wardrobe.picture(frames[tag]).size
                images[tag] = outfit.fit_pose(source[other], size, colors)
        try:
            output, count, _ = outfit.full_swap(original, (images,actions))
        except ValueError as exc:
            if 'maior que o espaço' in str(exc):
                continue
            raise
        if (not cosmetics.unchanged_logic(original, output) or len(original)!=len(output)
                or motion.timeline(output)!=motion.timeline(original)):
            raise ValueError('Sequência alterada')
        ready, order = wardrobe.sprites(output)
        if any(wardrobe.picture(ready[k]).size!=wardrobe.picture(img).size for k,img in frames.items()):
            raise ValueError('Dimensões alteradas')
        with zipfile.ZipFile(destination, 'x', zipfile.ZIP_DEFLATED) as z:
            z.writestr('acoes.json', json.dumps(order,separators=(',',':')))
            z.writestr('timeline.sha256', outfit.signature(original))
            for tag, png in sorted(ready.items()):
                z.writestr(str(tag)+'.png', png)
        return {'BR':sha256(original).hexdigest(),'origem':sha256(exchange).hexdigest(),
                'pacote':sha256(destination.read_bytes()).hexdigest(),
                'poses':count,'ações':len(order)}
    raise ValueError('O traje não cabe na entrada BR')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description='Conferir sequência de traje para o cliente BR')
    parser.add_argument('target', type=Path, help='Modelo BR original')
    parser.add_argument('donor', type=Path, help='Modelo visual local, de qualquer região')
    parser.add_argument('output', type=Path, help='Novo arquivo ZIP de imagens')
    args = parser.parse_args()
    if args.output.suffix.lower() != '.zip':
        parser.error('Use um arquivo .zip novo')
    print(json.dumps(prepare(args.target,args.donor,args.output),ensure_ascii=False))
