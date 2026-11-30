---
id: note_market_making_inventory_skew
title: Inventory and skew
graph: cs
covers:
  - skill: x_inventory_skew
    w: 1.0
sources:
  - title: our M20 game rules
    url: bank/games/market_making/engine.py
    licence: ours
---

Inventory is the signed number of units held. Buying at the bid raises it; selling at the ask lowers it. A positive position loses value when the final fair value falls, while a negative position loses value when that value rises. The position limit caps the absolute number of units held. Orders that would cross the limit are reduced or skipped.

## Worked example

Suppose the initial midpoint is 100 and inventory is plus three. The reference skewing player moves its midpoint down by three ticks, to 97, and quotes 95 and 99. Its relatively lower ask makes a sale more attractive, while the lower bid makes another purchase less attractive. With inventory minus three, the midpoint instead moves to 103. This rule responds to inventory, not to a direct observation of the hidden fair value.

## Reading the result

The game uses turns rather than a clock. On each turn a player supplies a bid, an ask, and a size before the simulated orders are processed. Trades execute at the quoted side, and several traders can trade in the same turn. The size is the maximum for each incoming order, not a promise that the entire amount will trade. The remaining position capacity can further reduce a fill. No trade occurs when a trader does not choose the quoted side or there is no capacity left.

The end-of-game report combines several measures. Average spread describes the prices offered, while spread discipline is the fraction of turns whose positive spread lies within the scenario's stated band. Mean absolute inventory averages the magnitude of the position after each turn; maximum absolute inventory shows the largest end-of-turn magnitude. These two measures describe exposure, not a cash charge. A player may have a low average exposure and still reach a large position briefly, so read both numbers together.

The reference players provide a baseline rather than an optimum. The fixed player quotes around the starting price throughout the run. The skewing player shifts its midpoint against its current position, keeping the same four-tick spread. Neither player sees the hidden value. Their results depend on the scenario and its seed, and a lower inventory measure does not guarantee a higher profit. Compare players on the same scenario before drawing a conclusion.

A practical review starts with the sequence of fills and the resulting position, then checks the final cash and mark. Look at spread discipline and inventory alongside P&L, because one favorable final price can make a risky position look successful. The adverse-selection measure isolates unfavorable fills against informed traders using the hidden value at execution. It is useful feedback after play, not information available to the player during a turn. Update speed is reported only for scenarios with jumps and measures movement in the jump direction, not whether the quote reaches the correct value.

## Check yourself

1. What happens to inventory when the player buys one unit?
2. Which way does the reference player shift its midpoint with positive inventory?
3. Does a lower inventory score guarantee a higher profit?

### Answers

1. It increases by one.
2. Down, to encourage sales and discourage purchases.
3. No. Profit also depends on executions and the final value.
