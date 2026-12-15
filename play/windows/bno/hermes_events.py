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


def read_index():
    request = Request(BASE, headers={"User-Agent": "BNO-Hermes/0.6.6", "Accept": "text/html"})
    with build_opener(NoRedirect()).open(request, timeout=8) as response:
        if response.headers.get_content_type() != "text/html":
            raise ValueError("Resposta do fórum incompatível")
        data = response.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError("Índice do fórum acima do limite")
        page = Links()
        page.feed(data.decode(response.headers.get_content_charset() or "utf-8", errors="replace"))
        page.close()
    if not page.notices:
        raise ValueError("Nenhum anúncio datado reconhecido no índice")
    return sorted(page.notices.values(), key=lambda row: row["starts"], reverse=True)[:20]


def refresh(db, today, published, fetch=read_index):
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
            prior = {row["id"] for row in rows}
            rows = current
            for row in rows:
                row["new"] = row["id"] not in prior and row["starts"] > published
            with con:
                con.execute("DELETE FROM forum_br")
                con.executemany("INSERT INTO forum_br VALUES (?,?)",
                                [(row["id"], json.dumps(row, ensure_ascii=False)) for row in rows])
            state = f"Fórum oficial consultado em {today:%d/%m/%Y}"
    return state, rows
