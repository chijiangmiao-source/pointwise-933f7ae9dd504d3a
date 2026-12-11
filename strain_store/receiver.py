import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from .reading import Reading


@dataclass(frozen=True)
class Observation:
    reading: object
    bytes_read: int
    calls: int


def inspect_port(port):
    if port is None:
        return Observation(None, 0, 0)
    data = port.take()
    child = subprocess.run([sys.executable, '-B', '-m', 'strain_store.head'],
                           input=data, cwd=Path(__file__).resolve().parent.parent,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
    if child.returncode not in (0, 4):
        raise RuntimeError(child.stderr.decode(errors='replace') or 'reader process failed')
    reply = json.loads(child.stdout)
    if child.returncode == 4:
        if reply != {'status': 'unreadable'}:
            raise RuntimeError('invalid refusal from reader')
        result = None
    else:
        result = Reading.from_message(reply)
    return Observation(result, port.bytes_read, port.calls)
