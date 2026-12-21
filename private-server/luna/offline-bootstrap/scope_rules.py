"""Scope for outgoing attacks, based on the Portuguese SkillCFG shipped with this build."""
from functools import lru_cache
import re

LABELS={'poison':r'veneno|envenenamento|toxicidade','burn':r'chamas|queimadura',
        'sealed':r'selamento|\bselo\b','sleep':r'\bsono\b','blind':'cegueira',
        'palsy':r'paralisia','confused':'confusão','marked':r'\bmarca\b',
        'disabled':'imobilidade','bleeding':'laceração','weak':'fraqueza',
        'suppress_status':r'supressão de imunidade a status'}
TEAM=re.compile(r'(?:tod[oa]s? (?:os |as )?)?(?:equipe (?:de |do )?(?:inimig[oa]|adversári[oa])|grupo (?:inimigo|adversário))|(?:todos os|aos|dos) inimigos\b')
COUNT=re.compile(r'(?<![\d,])(\d{1,2}) (?:inimigos?|adversários?|alvos?|ninjas inimigos?|unidades inimigas?)\b')
SINGLE=re.compile(r'(?:ao? |do |no )(?:alvo|inimigo|adversário) (?:escolhido|selecionado|visado|designado)')


@lru_cache(maxsize=8192)
def description(sid):
    from native_fight import catalog_skills
    row=catalog_skills().get(sid)
    if row is None:
        return ''
    return ' '.join(re.sub('<[^>]*>', '', row.findtext('desc') or '').lower().split())


@lru_cache(maxsize=8192)
def scope(sid):
    if sid in (21001944,21001948):
        return -1
    text=description(sid)
    if text.startswith('persegue'):
        text=re.split(r'causa(?:ndo)? |ataca ',text,maxsplit=1)[-1]
    text=re.split(r'[.!]|caso |se o alvo |se houver |sempre que ',text,maxsplit=1)[0]
    count=COUNT.search(text)
    if count:
        return min(27,max(1,int(count[1])))
    if 'linha de inimigos' in text or 'uma linha inimiga' in text or 'linha inimiga à frente' in text:
        return -1
    if TEAM.search(text):
        return 27
    return 1


def others(sid,dest,team):
    n=scope(sid)
    if n==-1:
        # The native battlefield uses a three-column, row-major grid per player.
        return [u for u in team if u is not dest and u.pos//3==dest.pos//3] if dest.pos<100 else [
            u for u in team if u is not dest and (u.pos-100)//3==(dest.pos-100)//3]
    return [u for u in team if u is not dest][:n-1]


@lru_cache(maxsize=8192)
def effects(sid,secondary):
    from native_fight import BUFF_RULES,technique
    text=description(sid)
    result={}
    for buff in technique(sid).buffs:
        if buff not in BUFF_RULES:
            continue
        kind,turns,hint=BUFF_RULES[buff]
        match=re.search(LABELS[kind],text)
        if secondary:
            if not match:
                continue
            clause=re.split(r'[.;]',text[match.end():],maxsplit=1)[0]
            single=SINGLE.search(clause)
            if single and not (TEAM.search(clause[:single.start()]) or COUNT.search(clause[:single.start()])):
                continue
            if SINGLE.search(text[:match.start()]) and not TEAM.search(clause) and not COUNT.search(clause):
                continue
        if match:
            duration=re.match(r'(?: grave)? (?:por|durante) (\d) rodada',text[match.end():])
            if duration:
                turns=max(1,int(duration[1]))
        result[kind]=(turns,hint)
    return sorted(result.items(),key=lambda row:row[0]!='suppress_status')


def apply(sid,target,hints,secondary=False):
    for effect,(turns,hint) in effects(sid,secondary):
        if target.effect(effect,turns) and hint:
            hints.append((target.pos,hint))


@lru_cache(maxsize=8192)
def immunity(sid):
    from native_fight import catalog_skills
    row=catalog_skills().get(sid)
    if row is None or row.findtext('type')!='3':
        return False
    text=re.split(r'[.;]',description(sid))[0]
    if re.search(r'caso |rodada|se |sempre|enquanto|quando|aliados|equipe|supressão|exceto|após|inimigos|ao receber',text):
        return False
    return bool(re.search(r'\b(?:imune|imunidade)\b.{0,75}(?:status|efeitos?) negativos?',text))
