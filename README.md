# Cat Keyboard — Deny Everything

[![make.fun bounty](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounties/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=badge&utm_campaign=cat-keyboard-20261219)
[![make.fun rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/Luis-00004/cat-keyboard-20261219/rank.svg)](https://make.fun/bounties/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=badge&utm_campaign=cat-keyboard-20261219)
[![make.fun reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/Luis-00004/cat-keyboard-20261219/reward.svg)](https://make.fun/bounties/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=badge&utm_campaign=cat-keyboard-20261219)

A big orange cat sits on an oversized keyboard, one paw still planted on
the keys, the other raised in denial, huge innocent eyes locked on the
viewer. The monitor glows with the gibberish it typed — and the spotlight
throws a giant shadow on the wall behind it: the same cat, hunched over a
shadow keyboard, both paws hammering. The cat denies everything. The
shadow tells the truth.

## Run

Python 3, standard library only (hand-rolled rasterizer, 2x supersample,
PNG written via `zlib`/`struct`). Deterministic: same bytes every run.

```sh
python3 main.py            # writes /output/entry.png (1024x1024)
python3 main.py entry.png  # or pass an explicit output path
```
