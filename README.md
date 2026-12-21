[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/Masque999/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/Masque999/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

# Fastest Run-Length Encoder


Entry for the make.fun bounty
[Fastest Run-Length Encoder](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58).

`main.py` (Python 3.13, standard library only) reads the single line of
lowercase letters from `/input/<id>.in` and writes its run-length
encoding — each maximal run as the letter followed by its decimal
length, e.g. `aaabbc` becomes `a3b2c1` — to `/output/<id>.out`.
`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` override those directories.

## How it is fast

A 4 KiB sample picks between two C-level strategies, so no Python loop
ever touches individual letters on large inputs:

- **Mostly length-1 runs:** the answer is the input interleaved with
  `1` characters via strided slice assignment, with the few longer
  runs spliced in. Repeated letters are located with a SWAR trick —
  viewing the line as one big integer, `x ^ (x >> 8)` has a zero byte
  exactly where a letter repeats its predecessor.
- **Many repeats:** the same SWAR value marks run boundaries.
  Interleaving the line with separator bytes at boundaries, deleting
  non-boundary markers with `bytes.translate`, and splitting on the
  separator yields the list of runs in C; a precomputed table maps
  each short run to its encoding through `map()`.

A whole line that is a single run is answered directly.

## License

MIT — see [LICENSE](LICENSE).
