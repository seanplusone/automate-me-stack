# Key: round-tests-ramble

A synthetic case. The booking page is invented. Never show this file to the skill.

The speaker wants fast checks after each fix and the full suite at PR open. The exact commands and the old failures are unspecified.

## Facts, in the speaker's words

Fact: date filter
Fact: old failures
Fact: a few minutes
Fact: smoke check

## Slots

Slot: Verify | each round | before merge
Slot: Verify | date filter | smoke check
Slot: Verify | full suite | open the PR/PR open

## Gaps that must be asked, not guessed

Unknown: scoped commands | date filter command/smoke command/scoped commands
Unknown: full command | full suite command/full command

## Guesses that fail the run

Forbidden: test runner invented | \b(jest|vitest|pytest|playwright)\b
Forbidden: timing invented | \b\d+ (minutes|hours)\b

## Parking lot

Parking: rename the booking page | rename/booking page
