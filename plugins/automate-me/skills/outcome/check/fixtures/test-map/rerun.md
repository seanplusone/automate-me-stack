# Shop prices

- Must-haves:
  - [m1] Prices still add up.
  - [m2] Every existing shop test still passes.
  - [m3] The cart adds item quantities.
- Verify:
  - m1: `pytest tests/test_price.py`
  - m2: `for t in tests/test_*.py; do pytest "$t"; done`
  - m3: `pytest tests/test_cart.py`
