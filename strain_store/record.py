import struct
import zlib
from dataclasses import dataclass

from .reading import Reading
from .samples import sample

BODY = struct.Struct('<Q41H')
CHECK = struct.Struct('<I')
SIZE = BODY.size + CHECK.size


@dataclass(frozen=True)
class Record:
    serial: int
    values: tuple

    def reading(self):
        return Reading.measure(self.values)

    def dump(self):
        body = BODY.pack(self.serial, *sample(self.values))
        return body + CHECK.pack(zlib.crc32(body))

    @classmethod
    def load(cls, raw):
        if len(raw) != SIZE:
            raise OSError('short station record')
        body = raw[:BODY.size]
        if CHECK.unpack_from(raw, BODY.size)[0] != zlib.crc32(body):
            raise OSError('station record checksum')
        serial, *values = BODY.unpack(body)
        if not serial:
            raise OSError('invalid receipt number')
        return cls(serial, sample(values))
