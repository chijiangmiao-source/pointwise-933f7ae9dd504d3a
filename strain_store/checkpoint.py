from .durable import replace_bytes
from .record import Record


class Checkpoint:
    def __init__(self, directory):
        self.path = directory / 'station.base'

    def read(self):
        try:
            data = self.path.read_bytes()
        except FileNotFoundError:
            return None
        return Record.load(data)

    def save(self, point):
        replace_bytes(self.path, point.dump())
