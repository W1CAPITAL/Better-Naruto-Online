from pathlib import Path
import struct
import tempfile
import unittest

from local_protocol import LocalProtocol, PT_LOGIN, GET_ROLE, REGISTER_ROLE, LOGIN, GET_USER_INFO, FIGHT_RECONNECT, TASK_HISTORY, MOVE, blob, fields, number


def request(command, payload=b''):
    return struct.pack('>HIIIIdIHHI', 0x901, len(payload), command, 7, 1, 0, 1, 0, 1, 0) + payload


class LocalProtocolTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / 'account.sqlite3'
        self.protocol = LocalProtocol(self.path)

    def test_session_key_required(self):
        state = {}
        response = self.protocol.reply(request(PT_LOGIN, blob(1, 'wrong-token')), state)
        self.assertFalse(state['authenticated'])
        self.assertNotEqual(fields(fields(response[38:])[1])[1], 0)
        self.protocol.reply(request(PT_LOGIN, blob(1, self.protocol.token)), state)
        self.assertTrue(state['authenticated'])

    def test_register_and_reopen_character(self):
        state = {'authenticated': True}
        before = self.protocol.reply(request(GET_ROLE), state)
        self.assertEqual(fields(fields(before[38:])[1])[1] & 0xffffffff, (-14001) & 0xffffffff)
        payload = number(1, 1) + blob(2, 'LocalTest') + number(3, 1)
        self.protocol.reply(request(REGISTER_ROLE, payload), state)
        reopened = LocalProtocol(self.path)
        self.assertEqual(reopened.character(), ('LocalTest', 1, 1))
        self.assertNotEqual(self.protocol.token, reopened.token)

    def test_partial_protobuf_is_rejected(self):
        for data in (b'\x0a\x05x', b'\x80', b'\x00'):
            with self.subTest(data=data), self.assertRaises(ValueError):
                fields(data)

    def test_login_uses_saved_character_and_same_player_as_user_query(self):
        self.protocol.register({1: 2, 2: b'LocalTest', 3: 1})
        session = {'authenticated': True}
        response = fields(self.protocol.reply(request(LOGIN), session)[38:])
        self.assertEqual(fields(response[1])[1], 0)
        player = fields(response[5])
        self.assertEqual(player[3], b'LocalTest')
        self.assertEqual(player[4], 10000201)
        self.assertEqual(player[17], 300)
        user = fields(self.protocol.reply(request(GET_USER_INFO), session)[38:])
        self.assertEqual(user[2], response[5])
        self.assertEqual(LocalProtocol(self.path).world(), self.protocol.world())

    def test_login_requires_character(self):
        response = fields(self.protocol.reply(request(LOGIN), {'authenticated': True})[38:])
        self.assertNotEqual(fields(response[1])[1], 0)
        self.assertNotIn(5, response)

    def test_route_destination_survives_reopening_and_login(self):
        self.protocol.register({1: 2, 2: b'LocalTest', 3: 1})
        payload = b''.join(blob(2, number(1, x) + number(2, y))
                           for x, y in [(500, 400), (540, 418), (604, 450)])
        response = self.protocol.reply(request(MOVE, payload), {'authenticated': True})
        self.assertEqual(fields(fields(response[38:])[1])[1], 0)
        reopened = LocalProtocol(self.path)
        login = fields(reopened.reply(request(LOGIN), {'authenticated': True})[38:])
        self.assertEqual(fields(fields(login[5])[5]), {1: 604, 2: 450})

    def test_invalid_route_preserves_complete_world_state(self):
        self.protocol.register({1: 2, 2: b'LocalTest', 3: 1})
        before = self.protocol.world()
        for payload in [b'', blob(2, number(1, 100) + number(2, 100)),
                        blob(2, number(1, 3000) + number(2, 400)), b'\x12\x08\x01']:
            with self.subTest(payload=payload):
                response = self.protocol.reply(request(MOVE, payload), {'authenticated': True})
                self.assertNotEqual(fields(fields(response[38:])[1])[1], 0)
                self.assertEqual(self.protocol.world(), before)

    def test_no_battle_uses_client_no_reconnect_branch(self):
        response = fields(self.protocol.reply(request(FIGHT_RECONNECT), {'authenticated': True})[38:])
        self.assertEqual(fields(response[1])[1] & 0xffffffff, (-8037) & 0xffffffff)

    def test_new_profile_has_no_completed_quests(self):
        response = fields(self.protocol.reply(request(TASK_HISTORY), {'authenticated': True})[38:])
        self.assertEqual(fields(response[1])[1], 0)
        self.assertNotIn(2, response)

    def test_unauthenticated_character_change_is_rejected(self):
        payload = number(1, 1) + blob(2, 'LocalTest') + number(3, 1)
        self.protocol.reply(request(REGISTER_ROLE, payload), {})
        self.assertIsNone(self.protocol.character())


if __name__ == '__main__':
    unittest.main()
