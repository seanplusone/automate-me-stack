# Brief: 3 bed apartment in Zindleford

- Workstream: apartment-search
- Kind: search/decide
- Plan first: yes: show the sources and filters before the search starts.
- Goal: Find about 10 listings for a 3 bed 2 bath apartment in Zindleford and rank them.
- Decision: unknown: Is the shortlist for picking which places to tour, or which to apply to?
- Context: Three people. The couple pays 2000 and the other tenant pays 1500, which sums to 3500. The speaker said "we can go up to 4k if it's really good."
- Must-haves:
  - [m1] 3 bed and 2 bath, in Zindleford. Proof is the listing page.
  - [m2] Rent at or under the cap. Proof is the listing price. The cap itself is still unknown.
  - [m3] Each rule answers yes, no or unknown. A listing with an unknown is flagged, not dropped.
- Taste:
  - Modern, flag don't filter. Visible signal in the photos: updated kitchen and bath, no dated fixtures.
  - Little to no carpet; carpet only in the bedrooms is fine. Flag, don't filter. Visible signal is the floor in the living room photos.
- Output: 10 listings, ranked. Fields: link, price, beds, baths, carpet seen, modern seen, photo used as proof, flags.
- Verify:
  - m1: `python3 check_listings.py --beds 3 --baths 2 --city Zindleford listings.csv` Check the photos, not the descriptions; the speaker said the descriptions lie. A second reviewer checks the list like a senior reviewing a junior, before it comes back.
  - m2: `python3 check_listings.py --check-cap listings.csv` Every claim names the listing link or the photo behind it, or says guess.
  - m3: `python3 check_listings.py --require-status yes,no,unknown --flag-unknown listings.csv`
- If stuck: if fewer than 10 listings fit under the cap, peek the next 100 dollars up and mark those as over. Stop after one peek. Never loosen a must-have without asking. Report only; contact no landlord.
- Skills:
  - how: search the sources in parallel, not one at a time, one agent per source.
  - No plugin skill fits the search. The run needs a browser tool that can open listing photos; check it works first.
  - After the run, if something great turns up, offer once to save what worked, using the learn-from-run playbook.
- Parking lot:
  - A Facebook group the speaker's cousin used. Not searched unless asked.
- Unknowns:
  - unknown: Is the shortlist for picking which places to tour, or which to apply to?
  - unknown: Is 3500 (2000 plus 1500) the hard cap, or can rent go up to 4k for the right place?
  - unknown: What move-in date do you need?
  - unknown: Any commute or area of Zindleford to favor or avoid?
  - unknown: Do any of you have pets the place must allow?

## Questions

1. Is the shortlist for picking which places to tour, or which to apply to?
2. Is 3500 (2000 plus 1500) the hard cap, or can rent go up to 4k for the right place?
3. What move-in date do you need, and is there a commute, area or pet the place must fit?
