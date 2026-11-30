---
id: note_market_making_order_flow
title: Order flow and adverse selection
graph: cs
covers:
  - skill: x_updating_quotes_on_order_flow
    w: 1.0
sources:
  - title: our M20 game rules
    url: bank/games/market_making/engine.py
    licence: ours
---

Every turn contains simulated traders. Informed traders compare their noisy estimate of fair value with the quotes: they buy when their estimate exceeds the ask and sell when it is below the bid. Noise traders choose a buy, a sell, or no order. The player sees filled sides, prices, and sizes, but does not receive the hidden fair value or a label saying which trader was informed.

## Worked example

Suppose an informed trader buys one unit at an ask of 102 while the current hidden value is 105. The game records three ticks of adverse-selection loss for that fill. If another informed trader buys at 102 while the hidden value is 100, that fill contributes zero to this loss measure. The measure sums only unfavorable informed fills; it does not subtract favorable fills or represent the entire final P&L.

## Reading the result

The game uses turns rather than a clock. On each turn a player supplies a bid, an ask, and a size before the simulated orders are processed. Trades execute at the quoted side, and several traders can trade in the same turn. The size is the maximum for each incoming order, not a promise that the entire amount will trade. The remaining position capacity can further reduce a fill. No trade occurs when a trader does not choose the quoted side or there is no capacity left.

The end-of-game report combines several measures. Average spread describes the prices offered, while spread discipline is the fraction of turns whose positive spread lies within the scenario's stated band. Mean absolute inventory averages the magnitude of the position after each turn; maximum absolute inventory shows the largest end-of-turn magnitude. These two measures describe exposure, not a cash charge. A player may have a low average exposure and still reach a large position briefly, so read both numbers together.

The reference players provide a baseline rather than an optimum. The fixed player quotes around the starting price throughout the run. The skewing player shifts its midpoint against its current position, keeping the same four-tick spread. Neither player sees the hidden value. Their results depend on the scenario and its seed, and a lower inventory measure does not guarantee a higher profit. Compare players on the same scenario before drawing a conclusion.

A practical review starts with the sequence of fills and the resulting position, then checks the final cash and mark. Look at spread discipline and inventory alongside P&L, because one favorable final price can make a risky position look successful. The adverse-selection measure isolates unfavorable fills against informed traders using the hidden value at execution. It is useful feedback after play, not information available to the player during a turn. Update speed is reported only for scenarios with jumps and measures movement in the jump direction, not whether the quote reaches the correct value.

## Check yourself

1. When does an informed trader buy?
2. Does the player see whether a fill was informed?
3. What adverse-selection loss is recorded for an informed purchase at 102 when fair value is 105?

### Answers

1. When the trader's estimate exceeds the ask.
2. No. The revealed fill omits that label.
3. Three ticks per unit.
