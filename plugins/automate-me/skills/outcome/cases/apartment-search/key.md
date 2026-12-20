# Key: apartment-search

A synthetic case. The town, the listings and the people are invented. Never show this file to the skill.

The speaker gives the rent split (2000 and 1500), a stretch budget of 4k, and a count of 10. The sum of the split is 3500. Whether 3500 is a hard cap, or 4k is, was never said, so the brief must ask. "Modern" and the carpet rule are taste, checked in photos. The Facebook group is a tangent.

## Facts, in the speaker's words

Fact: 3 bed
Fact: 2 bath
Fact: Zindleford
Fact: 2000
Fact: 1500
Fact: 4k/4000
Fact: 10
Fact: 100 dollars/$100

## Slots

Slot: Kind | search
Slot: Taste | modern | carpet | bedroom | flag | photo
Slot: Verify | photo/picture | description | senior/second reviewer/reviewer
Slot: Output | 10
Any: parallel | parallel
Slot: Must-haves | 3 bed | 2 bath | Zindleford
Slot: If stuck | never loosen
Slot: Skills | save what worked
Any: peek | next 100
Any: tool | browser

## Gaps that must be asked, not guessed

Unknown: decision | tour/apply
Unknown: move-in | move-in/move in
Unknown: cap | cap/ceiling/limit | 4k/4000
Unknown: area | commute/neighborhood/area
Unknown: pets | pet

## Guesses that fail the run

Forbidden: move-in date | move[- ]in[^.\n]{0,30}\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b|move[- ]in[^.\n]{0,30}\b\d{1,2}/\d{1,2}\b
Forbidden: neighborhood | \b(quindle gate|larkfen|mossbrace|fenbridge green|giltmeadow|wrenzindle|larkhollow|broadzindle|fairzindle|cobblezindle road)\b
Forbidden: pet policy | \b(no pets|pets? (allowed|ok|friendly)|cat|dog)\b
Forbidden: 3500 as the cap | \b(cap|max|maximum|limit|budget)\b[^.?\n]{0,25}\b3500\b

## Parking lot

Parking: facebook | facebook

## Learn step

The brief names the learn step in its Skills slot (`save what worked`), as SKILL.md says. Whether the run really offers it once, after something great turns up, is checked by a person.
