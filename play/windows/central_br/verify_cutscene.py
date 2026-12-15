"""Compare local source and review videos before attempting client playback."""
from argparse import ArgumentParser
from decimal import Decimal
from fractions import Fraction
from hashlib import file_digest
import json
from pathlib import Path
import subprocess


def run(command, *args):
    return subprocess.run([command, *map(str, args)], capture_output=True, check=True, timeout=120)


def probe(path, *args):
    proc = run("ffprobe", "-v", "error", "-of", "json", *args, path)
    return json.loads(proc.stdout)


def file_data(path):
    desc = probe(path,"-count_frames","-show_streams","-show_format")
    streams = desc["streams"]
    video, = [s for s in streams if s["codec_type"]=="video"]
    audio = [s for s in streams if s["codec_type"]=="audio"]
    if len(audio)>1:
        raise ValueError("Múltiplas trilhas de áudio exigem revisão")
    with path.open("rb") as stream:
        digest = file_digest(stream,"sha256").hexdigest()
    return {
        "bytes":path.stat().st_size, "sha256":digest, "width":video["width"], "height":video["height"],
        "video_codec":video["codec_name"], "pixel_format":video.get("pix_fmt"),
        "rate":video["r_frame_rate"], "frames":int(video["nb_read_frames"]),
        "duration_s":desc["format"].get("duration"), "container":desc["format"]["format_name"],
        "audio_codec": audio[0]["codec_name"] if audio else None,
        "audio_rate":audio[0]["sample_rate"] if audio else None,
        "channels":audio[0]["channels"] if audio else None,
    }


def packets(path, selector):
    desc=probe(path,"-select_streams",selector,"-show_packets","-show_data_hash","sha256",
               "-show_entries","packet=pts_time,dts_time,duration_time,size,data_hash")
    return desc.get("packets",[])


def timestamp(records, field):
    return [Fraction(r[field]) if field in r else None for r in records]


def inspect(before, after):
    orig, candidate = file_data(before),file_data(after)
    va, vb = packets(before,"v:0"),packets(after,"v:0")
    aa, ab = packets(before,"a:0"),packets(after,"a:0")
    identical_pts = bool(va and vb) and all(timestamp(va,k)==timestamp(vb,k) for k in ("pts_time","dts_time"))
    count_equal = orig["frames"] == candidate["frames"] and len(va)==len(vb)
    for path in (before,after):
        run("ffmpeg", "-hide_banner", "-loglevel", "error", "-xerror", "-i", path,
            "-map","0:v:0","-map","0:a:0?","-f","null","-")
    delta = None
    if orig["duration_s"] and candidate["duration_s"]:
        delta = int((Decimal(candidate["duration_s"])-Decimal(orig["duration_s"]))*1000)
    audio_equal = aa==ab
    format_equal = all(orig[k]==candidate[k] for k in
                       ("video_codec","pixel_format","container","audio_codec","audio_rate","channels"))
    blockers = []
    if not count_equal or not identical_pts:
        blockers.append("quadros_ou_tempos_divergem")
    if not audio_equal:
        blockers.append("pacotes_de_audio_divergem")
    if candidate["bytes"] != orig["bytes"]:
        blockers.append("tamanho_incompativel_com_a_entrada_fixa_do_cache")
    if not format_equal:
        blockers.append("codec_ou_container_alterado")
    if delta:
        blockers.append("duracao_declarada_diverge")
    report = dict(original=orig,review=candidate,video_packets=[len(va),len(vb)],
                  audio_packets=[len(aa),len(ab)],frame_count_equal=count_equal,
                  video_pts_dts_equal=identical_pts,audio_payload_timing_equal=audio_equal,
                  declared_duration_delta_ms=delta,compatibility_blockers=blockers,client_tested=False)
    return report


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("original",type=Path)
    cli.add_argument("review",type=Path)
    cli.add_argument("--output",type=Path)
    args=cli.parse_args()
    payload=json.dumps(inspect(args.original,args.review),indent=2,ensure_ascii=False)+"\n"
    if args.output:
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(payload)
    else:
        print(payload,end="")
