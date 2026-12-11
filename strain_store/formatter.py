from .codec import encode_word


def format_sector(values, measured):
    word = encode_word(values, measured)
    return word.to_bytes(64, 'little')
