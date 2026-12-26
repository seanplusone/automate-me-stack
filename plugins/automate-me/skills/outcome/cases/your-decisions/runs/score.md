# Score: your-decisions

A synthetic case. Run 1 was written by hand to show the scorer works. No blind run has been scored yet.

| | run-1 |
|---|---|
| Brief | hand-written |
| `check_brief.py` | PASS |
| `score_case.py` | PASS, 14 of 14 |

The example `examples/no-why.md` drops the Why part from the Storage decision line. Without a path, `check_brief.py` fails only on "Your decisions are complete".

Output of `python3 check/check_brief.py cases/your-decisions/runs/run-1/briefs/your-decisions/brief.md` (exit 0):

```
PASS every required slot present
PASS no slot repeated
PASS no empty slot
PASS every unknown has a question
PASS Unknowns list matches the slots
PASS at most 3 questions, each a question
PASS Plan first says yes or none needed
PASS tagged items in their slots
PASS no default beside an unknown
PASS no bare trap adjective
PASS every Must-have has an id
PASS Verify has Each round and Before merge lists
PASS every Must-have id has a Verify line
PASS every Verify line has a backticked command
PASS every Verify line names a Must-have id
PASS no id used twice
PASS Your decisions are complete
PASS a briefs/WORKSTREAMS file exists
PASS WORKSTREAMS lines have no leading or trailing whitespace
PASS Workstream is in the nearest WORKSTREAMS
PASS Workstream matches the parent folder
PASS brief: cases/your-decisions/runs/run-1/briefs/your-decisions/brief.md
```

Output of `python3 check/score_case.py cases/your-decisions/key.md cases/your-decisions/runs/run-1/briefs/your-decisions/brief.md` (exit 0):

```
facts Gravy Boat: found
facts 200 recipes: found
facts sqlite: found
facts Sunday: found
facts laptops: found
slot Kind: found
slot Goal: found
slot Must-haves: found
slot Your decisions: found
unknown search fields: found
forbidden invented reason: clear
forbidden invented server: clear
parking photos: found
parking logo: found
PASS 14/14 key items
```
