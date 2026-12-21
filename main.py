"""Fastest run-length encoder.

Reads each /input/<id>.in (one line of lowercase letters) and writes the
run-length encoding to /output/<id>.out.  MAKEFUN_INPUT_DIR /
MAKEFUN_OUTPUT_DIR override those directories when set.

Method, chosen from a 4 KiB sample of the input:

* A single run for the whole line is answered directly.
* When few adjacent letters are equal (most runs have length 1), the
  answer is mostly the input interleaved with b"1" characters, built by
  strided slice assignment.  The few longer runs are then spliced in.
  Adjacent-equal positions come from a SWAR trick: viewing the line as
  one big integer, x ^ (x >> 8) has a zero byte exactly where a letter
  repeats its predecessor, so the C-level bytes.find locates every
  repeated letter without a per-letter Python loop.
* Otherwise the same SWAR value marks run boundaries: interleaving the
  line with separator bytes at boundaries, deleting the non-boundary
  markers with bytes.translate, and splitting on the separator yields
  the list of runs, all in C.  A precomputed table maps each short run
  to its encoding via map(), so no Python loop touches individual
  letters or runs on this path either.
"""

import os


class _RunTable(dict):
    """Maps a run (e.g. b"aaa") to its encoding (b"a3").

    Short runs are precomputed; a long run is encoded on demand in
    __missing__ instead of being stored, so the table stays small.
    """

    def __missing__(self, run):
        return run[:1] + str(len(run)).encode()


def _swar_repeats(data):
    """Bytes whose zero positions mark letters equal to their predecessor.

    Position i (i > 0) is zero exactly when data[i] == data[i - 1];
    position 0 holds data[0] itself, which is a letter, never zero.
    """
    x = int.from_bytes(data, "big")
    return (x ^ (x >> 8)).to_bytes(len(data), "big")


def _encode_sparse(data):
    """Encode when most runs have length 1 (few repeated letters)."""
    n = len(data)
    repeats = _swar_repeats(data)
    out = bytearray(2 * n)
    out[0::2] = data
    out[1::2] = b"1" * n
    pos = repeats.find(b"\x00")
    if pos == -1:
        return bytes(out)
    # Splice an encoding in place of each maximal run of length >= 2.
    # A run of length L shows up as L - 1 consecutive zero bytes.  Only
    # lengths 2..9 are tabled: on this path longer runs are rare enough
    # that encoding them directly beats building a bigger table.
    table = [b""] * (26 * 10)
    for c in range(26):
        letter = bytes([97 + c])
        for length in range(2, 10):
            table[c * 10 + length] = letter + str(length).encode()
    pieces = []
    append = pieces.append
    view = memoryview(out)
    prev_end = 0
    while pos != -1:
        start = pos - 1
        end = pos
        while end + 1 < n and repeats[end + 1] == 0:
            end += 1
        length = end - start + 1
        letter = data[start]
        append(view[prev_end:start * 2])
        if length < 10:
            append(table[(letter - 97) * 10 + length])
        else:
            append(bytes([letter]) + str(length).encode())
        prev_end = (start + length) * 2
        pos = repeats.find(b"\x00", end + 1)
    append(view[prev_end:])
    return b"".join(pieces)


# Translate table: zero byte -> zero byte (deleted later), any other
# byte -> "|" separator.
_SEP_TABLE = b"\x00" + b"|" * 255


def _encode_dense(data):
    """Encode when repeated letters are common, via C-level splitting."""
    n = len(data)
    repeats = _swar_repeats(data)
    # A separator belongs after position i when the next letter differs,
    # i.e. when repeats[i + 1] is nonzero; the last letter always ends
    # a run.  Translating repeats turns nonzero bytes into "|" and
    # keeps zero bytes, which are deleted after interleaving.
    marked = repeats.translate(_SEP_TABLE)
    out = bytearray(2 * n)
    out[0::2] = data
    out[1:-1:2] = memoryview(marked)[1:]
    out[-1] = 124  # "|"
    runs = bytes(out).translate(None, delete=b"\x00").split(b"|")
    runs.pop()  # empty piece after the trailing separator
    # Lengths 1..12 cover nearly every run; longer ones fall through
    # to _RunTable.__missing__, so a bigger table would only cost time
    # to build.
    table = _RunTable(
        (bytes([c]) * length, bytes([c]) + str(length).encode())
        for c in range(97, 123)
        for length in range(1, 13)
    )
    return b"".join(map(table.__getitem__, runs))


def encode(data):
    n = len(data)
    if n == 0:
        return b""
    if n == 1:
        return data + b"1"
    sample = data[:4096]
    if sample == sample[:1] * len(sample) and data == data[:1] * n:
        return data[:1] + str(n).encode()
    # Count repeated letters in the sample with the SWAR trick; the
    # sparse path wins while repeats stay under a fifth of the sample.
    repeats = _swar_repeats(sample).count(0)
    if repeats * 5 < len(sample):
        return _encode_sparse(data)
    return _encode_dense(data)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    for name in os.listdir(in_dir):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(in_dir, name), "rb") as fh:
            raw = fh.read()
        if raw.endswith(b"\n"):
            raw = raw[:-1]
            if raw.endswith(b"\r"):
                raw = raw[:-1]
        result = encode(raw) + b"\n"
        out_name = name[:-3] + ".out"
        with open(os.path.join(out_dir, out_name), "wb") as fh:
            fh.write(result)


if __name__ == "__main__":
    main()
