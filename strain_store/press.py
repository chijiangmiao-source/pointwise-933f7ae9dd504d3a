from .defects import measure
from .formatter import format_sector
from .programmer import program


def prepare(carrier, point, defects, event):
    measured = measure(defects)
    command = format_sector(point.values, measured)
    program(carrier.incoming, command, measured, event)
    carrier.commit()
