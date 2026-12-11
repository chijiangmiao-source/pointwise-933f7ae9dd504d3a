from functools import lru_cache

GENERATOR = 0x101877
WIDTH = 20


def remainder(word):
    while word.bit_length() > WIDTH:
        shift = word.bit_length() - WIDTH - 1
        word ^= GENERATOR << shift
    return word


@lru_cache(maxsize=1)
def single_bit_positions():
    return {remainder(1 << position): position for position in range(512)}
