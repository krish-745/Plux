"""Independent closed forms for each case shape and cash-flow simulation."""
from fractions import Fraction as F

from bank.families.numbers_cases.runway import simulate


def answers(k):
    """Compute keys directly from the scenario inputs, without the sheets."""
    cash, spend = 200 + 20*k, 40 + 5*k
    old_users, old_price = 100 + 10*k, 20 + k
    values = [F(90+20*k, 2)-10, F(160, 4)-10, F(3*80, 4)-10]
    return [
        F(120*10*k, 4*10*k),
        (50+10*k)*6,
        F(600+100*k, 60+10*k),
        F(10*k*(100+10*k), 5),
        spend-10,
        F(cash-20, spend-10),
        simulate(200+20*k, 20, 40, 10, 5+5*k),
        F(5*(280+20*k), 5*140-4*10*(10+k)),
        F(100*(80+10*k), 100+20*k),
        (1000+100*k)*F(16, 25),
        (1000+100*k)*(10+k)*F(36, 25),
        F(100*((old_users+30-10)*old_price-old_users*old_price), old_users*old_price),
        F(100*(200+20*k), 1000+100*k),
        F(1000+100*k, 10),
        10*(100+10*k),
        F((1000+100*k)+(600+100*k), 30),
        (1000+100*k)*100,
        F(100000+10000*k, 2),
        F(100000+10000*k, 10),
        (600+100*k)*100-F(100000+10000*k, 2),
        F(100+20*k, 10),
        F(3*(120+20*k), 20),
        values.index(max(values))+1,
        F((100+20*k)*4*3*2, 4*10*8),
        F(1200+120*k, 20*(50-20)),
        F(5*(40+10*k), 4),
        F(50*3*10*20, 5*(1200+120*k)),
        F(5*(1200+200*k), 200),
        10*(30+10*k),
        8*(100+10*k)-200,
        100+10*k-40,
        F(120+20*k, 20),
        F(120+20*k, 50-20),
        100+10*k-20,
        F((100+10*k)*10-60*10, 100),
        F(300+30*k, 30),
        F(10*(30+10*k), 50),
    ]
