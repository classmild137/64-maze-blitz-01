"""64-Maze Blitz -- fastest exact shortest-path solver for grid mazes.

Reads one batch of mazes and writes one answer per maze: the fewest
4-directional steps from 'S' to 'E', or -1 if 'E' cannot be reached.
Python 3.13, standard library only, no network.

Method, built from scratch: bitset breadth-first search. Two variants,
picked per maze by a cheap structural test:

* Giant-int BFS (the usual case). The whole grid is one big integer,
  one bit per cell plus a guard bit per row so a step can never wrap
  around an edge. One BFS level is four shifts, three ORs and one AND
  on that integer -- about ten bigint ops per level, however many
  cells the level holds. The open mask is built in C: the maze's rows
  are translated ('.'/'S'/'E' -> '1', '#' and the row separator -> '0')
  and parsed as one binary number, so no per-cell Python loop runs
  anywhere in the parse either.

* Row-wise bitset BFS (long narrow corridors only). Rows are Python
  ints, one bit per column, and each level touches only the rows the
  frontier can reach next, so a 1-wide corridor that snakes through a
  120x120 grid costs ~3 small-int rows per level instead of a 14k-bit
  integer per level.

The switch: a maze goes row-wise only when it is big (at least 6000
cells, so the giant int's per-level cost is real) and almost no open
cell has three or more open neighbours (branch ratio below 2%, so the
frontier stays a thin wavefront). That ratio is itself computed with
bitset ops on the giant int: a cell has an open neighbour left/right/
above/below exactly where the shifted masks overlap, and "at least
three of the four" is a few ANDs and ORs. Serpentine and spiral
corridors measure ~0.0-0.1% and go row-wise; perfect and braided
mazes measure ~5-17% and open grids ~100%, and go giant-int.

Input/output: the harness mounts the batch at /input/<id>.in (or the
directory named by MAKEFUN_INPUT_DIR) and takes answers from
/output/<id>.out (or MAKEFUN_OUTPUT_DIR). With file arguments it reads
that batch and writes that file; with neither, it reads stdin and
writes stdout, which is how the listing's free-sample check runs it.
"""

import os
import sys


def _translate_table():
    t = bytearray(range(256))
    t[ord(".")] = ord("1")
    t[ord("#")] = ord("0")
    t[ord("S")] = ord("1")
    t[ord("E")] = ord("1")
    t[ord("\n")] = ord("0")  # row separator becomes the guard bit
    return bytes(t)


_TAB = _translate_table()
_TAB_ROW = bytes.maketrans(b".#SE", b"1001")


def _bfs_giant(C, open_g, sr, sc, er, ec):
    """Bitset BFS with the whole grid in one int; bit r*(C+1)+c."""
    W = C + 1
    ebit = 1 << (er * W + ec)
    cur = 1 << (sr * W + sc)
    unvis = open_g ^ cur  # open cells not yet reached (S already visited)
    d = 0
    while True:
        d += 1
        nxt = ((cur << 1) | (cur >> 1) | (cur << W) | (cur >> W)) & unvis
        if nxt & ebit:
            return d
        if not nxt:
            return -1
        unvis ^= nxt  # nxt lies inside unvis, so XOR removes exactly it
        cur = nxt


def _bfs_rows(R, C, rows, sr, sc, er, ec):
    """Bitset BFS with one int per row; bit c is column c.

    Only rows the frontier can reach next are touched, via a padded
    pair of lists that swap roles each level. The padding (two guard
    cells each side) makes the fr[r-1] / fr[r+1] reads safe at the
    edges, and every row the old frontier held is rewritten each
    level, so no stale frontier value can ever leak back in.
    """
    masks = [int(r[::-1].translate(_TAB_ROW), 2) for r in rows]
    unv = [0, 0] + masks + [0, 0]  # unvisited open bits, padded
    fr = [0] * (R + 4)
    nx = [0] * (R + 4)
    sp = sr + 2
    fr[sp] = 1 << sc
    unv[sp] ^= 1 << sc
    lo = hi = sp
    ep = er + 2
    d = 0
    while True:
        d += 1
        nlo, nhi = R + 4, -1
        r0 = lo - 1
        r1 = hi + 1
        for r in range(r0, r1 + 1):
            m = ((fr[r] << 1) | (fr[r] >> 1) | fr[r - 1] | fr[r + 1]) & unv[r]
            nx[r] = m
            if m:
                unv[r] ^= m
                if r < nlo:
                    nlo = r
                if r > nhi:
                    nhi = r
        if ep >= nlo and ep <= nhi and (nx[ep] >> ec) & 1:
            return d
        if nhi < 0:
            return -1
        fr, nx = nx, fr
        lo, hi = nlo, nhi


def solve(data):
    lines = data.split(b"\n")
    t = int(lines[0])
    idx = 1
    out = []
    append = out.append
    for _ in range(t):
        R, C = map(int, lines[idx].split())
        idx += 1
        rows = [r.rstrip(b"\r") for r in lines[idx:idx + R]]
        # A CRLF batch would otherwise crash the binary parse below:
        # '\r' is not a binary digit, and it would also shift the
        # row stride the S/E positions are computed against.
        idx += R
        blob = b"\n".join(rows)
        open_g = int(blob.translate(_TAB)[::-1], 2)
        W = C + 1
        sr, sc = divmod(blob.find(b"S"), W)
        er, ec = divmod(blob.find(b"E"), W)
        # Row-wise only for big, nearly branch-free mazes: a corridor's
        # frontier stays a thin wavefront, so per-level row work beats
        # per-level whole-grid work. Everything else goes giant-int.
        if R * C >= 6000:
            left = open_g & (open_g << 1)
            right = open_g & (open_g >> 1)
            down = open_g & (open_g >> W)
            up = open_g & (open_g << W)
            ge3 = (left & right & (down | up)) | (down & up & (left | right))
            branchy = ge3.bit_count() * 50 >= open_g.bit_count()
        else:
            branchy = True
        if branchy:
            append(_bfs_giant(C, open_g, sr, sc, er, ec))
        else:
            append(_bfs_rows(R, C, rows, sr, sc, er, ec))
    return ("\n".join(map(str, out)) + "\n").encode()


def main():
    # The harness mounts the batch at /input and takes answers from
    # /output; under its process driver those mounts are stand-in
    # directories named by MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR.
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    if len(sys.argv) > 2:
        src, dst = sys.argv[1], sys.argv[2]
    elif len(sys.argv) > 1:
        src, dst = sys.argv[1], None
    else:
        try:
            names = sorted(os.listdir(input_dir))
        except OSError:
            names = []
        if names:
            src = os.path.join(input_dir, names[0])
            dst = None
        else:
            sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))
            return
    with open(src, "rb") as f:
        data = f.read()
    blob = solve(data)
    if dst is None:
        base = os.path.basename(src)
        if base.endswith(".in"):
            base = base[:-3]
        dst = os.path.join(output_dir, base + ".out")
        os.makedirs(output_dir, exist_ok=True)
    with open(dst, "wb") as f:
        f.write(blob)


if __name__ == "__main__":
    main()
