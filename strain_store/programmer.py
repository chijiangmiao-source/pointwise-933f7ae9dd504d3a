import os

from .defects import imprint
from .durable import exact


def program(path, command, measured, event):
    physical = imprint(command, measured)
    with path.open('wb', buffering=0) as out:
        exact(out, physical[:32])
        os.fsync(out.fileno())
        event('half')
        exact(out, physical[32:])
        os.fsync(out.fileno())
