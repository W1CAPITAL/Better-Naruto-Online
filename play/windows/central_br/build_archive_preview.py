"""Draw clips from the supplied BR bitmaps and MME timeline without loading a SWF."""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from bno.motion import timeline
from bno.wardrobe import sprites

ITEMS = (
    ("Chama Negra · efeito 2997", "PT_NarutoAlpha7.77Build300/assets/battle/effect/heiyan.swf",
     58148, "dran", "Efeito da tabela PT. A prévia não atribui um ninja ao efeito."),
    ("Modelo de luta 11004842", "PT_NarutoAlpha6.20Build302/assets/battle/role/left/11004842.swf",
     279331, "C_idle", "Modelo PT com ações originais. A associação com um personagem jogável ainda precisa de confirmação."),
)


def build(archive, destination):
    staged = []
    with ZipFile(archive) as source:
        for title,path,size,start,note in ITEMS:
            file = source.getinfo("resources/"+path)
            if file.file_size!=size:
                raise ValueError("Outro tamanho para "+path)
            raw=source.read(file)
            fps, ids, clips=timeline(raw)
            frames, _ = sprites(raw)
            ids_used = {row[2] for _, layers in clips.values() for row in layers}
            images={key:base64.b64encode(frames[ids[key]]).decode("ascii") for key in ids_used}
            staged.append(dict(title=title,path=path,sha256=sha256(raw).hexdigest(),start=start,
                               note=note,fps=fps,clips=clips,images=images))
    template=Path(__file__).with_name("archive_preview.html").read_text(encoding="utf-8")
    payload=json.dumps(staged,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    with destination.open("x",encoding="utf-8") as file:
        file.write(template.replace("/*DATA*/",payload))
    return [{"path": r["path"],"sha256":r["sha256"],"fps":r["fps"],"clips":len(r["clips"]),
             "images":len(r["images"])} for r in staged]


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("destination",type=Path)
    args=cli.parse_args()
    print(json.dumps(build(args.archive,args.destination),indent=2,ensure_ascii=False))
