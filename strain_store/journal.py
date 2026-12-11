import os

from .durable import exact, replace_bytes
from .record import Record, SIZE


class Journal:
    def __init__(self, directory):
        self.path = directory / 'captures.wal'
        if not self.path.exists():
            replace_bytes(self.path, b'')

    def replay(self):
        with self.path.open('r+b', buffering=0) as stream:
            while True:
                start = stream.tell()
                raw = stream.read(SIZE)
                if not raw:
                    return
                if len(raw) < SIZE:
                    stream.truncate(start)
                    os.fsync(stream.fileno())
                    return
                yield Record.load(raw)

    def append(self, record):
        with self.path.open('ab', buffering=0) as stream:
            exact(stream, record.dump())
            os.fsync(stream.fileno())

    def retain_after(self, serial):
        suffix = bytearray()
        for record in self.replay():
            if record.serial > serial:
                suffix.extend(record.dump())
        replace_bytes(self.path, suffix)
