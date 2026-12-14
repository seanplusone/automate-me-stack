# Round brief shape

A round brief holds one round of a scene build, so an agent gets one change, one reference image and one done check. Every part is checkable by script.

Check a file with `check_round_brief.py <brief.md> [--root DIR]` from the plugin's `shared/` folder, with Python 3. It prints PASS or FAIL, names each missing part, and exits 1 on FAIL.

## Slots

Each slot appears once, with exactly this label:

```
# Round: <short title>

- Reference: <path to an image>
- Scale:
  - Final scale: <how many items, over how big an area>
  - Maker and placement: <the reusable maker, and the placement list>
  - This round tunes: <the one thing this round changes>
- Goal: <what this round changes>
- Done check: <what to render and what must match>
- May touch:
  - <file the agent may edit>
- Don'ts:
  - Don't hand-make anything an asset or a built-in tool already gives you.
  - <a don't for this round>
- Extra angles:
  - <a camera angle that is not the main one>
  - <another one>
- Self-compare: up to 3
```

| Slot | Rule |
|---|---|
| Reference | A path to a `.png`, `.jpg`, `.jpeg`, `.webp` or `.gif` that exists. Paths are relative to `--root`, which defaults to the brief's folder. |
| Scale | All three parts, each filled. |
| Goal, Done check, May touch | Filled. |
| Don'ts | The no-hand-make line, exactly as shown, plus at least one more. |
| Extra angles | At least 2 different angles. |
| Self-compare | `up to N`, with N from 1 to 3. |

A value left as `<...>`, `none`, `tbd`, `todo` or `n/a` counts as empty.

## Example

See `cases/round-brief/good.md`. It is a synthetic brief for a small hillside village.
