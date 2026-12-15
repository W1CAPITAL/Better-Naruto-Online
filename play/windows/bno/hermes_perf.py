"""Summarize existing Direct3D counters and local process measurements."""
from math import isfinite
from statistics import median
from time import monotonic, sleep

import psutil


def capture_numbers(numbers, busy, limit, state, now):
    if len(numbers) not in (5, 8, 10) or not all(isfinite(x) and x >= 0 for x in numbers):
        return None
    native, generated, output, width, height = numbers[:5]
    repeated, uncertain = numbers[8:10] if len(numbers) == 10 else (None, None)
    return dict(at=now, captured=native, generated=generated, output=output,
                width=width, height=height, repeated=repeated, uncertain=uncertain,
                busy=busy, target=limit, live=state == 0)


def window_summary(samples, now, limit=10):
    rows = [row for row in samples if row["live"] and 0 <= now-row["at"] <= limit]
    if len(rows) < 3:
        return None
    end = rows[-1]
    rows = [row for row in rows if all(row[key] == end[key] for key in ("width","height","target"))]
    if len(rows) < 3:
        return None
    def midpoint(key):
        values = [r[key] for r in rows if r[key] is not None]
        return round(median(values),1) if values else None
    summary = {key: midpoint(key) for key in ("captured","generated","output","repeated","uncertain","busy")}
    summary.update(samples=len(rows), target=end["target"], resolution=f'{end["width"]:.0f} × {end["height"]:.0f}')
    return summary


def measure_processes(game_pid, render_pid, seconds=3):
    processes = []
    for label, pid in (("Jogo", game_pid), ("Vídeo BNO", render_pid)):
        if not pid:
            continue
        try:
            process = psutil.Process(pid)
            process.cpu_percent()
            processes.append((label, process))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    if processes:
        sleep(seconds)
    result = []
    cores = psutil.cpu_count() or 1
    for label, process in processes:
        try:
            if process.is_running():
                result.append(dict(label=label, cpu=round(process.cpu_percent()/cores,1),
                                   ram_mib=round(process.memory_info().rss/(1<<20))))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return result


def report(frame, processes):
    lines = ["Desempenho"]
    lines.extend(f"{row['label']} · CPU {row['cpu']:.1f}% do total · RAM residente {row['ram_mib']} MiB"
                 for row in processes)
    if frame is None:
        return lines + ["Abra o jogo com a apresentação BNO ativa por alguns segundos e meça novamente."]
    lines.append(f"Mediana de {frame['samples']} amostras recentes em {frame['resolution']}")
    lines.append(f"{frame['captured']:.1f} capturas novas/s · {frame['generated']:.1f} quadros gerados/s · {frame['output']:.1f} FPS de saída")
    if frame["repeated"] is not None:
        lines.append(f"{frame['repeated']:.1f} capturas repetidas/s · {frame['uncertain']:.1f} sem comparação/s")
    if frame["busy"] is not None:
        lines.append(f"Tempo ocupado no processamento de vídeo · {frame['busy']:.1f}%")
    if frame["target"] and frame["output"] < .8 * frame["target"]:
        lines.append(f"Saída abaixo da meta de {frame['target']} FPS. Compare com o perfil Leve na mesma cena.")
    return lines
