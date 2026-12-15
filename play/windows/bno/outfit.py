"""Match visual material to the local battle clips without importing client logic."""
from . import motion
from .wardrobe import sprites, picture, paint, moving_poses, encode
from PIL import Image


def bind(mapping, key, donor):
    if mapping.setdefault(key, donor) != donor:
        raise ValueError('A mesma pose teria desenhos diferentes em duas ações')


def full_swap(raw, source, tone=0):
    """For a legacy pose ZIP there are no time codes. Require 1:1 action lists."""
    frames, actions = sprites(raw)
    other, sequence = source
    mapping = {}
    for name, keys in actions.items():
        refs = sequence.get(name, ())
        if len(keys) != len(refs):
            raise ValueError('Faltam poses de luta em ' + name)
        for target, ref in zip(keys, refs):
            bind(mapping, target, ref)
    if moving_poses(frames, actions, other, mapping) != mapping:
        raise ValueError('O modelo perderia movimento')
    for k, ref in mapping.items():
        if frames[k] == other[ref]:
            continue
        if min(picture(frames[k]).size) < 8:
            raise ValueError('Pose sem espaço para substituição')
        alt = picture(other[ref]).convert('RGBA')
        if min(alt.size) < 8 or bool(alt.getbbox()) != bool(picture(frames[k]).convert('RGBA').getbbox()):
            raise ValueError('Pose de luta sem imagem')
    # Re-key by target before composing. No nearest-index fallback.
    fitted = {**frames, **{k:other[ref] for k,ref in mapping.items()}}
    rendered, count, swapped = paint(raw, tone, (fitted, actions))
    actual, order = sprites(rendered)
    if order != actions or any(actual[k] == frames[k] and frames[k] != fitted[k]
                               and min(picture(frames[k]).size) >= 8 for k in mapping):
        raise ValueError('Troca parcial de traje')
    return rendered, count, swapped


def check_body_bounds(before,after,*,battle=False):
    """Reject a smaller or incomplete body replacement, including the charge poses."""
    original,_ = sprites(before)
    edited,_ = sprites(after)
    for key,old in original.items():
        new = edited[key]
        if old==new:
            continue
        a = picture(old).convert('RGBA').getbbox()
        b = picture(new).convert('RGBA').getbbox()
        if not a or not b:
            if a!=b:
                raise ValueError('Transparência incompatível no modelo')
            continue
        height = a[3]-a[1]
        if height>=24 and ((b[3]-b[1])*5<height*4 or abs(a[3]-b[3])*5>height):
            raise ValueError('A veste alteraria a escala ou a altura do personagem')

    if not battle:
        return
    idle,charge = motion.charge_body_tags(before,original)
    def altered(key):
        a = picture(original[key]).convert('RGBA').convert('RGBa')
        b = picture(edited[key]).convert('RGBA').convert('RGBa')
        return a.size!=b.size or a.tobytes()!=b.tobytes()

    if charge and any(altered(key) for key in idle) and any(not altered(key) for key in charge):
        raise ValueError('Traje sem todos os quadros de preparo do jutsu')


def matching_poses(target, donor, reviewed=None):
    """Map numeric MME assets by layer and time. A backup clip may reuse known poses."""
    fps, ids, clips = motion.timeline(target)
    rate, other, source = motion.timeline(donor)
    if rate != fps:
        raise ValueError('Ritmo de luta incompatível')
    mapping = dict(reviewed or {})
    needed = set()
    for name, (duration, layers) in clips.items():
        needed.update(q[2] for q in layers)
        if name not in source:
            continue
        length, refs = source[name]
        if length != duration or len(layers) != len(refs):
            raise ValueError('Duração incompatível em ' + name)
        for dst, src in zip(layers, refs):
            if dst[:2] != src[:2]:
                raise ValueError('Intervalo incompatível em ' + name)
            bind(mapping, dst[2], src[2])
    if not needed <= mapping.keys() <= ids.keys() or not set(mapping.values()) <= other.keys():
        raise ValueError('Faltam imagens para a sequência de luta')
    return {ids[k]:other[v] for k,v in mapping.items()}


def fit_pose(data, size, colors):
    # The BR bitmap slot controls the hit anchor. Keep the original actor height
    # for narrow slots (cape, wings) instead of scaling the whole actor down.
    image = picture(data).convert('RGBA')
    width, height = size
    if min(*image.size, width, height) < 8:
        raise ValueError('Dimensão incompatível')
    w = min(width, round(image.width * height / image.height))
    scaled = image.resize((max(1,w),height), Image.Resampling.LANCZOS)
    result = Image.new('RGBA', size)
    result.paste(scaled, ((width-w)//2,0))
    return encode(result, colors)


def exclusive_tags(raw, action, cues):
    """Only the actor's private, visible bitmap tags can receive local skill cues."""
    _, ids, clips = motion.timeline(raw)
    owners = {}
    for name, (_, layers) in clips.items():
        for start, end, idx, *params in layers:
            if params[-1] > 0:
                owners.setdefault(ids[idx], set()).add(name)
    if any(i not in ids or owners.get(ids[i]) != {action} for i in cues):
        raise ValueError('Pose ausente ou compartilhada em ' + action)
    return {ids[i]: cue for i, cue in cues.items()}


def signature(raw):
    """Fingerprint the BR action XML (including events) and public symbol table."""
    from hashlib import sha256
    from .wardrobe import tags, inflate
    h = sha256()
    for tag, _, _, data in tags(inflate(raw)):
        if tag == 76 or (tag == 87 and data[6:].startswith(b'<actions ')):
            h.update(len(data).to_bytes(4, 'little'))
            h.update(data)
    return h.hexdigest()
