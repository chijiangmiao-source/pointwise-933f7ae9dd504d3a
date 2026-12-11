from .packing import unpack_values
from .reading import Reading
from .residue import WIDTH, remainder, single_bit_positions


class Unreadable(Exception):
    pass


def decode_sector(raw):
    if len(raw) != 64:
        raise ValueError('sector length')
    word = int.from_bytes(raw, 'little')
    syndrome = remainder(word)
    if syndrome:
        positions = single_bit_positions()
        if syndrome in positions:
            word ^= 1 << positions[syndrome]
        else:
            for first, position in positions.items():
                second = positions.get(first ^ syndrome)
                if second is not None:
                    word ^= (1 << position) | (1 << second)
                    break
            else:
                raise Unreadable('unreadable sector')
    return Reading.measure(unpack_values(word >> WIDTH))
