import tempfile
import unittest
import sqlite3
from contextlib import closing
from pathlib import Path
from world import World, WorldError


class WorldTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'world.sqlite3'
        self.world = World(self.path)
        self.p = self.world.create('Teste')
        self.id = self.p['id']

    def test_new_character_and_token(self):
        self.assertEqual(self.world.get(self.id)['balances']['lingotes'], 0)
        self.assertTrue(self.world.authenticate(self.id, self.p['token']))
        self.assertFalse(self.world.authenticate(self.id, 'wrong'))
        self.assertNotIn('token', self.world.get(self.id))

    def test_currencies_persist_after_reopen(self):
        self.world.set_balance(self.id, 'lingotes', 150, 'homologacao')
        self.world.set_balance(self.id, 'cupons', 20, 'homologacao')
        self.world.set_balance(self.id, 'ryos', 1000, 'homologacao')
        self.world.set_balance(self.id, 'lua', 5, 'homologacao')
        self.world.set_balance(self.id, 'sol', 8, 'homologacao')
        self.assertEqual(World(self.path).get(self.id)['balances'],
                         {'lingotes':150,'cupons':20,'ryos':1000,'lua':5,'sol':8})

    def test_invalid_balance_rejected(self):
        for value in (-1, 1.5, True, 1000000001):
            with self.assertRaises(WorldError):
                self.world.set_balance(self.id, 'ryos', value, 'teste')
        self.assertEqual(self.world.get(self.id)['balances']['ryos'], 0)
        self.assertEqual(self.world.audit(self.id), [])

    def test_local_level(self):
        for invalid in (0, 1000, 1.2, False):
            with self.assertRaises(WorldError):
                self.world.set_level(self.id, invalid, "teste")
        self.world.set_level(self.id, 82, "teste")
        self.assertEqual(World(self.path).get(self.id)["level"], 82)
        self.assertEqual(self.world.audit(self.id)[-1]["before"], 1)

    def test_speed_changes_movement_calculated_by_server(self):
        self.world.set_speed(self.id, 2, 'teste')
        self.assertEqual(self.world.move(self.id, 'leste')['x'], 52)
        self.world.set_speed(self.id, 0.5, 'teste')
        self.assertEqual(self.world.move(self.id, 'leste')['x'], 52.5)

    def test_invalid_speed_rejected(self):
        for value in (0, 4.1, float('nan'), True):
            with self.assertRaises(WorldError):
                self.world.set_speed(self.id, value, 'teste')

    def test_teleport_updates_authoritative_map_and_position(self):
        self.world.teleport(self.id, 'floresta', 20, 30, 'teste')
        self.assertEqual((self.world.get(self.id)['map'], self.world.get(self.id)['x'], self.world.get(self.id)['y']), ('floresta',20,30))
        self.assertEqual(self.world.move(self.id, 'norte')['y'],29)

    def test_teleport_rejects_unknown_map_or_bounds(self):
        for args in [('nao_existe', 20, 30),('vila',-1,30),('vila',101,30)]:
            with self.assertRaises(WorldError):
                self.world.teleport(self.id, *args, 'teste')
        self.assertEqual(self.world.get(self.id)['map'],'vila')

    def test_movement_cannot_leave_map(self):
        self.world.teleport(self.id,'vila',100,100,'teste')
        self.assertEqual(self.world.move(self.id,'leste')['x'],100)

    def test_system_gate_is_enforced(self):
        with self.assertRaises(WorldError): self.world.enter_system(self.id,'loja')
        self.world.set_system(self.id,'loja',True,'teste')
        self.assertEqual(self.world.enter_system(self.id,'loja')['visits'],1)
        self.world.set_system(self.id,'loja',False,'teste')
        with self.assertRaises(WorldError): self.world.enter_system(self.id,'loja')

    def test_purchase_uses_server_balance_and_gate(self):
        self.world.set_balance(self.id,'ryos',50,'teste')
        with self.assertRaises(WorldError): self.world.buy(self.id,'pocao')
        self.world.set_system(self.id,'loja',True,'teste')
        self.world.buy(self.id,'pocao')
        p=self.world.get(self.id)
        self.assertEqual(p['balances']['ryos'], 25)
        self.assertEqual(p['inventory']['pocao'], 1)

    def test_insufficient_funds_does_not_grant_item(self):
        self.world.set_system(self.id,'loja',True,'teste')
        with self.assertRaises(WorldError): self.world.buy(self.id,'pocao')
        self.assertEqual(self.world.get(self.id)['inventory'],{})

    def test_admin_changes_have_audit_records(self):
        self.world.set_balance(self.id,'cupons',30,'ajuste de teste')
        self.world.set_speed(self.id,2,'movimento')
        records=self.world.audit(self.id)
        self.assertEqual([r['action'] for r in records],['balance','speed'])
        self.assertEqual(records[0]['before'],0)
        self.assertEqual(records[0]['after'],30)
        self.assertEqual(records[0]['reason'],'ajuste de teste')

    def test_admin_reason_required(self):
        with self.assertRaises(WorldError): self.world.set_speed(self.id,2,'  ')
        self.assertEqual(self.world.get(self.id)['speed'],1)

    def test_rejects_foreign_database(self):
        path=Path(self.temp.name)/'other.sqlite3'
        with closing(sqlite3.connect(path)) as con:
            con.execute('create table users (id integer)')
            con.commit()
        with self.assertRaises(WorldError): World(path)
        with closing(sqlite3.connect(path)) as con:
            self.assertEqual(con.execute('select name from sqlite_master where type="table"').fetchall(), [('users',)])


if __name__ == '__main__': unittest.main()
