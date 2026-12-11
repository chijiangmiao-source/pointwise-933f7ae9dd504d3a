from .packing import pack_values
from .residue import WIDTH, remainder


def format_sector(values, measured):
    data = pack_values(values) << WIDTH
    return (data | remainder(data)).to_bytes(64, 'little')
