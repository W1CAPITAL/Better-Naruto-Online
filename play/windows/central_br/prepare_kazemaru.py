"""Bind the supplied Kazemaru effect drawings to confirmed BR action events for offline review."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile
import json
import re

from bno.motion import timeline
from bno.wardrobe import sprites

MODELS = ("10000101","13104401")
# Clip counts in this table are review settings. Event timestamps come from the BR MME.
MOVES = (
    ("entrada","Entrada",None,"C_entry",None,True),
    ("taijutsu","Ataque Taijutsu","20000101","A_1hit1","4026",False),
    ("cura","Jutsu de Cura","20000104","SP_skill_6","2030",True),
    ("chicotada","Chicotada Flutuante","20000107","A_1hit2","4033",False),
    ("dragao","Jutsu do Dragão da Água","20000116","SP_skill_1","2088",False),
    ("bisturi","Bisturi de Chakra","20000118","SP_skill_3","4001",False),
)


def by_id(path):
    return {node.get("id"):node for node in ElementTree.parse(path).getroot()}


def encode(data):
    return b64encode(data).decode("ascii")


def build(source, extract, xml, output):
    skills = by_id(xml/"SkillAction.xml")
    effects = by_id(xml/"Effect.xml")
    bank = {}
    with ZipFile(source) as z:
        stage = json.loads(z.read("staging.json"))
        if stage["canvas"]!=[128,96] or stage["anchor"]!=[64,86]:
            raise ValueError("Prancha Kazemaru incompatível")
        for entry in stage["frames"]:
            if entry["layer"]!="vfx":
                continue
            path = entry["path"]
            if not re.fullmatch(r"vfx/[a-z]+/\d{4}\.png",path):
                raise ValueError("Entrada de efeito incompatível")
            data = z.read(path)
            if sha256(data).hexdigest()!=entry["sha256"]:
                raise ValueError("Efeito alterado")
            bank.setdefault(entry["action"],[]).append((path,encode(data)))
    if sum(map(len,bank.values()))!=19:
        raise ValueError("Faltam quadros no banco Kazemaru")
    models = {}
    for model in MODELS:
        with ZipFile(extract) as z:
            candidates = [n for n in z.namelist()
                          if re.fullmatch(r"resources/PT_NarutoAlpha[\d.]+Build\d+/assets/battle/role/left/"+model+r"\.swf",n)]
            if len(candidates)!=1:
                raise ValueError("Modelo BR ausente ou ambíguo "+model)
            raw = z.read(candidates[0])
        refs, _ = sprites(raw)
        fps, ids, clips = timeline(raw)
        document = ElementTree.parse(xml/(model+".xml")).getroot()
        moves, parts = {}, {}
        for name,label,code,action,effect_id,stay in MOVES:
            node = document.find(f'./action[@name="{action}"]')
            if node is None or action not in clips or fps!=24:
                raise ValueError("Ação sem agenda PT")
            positions = {}
            def events(event):
                return sorted({int(t.get("index","0")) for t in node.iter("frame")
                               if event in t.get("event","").split(",")})
            if effect_id:
                skill = skills[code]
                if skill.get("attackAction")!=action or effect_id not in {n.get("id") for n in skill.findall("SkillEffect")}:
                    raise ValueError("Técnica fora da ação BR")
                start, = events("playSkillEffect")
                effect = effects[effect_id]
                positions = dict(resource=Path(effect.get("res")).name,
                                 offset=[float(v) for v in effect.get("pos","0,0").split(",")])
            else:
                start = 0
                positions = dict(resource=None,offset=[0,0])
            duration, rows = clips[action]
            for _,_,num,*_ in rows:
                if num not in parts:
                    parts[num] = encode(refs[ids[num]])
            moves[name] = dict(label=label, code=code, action=action, start=start, hits=events("hit"),
                               duration=duration, layers=rows, stationary=stay, **positions)
        models[model] = dict(fps=fps,moves=moves,parts=parts)
    payload=json.dumps(dict(models=models,vfx={k:[data for _,data in sorted(v)] for k,v in bank.items()}),
                       separators=(",",":"),ensure_ascii=False).replace("<","\\u003c")
    template=Path(__file__).with_name("kazemaru_review.html").read_text(encoding="utf-8")
    with output.open("x",encoding="utf-8") as file:
        file.write(template.replace("/*REVIEW*/",payload))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("source","extract","xml","output"):
        cli.add_argument(field,type=Path)
    build(**vars(cli.parse_args()))
