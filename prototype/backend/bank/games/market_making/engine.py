"""Deterministic turn-based market-making simulation; prices use integer ticks."""
import random


class Game:
    def __init__(self, scenario):
        self.scenario = scenario
        self.rng = random.Random(scenario['seed'])
        self._fair = scenario['start']
        self.cash = 0
        self.inventory = 0
        self.turn = 0
        self.history = []
        self.jumps = []

    def quote(self, bid, ask, size):
        s = self.scenario
        if self.turn >= s['turns']:
            raise ValueError('game is over')
        if any(not isinstance(x, int) or isinstance(x, bool) for x in (bid, ask, size)):
            raise ValueError('quotes and size must be integer ticks')
        if bid >= ask or size <= 0:
            raise ValueError('quote must have positive spread and size')
        old = self._fair
        self._fair += s['trend'] + self.rng.choice([-s['volatility'], 0, s['volatility']])
        if str(self.turn) in s['jumps']:
            self._fair += s['jumps'][str(self.turn)]
            self.jumps.append((self.turn, old, self._fair))
        trades = []
        for _ in range(s['traders']):
            informed = self.rng.random() < s['informed']
            estimate = self._fair + self.rng.randint(-2, 2)
            side = ('buy' if estimate > ask else 'sell' if estimate < bid else None) if informed else self.rng.choice(['buy', 'sell', None])
            if side == 'buy':
                qty = min(size, s['limit'] + self.inventory)
                if qty:
                    self.inventory -= qty
                    self.cash += qty * ask
                    trades.append({'side': side, 'price': ask, 'size': qty, 'informed': informed})
            elif side == 'sell':
                qty = min(size, s['limit'] - self.inventory)
                if qty:
                    self.inventory += qty
                    self.cash -= qty * bid
                    trades.append({'side': side, 'price': bid, 'size': qty, 'informed': informed})
        self.history.append({'bid': bid, 'ask': ask, 'inventory': self.inventory, 'cash': self.cash,
                             'fair': self._fair, 'trades': trades})
        self.turn += 1
        return [{k: v for k, v in trade.items() if k != 'informed'} for trade in trades]

    def scores(self):
        if self.turn != self.scenario['turns']:
            raise ValueError('finish all turns before scoring')
        h = self.history
        delays = []
        for turn, before, after in self.jumps:
            baseline = (h[turn - 1]['bid'] + h[turn - 1]['ask']) / 2 if turn else self.scenario['start']
            direction = 1 if after > before else -1
            delays.append(next((i - turn for i in range(turn, len(h)) if direction * ((h[i]['bid'] + h[i]['ask']) / 2 - baseline) > 0), len(h) - turn))
        lost = sum(max(0, (row['fair'] - t['price']) * t['size'] * (1 if t['side'] == 'buy' else -1))
                   for row in h for t in row['trades'] if t['informed'])
        low, high = self.scenario['spread_band']
        return {'pnl': self.cash + self.inventory * self._fair,
                'average_spread': sum(r['ask'] - r['bid'] for r in h) / len(h),
                'mean_abs_inventory': sum(abs(r['inventory']) for r in h) / len(h),
                'max_abs_inventory': max(abs(r['inventory']) for r in h),
                'spread_discipline': sum(low <= r['ask'] - r['bid'] <= high for r in h) / len(h),
                'update_speed': sum(delays) / len(delays) if delays else None,
                'adverse_selection': lost}


def play(scenario, skew=False):
    game = Game(scenario)
    for _ in range(scenario['turns']):
        mid = scenario['start'] - (game.inventory if skew else 0)
        game.quote(mid - 2, mid + 2, 1)
    return game.scores()


def scenarios():
    result = []
    for i in range(20):
        group = i // 5
        s = {'seed': 7100 + i, 'description': ['Calm flow', 'Steady drift', 'Abrupt price changes', 'Information-heavy flow'][group] + f' {i % 5 + 1}',
             'start': 100, 'turns': 60, 'trend': 1 if group == 1 else 0,
             'volatility': 1 if group in (1, 2) else 0,
             'jumps': {'20': 8, '40': -8} if group == 2 else {},
             'informed': [0.15, 0.3, 0.4, 0.7][group], 'traders': 3,
             'limit': 10, 'tick_size': 1, 'spread_band': [2, 6]}
        s['reference_scores'] = {'naive': play(s), 'skew': play(s, True)}
        result.append(s)
    return result

