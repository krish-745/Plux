---
id: note_market_making_pnl_and_risk
title: P&L and risk in the game
graph: cs
covers:
  - skill: x_inventory_skew
    w: 1.0
sources:
  - title: our M20 game rules
    url: bank/games/market_making/engine.py
    licence: ours
---

Cash changes at the actual execution price. A purchase at the bid spends cash and adds inventory; a sale at the ask receives cash and subtracts inventory. At the end, the game marks the remaining position to the final hidden fair value. Final P&L is cash plus inventory multiplied by that value. This mark makes an open position comparable with one that was closed.

## Worked example

Start with zero cash and inventory. Buy two units at 98, then sell one at 102. Cash is minus 94 and inventory is one. If the final fair value is 101, marked P&L is minus 94 plus 101, or seven ticks. If the final value is 90 instead, the same cash and position give minus four ticks. The mark matters even though the trade history has not changed.

## Reading the result

The game uses turns rather than a clock. On each turn a player supplies a bid, an ask, and a size before the simulated orders are processed. Trades execute at the quoted side, and several traders can trade in the same turn. The size is the maximum for each incoming order, not a promise that the entire amount will trade. The remaining position capacity can further reduce a fill. No trade occurs when a trader does not choose the quoted side or there is no capacity left.

The end-of-game report combines several measures. Average spread describes the prices offered, while spread discipline is the fraction of turns whose positive spread lies within the scenario's stated band. Mean absolute inventory averages the magnitude of the position after each turn; maximum absolute inventory shows the largest end-of-turn magnitude. These two measures describe exposure, not a cash charge. A player may have a low average exposure and still reach a large position briefly, so read both numbers together.

The reference players provide a baseline rather than an optimum. The fixed player quotes around the starting price throughout the run. The skewing player shifts its midpoint against its current position, keeping the same four-tick spread. Neither player sees the hidden value. Their results depend on the scenario and its seed, and a lower inventory measure does not guarantee a higher profit. Compare players on the same scenario before drawing a conclusion.

A practical review starts with the sequence of fills and the resulting position, then checks the final cash and mark. Look at spread discipline and inventory alongside P&L, because one favorable final price can make a risky position look successful. The adverse-selection measure isolates unfavorable fills against informed traders using the hidden value at execution. It is useful feedback after play, not information available to the player during a turn. Update speed is reported only for scenarios with jumps and measures movement in the jump direction, not whether the quote reaches the correct value.

## Check yourself

1. How is an open position valued at the end?
2. What is P&L with cash minus 94, inventory one, and final value 101?
3. Does mean absolute inventory measure a cash charge?

### Answers

1. At the final hidden fair value.
2. Seven ticks: minus 94 plus 101.
3. No. It measures position exposure.
