---
id: note_market_making_updating_quotes
title: Updating quotes after a jump
graph: cs
covers:
  - skill: x_updating_quotes_on_order_flow
    w: 1.0
sources:
  - title: our M20 game rules
    url: bank/games/market_making/engine.py
    licence: ours
---

The hidden value can move through a random walk, a steady drift, or a scheduled jump. A player receives trades rather than a news announcement, so order flow is evidence rather than a direct price feed. A sequence of buys can be consistent with a higher value, but noise traders can also buy. Adjusting a midpoint after every single fill may therefore react to noise as well as information.

## Worked example

Imagine that the hidden value jumps up at turn 20 and the midpoint immediately before the jump was 100. If the quoted midpoint first exceeds 100 at turn 23, the measured delay is three turns. A move at turn 20 has delay zero. If no move toward the jump occurs before the game ends, the delay is the number of turns remaining from the jump. For multiple jumps, the score averages these delays.

## Reading the result

The game uses turns rather than a clock. On each turn a player supplies a bid, an ask, and a size before the simulated orders are processed. Trades execute at the quoted side, and several traders can trade in the same turn. The size is the maximum for each incoming order, not a promise that the entire amount will trade. The remaining position capacity can further reduce a fill. No trade occurs when a trader does not choose the quoted side or there is no capacity left.

The end-of-game report combines several measures. Average spread describes the prices offered, while spread discipline is the fraction of turns whose positive spread lies within the scenario's stated band. Mean absolute inventory averages the magnitude of the position after each turn; maximum absolute inventory shows the largest end-of-turn magnitude. These two measures describe exposure, not a cash charge. A player may have a low average exposure and still reach a large position briefly, so read both numbers together.

The reference players provide a baseline rather than an optimum. The fixed player quotes around the starting price throughout the run. The skewing player shifts its midpoint against its current position, keeping the same four-tick spread. Neither player sees the hidden value. Their results depend on the scenario and its seed, and a lower inventory measure does not guarantee a higher profit. Compare players on the same scenario before drawing a conclusion.

A practical review starts with the sequence of fills and the resulting position, then checks the final cash and mark. Look at spread discipline and inventory alongside P&L, because one favorable final price can make a risky position look successful. The adverse-selection measure isolates unfavorable fills against informed traders using the hidden value at execution. It is useful feedback after play, not information available to the player during a turn. Update speed is reported only for scenarios with jumps and measures movement in the jump direction, not whether the quote reaches the correct value.

## Check yourself

1. Does the player receive the hidden fair value after each turn?
2. What is the delay if the midpoint first moves toward a jump three turns later?
3. What delay is assigned if the midpoint never moves in that direction?

### Answers

1. No. The player observes trades.
2. Three turns.
3. The number of turns remaining from the jump.
