# The World in One Day

Thursday 3 December 2026 world news in one image, built for make.fun.

[Make.fun bounty](https://make.fun/competitions/news-image-20261203)

[![news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/competitions/news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/dankurniaone/news-image-20261203/rank.svg)](https://make.fun/competitions/news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/dankurniaone/news-image-20261203/reward.svg)](https://make.fun/competitions/news-image-20261203)

## What it is

`main.py` draws a 1024x1024 broadsheet PNG that sums up Thursday 3 December 2026: 48 stories across 10 regions, each with a status tag (CONFIRMED, OFFICIAL, REPORTED, CLAIM) and a legend, a big-number strip, a region-count strip, a UTC timeline, and a DATE CHECK box that lists what was left out because the event happened on another day.

The three lead photos are real freely licensed file photos from Wikimedia Commons, credited on the page. Everything else is drawn in code with a hand-made 5x7 font and a tiny pure-Python PNG reader and writer.

## Run it

```sh
python3 main.py
```

Writes `/output/entry.png`. Python 3.13 standard library only, no network, deterministic: two runs write identical bytes.

## Photos

- Beijing skyline, CC BY 2.0, Francisco Anzola
- Parliament House Delhi, CC BY-SA 4.0, Nikhilb239
- Lightning storm over ocean at night, CC BY-SA 4.0, bigwavephoto

All three are file photos, not from 3 December, and captioned as such on the page.
