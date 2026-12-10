"""Specifications of the symmetric functions.

A symmetric function of n inputs is given by, for each output, its value on
inputs with exactly c ones, c = 0..n.
"""

FUNCTIONS = ['majority', 'mod3', 'mod4', 'sort', 'sum', 'threshold2', 'threshold3', 'threshold4', 'exact2', 'exact3', 'aox']
BASES = ['b2', 'u2']
NMAX = 63
NS = list(range(2, NMAX + 1))


def num_sum_bits(n):
    return n.bit_length()  # ceil(log2(n + 1))


def spec(fname, n):
    """List of outputs; each output is a list of n+1 values (by count of ones)."""
    cs = range(n + 1)
    if fname == 'majority':
        return [[int(2 * c > n) for c in cs]]
    if fname.startswith('mod'):
        k = int(fname[len('mod'):])
        return [[int(c % k == 0) for c in cs]]
    if fname == 'sum':
        return [[(c >> j) & 1 for c in cs] for j in range(num_sum_bits(n))]
    if fname == 'sort':
        # outputs y1 <= y2 <= ... <= yn: the input bits sorted ascending
        return [[int(c >= n + 1 - i) for c in cs] for i in range(1, n + 1)]
    if fname.startswith('threshold'):
        k = int(fname[len('threshold'):])
        return [[int(c >= k) for c in cs]]
    if fname.startswith('exact'):
        k = int(fname[len('exact'):])
        return [[int(c == k) for c in cs]]
    if fname == 'aox':
        # AND, OR and XOR of all inputs
        return [[int(c == n) for c in cs], [int(c >= 1) for c in cs], [c % 2 for c in cs]]
    raise ValueError(fname)


def output_names(fname, n):
    if fname == 'sum':
        return ['s%d' % j for j in range(num_sum_bits(n))]
    if fname == 'sort':
        return ['y%d' % i for i in range(1, n + 1)]
    if fname == 'aox':
        return ['y_and', 'y_or', 'y_xor']
    return ['y']


def is_trivial(fname, n):
    """Some output is constant or equal to an input (no gates needed or
    impossible to write as a circuit)."""
    return any(len(set(o)) == 1 for o in spec(fname, n))


def file_name(fname, basis, n, size):
    return '%s_%s_n%02d_size%d.bench' % (fname, basis, n, size)
