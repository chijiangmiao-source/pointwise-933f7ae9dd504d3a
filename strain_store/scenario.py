import io
import os
import signal
from pathlib import Path
from threading import Event, Thread

from .defects import imprint
from .formatter import format_sector
from .port import SectorPort
from .receiver import inspect_port
from .station import Station

ZERO = (0,) * 41
PREVIOUS = (7,) * 41
RETEST = ZERO[:16] + (23,) + ZERO[17:]
CONTACTS = ((0, 1), (1, 1))


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def bench():
    raw = imprint(format_sector(ZERO, CONTACTS), CONTACTS)
    for flip in (None, 2):
        obs = inspect_port(SectorPort(io.BytesIO(raw), flip))
        check((obs.calls, obs.bytes_read) == (1, 64), 'bench read window')
        if obs.reading is None:
            detail = 'unreadable'
        else:
            check(obs.reading.values == ZERO, 'wrong bench readings')
            detail = f'count={len(obs.reading.values)} span={obs.reading.span}'
        check(flip is not None or obs.reading is not None, 'station write check failed')
        print(f'bench flip={flip} bytes={obs.bytes_read} {detail}', flush=True)


def interrupted_shift(directory, boundary):
    station = Station(directory)
    station.sign(PREVIOUS)
    station.issue()
    station.sign(ZERO)
    old = station.snapshot()
    paused = Event()
    resume = Event()
    failures = []

    def events(stage):
        if stage == 'half':
            check(station.carrier.incoming.stat().st_size == 32, 'incorrect physical cut')
            paused.set()
            if not resume.wait(12):
                raise TimeoutError('plate remained paused')
        if stage == 'durable' and boundary == stage:
            os.kill(os.getpid(), signal.SIGKILL)

    def issue():
        try:
            station.issue(CONTACTS, events)
        except BaseException as exc:
            failures.append(exc)

    thread = Thread(target=issue, daemon=True)
    thread.start()
    if not paused.wait(10):
        raise RuntimeError(f'no half-sector event: {failures!r}')
    try:
        station.sign(RETEST)
        new = station.snapshot()
        check(old.values == ZERO and new.values == RETEST, 'station snapshots changed')
        check(old.reading().span == 0 and new.reading().span == 23, 'snapshot measurement')
        size = (Path(directory) / 'incoming.slot').stat().st_size
        check(size == 32, 'press advanced while paused')
        print(f'paused bytes={size} old_span={old.reading().span} new_span={new.reading().span}', flush=True)
        if boundary == 'half':
            os.kill(os.getpid(), signal.SIGKILL)
    finally:
        resume.set()
    thread.join(12)
    if failures:
        raise failures[0]
    raise RuntimeError('requested interruption did not happen')
