from pathlib import Path
from threading import Lock

from .acquisition import Acquisition
from .carrier import Carrier
from .press import prepare


def quiet(stage):
    pass


class Station:
    def __init__(self, directory):
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        self.acquisition = Acquisition(directory)
        self.carrier = Carrier(directory)
        self.press_lock = Lock()

    def sign(self, values):
        return self.acquisition.sign(values)

    def snapshot(self):
        return self.acquisition.snapshot()

    def issue(self, defects=(), event=quiet):
        with self.press_lock:
            point = self.snapshot()
            if point is None:
                return None
            prepare(self.carrier, point, defects, event)
            self.acquisition.fold(point)
            event('durable')
            return point.serial
