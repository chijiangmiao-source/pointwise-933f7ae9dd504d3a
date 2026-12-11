from .codec import decode_word
from .reading import Reading


class Unreadable(Exception):
    pass


def decode_sector(raw):
    if len(raw) != 64:
        raise ValueError('sector length')
    word = int.from_bytes(raw, 'little')
    try:
        values = decode_word(word)
    except ValueError as exc:
        raise Unreadable('unreadable sector') from exc
    return Reading.measure(values)
