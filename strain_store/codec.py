"""Defect-aware 64-byte sector codec for the handoff slot.

The sector carries 41 unsigned 12-bit samples (492 payload bits) inside
512 bits.  At handoff the station may measure up to two slot bits that are
physically fixed at 0 or 1; the off-station read head never receives that
measurement, and one additional bit may flip during the read.

The codec is a joint encoder/decoder design:

* Every physical position ``p`` owns a distinct non-zero 10-bit tag
  ``TAG[p] = 512 + p``.  The tags are the columns of a parity-check matrix
  of a [512, 502] code ``C``: a word ``x`` is valid when
  ``syndrome(x) = XOR TAG[p]`` over its set bits is zero.  A single read
  flip at position ``p`` changes the syndrome to exactly ``TAG[p]``, so the
  reader corrects that one flip without knowing any defect measurement.
* The tag subcode ``K = {k(z): k(z)[p] = parity(TAG[p] & z)}`` is ten
  dimensional and lies inside ``C`` (the tag outer products cancel over
  GF(2)).  Its coordinate functionals ``TAG[p]`` are pairwise distinct and
  non-zero, so the issuer can always choose ``z`` to force the at most two
  measured stuck bits to their fixed levels.
* The remaining 492 degrees carry the packed samples.  A fixed systematic
  base word ``x0`` carries the payload; the adaptation word ``k(z)`` is
  XORed on top.  After single-flip correction the reader recovers ``z``
  from ten independent adapt coordinates, removes ``k(z)`` and unpacks the
  payload.
"""

from .packing import pack_values, unpack_values
from .samples import sample

TAG_BITS = 10
TAG_BASE = 1 << (TAG_BITS - 1)  # 512: every tag has the top tag bit set
SECTOR_BITS = 512
PAYLOAD_BITS = 12 * 41


def _tag(position):
    return TAG_BASE | position


TAG = tuple(_tag(p) for p in range(SECTOR_BITS))

# TAG_MASK[j] is the 512-bit mask of positions whose tag has bit j set.
TAG_MASK = tuple(
    sum(1 << p for p in range(SECTOR_BITS) if (TAG[p] >> j) & 1)
    for j in range(TAG_BITS)
)


def syndrome(word):
    """Return the 10-bit tag syndrome of a 512-bit sector word."""
    result = 0
    remaining = word
    while remaining:
        lowest = remaining & -remaining
        position = lowest.bit_length() - 1
        result ^= TAG[position]
        remaining ^= lowest
    return result


def solve_linear(rows, rhs, width):
    """Solve ``A z = rhs`` over GF(2).

    ``rows[i]`` is a bit mask selecting the ``width`` variables of equation
    ``i``; ``rhs[i]`` is the right-hand bit.  Returns a solution encoded as
    an int (free variables left zero), or ``None`` when inconsistent.
    """
    mask_limit = (1 << width) - 1
    equations = [(int(rows[i]) & mask_limit, int(rhs[i]) & 1)
                 for i in range(len(rows))]
    pivot_rows = {}
    row_index = 0
    for column in range(width):
        pivot = -1
        for i in range(row_index, len(equations)):
            if (equations[i][0] >> column) & 1:
                pivot = i
                break
        if pivot < 0:
            continue
        equations[row_index], equations[pivot] = equations[pivot], equations[row_index]
        mask, bit = equations[row_index]
        for i in range(len(equations)):
            if i != row_index and ((equations[i][0] >> column) & 1):
                equations[i] = (equations[i][0] ^ mask,
                                equations[i][1] ^ bit)
        pivot_rows[column] = row_index
        row_index += 1
    for mask, bit in equations:
        if mask == 0 and bit:
            return None
    solution = 0
    for column, index in pivot_rows.items():
        if equations[index][1]:
            solution |= 1 << column
    return solution


def _independent_positions(excluded=()):
    """Greedy selection of ten positions with linearly independent tags."""
    basis = {}
    chosen = []
    excluded_set = set(excluded)
    for position in range(SECTOR_BITS):
        if position in excluded_set:
            continue
        value = TAG[position]
        reduced = value
        while reduced:
            bit = reduced.bit_length() - 1
            if bit in basis:
                reduced ^= basis[bit]
            else:
                basis[bit] = reduced
                chosen.append(position)
                break
        if len(chosen) == TAG_BITS:
            break
    if len(chosen) != TAG_BITS:  # pragma: no cover - construction is fixed
        raise RuntimeError('cannot build tag basis')
    return tuple(chosen)


