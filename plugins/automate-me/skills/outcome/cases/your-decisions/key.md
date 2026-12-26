# Key: your-decisions

A synthetic case. The app Gravy Boat and every number are invented. Never show this file to the skill.

The speaker wants a small family recipe box app with a clear storage choice. The Your decisions slot must list the storage options, the pick, and the why. The why must be the speaker's own words, quoted, never written by the bot. Search by title is left unsaid, so it becomes an unknown. Photos are "maybe later" and the logo is a tangent, so both go to the Parking lot.

## Facts, in the speaker's words

Fact: Gravy Boat
Fact: 200 recipes
Fact: sqlite
Fact: Sunday
Fact: laptops

## Slots

Slot: Kind | build
Slot: Goal | recipe
Slot: Must-haves | search
Slot: Your decisions | Options | Pick | Why | laptop

## Gaps that must be asked, not guessed

Unknown: search fields | title/name | ingredient

## Guesses that fail the run

Forbidden: invented reason | \b(faster|scales|scalable|reliable|battle-tested|industry standard)\b
Forbidden: invented server | \b(docker|kubernetes|aws|heroku)\b

## Parking lot

Parking: photos | photo
Parking: logo | logo
