"""Analyze the Central BR export using the existing roster and farm assumptions."""
from datetime import date, timedelta
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
import json

LIMIT = 250_000
DEFAULT = ("10000101", "11000101", "11000201", "11000301")


def load_profile(path):
    with Path(path).open("rb") as file:
        raw = file.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("Perfil acima do limite")
    obj = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(obj, dict) or obj.get("schema") != 1 or obj.get("region") != "BR":
        raise ValueError("Exporte um perfil BR pela Central")
    data = obj.get("data")
    if not isinstance(data, dict) or any(type(v) not in (int, float, str, bool) for v in data.values()):
        raise ValueError("Dados do perfil inválidos")
    return data


def int_field(data, name, default=0, limit=10**9):
    try:
        return max(0, min(limit, int(float(data.get(name, default)))))
    except (ValueError, TypeError, OverflowError):
        return default


def farm(profile, catalog, today):
    mode = profile.get("mode", "base")
    days = int_field(profile, "days", 30, 365)
    if mode == "base":
        rows = catalog["est"]
        prefix, cycle = "c", 28
    elif mode == "personal":
        rows = [(x[0], x[3]) for x in catalog["user"]]
        prefix, cycle = "u", 30
    else:
        rows = []
        prefix, cycle = "", 1
    selected = [(name, int_field(profile, prefix+str(i), estimate))
                for i, (name, estimate) in enumerate(rows)
                if profile.get(prefix+"on"+str(i), mode == "base" or i not in (0,1,4))]
    if mode == "base" and selected:
        caution = "A previsão inclui fontes condicionais da referência comunitária."
    else:
        caution = "Confira a disponibilidade das fontes selecionadas na conta."
    cycle_income = sum(value for _, value in selected)
    gross = int((Decimal(cycle_income * days)/cycle).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    income = gross + int_field(profile, "extra")
    balance = int_field(profile, "balance") + income - int_field(profile, "spend")
    reserve = balance - int_field(profile, "hold")
    gold = int_field(profile, "gold") - int_field(profile, "cost") - int_field(profile, "safe")
    goal = int_field(profile, "goal", 40000)
    lines = [f"Período de {days} dias até {today+timedelta(days=days):%d/%m/%Y}",
             f"Entradas estimadas {income:,} • Saldo previsto {balance:,}",
             f"Livre após reserva {reserve:,} cupons • {gold:,} lingotes",
             f"Faltam {max(0, goal-balance):,} cupons para a meta" if goal else "Meta em aberto"]
    lines = [line.replace(",", ".") for line in lines]
    if min(reserve, gold) < 0:
        lines.append("A previsão compromete uma reserva. Revise os gastos do período.")
    if selected:
        top = sorted(selected, key=lambda row: -row[1])[:3]
        lines.append("Maiores entradas por ciclo")
        lines.extend(f"• {name} · {value}" for name, value in top)
    return lines + [caution]


def formation(profile, catalog):
    roster, skills = catalog["roster"], catalog["skills"]
    team = [str(profile.get("unit"+str(i), code)) for i, code in enumerate(DEFAULT)]
    if len(set(team)) != 4 or sum(key.startswith("10") for key in team) > 1:
        return ["Selecione quatro IDs distintos e até um protagonista na Central BR."]
    if not all(key in roster for key in team):
        return ["Há ninjas ausentes no catálogo local. Exporte a formação com a mesma versão."]
    available = [roster[key][1] for key in team]
    opening = str(profile.get("start", "0_20000112"))
    candidates = [(i, code) for i, codes in enumerate(available)
                  for code in codes if code in skills and skills[code][1] in (0,2)]
    if not candidates:
        return ["A formação carece de ataques ou esotéricas no catálogo."]
    chosen = next(((i,k) for i,k in candidates if f"{i}_{k}" == opening), candidates[0])
    chases = []
    for i, codes in enumerate(available):
        options = [k for k in codes if k in skills and skills[k][1] == 1]
        fallback = "20000118" if team[i] == DEFAULT[0] and "20000118" in options else next(iter(options), "")
        saved = str(profile.get(f"chase{i}", fallback))
        chases.append(saved if saved in options or saved == "" else fallback)

    def path(start):
        route = [start]
        state = skills[start[1]][3]
        used = set()
        while state:
            match = next(((i, k) for i, k in enumerate(chases)
                          if k and i not in used and skills[k][2] == state), None)
            if match is None:
                break
            route.append(match)
            used.add(match[0])
            state = skills[match[1]][3]
        return route

    current = path(chosen)
    best = max((path(start) for start in candidates), key=len)
    def label(pair):
        i, code = pair
        return f"{roster[team[i]][0]} · {skills[code][0]}"
    lines = [f"Abertura selecionada · {len(current)-1} perseguição(ões) possíveis"]
    lines.extend("• "+label(pair) for pair in current)
    if len(best) > len(current):
        lines.append(f"Outra abertura com {len(best)-1} perseguição(ões) possíveis")
        lines.extend("• "+label(pair) for pair in best)
    lines.append("Estimativa por encadeamento de estados e ordem das posições. Confira talentos e condições no jogo.")
    return lines
