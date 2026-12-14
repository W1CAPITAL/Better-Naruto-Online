from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
import json
import zipfile

from bno import core
from bno.resources import catalog, Inventory
from bno.session import Session
from bno.windows import child_window_style, WS_CHILD, WS_POPUP

ROOT = Path(__file__).resolve().parents[1]
KEY = 'PT_NarutoAlpha6.00Build300/assets/scene/map/30100/ImgItem/a.jpg'
INDEX = {KEY: 6, KEY.replace('a.jpg','b.jpg'): 8}


class PlayerTest(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.client = self.base / 'Naruto Online'
        for filename in core.REQUIRED_FILES:
            path = self.client / filename
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(b'fixture')

    def test_portable(self):
        with mock.patch.object(core.sys,'frozen',True,create=True), mock.patch.object(core.sys,'executable',str(self.base/'BNO.exe')):
            self.assertEqual(core.discover_installation(), self.client)

    def test_client_validation(self):
        scanner = core.InstallationScanner()
        self.assertTrue(scanner.inspect(self.client).valid)
        (self.client / 'CefSharp.BrowserSubprocess.exe').write_bytes(b'')
        info = scanner.inspect(self.client)
        self.assertFalse(info.valid)
        self.assertIn('CefSharp.BrowserSubprocess.exe', info.missing_required)

    def test_report_does_not_log_paths(self):
        (self.client/'Naruto Online.exe.config').write_text('<root><supportedRuntime sku="SECRET"/></root>')
        report = core.build_diagnostic_report(core.InstallationScanner().inspect(self.client))
        self.assertNotIn(str(self.base), report)
        self.assertNotIn('SECRET',report)

    def test_existing_process(self):
        game = core.GameLauncher()
        with mock.patch.object(core, 'find_running_game_process', return_value=20), mock.patch.object(core.psutil,'Process') as proc, mock.patch.object(core.subprocess,'Popen') as start:
            proc.return_value=mock.Mock(spec=["is_running"])
            proc.return_value.is_running.return_value=True
            result = game.launch(self.client)
            self.assertEqual(result.process_id,20)
            self.assertFalse(result.started)
            self.assertTrue(game.running())
            start.assert_not_called()

    def test_user_requested_new_window(self):
        game = core.GameLauncher()
        with mock.patch.object(core,"find_running_game_process",return_value=20) as find, \
             mock.patch.object(core.subprocess,"Popen") as popen:
            popen.return_value.pid=84
            result=game.launch(self.client,reopen=True)
            self.assertTrue(result.started)
            self.assertEqual(result.process_id,84)
            find.assert_not_called()
            popen.assert_called_once_with([str(self.client/core.GAME_EXE)],cwd=str(self.client),shell=False)

    def test_normal_launch(self):
        game = core.GameLauncher()
        with mock.patch.object(core, 'find_running_game_process', return_value=None), mock.patch.object(core.subprocess,'Popen') as popen:
            popen.return_value.pid=84
            self.assertTrue(game.launch(self.client).started)
            popen.assert_called_once_with([str(self.client/core.GAME_EXE)],cwd=str(self.client),shell=False)
            popen.return_value.returncode=9
            self.assertEqual(game.result_code(), 9)
        self.assertFalse(game.launch('relative').started)

    def test_embedding(self):
        style=child_window_style(WS_POPUP)
        self.assertTrue(style & WS_CHILD)
        self.assertFalse(style & WS_POPUP)

    def test_bounded_session(self):
        log=Session()
        for _ in range(200):
            log.note('Evento')
        log.exit(-1073741819)
        self.assertEqual(len(log.lines),120)
        self.assertIn('0xC0000005',log.text())

    def test_zip_inventory(self):
        path = self.base / 'archive.zip'
        with zipfile.ZipFile(path,'w') as z:
            z.writestr('origin/'+KEY, b'123456')
            z.writestr('duplicate/'+KEY,b'XX')
            z.writestr('../'+KEY,b'123456')
            z.writestr('secret.txt',b'XXX')
        report=Inventory(INDEX).read(path)
        self.assertEqual(report.summary()['comBytes'],1)
        self.assertEqual(report.summary()['bytesObservados'],6)
        self.assertEqual(report.unlisted,2)
        self.assertNotIn('secret',report.export('','Todos'))
        self.assertEqual(len(list(report.matches('b.jpg','Sem registro'))),1)

    def test_folder_inventory(self):
        path=self.base / KEY
        path.parent.mkdir(parents=True)
        path.write_bytes(b'123456')
        self.assertEqual(Inventory(INDEX).read(self.base).found[KEY][0],'Mesmo tamanho')
        self.assertEqual(Inventory(INDEX).read(self.base / KEY.split('/')[0]).summary()['identificados'],1)

    def test_json_recovery(self):
        path=self.base/'log.json'
        rows=[dict(fase=step,http=status,bytes=n,recurso='/'+KEY) for step,status,n in (
            ('REQUEST',0,0),('ERROR',0,0),('REQUEST',0,0),('COMPLETE',200,6))]
        rows.append(dict(fase='REQUEST',recurso='/'+KEY+'?secret'))
        path.write_text(json.dumps(dict(registros=rows)))
        report=Inventory(INDEX).read(path)
        self.assertEqual((report.failures,report.summary()['recuperados']),(1,1))
        self.assertEqual(len(list(report.matches('','Falhas'))),1)
        self.assertNotIn('secret',report.export('','Identificados'))
        path.write_text('{}')
        with self.assertRaises(ValueError):
            Inventory(INDEX).read(path)

    def test_bundled_catalog(self):
        index=catalog(ROOT / 'assets/catalog.tsv.gz')
        self.assertEqual((len(index),sum(index.values())),(57_806,8_344_500_149))
        self.assertIn('PT_NarutoAlpha6.00Build300/assets/scene/map/10004/MapInfo.map',index)


class DisplayTest(TestCase):
    def test_video_options(self):
        from bno.presentation import flags
        for mask in range(16):
            settings = dict(zip(("video_detail","video_color","video_smooth","video_4k"),
                                (bool(mask & 1 << i) for i in range(4))))
            self.assertEqual(flags(settings), mask | (1 if mask & 8 else 0))

    def test_migrate_settings(self):
        with TemporaryDirectory() as temp:
            f = Path(temp) / "prefs"
            s = core.SettingsStore(f)
            self.assertTrue(s.load()["embed_game"])
            f.write_text('{"embed_game":false,"video_4k":"yes","other":"unrelated"}')
            options = s.load()
            self.assertTrue(options["auto_fullscreen"])
            self.assertFalse(options["embed_game"])
            self.assertFalse(options["video_4k"])
            self.assertNotIn("other",options)
            s.save(dict(options, video_4k=True))
            self.assertTrue(s.load()["video_4k"])

    def test_measured_output(self):
        from io import BytesIO
        from bno.presentation import measure
        state = mock.Mock()
        measure(BytesIO(b'bad\n23.9 23.7 47.6 3840 2160\n'),state)
        self.assertIn("48 FPS",state.metrics)
        self.assertIn("3840",state.metrics)
