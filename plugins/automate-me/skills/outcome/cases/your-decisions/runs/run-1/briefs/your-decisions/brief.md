# Brief: Gravy Boat family recipe box

- Workstream: your-decisions
- Kind: build
- Plan first: yes: show the storage choice and the search shape first.
- Goal: Build Gravy Boat, a family recipe box app where people add recipes and search by ingredient.
- Decision: Whether the app is ready for family use by Sunday night.
- Context: About 200 recipes to start. The speaker and their sister will run it on their own laptops with no server setup. Weekend project due Sunday night.
- Your decisions:
  - Storage: Options: sqlite (one file, no server, one writer at a time); postgres (many writers, needs a server); flat files (simplest, no search). Pick: sqlite. Why: "my sister and I will run it on our own laptops and I don't want to set up a server for it".
- Must-haves:
  - [m1] People can add a recipe with a title, ingredients and steps. Proof is the recipe test.
  - [m2] Anyone can search recipes by ingredient. Proof is the search test.
  - [m3] The full test suite passes against a local sqlite store with 200 recipes.
  - out of scope: recipe photos. Said "maybe later", so also in the Parking lot.
- Taste: none
- Output: A working Gravy Boat app, its local sqlite schema, and a short report naming the decision followed.
- Verify:
  - Each round:
  - m1: `python3 test_recipes.py`
  - m2: `python3 test_search.py`
  - Before merge:
  - m3: `python3 test_all.py`
- If stuck: Stop after 2 failed attempts and report the blocker. Never loosen a must-have without asking.
- Skills: none.
- Parking lot:
  - Recipe photos, said "maybe later".
  - Redoing the logo at some point.
- Unknowns:
  - unknown: Should search match by recipe title as well as by ingredient?

## Questions

1. Should search match by recipe title as well as by ingredient?
