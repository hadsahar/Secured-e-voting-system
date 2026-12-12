"""Tests for the voters file parser. Plain unittest: no Django or ML stack needed.

Run from DjangoWebApp/src:  python -m unittest voter.test_voters_file
"""
import io
import json
import pickle
import unittest

from voter.voters_file import (DOCUMENT_FIELDS, MAX_FILE_BYTES, VotersFileError,
                               parse_voters_file)


def _doc(name, id_num='123456789'):
    doc = {field: 'x' for field in DOCUMENT_FIELDS[name]}
    doc['id_num'] = id_num
    return doc


def _voter(id_num='123456789', driving_license=True, passport=False):
    return {'id_num': id_num,
            'id': _doc('id', id_num),
            'driving_license': _doc('driving_license', id_num) if driving_license else None,
            'passport': _doc('passport', id_num) if passport else None}


def _upload(content):
    if not isinstance(content, bytes):
        content = json.dumps(content).encode('utf-8')
    return io.BytesIO(content)


class ParseVotersFileTests(unittest.TestCase):
    def test_valid_file(self):
        voters = parse_voters_file(_upload([_voter(), _voter('222222222', passport=True)]))
        self.assertEqual(len(voters), 2)
        self.assertEqual(voters[0]['id']['id_num'], '123456789')
        self.assertIsNone(voters[0]['passport'])
        self.assertEqual(voters[1]['passport']['id_num'], '222222222')

    def test_missing_optional_documents_become_none(self):
        record = {'id_num': '1', 'id': _doc('id', '1')}
        voters = parse_voters_file(_upload([record]))
        self.assertIsNone(voters[0]['driving_license'])
        self.assertIsNone(voters[0]['passport'])

    def test_pickle_is_rejected(self):
        # The old upload format is no longer accepted.
        with self.assertRaises(VotersFileError):
            parse_voters_file(_upload(pickle.dumps([_voter()])))

    def test_not_a_list(self):
        with self.assertRaises(VotersFileError):
            parse_voters_file(_upload({'id_num': '1'}))

    def test_missing_id_document(self):
        record = _voter()
        record['id'] = None
        with self.assertRaises(VotersFileError):
            parse_voters_file(_upload([record]))

    def test_missing_field(self):
        record = _voter()
        del record['id']['birth_date']
        with self.assertRaisesRegex(VotersFileError, 'birth_date'):
            parse_voters_file(_upload([record]))

    def test_driving_license_needs_address(self):
        record = _voter()
        del record['driving_license']['address']
        with self.assertRaisesRegex(VotersFileError, 'address'):
            parse_voters_file(_upload([record]))

    def test_non_string_value(self):
        record = _voter()
        record['id']['id_num'] = {'$where': 'x'}
        with self.assertRaises(VotersFileError):
            parse_voters_file(_upload([record]))

    def test_unknown_top_level_key(self):
        record = _voter()
        record['is_staff'] = 'true'
        with self.assertRaises(VotersFileError):
            parse_voters_file(_upload([record]))

    def test_too_large(self):
        with self.assertRaises(VotersFileError):
            parse_voters_file(io.BytesIO(b' ' * (MAX_FILE_BYTES + 1)))

    def test_not_utf8(self):
        with self.assertRaises(VotersFileError):
            parse_voters_file(io.BytesIO(b'\xff\xfe[]'))


if __name__ == '__main__':
    unittest.main()
