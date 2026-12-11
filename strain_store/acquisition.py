from threading import Lock

from .checkpoint import Checkpoint
from .journal import Journal
from .record import Record
from .recovery import restore
from .samples import sample


class Acquisition:
    def __init__(self, directory):
        self.lock = Lock()
        self.journal = Journal(directory)
        self.checkpoint = Checkpoint(directory)
        self.latest = restore(self.checkpoint, self.journal)

    def sign(self, values):
        values = sample(values)
        with self.lock:
            serial = 1 if self.latest is None else self.latest.serial + 1
            record = Record(serial, values)
            self.journal.append(record)
            self.latest = record
            return serial

    def snapshot(self):
        with self.lock:
            return self.latest

    def fold(self, point):
        with self.lock:
            self.checkpoint.save(point)
            self.journal.retain_after(point.serial)
