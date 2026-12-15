from collections import deque
from datetime import date
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from bno import hermes_events as events, hermes_perf as perf, hermes_planner as planner
from bno.presentation import measure

TODAY = date(2026, 12, 15)


class HermesExtendedTests(unittest.TestCase):
    def test_forum_scope_dates_and_cache(self):
        parser = events.Links()
        for href, title in (
            ("/page/show-post-99-1.html?ref=other", "Novidades da Atualização de 17 de Dezembro de 2026"),
            ("/page/show-post-98-1.html", "Atualização de Eventos de 31 de Fevereiro de 2027"),
            ("https://example.com/page/show-post-95-1.html", "Atualização de Eventos de 18 de Dezembro de 2026"),
            ("/page/show-post-99-2.html", "Novidades da Atualização de 17 de Dezembro de 2026"),
        ):
            parser.feed(f'<a href="{href}"><b>{title}</b></a>')
        self.assertEqual(list(parser.notices), ["99"])
        row = parser.notices["99"]
        self.assertEqual(row["starts"], "2026-12-17")
        self.assertEqual(row["url"], events.BASE + "page/show-post-99-1.html")
        with TemporaryDirectory() as root:
            db = Path(root)/"hermes.sqlite"
            self.assertTrue(events.refresh(db, TODAY, "2026-12-10", lambda:[dict(row)])[1][0]["new"])
            def unavailable():
                raise TimeoutError()
            status, entries = events.refresh(db, TODAY, "2026-12-10", unavailable)
            self.assertIn("Falha", status)
            self.assertEqual(entries[0]["id"], "99")
            self.assertFalse(events.refresh(db,TODAY,"2026-12-10",lambda:[dict(row)])[1][0]["new"])

    def test_read_official_article_by_cycle(self):
        page = """<h3>1. Atualização de Sistema</h3><div>1) Antes</div>
        <h3>2. Atualização de Eventos</h3><p><b>1) Primeira oficina</b><br>
        Duração: 31 de dezembro a 06 de janeiro<br>Nível necessário: 40</p>
        <script>2) Oculto</script><p>2) Segundo evento</p>
        <p>Duração: 31 de dezembro a 07 de janeiro<br>Prêmios:</p>"""
        rows = events.read_article(page,date(2026,12,31))
        self.assertEqual(rows,[dict(name='Primeira oficina', starts='2026-12-31',
                                    ends='2027-01-06',level=40),
                               dict(name='Segundo evento', starts='2026-12-31',
                                    ends='2027-01-07',level=None)])

    def test_reserves_and_cycle_projections(self):
        data = dict(mode="base", balance=100, spend=200, hold=60, days=7,
                    extra=10, gold=30, cost=1, safe=40, goal=500)
        rows = planner.farm(data, dict(est=[["Renda", 560]], user=[]), TODAY)
        self.assertIn("Entradas estimadas 150 • Saldo previsto 50", rows)
        self.assertIn("Livre após reserva -10 cupons • -11 lingotes", rows)
        self.assertIn("Faltam 450 cupons para a meta", rows)

    def test_formation_uses_selected_chases_and_same_roster(self):
        roster = dict(zip(planner.DEFAULT, ([str(i), ids] for i, ids in enumerate(
            (["a","b"], ["c"], ["d"], ["e"])))))
        skills = {"a":["A",0,None,"Queda"], "b":["B",2,None,"Voo"], "c":["C",1,"Voo","Queda"],
                  "d":["D",1,"Queda",None], "e":["E",1,"Queda","Voo"]}
        rows = planner.formation(dict(start="0_a",chase3=""),dict(roster=roster,skills=skills))
        self.assertTrue(any("Outra abertura com 2 " in line for line in rows))
        self.assertTrue(any("0 · B" in line for line in rows))
        self.assertFalse(any("3 · E" in line for line in rows))

    def test_existing_video_stream_and_sample_validity(self):
        proc = SimpleNamespace(metrics=None, limit=60, hermes_samples=deque(maxlen=20))
        stream = b"LOAD 30 45\n" + b"30 12 42 1920 1080 1920 1080 0 6 2\n"*3
        measure(BytesIO(stream), proc)
        samples = list(proc.hermes_samples)
        frame = perf.window_summary(samples, samples[-1]["at"])
        self.assertEqual((frame["busy"], frame["captured"],frame["generated"],frame["output"]),(45,30,12,42))
        self.assertTrue(any("perfil Leve" in line for line in perf.report(frame, [])))
        self.assertIsNone(perf.window_summary(samples, samples[-1]["at"] + 30))
        self.assertIsNone(perf.capture_numbers([float("nan")]*5, None, 60, 0, 1))
