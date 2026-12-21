import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import hall
import updater


class UpdateTests(unittest.TestCase):
    def test_public_manifest_when_api_is_rate_limited(self):
        v='9.9.9'
        record={'version':v,'assets':[dict(name=name,size=52,digest='sha256:'+'d'*64)
                                       for name in (updater.EXE,updater.ZIP)]}
        with patch('updater.read',side_effect=[dict(channel='stable',latest=dict(version=v)),OSError(),record]) as q:
            self.assertEqual(updater.lookup(),(v,'https://github.com/'+updater.PROJECT+'/releases/download/luna-s1-v9.9.9/Luna-S1.zip',52,'d'*64))
            self.assertTrue(q.call_args.args[0].endswith('/luna-s1-v9.9.9/luna-release.json'))
        with patch('updater.read',return_value=dict(record,version='1.0.0')):
            with self.assertRaises(ValueError):
                updater.confirmed(v)

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()

    def test_no_downgrade_or_incomplete_release(self):
        with patch('updater.read',return_value={'channel':'stable','latest':{'version':'1.3.2'}}) as query:
            self.assertIsNone(updater.lookup())
            self.assertEqual(query.call_count,1)
        with patch('updater.read',side_effect=[OSError(),[dict(tag_name='luna-s1-v1.7.0',draft=False,prerelease=False,assets=[])]]):
            self.assertIsNone(updater.lookup())

    def test_reuse_only_identical_media(self):
        folder=self.root/'stage'
        folder.mkdir()
        current=self.root/'BNO.pack'
        current.write_bytes(b'kept')
        (folder/current.name).write_bytes(b'kept')
        updater.apply(folder,self.root,self.root/'backup')
        self.assertFalse((self.root/'backup'/current.name).exists())
        (folder/current.name).write_bytes(b'next')
        updater.apply(folder,self.root,self.root/'backup2')
        self.assertEqual(current.read_bytes(),b'next')
        self.assertEqual((self.root/'backup2'/current.name).read_bytes(),b'kept')

    def test_rollback(self):
        folder=self.root/'download'
        folder.mkdir()
        for name in ('first.py','updater.py'):
            (self.root/name).write_bytes(b'previous')
            (folder/name).write_bytes(b'new')
        import os
        real=os.replace
        def interrupted(src,dest):
            if src==folder/'updater.py':
                raise PermissionError()
            real(src,dest)
        with patch('updater.os.replace',side_effect=interrupted),self.assertRaises(PermissionError):
            updater.apply(folder,self.root,self.root/'old')
        for name in ('first.py','updater.py'):
            self.assertEqual((self.root/name).read_bytes(),b'previous')

    def test_profile_not_updatable(self):
        path=self.root/'bad.zip'
        with ZipFile(path,'w') as archive:
            archive.writestr('luna/VERSION',updater.VERSION)
            archive.writestr(updater.PREFIX+'data/user.py','')
        with self.assertRaisesRegex(ValueError,'Arquivo inválido'):
            updater.stage(path,self.root,updater.VERSION)

    def test_reset(self):
        state={}
        with patch('hall.time.time',return_value=86399):
            hall.progress(state,'quests')
            hall.progress(state,'wins')
        with patch('hall.time.time',return_value=86400):
            hall.progress(state,'wins')
        self.assertEqual(state['hall_today'],{'day':1,'wins':1})

    def test_shop_and_account_gate(self):
        from local_protocol import LocalProtocol
        import luna_menu
        game=LocalProtocol(self.root/'test.db')
        game.register({1:2,2:b'Teste',3:1})
        session={'in_world':True}
        with self.assertRaisesRegex(ValueError,'online'):
            hall.handle(game,session,'hall')
        with game.update_world() as (state,_):
            state['money']=1000000
        with patch('luna_menu.time.time',return_value=1728000000):
            first=hall.handle(game,session,'loja')
            item=first['rows'][0]
            self.assertEqual(len(first['rows']),9)
            before=luna_menu.store(game,session,262128,{})
            paid=hall.handle(game,session,'loja '+item['id'])
            self.assertEqual(first['money']-paid['money'],int(item['cost'].split()[0]))
            self.assertEqual(paid['rows'][0]['count'],item['count']-1)
            # The four warehouse currencies are independent from F10's market.
            self.assertEqual(before,luna_menu.store(game,session,262128,{}))
            self.assertEqual(hall.handle(game,session,'loja')['rows'][0]['count'],item['count']-1)
        with self.assertRaises(ValueError):
            hall.handle(game,dict(session,pve=True),'loja')
