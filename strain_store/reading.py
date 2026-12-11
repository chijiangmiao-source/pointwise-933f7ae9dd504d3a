from dataclasses import dataclass

from .samples import sample


@dataclass(frozen=True)
class Reading:
    values: tuple
    span: int

    @classmethod
    def measure(cls, values):
        values = sample(values)
        return cls(values, max(values) - min(values))

    def message(self):
        return {'status': 'ok', 'values': list(self.values), 'span': self.span}

    @classmethod
    def from_message(cls, message):
        if message.get('status') != 'ok':
            raise ValueError('unexpected reader response')
        reading = cls.measure(message['values'])
        if reading.span != message['span']:
            raise ValueError('inconsistent reader measurement')
        return reading
