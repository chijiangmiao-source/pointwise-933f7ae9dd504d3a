import json
import sys

from .decoder import Unreadable, decode_sector


def main():
    raw = sys.stdin.buffer.read(64)
    try:
        result = decode_sector(raw)
    except Unreadable:
        print(json.dumps({'status': 'unreadable'}))
        return 4
    print(json.dumps(result.message(), separators=(',', ':')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
