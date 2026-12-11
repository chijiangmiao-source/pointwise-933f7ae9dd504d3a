def measure(pairs):
    pairs = tuple(tuple(pair) for pair in pairs)
    if len(pairs) > 2:
        raise ValueError('slot measurement exceeds device specification')
    seen = set()
    for position, value in pairs:
        if type(position) is not int or position not in range(512) or position in seen:
            raise ValueError('invalid measured position')
        if value not in (0, 1):
            raise ValueError('invalid measured level')
        seen.add(position)
    return pairs


def imprint(raw, measured):
    if len(raw) != 64:
        raise ValueError('one physical sector required')
    image = bytearray(raw)
    for position, value in measured:
        index, bit = divmod(position, 8)
        image[index] = (image[index] & ~(1 << bit)) | (value << bit)
    return bytes(image)
