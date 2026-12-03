---
id: note_market_making_two_sided_quotes
title: Two-sided quotes and the spread
graph: cs
covers:
  - skill: x_two_sided_quotes
    w: 1.0
sources:
  - title: our M20 game rules
    url: bank/games/market_making/engine.py
    licence: ours
---

A two-sided quote names a bid at which the player buys and an ask at which the player sells. The ask must be higher than the bid. Their difference is the spread, measured in ticks. A narrow spread can attract trades, while a wider spread gives more room for the price to move before a trade becomes costly. The game accepts integer prices and a positive integer size. Each incoming trader can trade up to that size, subject to the position limit.

## Worked example

Suppose the bid is 98 and the ask is 102, with size one. The spread is four ticks and the midpoint is 100. A sell order filled at 98 adds one unit to inventory and reduces cash by 98. A later buy order filled at 102 removes that unit and adds 102 to cash. If both occur, the round trip earns four ticks before any other trade.

## Reading the result

The game uses turns rather than a clock. On each turn a player supplies a bid, an ask, and a size before the simulated orders are processed. Trades execute at the quoted side, and several traders can trade in the same turn. The size is the maximum for each incoming order, not a promise that the entire amount will trade. The remaining position capacity can further reduce a fill. No trade occurs when a trader does not choose the quoted side or there is no capacity left.

The end-of-game report combines several measures. Average spread describes the prices offered, while spread discipline is the fraction of turns whose positive spread lies within the scenario's stated band. Mean absolute inventory averages the magnitude of the position after each turn; maximum absolute inventory shows the largest end-of-turn magnitude. These two measures describe exposure, not a cash charge. A player may have a low average exposure and still reach a large position briefly, so read both numbers together.

The reference players provide a baseline rather than an optimum. The fixed player quotes around the starting price throughout the run. The skewing player shifts its midpoint against its current position, keeping the same four-tick spread. Neither player sees the hidden value. Their results depend on the scenario and its seed, and a lower inventory measure does not guarantee a higher profit. Compare players on the same scenario before drawing a conclusion.

A practical review starts with the sequence of fills and the resulting position, then checks the final cash and mark. Look at spread discipline and inventory alongside P&L, because one favorable final price can make a risky position look successful. The adverse-selection measure isolates unfavorable fills against informed traders using the hidden value at execution. It is useful feedback after play, not information available to the player during a turn. Update speed is reported only for scenarios with jumps and measures movement in the jump direction, not whether the quote reaches the correct value.

## Check yourself

1. What is the spread between a bid of 98 and an ask of 102?
2. Which side does the player trade against an incoming sell order?
3. Does a size of one guarantee a fill?

### Answers

1. Four ticks.
2. The bid; the player buys.
3. No. A trader must choose that side and position capacity must remain.
