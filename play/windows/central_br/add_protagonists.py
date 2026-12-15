"""Add verified clips from supplied BR files to the existing local comparison."""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree

from bno import hermes, motion, protagonists
from bno.wardrobe import inflate, sprites, tags

ENTRIES = {
    "Luta-13105204": ("Lâmina das Trevas · Veste de luta", "SP_skill2"),
    "Vila-10000401": ("Lâmina das Trevas · Vila", "run_2"),
    "Vila-10000301": ("Dançarina dos Ventos · Vila", "run_2"),
    "Vila-10000501": ("Punho de Pedra · Vila", "run_2"),
    "Ficha-10000501": ("Punho de Pedra · Ficha", "C_idle"),
}
MARKER = "const D="
DECODER = json.JSONDecoder()


def source_json(html):
    data, end = DECODER.raw_decode(html.split(MARKER,1)[1])
    tail = html.split(MARKER,1)[1][end:]
    if not tail.startswith(",P="):
        raise ValueError("Comparador de origem incompatível")
    pictures, _ = DECODER.raw_decode(tail[3:])
    return data, pictures


def build(previous, central, action_file, models, output):
    data, pictures = source_json(previous.read_text(encoding="utf-8"))
    names = hermes.read_catalog(central)["skills"]
    related = {}
    for node in ElementTree.parse(action_file).getroot():
        skill = node.get("id", "")
        label = names.get(skill)
        if skill.startswith("200004") and label and node.get("attackAction"):
            related.setdefault(node.get("attackAction"), []).append((skill, label[0]))

    for stem, (title, default) in ENTRIES.items():
        original = (models/(stem+".swf")).read_bytes()
        kind, key = stem.split("-")
        updated, _, _ = protagonists.render(original,kind,key)
        fps, ids, clips = motion.timeline(original)
        assert motion.timeline(updated) == (fps,ids,clips)
        before, _ = sprites(original)
        after, _ = sprites(updated)
        xml = next(ElementTree.fromstring(d[6:]) for tag,_,_,d in tags(inflate(original))
                   if tag==87 and d[6:].startswith(b"<actions "))
        actions = {}
        images = {}
        for name,(duration, layers) in clips.items():
            options = related.get(name, [])
            if kind=="Luta" and not options:
                continue
            parts = [[start,end,ids[k],*positions] for start,end,k,*positions in layers]
            used = {row[2] for row in parts}
            for idx in used-images.keys():
                images[idx] = []
                for raw in (before[idx],after[idx]):
                    digest = sha256(raw).hexdigest()[:20]
                    pictures[digest] = base64.b64encode(raw).decode("ascii")
                    images[idx].append(digest)
            action = xml.find(f'./action[@name="{name}"]')
            hits = sorted({int(f.get("index","0")) for f in action.iter("frame")
                           if "hit" in f.get("event","").split(",")})
            labels = list(dict.fromkeys(label for _,label in options if label and label!="0"))
            actions[name] = dict(title=" / ".join(labels) or name, ids=[code for code,_ in options],
                                 frames=duration, layers=parts, hits=hits, external=[], first=0,
                                 modified=sum(before[idx]!=after[idx] for idx in used))
        data[stem] = dict(title=title, fps=fps, actions=actions, images=images, initial=default)
        print(stem,len(actions))

    template = Path(__file__).with_name("compare.html").read_text(encoding="utf-8")
    template = template.replace("0.6.4 • Estudo de movimento","0.6.6 • Protagonistas no BR")
    template = template.replace("ANTES　0.6.3","ANTES").replace("ATUAL　0.6.4","TEMA ATUAL")
    template = template.replace("['10000101','13104401','10000201','13104402']", "Object.keys(D)")
    template = template.replace("pick.value='SP_skill_2';load()",
                                "pick.value=m.initial||'SP_skill_2';if(pick.selectedIndex<0)pick.selectedIndex=0;load()")
    template = template.replace("function seek(v){play(false);","function seek(v){if(!loaded)return;play(false);")
    template = template.replace("A prévia usa as imagens dos dois pacotes e o tempo de cada pose no arquivo de luta.",
        "A luta do Lâmina nesta prévia usa a veste 13105204. As opções de vila e ficha usam seus arquivos próprios.")
    payload = json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    output.write_text(template.replace("__DATA__",payload).replace("__PNG__",json.dumps(pictures)),encoding="utf-8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    for key in ("previous","central","action_file","models","output"):
        cli.add_argument(key, type=Path)
    build(**vars(cli.parse_args()))
