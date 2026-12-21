from pathlib import Path
import tempfile
import unittest

from local_protocol import (GET_FORMATION, GET_NINJA_PACKAGE, GET_NINJA_STORAGE, GET_NINJA_TROOP,
                            GET_TALENT_PAGES, GET_STRENGTHEN_LIST,
                            GET_TRANSFIGURATION,
                            GET_NINJA_INFO,
                            GET_EAT_EXP_INFO,
                            GET_TACTICS, GET_WOLF_TACTICS,
                            GET_PROMOTION, GET_TITLES, LocalProtocol, fields, number)
from test_local_protocol import request


def sint(value):
    return (value >> 1) ^ -(value & 1)


class RosterProtocolTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.protocol = LocalProtocol(Path(self.directory.name) / 'account.sqlite3')
        self.protocol.register({1: 2, 2: b'RosterTest', 3: 1})
        self.session = {'authenticated': True}

    def query(self, command, payload=b''):
        return fields(self.protocol.reply(request(command, payload), self.session)[38:])

    def test_package_contains_main_ninja_and_catalog_attributes(self):
        response = self.query(GET_NINJA_PACKAGE, number(1, 1))
        package = fields(response[2], repeated=(1,))
        self.assertEqual(len(package[1]), 1)
        ninja = fields(package[1][0])
        self.assertEqual((ninja[1], ninja[2], ninja[3], sint(ninja[15])), (0, 10000201, 1, 0))
        self.assertEqual(ninja[4], 2)  # Main role is carried, not an unowned candidate.
        properties = fields(fields(ninja[5])[5])
        self.assertEqual(properties[1], 164)
        self.assertEqual(fields(properties[2])[1], 164)
        self.assertEqual(fields(properties[3])[1], 76)

    def test_formation_references_the_same_ninja_as_the_package(self):
        package = fields(self.query(GET_NINJA_PACKAGE)[2], repeated=(1,))
        ninja = fields(package[1][0])
        formation = fields(self.query(GET_FORMATION, number(1, 0))[2], repeated=(4,))
        arranged = fields(formation[4][0])
        self.assertEqual(arranged[1], ninja[1])
        self.assertEqual(sint(arranged[3]), ninja[2])
        self.assertEqual(sint(arranged[4]), 164)
        self.assertIn(5, formation)  # Non-null ProtoNinjaShortKey for the decoder.
        keys = fields(formation[5])
        self.assertEqual(keys[1], 0)  # Main role, not an empty slot.
        self.assertTrue(all(keys[tag] & 0xffffffff == 0xffffffff for tag in range(2, 6)))

    def test_talents_supply_catalog_skills_and_complete_nonnull_groups(self):
        response = self.query(GET_TALENT_PAGES, number(1, 1))
        page = fields(response[2], repeated=(5,))
        special = [fields(s) for s in fields(page[3], repeated=(1,))[1]]
        normal = [fields(s) for s in fields(page[4], repeated=(1,))[1]]
        self.assertEqual(special[0], {1: 20000210, 2: 1, 3: 1})
        self.assertEqual(normal[0], {1: 20000201, 2: 1, 3: 1})
        self.assertEqual(sum(s[2] for s in special + normal), 2)
        self.assertEqual(len(page[5]), 3)
        self.assertTrue(all(len(fields(g, repeated=(1,))[1]) == 4 for g in page[5]))

    def test_development_collection_includes_owned_main_role(self):
        response = self.query(GET_STRENGTHEN_LIST, number(1, 0))
        self.assertEqual(fields(response[1])[1], 0)
        collection = fields(response[2], repeated=(1,))[1]
        owned=[record for record in map(fields,collection) if record[1]==1]
        hidden=[record for record in map(fields,collection) if record[1]==0]
        self.assertEqual(len(owned),1)
        self.assertGreater(len(hidden),20)
        oro=next(fields(record[3]) for record in hidden if fields(record[3])[1]==11002161)
        self.assertEqual(oro,{1:11002161,2:20400388,3:0,4:80})
        item=owned[0]
        self.assertEqual(item[1], 1)
        self.assertEqual(fields(item[2])[1], 0)

    def test_granted_ninjas_survive_reopening_and_match_every_roster_query(self):
        ids = [11001941, 11000101, 11000301]
        sequences = [self.protocol.grant_ninja(ninja_id) for ninja_id in ids]
        self.assertEqual(sequences, [1, 2, 3])
        self.assertEqual(self.protocol.grant_ninja(ids[0]), 1)
        reopened = LocalProtocol(self.protocol.path)
        self.assertEqual([r[1] for r in reopened.roster()], [10000201] + ids)
        package = fields(self.query(GET_NINJA_PACKAGE)[2], repeated=(1,))[1]
        formation = fields(self.query(GET_FORMATION)[2], repeated=(4,))[4]
        self.assertEqual([fields(n)[1] for n in package], [0, 1, 2, 3])
        self.assertEqual([fields(n)[1] for n in formation], [0, 1, 2, 3])
        self.assertEqual([sint(fields(n)[15]) for n in package], [0, 2, 0, 0])
        collection = fields(self.query(GET_STRENGTHEN_LIST)[2], repeated=(1,))[1]
        self.assertEqual(sum(fields(record)[1] for record in collection),4)
        detail = self.protocol.reply(request(GET_NINJA_INFO, number(1, 0) + number(1, 1)), self.session)
        self.assertEqual([fields(n)[1] for n in fields(detail[38:], repeated=(2,))[2]], [0, 1])

    def test_invalid_grant_preserves_existing_roster(self):
        self.protocol.grant_ninja(11001941)
        before = self.protocol.roster()
        with self.assertRaises(ValueError):
            self.protocol.grant_ninja(999999999)
        self.assertEqual(self.protocol.roster(), before)

    def test_detail_query_uses_the_command_observed_in_the_real_client(self):
        self.assertEqual(GET_NINJA_INFO, 201474)
        # Captured on 18/12, request for sequence zero (the main role).
        response = self.query(201474, bytes.fromhex('0800'))
        self.assertEqual(fields(response[1])[1], 0)
        self.assertEqual(fields(response[2])[1], 0)

    def test_star_metadata_supplies_the_list_dereferenced_by_ninja_bar_view(self):
        self.protocol.grant_ninja(11001941)
        info = fields(self.protocol.ninja_info(self.protocol.roster()[1]))
        stars = fields(info[16], repeated=(3,))
        self.assertEqual((stars[1], stars[2]), (20400413, 2))
        self.assertEqual([fields(detail) for detail in stars[3]], [{1: 11001941, 2: b} for b in [0,0,0,5,10]])

    def test_guy_skills_include_ultimate_and_visible_base_skills(self):
        sequence = self.protocol.grant_ninja(11001941)
        info = fields(self.protocol.ninja_info(self.protocol.roster()[sequence]))
        skills = fields(info[29], repeated=(11,))[11]
        self.assertEqual([fields(s)[4] for s in skills], [21001947, 21001943, 21001944, 21001945, 21001946])

    def test_main_skills_follow_the_selected_level_sixty_talents(self):
        self.protocol.set_player_level(60)
        info = fields(self.protocol.ninja_info())
        skills = [fields(s)[4] for s in fields(info[29], repeated=(11,))[11]]
        self.assertEqual(skills, [20000210, 20000201, 20200217, 20001239, 20010269])

    def test_main_has_no_usable_food(self):
        before = self.protocol.roster()
        response = self.query(GET_EAT_EXP_INFO, number(1, 0))
        self.assertEqual(fields(response[1])[1], 0)
        self.assertEqual([fields(response[i])[1] for i in range(6,9)], [0,0,0])
        self.assertEqual(self.protocol.roster(), before)

    def test_level_sixty_preserves_world_and_companions_after_reopening(self):
        self.protocol.grant_ninja(11001941)
        before = self.protocol.world()
        self.protocol.set_player_level(60)
        reopened = LocalProtocol(self.protocol.path)
        expected = dict(before, level=60, exp=0)
        self.assertEqual(reopened.world(), expected)
        self.assertEqual(reopened.roster()[0][2], 60)
        self.assertEqual(reopened.roster()[1][2], 1)
        with self.assertRaises(ValueError):
            reopened.set_player_level(99999)
        self.assertEqual(reopened.world(), expected)

    def test_both_strategy_queries_return_an_empty_unselected_list(self):
        for command in (GET_TACTICS, GET_WOLF_TACTICS):
            response = self.query(command, number(1, 1))
            self.assertEqual(fields(response[1])[1], 0)
            self.assertEqual(sint(response[2]), -1)
            self.assertNotIn(3, response)

    def test_initial_transfiguration_is_inactive_with_no_spendable_items(self):
        response = self.query(GET_TRANSFIGURATION)
        self.assertEqual(fields(response[1])[1], 0)
        self.assertEqual(fields(response[2]), {1: 0, 2: 0, 3: 0, 4: 0})

    def test_empty_storage_still_has_its_wrapper_to_finish_client_queue(self):
        response = self.query(GET_NINJA_STORAGE)
        self.assertEqual(fields(response[1])[1], 0)
        self.assertEqual(response[2], b'')

    def test_ninja_window_home_response_matches_existing_roster_and_formation(self):
        home = self.query(GET_NINJA_TROOP)
        self.assertEqual(fields(home[1])[1], 0)
        self.assertEqual(home[2], self.query(GET_NINJA_PACKAGE)[2])
        self.assertEqual(home[3], self.query(GET_NINJA_STORAGE)[2])
        self.assertEqual(home[4], self.query(GET_FORMATION)[2])
        self.assertEqual([sint(home[field]) for field in (5, 7, 8)], [0, 0, 0])

    def test_initial_title_and_promotion_queries_complete(self):
        titles = self.query(GET_TITLES)
        self.assertEqual(fields(titles[1])[1], 0)
        self.assertEqual(titles[2], 0)
        promotion = self.query(GET_PROMOTION)
        self.assertEqual(fields(promotion[1])[1], 0)
        self.assertIn(4, promotion)


if __name__ == '__main__':
    unittest.main()
