import argparse
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

from .receiver import inspect_port
from .scenario import PREVIOUS, RETEST, ZERO, bench, check, interrupted_shift
from .station import Station


def run_cut(root, boundary):
    directory = root / boundary
    child = subprocess.run([sys.executable, '-B', '-m', 'strain_store.demo', '--worker',
                            str(directory), boundary], capture_output=True, text=True, timeout=35)
    if child.returncode != -signal.SIGKILL:
        raise RuntimeError(f'worker returned {child.returncode}: {child.stdout} {child.stderr}')
    check('paused bytes=32 old_span=0 new_span=23' in child.stdout.splitlines(), 'missing concurrent receipt')
    print(child.stdout, end='')
    station = Station(directory)
    check(station.snapshot().values == RETEST, 'lost confirmed retest')
    flip = 2 if boundary == 'durable' else None
    obs = inspect_port(station.carrier.port(flip))
    check((obs.calls, obs.bytes_read) == (1, 64), 'reopened sector read window')
    expected = ZERO if boundary == 'durable' else PREVIOUS
    refusal = obs.reading is None
    if refusal:
        check(boundary == 'durable', 'previous plate is unreadable')
        status = 'unreadable'
    else:
        check(obs.reading.values == expected and obs.reading.span == 0, 'incorrect issued plate after restart')
        status = f'values={list(obs.reading.values)} span={obs.reading.span}'
    print(f'reopen cut={boundary} bytes={obs.bytes_read} {status}')
    # Read the same issued plate without a transient read fault as a control.
    control = inspect_port(station.carrier.port())
    check(control.reading is not None and control.reading.values == expected, 'wrong plate selected')
    check(control.bytes_read == 64 and control.calls == 1, 'control read window')
    serial = station.issue()
    del station
    station = Station(directory)
    last = inspect_port(station.carrier.port())
    check(serial == station.snapshot().serial == 3, 'lost receipt number')
    check(last.calls == 1 and last.bytes_read == 64, 'continued plate read window')
    check(last.reading is not None and last.reading.values == RETEST and last.reading.span == 23, 'incorrect continued plate')
    print(f'continued cut={boundary} receipt={serial} item17={last.reading.values[16]} span={last.reading.span}')
    return refusal


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--worker', nargs=2, metavar=('DIRECTORY', 'BOUNDARY'))
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.worker:
        directory, boundary = args.worker
        if boundary not in ('half', 'durable'):
            parser.error('unknown interruption')
        interrupted_shift(directory, boundary)
        return 1
    bench()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        run_cut(root, 'half')
        refused_zero = run_cut(root, 'durable')
    if args.check and refused_zero:
        print('ZERO_SAMPLE_UNREADABLE')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
