from .durable import install
from .port import SectorPort


class Carrier:
    def __init__(self, directory):
        self.current = directory / 'issued.slot'
        self.incoming = directory / 'incoming.slot'

    def commit(self):
        if self.incoming.stat().st_size != 64:
            raise OSError('incomplete slot')
        install(self.incoming, self.current)

    def port(self, flip=None):
        try:
            stream = self.current.open('rb', buffering=0)
        except FileNotFoundError:
            return None
        return SectorPort(stream, flip)
