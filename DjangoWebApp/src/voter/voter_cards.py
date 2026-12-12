"""Voter card records: the data an administrator needs to hand each voter
their personal code and list codes.

These records are sensitive, so they are kept in a private directory that the
web server never serves. Plain Python: no Django needed, so it can be tested
on its own.
"""
import json
import os

FILE_MODE = 0o600
DIR_MODE = 0o700


class VoterCardsPathError(ValueError):
    """The voter cards file would land somewhere the web server can serve."""


def _is_inside(path, directory):
    path = os.path.realpath(path)
    directory = os.path.realpath(directory)
    return os.path.commonpath([path, directory]) == directory


def check_private_path(path, public_dirs):
    """Raise VoterCardsPathError if path sits inside any public directory."""
    for directory in public_dirs:
        if directory and _is_inside(path, directory):
            raise VoterCardsPathError(
                f'Voter cards must not be stored under a served directory: {directory}')


def append_voter_card(path, record, public_dirs=()):
    """Append one record as a JSON line, creating a private file if needed."""
    check_private_path(path, public_dirs)
    os.makedirs(os.path.dirname(path), mode=DIR_MODE, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, FILE_MODE)
    with os.fdopen(fd, 'a', encoding='utf-8') as f:
        f.write(json.dumps(record, ensure_ascii=False) + '\n')
