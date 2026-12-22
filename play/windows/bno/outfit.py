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


MIN_BODY_MASS = .60


def check_body_bounds(before,after,*,battle=False):
    """Reject incomplete bodies and extreme width/height collapse in visible actor poses."""
    original,_ = sprites(before)
    edited,_ = sprites(after)
    fps, ids, clips = motion.timeline(before,bounds_only=not battle and signature(before)==signature(after))
    if battle:
        idle,charge = motion.charge_body_tags(before,original)
        body_keys = idle | charge
    else:
        body_keys = set()
        for name,(duration,layers) in clips.items():
            if name == 'C_idle' or name.startswith(('idle_', 'run_')):
                body_keys.update(ids[row[2]] for row in layers if row[-1] > 0 and row[7] != 0 and row[8] != 0)
        # Keep only body-sized poses; tiny effects, shadows and accessory layers are not bodies.
        measured = {}
        for key in body_keys:
            box = picture(original[key]).convert('RGBA').getchannel('A').getbbox()
            if box:
                w,h = box[2]-box[0],box[3]-box[1]
                if h >= 24 and w >= 10:
                    measured[key] = (w,h)
        max_h = max((h for w,h in measured.values()),default=0)
        body_keys = {key for key,(w,h) in measured.items() if h >= max_h*.65 and w >= 10}
    reference = max((picture(original[k]).height for k in body_keys),default=0)
    for key,old in original.items():
        new = edited[key]
        if old==new:
            continue
        original_alpha=picture(old).convert('RGBA').getchannel('A')
        new_alpha=picture(new).convert('RGBA').getchannel('A')
        if original_alpha.getextrema()[0]<16 and new_alpha.getextrema()[0]>200:
            raise ValueError('Fundo opaco na silhueta')
        a = original_alpha.getbbox()
        b = new_alpha.getbbox()
        if not a or not b:
            if a!=b:
                raise ValueError('Transparência incompatível no modelo')
            continue
        old_w,old_h = a[2]-a[0],a[3]-a[1]
        new_w,new_h = b[2]-b[0],b[3]-b[1]
        if old_h>=24 and (new_h*5<old_h*4 or abs(a[3]-b[3])*5>old_h):
            raise ValueError('A veste alteraria a escala ou a altura do personagem')
        if old_h>=24 and (key in body_keys or (reference and old_h>=reference*.65 and old_w>=10)):
            def mass(alpha):
                return sum(i*n for i,n in enumerate(alpha.histogram()))
            weight=mass(original_alpha)
            if not MIN_BODY_MASS*weight<=mass(new_alpha)<=1.65*weight:
                raise ValueError('Área da silhueta incompatível')
            # A cape or weapon may be narrow; only actor-body poses are guarded here.
            if new_h*100 >= old_h*80 and (new_w*100 < old_w*62 or new_w*old_h*100 < old_w*new_h*62):
                raise ValueError('A largura ou proporção da silhueta do personagem é incompatível')

    if battle:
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


def check_walk(frames,actions,output):
    """Validate every visible body in a compiled movement variant."""
    if not any(a.startswith(('idle_','run_')) for a in actions):
        raise ValueError('Sem ciclo de movimento')
    for k in {k for a,seq in actions.items() if a.startswith(('idle_','run_')) for k in seq}:
        before=picture(frames[k]).convert('RGBA')
        if min(before.size)<10 or before.height<36 or not before.getbbox():
            continue
        after=picture(output[k]).convert('RGBA')
        if before.size!=after.size or before.convert('RGBa').tobytes()==after.convert('RGBa').tobytes():
            raise ValueError('Pose sem figurino no ciclo de movimento')
