"""Parse the voters file that an admin uploads to create an election's voters.

The file is plain JSON (it used to be a pickled pandas DataFrame; pickle is
not a format to accept from outside), checked against the expected shape
before anything touches the database.

Expected format: a JSON list with one object per voter::

    [
      {
        "id_num": "123456789",
        "id": {"id_num": "123456789", "heb_first_name": "...", ...},
        "driving_license": {...} or null,
        "passport": {...} or null
      }
    ]

Each document needs at least the fields in DOCUMENT_FIELDS, and every
field value is a string. Dates are strings, as before, and are
parsed later by the document models.
"""
import json

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_VOTERS = 100_000

DOCUMENT_FIELDS = {
    'id': ('id_num', 'heb_first_name', 'heb_last_name',
           'birth_date', 'gen_date', 'exp_date'),
    'driving_license': ('id_num', 'first_name', 'last_name',
                        'heb_first_name', 'heb_last_name',
                        'license_num', 'unique_num', 'address',
                        'birth_date', 'gen_date', 'exp_date'),
    'passport': ('id_num', 'first_name', 'last_name', 'passport_num',
                 'gender', 'birth_date', 'gen_date', 'exp_date'),
}
OPTIONAL_DOCUMENTS = ('driving_license', 'passport')


class VotersFileError(ValueError):
    """The uploaded voters file is not in the expected format."""


def _check_document(record_no, name, document):
    if not isinstance(document, dict):
        raise VotersFileError(f'Voter {record_no}: "{name}" must be an object.')
    missing = [f for f in DOCUMENT_FIELDS[name] if f not in document]
    if missing:
        raise VotersFileError(
            f'Voter {record_no}: "{name}" is missing {", ".join(missing)}.')
    for field, value in document.items():
        if not isinstance(value, str):
            raise VotersFileError(
                f'Voter {record_no}: "{name}.{field}" must be a string.')
    return dict(document)


def parse_voters_file(uploaded_file):
    """Return a list of voter records from an uploaded JSON file.

    Raises VotersFileError if the file is too large, is not valid JSON, or
    does not match the expected format.
    """
    raw = uploaded_file.read(MAX_FILE_BYTES + 1)
    if len(raw) > MAX_FILE_BYTES:
        raise VotersFileError('The voters file is too large.')
    try:
        data = json.loads(raw.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise VotersFileError('The voters file is not valid UTF-8 JSON.') from exc

    if not isinstance(data, list):
        raise VotersFileError('The voters file must be a JSON list.')
    if len(data) > MAX_VOTERS:
        raise VotersFileError('The voters file has too many voters.')

    voters = []
    for record_no, record in enumerate(data, start=1):
        if not isinstance(record, dict):
            raise VotersFileError(f'Voter {record_no} must be an object.')
        extra = [k for k in record if k not in ('id_num', *DOCUMENT_FIELDS)]
        if extra:
            raise VotersFileError(
                f'Voter {record_no} has unknown fields {", ".join(extra)}.')
        id_num = record.get('id_num')
        if not isinstance(id_num, str) or not id_num:
            raise VotersFileError(f'Voter {record_no}: "id_num" must be a non-empty string.')
        if record.get('id') is None:
            raise VotersFileError(f'Voter {record_no}: "id" is required.')

        voter = {'id_num': id_num,
                 'id': _check_document(record_no, 'id', record['id'])}
        for name in OPTIONAL_DOCUMENTS:
            document = record.get(name)
            voter[name] = None if document is None else _check_document(record_no, name, document)
        voters.append(voter)
    return voters
