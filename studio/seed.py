"""Starting balance for a fresh, verified GTLS v17 playtest only."""
import hashlib
import struct
import zlib

DEFAULT = 100_000
LIMIT = 99_999_999
from portable import RT, read
DIGEST = read(RT/'proof.json')['files'].get('fresh.gtls')


def fresh_career(template: bytes, credits: int) -> bytes:
    if type(credits) is not int or not 0 <= credits <= LIMIT:
        raise ValueError('Starting credits must be a whole number from 0 to 99,999,999.')
    # This is deliberately limited to the shipped editor seed. Never operate
    # on a player's existing career, or guess offsets for other save versions.
    if hashlib.sha256(template).hexdigest() != DIGEST:
        raise ValueError('Unrecognized fresh career template.')
    if credits == DEFAULT:
        return template
    tag, version, checksum = struct.unpack_from('<4sII', template)
    if tag != b'GTLS' or version != 17 or checksum != zlib.crc32(template[12:]):
        raise ValueError('Invalid fresh career header or checksum.')
    pos = 12
    while pos + 8 <= len(template):
        chunk, length = struct.unpack_from('<4sI', template, pos)
        pos += 8
        if chunk == b'PROG':
            if length != 12 or struct.unpack_from('<I', template, pos+4)[0] != DEFAULT:
                break
            data = bytearray(template)
            struct.pack_into('<I', data, pos+4, credits)
            struct.pack_into('<I', data, 8, zlib.crc32(data[12:]))
            return bytes(data)
        pos += length
    raise ValueError('Unexpected fresh career progress record.')

