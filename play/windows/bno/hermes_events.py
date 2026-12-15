"""Read the public BR announcements index on demand."""
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import unicodedata
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.error import URLError

BASE = "https://forum-narutopt.narutowebgame.com/"
PATH = re.compile(r"/?page/show-post-([0-9]{1,9})-1\.html(?:[?#].*)?")
TITLE = re.compile(r"(?:Novidades da Atualização|Atualização de Eventos|Manutenção de Rotina)"
                   r".*?\b(\d{1,2}) de ([a-zç]+) de (20\d{2})\b", re.I)
MONTHS = ("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
          "agosto", "setembro", "outubro", "novembro", "dezembro")
LIMIT = 2 << 20
ARTICLE = "https://naruto.narutowebgame.com/pt/articlelist/notice/anuncio_de_manutencao_de_rotina_"
DURATION = re.compile(r"^Duração\s*:\s*(\d{1,2})(?:\s+de\s+([a-zç]+))?\s+(?:a|até)\s+(\d{1,2})\s+de\s+([a-zç]+)", re.I)
NUMBERED = re.compile(r"^(\d{1,2})[)]\s+(.{2,125})$")
LEVEL = re.compile(r"^Nível necessário\s*:\s*(\d{1,3})\b", re.I)



def clean(value):
    return " ".join(unicodedata.normalize("NFC", value).split())


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.current = None
        self.notices = {}

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href") or ""
            self.current = [PATH.fullmatch(href.removeprefix(BASE)), []]

    def handle_data(self, data):
        if self.current and self.current[0]:
            self.current[1].append(data)

    def handle_endtag(self, tag):
        if tag != "a" or not self.current:
            return
        path, parts = self.current
        self.current = None
        title = clean("".join(parts))
        stamp = TITLE.search(title)
        if not path or not stamp:
            return
        day, month, year = stamp.groups()
        try:
            starts = date(int(year), MONTHS.index(month.lower()) + 1, int(day))
        except ValueError:
            return
        key = path.group(1)
        self.notices[key] = dict(id=key, title=title[:160], starts=starts.isoformat(),
                                 url=f"{BASE}page/show-post-{key}-1.html")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        return None


def public_html(url):
    request = Request(url, headers={"User-Agent": "BNO-Hermes/0.6.6", "Accept": "text/html"})
    with build_opener(NoRedirect()).open(request, timeout=8) as response:
        if response.headers.get_content_type() != "text/html":
            raise ValueError("Resposta oficial incompatível")
        data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError("Página oficial acima do limite")
        return data.decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def read_index():
    page = Links()
    page.feed(public_html(BASE))
    page.close()
    if not page.notices:
        raise ValueError("Nenhum anúncio datado reconhecido no índice")
    return sorted(page.notices.values(), key=lambda row: row["starts"], reverse=True)[:20]


class ArticleText(HTMLParser):
    blocks = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4"}
    ignored = {"script", "style"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.content = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.ignored:
            self.hidden += 1
        if not self.hidden and tag in self.blocks:
            self.content.append("\n")

    def handle_endtag(self, tag):
        if tag in self.ignored:
            self.hidden = max(0, self.hidden-1)
        if not self.hidden and tag in self.blocks:
            self.content.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.content.append(data)


def read_article(html, starts):
    text = ArticleText()
    text.feed(html)
    text.close()
    # Only scheduled entries following the heading. Descriptions and rewards
    # contain numbered lists, so each event must have its own duration line.
    lines = [clean(x) for x in "".join(text.content).splitlines() if clean(x)]
    section = next((i for i, line in enumerate(lines)
                    if re.fullmatch(r"(?:\d+[.)]\s*)?Atualizaç(?:ão|ões) de Eventos", line, re.I)), None)
    if section is None:
        return []
    entries = []
    pending = None
    for line in lines[section+1:]:
        heading = NUMBERED.fullmatch(line)
        if heading and int(heading[1]) == len(entries)+1 and len(entries) < 45:
            pending = heading[2]
        elif pending and (stamp := DURATION.match(line)):
            first, month1, last, month2 = stamp.groups()
            try:
                f = MONTHS.index((month1 or month2).lower())+1
                l = MONTHS.index(month2.lower())+1
                year = starts.year + int(f < starts.month-6)
                begin = date(year, f, int(first))
                end = date(year+int(l<f), l, int(last))
                if not 0 <= (end-begin).days <= 45 or abs((begin-starts).days)>21:
                    raise ValueError("Fora da edição")
            except ValueError:
                continue
            entries.append(dict(name=pending, starts=begin.isoformat(), ends=end.isoformat(), level=None))
            pending = None
        elif entries and pending is None and (level := LEVEL.match(line)):
            entries[-1]["level"] = int(level[1])
    return entries


def scan():
    notices = read_index()
    latest = notices[0]
    stamp = date.fromisoformat(latest["starts"])
    href = ARTICLE + stamp.strftime("%Y%m%d")
    try:
        details = read_article(public_html(href), stamp)
    except (OSError, ValueError, LookupError):
        details = []
    if details:
        latest["events"] = details
        latest["article"] = href
    return notices


def refresh(db, today, published, fetch=scan):
    """Keep the last good scan on network or page-format failures."""
    from .hermes import connection
    with connection(Path(db)) as con:
        con.execute("CREATE TABLE IF NOT EXISTS forum_br (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        rows = [json.loads(payload) for (payload,) in con.execute("SELECT payload FROM forum_br")]
        try:
            current = fetch()
        except (OSError, URLError, ValueError, LookupError):
            state = "Falha na consulta • usando a última verificação disponível"
        else:
            prior = {row["id"]: row for row in rows}
            rows = current
            for row in rows:
                row["new"] = row["id"] not in prior and row["starts"] > published
                previous = prior.get(row["id"], {})
                if "events" in previous and "events" not in row:
                    row["events"] = previous["events"]
                    row["article"] = previous["article"]
                    row["saved_details"] = True
            with con:
                con.execute("DELETE FROM forum_br")
                con.executemany("INSERT INTO forum_br VALUES (?,?)",
                                [(row["id"], json.dumps(row, ensure_ascii=False)) for row in rows])
            state = f"Fórum oficial consultado em {today:%d/%m/%Y}"
    return state, rows
