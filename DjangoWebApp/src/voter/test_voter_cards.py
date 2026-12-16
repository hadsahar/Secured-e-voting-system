"""Tests for voter card storage. Plain unittest: no Django or ML stack needed.

Run from DjangoWebApp/src:  python -m unittest voter.test_voter_cards
"""
import json
import os
import stat
import tempfile
import unittest

from voter.voter_cards import (FILE_MODE, VoterCardsPathError, append_voter_card,
                               check_private_path)


class VoterCardsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.public = os.path.join(self.root, 'static_files')
        self.private = os.path.join(self.root, 'private', 'voter_cards', 'voter_cards.jsonl')

    def tearDown(self):
        self.tmp.cleanup()

    def test_writes_json_lines(self):
        append_voter_card(self.private, {'id': '1', 'unique_num': 'a', 'A': 'ff00ff'})
        append_voter_card(self.private, {'id': '2', 'unique_num': 'b', 'A': '00ff00'})
        with open(self.private, encoding='utf-8') as f:
            rows = [json.loads(line) for line in f]
        self.assertEqual([r['id'] for r in rows], ['1', '2'])

    def test_creates_missing_parent_directories(self):
        append_voter_card(self.private, {'id': '1'})
        self.assertTrue(os.path.isfile(self.private))

    @unittest.skipIf(os.name != 'posix', 'file modes are POSIX only')
    def test_file_is_owner_only(self):
        append_voter_card(self.private, {'id': '1'})
        self.assertEqual(stat.S_IMODE(os.stat(self.private).st_mode), FILE_MODE)

    def test_refuses_path_inside_public_dir(self):
        target = os.path.join(self.public, 'voters', 'voters.txt')
        with self.assertRaises(VoterCardsPathError):
            append_voter_card(target, {'id': '1'}, public_dirs=[self.public])
        self.assertFalse(os.path.exists(target))

    def test_refuses_public_dir_itself_and_dot_dot_paths(self):
        with self.assertRaises(VoterCardsPathError):
            check_private_path(self.public, [self.public])
        sneaky = os.path.join(self.root, 'private', '..', 'static_files', 'x.jsonl')
        with self.assertRaises(VoterCardsPathError):
            check_private_path(sneaky, [self.public])

    def test_sibling_with_shared_prefix_is_allowed(self):
        check_private_path(os.path.join(self.root, 'static_files_private', 'x.jsonl'),
                           [self.public])

    def test_ignores_empty_public_dir_entries(self):
        check_private_path(self.private, ['', None])


if __name__ == '__main__':
    unittest.main()
