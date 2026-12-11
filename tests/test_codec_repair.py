import io
import random
import unittest

from strain_store.decoder import decode_sector
from strain_store.defects import imprint
from strain_store.formatter import format_sector
from strain_store.port import SectorPort
from strain_store.receiver import inspect_port

ZERO = (0,) * 41
CONTACTS = ((0, 1), (1, 1))


class ZeroSampleRepairCases(unittest.TestCase):
    def test_narrative_stuck_bits_and_read_flip(self):
        # The reported fault: slot bits 0 and 1 are fixed at 1, and the
        # night-shift read flips bit 2.  The review bench must still return
        # all 41 zero raw values with span zero.
        raw = imprint(format_sector(ZERO, CONTACTS), CONTACTS)
        for flip in (None, 2):
            port = SectorPort(io.BytesIO(raw), flip)
            reading = decode_sector(port.take())
            self.assertEqual((port.calls, port.bytes_read), (1, 64))
            self.assertEqual(reading.values, ZERO)
            self.assertEqual(reading.span, 0)

    def test_narrative_through_offstation_head(self):
        raw = imprint(format_sector(ZERO, CONTACTS), CONTACTS)
        obs = inspect_port(SectorPort(io.BytesIO(raw), 2))
        self.assertIsNotNone(obs.reading)
        self.assertEqual(obs.reading.values, ZERO)
        self.assertEqual(obs.reading.span, 0)
        self.assertEqual((obs.calls, obs.bytes_read), (1, 64))

    def test_every_defect_position_survives_any_flip(self):
        values = tuple((i * 137 + 11) % 4096 for i in range(41))
        for position in range(512):
            measured = ((position, position % 2),)
            raw = imprint(format_sector(values, measured), measured)
            # The read flip may land on the defect bit itself or elsewhere.
            for flip in (None, position, 2, 511):
                port = SectorPort(io.BytesIO(raw), flip)
                reading = decode_sector(port.take())
                self.assertEqual(reading.values, values, (position, flip))
                self.assertEqual(reading.span, max(values) - min(values))

    def test_seeded_two_defect_workload(self):
        randomizer = random.Random(20261211)
        for index in range(128):
            values = tuple(randomizer.randrange(4096) for _ in range(41))
            a, b = randomizer.sample(range(512), 2)
            levels = divmod(index % 4, 2)
            defects = tuple(zip((a, b), levels))[:index % 3]
            flip = (None, a, b, 511, randomizer.randrange(512))[index % 5]
            raw = imprint(format_sector(values, defects), defects)
            port = SectorPort(io.BytesIO(raw), flip)
            reading = decode_sector(port.take())
            self.assertEqual(reading.values, values, (index, defects, flip))
            self.assertEqual(reading.span, max(values) - min(values))


if __name__ == '__main__':
    unittest.main()
