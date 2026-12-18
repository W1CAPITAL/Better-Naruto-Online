import struct
from pathlib import Path
import tempfile
import unittest

from local_protocol import (CHANGE_SCENE, GET_NPC_LOCATION, GET_DUNGEON_LIST, GO_HOME, HUD_NOTIFY,
                            GET_FRIEND_APPLY_LIST,
                            LIMIT_EVENTS, MONTHLY_EVENT, LocalProtocol, fields, number)
from test_local_protocol import request


class WorldProtocolTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / 'account.sqlite3'
        self.protocol = LocalProtocol(self.path)
        self.protocol.register({1: 2, 2: b'WorldTest', 3: 1})
        self.session = {'authenticated': True}

    def test_portal_list_uses_this_scenes_catalog(self):
        response = fields(self.protocol.reply(request(GET_NPC_LOCATION), self.session)[38:], repeated=(2,))
        portals = [fields(value) for value in response[2]]
        self.assertEqual([row[1] for row in portals], [101])
        self.assertEqual(fields(portals[0][3]), {1: 33, 2: 2970})

    def test_portal_move_and_home_survive_reopening(self):
        response = fields(self.protocol.reply(request(CHANGE_SCENE, number(1, 1) + number(2, 101)), self.session)[38:])
        self.assertEqual(fields(response[1])[1], 0)
        self.assertEqual(response[2], 2015002)
        self.assertEqual(fields(response[3]), {1: 1859, 2: 207})
        from local_protocol import LocalProtocol
        reopened = LocalProtocol(self.path)
        self.assertEqual(reopened.world()['scene'], 2015002)
        response = fields(reopened.reply(request(GO_HOME), self.session)[38:])
        self.assertEqual(fields(response[2]), {1: 2015001, 2: 500, 3: 400, 4: 3})
        self.assertEqual(reopened.world()['scene'], 2015001)

    def test_wrong_scene_portal_does_not_change_state(self):
        before = self.protocol.world()
        response = fields(self.protocol.reply(request(CHANGE_SCENE, number(1, 1) + number(2, 118)), self.session)[38:])
        self.assertNotEqual(fields(response[1])[1], 0)
        self.assertEqual(self.protocol.world(), before)

    def test_hud_full_notification_is_once_per_connection(self):
        frame = request(GET_NPC_LOCATION)
        notifications = self.protocol.notifications(frame, self.session)
        self.assertEqual(len(notifications), 1)
        self.assertEqual(struct.unpack_from('>III', notifications[0], 6), (HUD_NOTIFY, 0, 3))
        body = fields(notifications[0][38:], repeated=(2,))
        self.assertEqual(body[1], 1)
        self.assertEqual([fields(item)[1] for item in body[2]], [1, 2, 9, 11])
        self.assertEqual(self.protocol.notifications(frame, self.session), [])
        self.assertEqual(self.protocol.notifications(frame, {}), [])

    def test_unconfigured_events_return_a_diagnostic_instead_of_waiting(self):
        for command in (LIMIT_EVENTS, MONTHLY_EVENT):
            response = self.protocol.reply(request(command), self.session)
            result = fields(fields(response[38:])[1])
            self.assertNotEqual(result[1], 0)
            self.assertIn(b'evento local', result[2])

    def test_empty_dungeon_list_does_not_encode_a_scalar_as_an_elite_dungeon(self):
        response = fields(self.protocol.reply(request(GET_DUNGEON_LIST), self.session)[38:])
        self.assertEqual(fields(response[1])[1], 0)
        self.assertNotIn(3, response)
        self.assertEqual((response[4], response[5]), (0, 0))

    def test_friend_application_response_has_no_unknown_field_that_stalls_client_decoder(self):
        response = self.protocol.reply(request(GET_FRIEND_APPLY_LIST), self.session)
        self.assertEqual(response[38:], bytes.fromhex('0a020800'))
        self.assertEqual(fields(response[38:]).keys(), {1})


if __name__ == '__main__':
    unittest.main()
