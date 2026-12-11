import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from strain_store.decoder import decode_sector
from strain_store.receiver import inspect_port
from strain_store.station import Station


class HandoffCases(unittest.TestCase):
    def test_interrupted_handoff(self):
        run = subprocess.run([sys.executable, '-B', '-m', 'strain_store.demo', '--check'],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=95)
        self.assertEqual(run.returncode, 0, run.stdout)

    def test_full_sector_workload(self):
        randomizer = random.Random(41)
        with tempfile.TemporaryDirectory() as directory:
            station = Station(Path(directory))
            for index in range(256):
                values = tuple(randomizer.randrange(4096) for _ in range(41))
                if index == 0:
                    values = (0,) * 41
                elif index == 1:
                    values = tuple(4095 if i % 2 else 0 for i in range(41))
                a, b = randomizer.sample(range(512), 2)
                levels = divmod(index % 4, 2)
                defects = tuple(zip((a, b), levels))[:index % 3]
                flip = (None, a, b, 511, randomizer.randrange(512))[index % 5]
                station.sign(values)
                station.issue(defects)
                port = station.carrier.port(flip)
                if index % 32 == 0:
                    seen = inspect_port(port)
                    self.assertIsNotNone(seen.reading, (index, defects, flip))
                    result = seen.reading
                else:
                    result = decode_sector(port.take())
                self.assertEqual((port.calls, port.bytes_read), (1, 64))
                self.assertEqual(result.values, values, (index, defects, flip))
                self.assertEqual(result.span, max(values) - min(values))
