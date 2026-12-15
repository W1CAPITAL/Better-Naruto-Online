"""Build an offline audit of the documented PT asset paths and supplied ZIPs."""
import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import re
from zipfile import ZipFile

RESOURCE = re.compile(
    r'(?:resources/)?(?:upstream/cdnnaruto-pt\.oasgames\.com/)?(?:Versões/)?'
    r'([a-z]{2,5}_NarutoAlpha\d+(?:\.\d+)+Build\d+)/'
    r'(assets/battle/(?:role/(?:left|right)|effect|video)/[a-z\d_./-]+\.(?:swf|flv|f4v|mp4))',
    re.I,
)
HEROES = {
    "10000301":"Dançarina dos Ventos", "10000401":"Lâmina das Trevas",
    "10000501":"Punho de Pedra", "13105204":"Lâmina das Trevas · veste 13105204",
}


def prior(path):
    text = path.read_text(encoding="utf-8-sig")
    return json.JSONDecoder().raw_decode(text.split("const D=",1)[1].lstrip())[0]


def valid_path(value):
    return not any(piece in ("", ".", "..") for piece in value.split("/"))


def lookup(path, seen):
    index = defaultdict(list)
    with gzip.open(path,"rt",encoding="utf-8") as file:
        for line in file:
            name, size = line.rstrip("\n").split("\t")
            match = RESOURCE.fullmatch(name)
            if match and valid_path(name):
                build, resource = match.groups()
                if resource.lower() in seen and build.upper().startswith("PT_"):
                    index[resource.lower()].append([build,int(size)])
    return index


def survey(archives):
    records = defaultdict(dict)
    counts = []
    for archive in archives:
        builds = Counter()
        with ZipFile(archive) as z:
            for info in z.infolist():
                path = info.filename.replace("\\","/")
                match = RESOURCE.fullmatch(path)
                if not match or not info.file_size or info.flag_bits&1 or not valid_path(path):
                    continue
                tag, resource = match.groups()
                resource = resource.lower()
                builds[tag]+=1
                sig = (tag.lower(),info.file_size,info.CRC)
                row = records[resource].setdefault(sig,[tag,info.file_size,f"{info.CRC:08x}",[]])
                if archive.name not in row[3]:
                    row[3].append(archive.name)
        counts.append([archive.name,sum(builds.values()),len(builds)])
    return {k:list(v.values()) for k,v in records.items()},counts


def build(previous, index, embedded_file, archives, output):
    data = prior(previous)
    for key, label in HEROES.items():
        if key in data["units"]:
            data["units"][key][0] = label
        elif key == "13105204":
            data["units"][key] = [label,key,data["units"]["10000401"][2]]
    wanted = {r[1].lower() for info in data["actions"].values() for r in info[2]}
    wanted |= {f'assets/battle/role/{side}/{info[1]}.swf'
               for info in data["units"].values() if info[1] for side in ("left","right")}
    records, sources = survey(archives)
    wanted.update(records)
    claims = json.loads(embedded_file.read_text(encoding="utf-8"))
    embedded = defaultdict(list)
    for claim in claims:
        match = RESOURCE.fullmatch("PT_NarutoAlpha1.0Build1/"+claim["path"])
        if not match or claim["path"].lower() not in wanted:
            continue
        embedded[claim["path"].lower()].append({"bytes":claim["bytes"],"source":claim["source"],
                                                "digest":claim["sha256"]})
    data = dict(units=data["units"], actions=data["actions"], base=records,
                sources=sources, catalog=lookup(index,wanted), embedded=embedded)
    html = Path(__file__).with_name("version_audit.html").read_text(encoding="utf-8")
    payload = json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    with output.open("x",encoding="utf-8") as file:
        file.write(html.replace("/*INDEX*/",payload))
    print({"battle_paths": len(records), "pt_tags": len({r[0] for v in records.values() for r in v
           if r[0].upper().startswith("PT_")}),"catalog_paths":len(data["catalog"]),
           "embedded":len(embedded),"sources":sources})


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("previous","index","embedded","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("archives",type=Path,nargs="+")
    args=cli.parse_args()
    build(args.previous,args.index,args.embedded,args.archives,args.output)
