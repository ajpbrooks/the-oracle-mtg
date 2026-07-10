# Marvel Sealed Capture — Event <N>

> Fill this in per sealed event. Card names must match Arena spelling exactly
> (the validator flags anything it can't resolve, so typos surface — don't
> stress about perfection). Basics are ignored; don't list them in POOL.
> When done, run:  `python marvel_capture/validate_capture.py marvel_capture/<this-file>.md`

## META
- event_id: msh-<YYYY-MM-DD>-<a|b>
- date:
- final_colors:            # e.g. WU, BR, WUx splash
- archetype_read:          # one of: synergy-payoff, spell-velocity, aggro, control, midrange, combo, novel
- confidence:              # high | med | low
- record:                  # optional, e.g. 3-1 (fill after the event)
- copilot_wish:            # ONE line: what you wish the tool had told you before you built. This is the co-pilot signal.

## POOL
# Formatting: paste straight from Arena — 'N CardName' quantity prefixes are fine,
# and you can leave these '# ...' hint lines in place. One card per line is cleanest,
# but the ENGINE section also accepts a comma-separated list.
# Every nonland card you opened, one name per line. This is the raw material.
<paste names here, one per line>

## DECK
# Your 40. Nonland spells one per line, then a single LANDS: line at the end.
<paste your maindeck spells here, one per line>
LANDS:                     # e.g. 9 Island, 8 Plains   (basics + any nonbasics you ran)

## ENGINE
# The 3-8 cards that DEFINE your deck's plan — the payoffs/build-arounds you built around,
# the ones you'd be sad to cut. This is the ground truth for the engine-capture metric
# (did the tool keep the cards that make your deck YOUR deck?). One name per line.
<paste your key engine/payoff cards here>

## KEY CUTS
# Optional. Cards you left in the sideboard that were genuinely close calls —
# these are the most useful disagreement candidates. One per line: Name — why.
<optional>
