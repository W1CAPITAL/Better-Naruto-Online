from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import json
import sqlite3

from bno.hermes import (analyze, read_announcement, remember, summarize_inventory,
                        format_report)
from bno.resources import Inventory

KEY = 'PT_NarutoAlpha6.00Build300/assets/battle/model/a.swf'
KEY2 = KEY.replace('a.swf', 'b.swf')
NOW = datetime(2026, 12, 15, 12, tzinfo=timezone.utc)
ANN = {
    'region': 'BR', 'language': 'pt-BR', 'from': '2026-12-10',
    'publication': '2026-12-09',
    'fields': ['name', 'end_day_december_2026', 'minimum_level', 'server_day', 'note'],
    'events': [['Carteira', 16, 1, 7, 'Conferir requisitos'],
               ['Super Festa', 23, 30, None, 'Condicional']],
}


class HermesTest(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = self.root / 'hermes.sqlite3'

    def test_missing_evidence_is_unknown_not_zero(self):
        report = analyze(None, None, [], None, NOW.date())
        self.assertEqual(report['installation']['state'], 'unknown')
        self.assertEqual(report['resources']['state'], 'unknown')
        self.assertEqual(report['calendar']['state'], 'unknown')
        self.assertTrue(report['queue'])
        self.assertNotIn('100%', format_report(report))

    def test_catalog_only_is_not_a_completed_scan(self):
        inv = Inventory({KEY: 6, KEY2: 8})
        snapshot = summarize_inventory(inv)
        self.assertEqual(snapshot['state'], 'reference_only')
        self.assertEqual(snapshot['catalogued'], 2)
        self.assertIsNone(snapshot['observed'])

    def test_capture_has_no_proof_of_local_file(self):
        inv = Inventory({KEY: 6})
        inv.source = 'Log do Android'
        inv.found[KEY] = ('Recebido', 6)
        snapshot = summarize_inventory(inv)
        self.assertEqual(snapshot['observed'], 1)
        self.assertEqual(snapshot['with_bytes'], 1)
        self.assertEqual(snapshot['local_confirmed_in_index'], 0)

    def test_failure_recovered_not_still_open(self):
        inv = Inventory({KEY: 6, KEY2: 8})
        inv.source = 'ZIP'
        inv.location = self.root / 'private.zip'
        inv.found = {KEY: ('Recuperado', 6), KEY2: ('Falha', 0)}
        inv.failed_keys = {KEY, KEY2}
        inv.failures = 2
        snapshot = summarize_inventory(inv)
        self.assertEqual(snapshot['open_failures'], 1)
        self.assertEqual(snapshot['recovered'], 1)
        self.assertEqual(snapshot['local_confirmed_in_index'], 1)
        self.assertNotIn(str(self.root), json.dumps(snapshot))

    def test_calendar_is_announced_not_confirmed_in_game(self):
        report = analyze(None, None, [], ANN, date(2026, 12, 15))
        self.assertEqual(report['calendar']['state'], 'announced')
        self.assertEqual(report['calendar']['events'][0]['days_left'], 1)
        self.assertEqual(report['calendar']['events'][0]['server_day'], 7)
        self.assertEqual(report['calendar']['events'][0]['state'], 'announced_only')
        self.assertEqual(analyze(None, None, [], ANN, date(2026, 12, 24))['calendar']['state'], 'expired')
        self.assertEqual(analyze(None, None, [], ANN, date(2026, 12, 8))['calendar']['state'], 'future')

    def test_foreign_or_corrupt_calendar_is_not_a_br_rule(self):
        wrong = dict(ANN, region='EN')
        self.assertEqual(analyze(None, None, [], wrong, NOW.date())['calendar']['state'], 'invalid')
        wrong = dict(ANN, events=[['Broken', 45, 1, None, '']])
        self.assertEqual(analyze(None, None, [], wrong, NOW.date())['calendar']['state'], 'invalid')

    def test_html_reads_json_without_executing_script(self):
        html = self.root / 'Central-BR.html'
        html.write_text("<script>'use strict';const D=" + json.dumps({'announcement': ANN}) +
                        ";throw Error('not executed');</script>", encoding='utf-8')
        self.assertEqual(read_announcement(html), ANN)
        html.write_text("<script>const D=fetch('secret');</script>", encoding='utf-8')
        self.assertIsNone(read_announcement(html))

    def test_history_deduplicates_and_preserves_previous_evidence(self):
        report = analyze(None, None, [], ANN, NOW.date())
        self.assertEqual(remember(self.db, report, NOW)['changed'], True)
        self.assertEqual(remember(self.db, report, NOW)['changed'], False)
        second = analyze({'valid': False, 'missing_required': 2}, None, [], ANN, NOW.date())
        self.assertEqual(remember(self.db, second, NOW)['changed'], True)
        with closing(sqlite3.connect(self.db)) as con:
            self.assertEqual(con.execute('SELECT count(*) FROM snapshots').fetchone()[0], 2)

    def test_reminders_are_manual_and_not_written_as_private_names(self):
        reminders = [{'name': 'private account label', 'time': '12:00', 'note': 'secret note'}]
        report = analyze(None, None, reminders, ANN, NOW.date())
        self.assertEqual(report['reminders']['count'], 1)
        self.assertNotIn('secret note', json.dumps(report))
        self.assertNotIn('private account label', json.dumps(report))

    def test_queue_prioritizes_installation_failure_and_is_read_only(self):
        report = analyze({'valid': False, 'missing_required': 2}, None, [], ANN, NOW.date())
        self.assertEqual(report['queue'][0]['id'], 'installation')
        self.assertTrue(all(not row['automatic_action'] for row in report['queue']))
