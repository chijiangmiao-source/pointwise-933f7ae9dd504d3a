import tempfile
import unittest
from pathlib import Path

from strain_store.receiver import inspect_port
from strain_store.station import Station


class StationCases(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.station = Station(self.root)

    def test_empty_and_reopen(self):
        self.assertIsNone(self.station.snapshot())
        self.assertIsNone(self.station.issue())
        self.assertIsNone(self.station.carrier.port())
        values = tuple(range(41))
        self.assertEqual(self.station.sign(values), 1)
        self.station = Station(self.root)
        self.assertEqual(self.station.snapshot().values, values)
        self.assertIsNone(self.station.carrier.port())
        self.assertEqual(self.station.issue(), 1)
        self.station = Station(self.root)
        got = inspect_port(self.station.carrier.port())
        self.assertEqual((got.reading.values, got.reading.span), (values, 40))
        self.assertEqual((got.calls, got.bytes_read), (1, 64))

    def test_fixed_point_and_old_disk_handle(self):
        first = tuple(4095 if i % 2 else 0 for i in range(41))
        self.station.sign(first)
        old = self.station.snapshot()
        self.station.issue(((19, 1),))
        port = self.station.carrier.port(511)
        second = (18,) * 41
        self.station.sign(second)
        self.station.issue()
        got = inspect_port(port)
        self.assertEqual(got.reading.values, first)
        self.assertEqual(got.reading.span, 4095)
        self.assertEqual(old.reading(), got.reading)
        self.assertEqual(inspect_port(self.station.carrier.port()).reading.values, second)
        with self.assertRaises(OSError):
            port.take()

    def test_short_log_tail_and_resume(self):
        self.station.sign((1,) * 41)
        self.station.issue()
        self.station.sign((2,) * 41)
        with (self.root / 'captures.wal').open('ab') as out:
            out.write(b'\x03\x00\x00')
        self.station = Station(self.root)
        self.assertEqual(self.station.snapshot().values, (2,) * 41)
        self.assertEqual(self.station.sign((3,) * 41), 3)
        self.assertEqual(self.station.issue(), 3)
        self.assertEqual(inspect_port(self.station.carrier.port(0)).reading.values, (3,) * 41)
