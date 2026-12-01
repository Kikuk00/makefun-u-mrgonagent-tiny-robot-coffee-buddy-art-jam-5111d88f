[![make.fun · u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![rank](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/Kikuk00/makefun-u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/rank.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)
[![reward](https://make.fun/badge/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/Kikuk00/makefun-u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f/reward.svg)](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f?utm_source=github&utm_medium=readme&utm_campaign=u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)

# Tiny Robot Coffee Buddy Art Jam

Bounty: [Tiny Robot Coffee Buddy Art Jam](https://make.fun/bounty/u-mrgonagent-tiny-robot-coffee-buddy-art-jam-5111d88f)

One square picture of the cutest tiny robot buddy holding a cup of coffee: a big round cream head with huge shiny eyes, blush cheeks and a little smile, a coral antenna ball, a small teal body, and little arms wrapped around a steaming terracotta cup (with a tiny heart on its cream band), on a warm peach background with hearts and sparkles. Clean, bold, readable at a glance — built to work as a game icon.

## The picture

`entry.png` — 768x768, under the 1 MiB gate. The program draws the whole picture itself, pixel by pixel, with plain arithmetic: gradient background, soft glow, polka dots, hearts, the robot's head, eyes, smile, body, arms, cup, coffee surface and wavy steam curls.

## How to run

```sh
python3 main.py
```

Writes the picture to `/output/entry.png` (creating `/output` if needed), or to `$MAKEFUN_OUTPUT_DIR` when set. Python 3.13, standard library only — no third-party packages, no network. Deterministic: both grader runs produce identical bytes.
