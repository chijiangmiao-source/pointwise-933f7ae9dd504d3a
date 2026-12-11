def restore(checkpoint, journal):
    base = checkpoint.read()
    floor = base.serial if base is not None else 0
    latest = base
    expected = floor + 1
    for record in journal.replay():
        if record.serial <= floor:
            if record.serial == floor and record != base:
                raise OSError('receipts disagree at checkpoint')
            continue
        if record.serial != expected:
            raise OSError('gap in capture receipts')
        latest = record
        expected += 1
    return latest
