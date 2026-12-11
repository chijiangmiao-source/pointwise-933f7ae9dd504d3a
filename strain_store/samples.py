COUNT = 41
MAX_VALUE = 4095


def sample(values):
    result = tuple(values)
    if len(result) != COUNT:
        raise ValueError('a capture has 41 readings')
    if any(type(value) is not int or not 0 <= value <= MAX_VALUE for value in result):
        raise ValueError('reading outside transducer range')
    return result
