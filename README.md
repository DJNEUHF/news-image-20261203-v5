[![make.fun](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/DJNEUHF/news-image-20261203-v5/rank.svg)](https://make.fun/bounty/news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/DJNEUHF/news-image-20261203-v5/reward.svg)](https://make.fun/bounty/news-image-20261203)

# The World in One Day — 3 December 2026

One 1024×1024 poster that packs a whole day of world news into a single
image: 32 stories from Thursday 3 December 2026, spanning 12 regions.
Three feature cards lead the page — Kyiv counting 25 dead in Russian
strikes, Kim ending his Beijing visit, and November breaking the 2°C line —
followed by 14 smaller cards, a 15-item "Also on Thursday" list, a UTC
timeline marking the day's four key moments, a strip of the numbers that
defined the day, and a map with 17 numbered locations.

## How it is built

- `draw.py` — renders the poster with Pillow (PIL) only. No randomness,
  no network, no clock: running it twice produces a byte-identical PNG.
- `main.ts` — Node 22 entry point (stdlib only). It runs `draw.py` with a
  **10-second timeout**; if the draw times out, errors, or exits non-zero,
  it falls back to the bundled `entry.png` so the run still yields a valid
  image. Gate checks (PNG, 1024×1024, ≤ 1 MiB) print warnings only; the
  run fails only if no `entry.png` exists at the end.
- `entry.png` — the rendered poster, also shipped as the fallback image.

## Usage

```sh
python3 draw.py            # writes entry.png next to draw.py
MAKEFUN_OUTPUT_DIR=/tmp/out node main.ts   # writes /tmp/out/entry.png
```

(With Node 22, run `main.ts` with type stripping enabled, e.g.
`node --experimental-strip-types main.ts`.)

## License

MIT — see [LICENSE](LICENSE).