# P: ten parity coordinates solved while building the systematic base word.
# U: ten systematic coordinates that expose the adaptation variable z.
# M: the remaining 492 coordinates carry the packed payload bits.
PARITY_POS = _independent_positions()
ADAPT_POS = _independent_positions(excluded=PARITY_POS)
_ADAPT_SET = set(ADAPT_POS)
MESSAGE_POS = tuple(
    p for p in range(SECTOR_BITS)
    if p not in set(PARITY_POS) and p not in _ADAPT_SET
)
if len(MESSAGE_POS) != PAYLOAD_BITS:  # pragma: no cover - construction fixed
    raise RuntimeError('payload layout does not fit the sector')

_PARITY_INDEX = {p: i for i, p in enumerate(PARITY_POS)}


def adaptation_word(z):
    """Build the 512-bit tag-subcode word ``k(z)``."""
    word = 0
    for bit in range(TAG_BITS):
        if (z >> bit) & 1:
            word ^= TAG_MASK[bit]
    return word


def _base_word(packed):
    """Systematic codeword carrying ``packed`` on MESSAGE_POS, zero on ADAPT_POS."""
    word = 0
    for index, position in enumerate(MESSAGE_POS):
        if (packed >> index) & 1:
            word |= 1 << position
    # Solve the ten parity coordinates from H x = 0.
    rows = []
    rhs = []
    for check_bit in range(TAG_BITS):
        unknown_mask = 0
        for index, position in enumerate(PARITY_POS):
            if (TAG[position] >> check_bit) & 1:
                unknown_mask |= 1 << index
        known_parity = 0
        for position in range(SECTOR_BITS):
            if position in _PARITY_INDEX:
                continue
            if ((word >> position) & 1) and ((TAG[position] >> check_bit) & 1):
                known_parity ^= 1
        rows.append(unknown_mask)
        rhs.append(known_parity)
    values = solve_linear(rows, rhs, TAG_BITS)
    if values is None:  # pragma: no cover - the tag columns are a basis
        raise RuntimeError('parity layout is not solvable')
    for index, position in enumerate(PARITY_POS):
        if (values >> index) & 1:
            word |= 1 << position
    return word


def encode_word(values, measured=()):
    """Encode 41 samples and the measured stuck bits into a 512-bit word."""
    values = sample(values)
    pairs = tuple(tuple(pair) for pair in measured)
    if len(pairs) > 2:
        raise ValueError('slot measurement exceeds device specification')
    packed = pack_values(values)
    base = _base_word(packed)
    if not pairs:
        z = 0
    else:
        rows = []
        rhs = []
        seen = set()
        for position, level in pairs:
            if type(position) is not int or position not in range(SECTOR_BITS):
                raise ValueError('invalid measured position')
            if level not in (0, 1) or position in seen:
                raise ValueError('invalid measured level')
            seen.add(position)
            rows.append(TAG[position])
            rhs.append(level ^ ((base >> position) & 1))
        z = solve_linear(rows, rhs, TAG_BITS)
        if z is None:  # pragma: no cover - distinct tags stay independent
            raise RuntimeError('cannot adapt to measured slot defects')
    word = base ^ adaptation_word(z)
    for position, level in pairs:
        if ((word >> position) & 1) != level:  # pragma: no cover - checked by tests
            raise RuntimeError('defect adaptation failed')
    return word


def decode_word(word):
    """Recover the 41 samples from a (possibly once-flipped) 512-bit word."""
    syndrome_value = syndrome(word)
    if syndrome_value == 0:
        corrected = word
    elif TAG_BASE <= syndrome_value < TAG_BASE + SECTOR_BITS:
        flip_position = syndrome_value - TAG_BASE
        corrected = word ^ (1 << flip_position)
    else:
        raise ValueError('sector syndrome outside single-read-fault range')
    if syndrome(corrected) != 0:
        raise ValueError('sector failed error correction')
    adapt_bits = [
        (corrected >> position) & 1 for position in ADAPT_POS
    ]
    z = solve_linear([TAG[p] for p in ADAPT_POS], adapt_bits, TAG_BITS)
    if z is None:
        raise ValueError('sector adaptation layer is inconsistent')
    base = corrected ^ adaptation_word(z)
    packed = 0
    for index, position in enumerate(MESSAGE_POS):
        if (base >> position) & 1:
            packed |= 1 << index
    return unpack_values(packed)
