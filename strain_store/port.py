class SectorPort:
    def __init__(self, stream, flip=None):
        if flip is not None and (type(flip) is not int or flip not in range(512)):
            stream.close()
            raise ValueError('read fault outside sector')
        self.stream = stream
        self.flip = flip
        self.calls = 0
        self.bytes_read = 0

    def take(self):
        if self.calls:
            raise OSError('read window has closed')
        self.calls += 1
        with self.stream as stream:
            data = stream.read(64)
        self.bytes_read += len(data)
        if len(data) != 64:
            raise OSError('short physical sector')
        if self.flip is None:
            return data
        word = int.from_bytes(data, 'little') ^ (1 << self.flip)
        return word.to_bytes(64, 'little')
