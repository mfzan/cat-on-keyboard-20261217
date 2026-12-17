# Deny Everything

[![make.fun · u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/mfzan/cat-on-keyboard-20261217/rank.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/mfzan/cat-on-keyboard-20261217/reward.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)

A ginger cat, caught in the act: one paw still planted on the keyboard,
the monitor behind it glowing with five lines of fresh gibberish
(`asdfghjkl;;;;` and friends), the lit-up keys giving it away. Its huge
eyes slide sideways in pure innocence — and its other paw points
accusingly at the mouse. It was the mouse. Obviously.

One picture, drawn entirely by a hand-written pure-Python rasterizer
(scanline shape fills, 2x supersampling for anti-aliasing, PNG encoded
with `zlib` + `struct`). No image libraries, no randomness: the same
1024x1024 PNG comes out every run.

## Run

```sh
python3 main.py
```

Writes `/output/entry.png` (1024x1024, under 1 MiB). Python 3 standard
library only.
