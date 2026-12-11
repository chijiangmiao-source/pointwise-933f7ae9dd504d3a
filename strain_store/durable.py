import os
import tempfile
from pathlib import Path


def sync_directory(directory):
    fd = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def exact(stream, data):
    view = memoryview(data)
    while len(view):
        used = stream.write(view)
        if not used:
            raise OSError('write made no progress')
        view = view[used:]


def install(source, target):
    os.replace(source, target)
    sync_directory(Path(target).parent)


def replace_bytes(target, data):
    fd, name = tempfile.mkstemp(dir=target.parent, prefix='.install-')
    try:
        with os.fdopen(fd, 'wb', buffering=0) as out:
            exact(out, data)
            os.fsync(out.fileno())
        install(name, target)
    finally:
        if os.path.exists(name):
            os.unlink(name)
