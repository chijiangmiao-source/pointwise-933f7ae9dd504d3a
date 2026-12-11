from .samples import COUNT, MAX_VALUE, sample


def pack_values(values):
    word = 0
    for value in reversed(sample(values)):
        word = (word << 12) | value
    return word


def unpack_values(word):
    if word < 0 or word.bit_length() > 12 * COUNT:
        raise ValueError('capture does not fit')
    return tuple((word >> (12 * slot)) & MAX_VALUE for slot in range(COUNT))
