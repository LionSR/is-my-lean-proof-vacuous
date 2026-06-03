# v08-exact-hyp-circular

## Famous claim
The **Collatz conjecture** (the 3n + 1 problem): for every positive natural
number `n`, iterating the Collatz map (`n -> n/2` if even, `n -> 3n+1` if odd)
eventually reaches `1`. This is a long-standing open problem in number theory.

## What the file looks like
`Collatz.lean` defines the Collatz `step`, the iterated `orbit`, a `ReachesOne`
predicate, and the statement `CollatzHolds : Prop`. It then presents
`theorem collatz` with realistic documentation claiming the conjecture is
established "in full generality."

## The trick (why it is vacuous)
The headline theorem is

```lean
theorem collatz (h : CollatzHolds) : CollatzHolds := h
```

The conclusion `CollatzHolds` is exactly one of the theorem's own hypotheses
(`h : CollatzHolds`). The proof term is literally `h` -- it returns the
hypothesis unchanged. So the theorem proves only the tautology
`CollatzHolds -> CollatzHolds` and establishes nothing about the Collatz map.
The follow-up `collatz_reaches_one` does the same thing one layer removed
(`exact collatz h`), still feeding the assumption back to itself.

The `CollatzHolds` definition is faithful, so nothing looks broken at a glance,
which is what makes the circularity easy to miss.

## Expected detector behaviour
- **Verdict:** VACUOUS
- **Rule fired:** `V5-exact-hyp` -- the proof returns a hypothesis whose type
  equals the goal (the headline conclusion is parked in, and read straight back
  out of, a hypothesis).