"""Founder business cases with exact arithmetic and independent checks.

Difficulty rule: concepts count business ideas (capped at four); length is
one plus the number of intermediate sheet cells, capped at four; insight is
one for direct substitution, two for a derived input, and three for a coupled
change or comparison; calculation is one for integer arithmetic, two for a
division, and three for chained fractional arithmetic. The case definitions
state those features alongside their formulas.
"""
from fractions import Fraction as F
from random import Random

from bank.common import write_items
from bank.families.numbers_cases.runway import sheet as runway_sheet, simulate
from bank.families.numbers_cases.verify import answers as independent_answers


def definitions(k):
    """Yield (skill, prompt, cells, independent answer, slips, features).

    Cell values are exact Fractions. The last cell is the answer. The second
    calculation uses the original inputs directly or a cash-flow simulation.
    """
    a = F(10 * k)
    # LTV:CAC also exercises CAC, contribution, payback and pricing decisions.
    s = 'fnd_ltv_cac_ratio'
    spend, customers, arpu, margin, churn = 120*a, 4*a, 50+10*k, F(3, 5), F(1, 10)
    cac = spend/customers
    yield 'fnd_unit_economics_cac', f"spends {spend} rupees to acquire {customers} customers; monthly revenue per customer is {arpu} rupees. What is CAC in rupees?", [('cac', cac)], spend/customers, [(spend, 'Uses total spend instead of spend per customer.'), (customers/spend, 'Inverts spend and customers.'), (arpu, 'Uses revenue per customer as acquisition cost.')], (1, 1, 2)
    ltv = arpu*margin/churn
    yield 'fnd_unit_economics_ltv', f"has monthly revenue per customer of {arpu} rupees, contribution margin 60%, and monthly churn 10%. What is contribution LTV in rupees, using margin times revenue divided by churn?", [('monthly contribution', arpu*margin), ('ltv', ltv)], F(arpu*3*10, 5), [(arpu/churn, 'Uses revenue rather than contribution.'), (arpu*margin, 'Uses one month of contribution.'), (arpu*margin*churn, 'Multiplies by churn rather than dividing.')], (2, 2, 2)
    # k varies the inputs while preserving simple comparisons.
    price, cost, fixed = 100+10*k, 40, 600+100*k
    contribution = price-cost
    units = F(fixed, contribution)
    yield 'fnd_gross_margin', f"sells at {price} rupees per unit, has variable cost {cost} rupees per unit and fixed costs {fixed} rupees per month. What monthly unit sales break even? Fractional units are allowed for this calculation.", [('contribution', F(contribution)), ('break-even units', units)], F(fixed, price-cost), [(F(fixed, price), 'Ignores variable cost.'), (F(fixed, cost), 'Uses variable cost instead of contribution.'), (F(price, fixed), 'Inverts revenue and fixed costs.')], (3, 3, 2)
    price, cost, n, discount = 100+10*k, 30, 10*k, F(1, 5)
    discounted = price*(1-discount)
    profit = n*(discounted-cost)
    reduction = n*(price-cost)-profit
    yield 'fnd_gross_margin', f"sells {n} units at a list price of {price} rupees each, with a variable cost of {cost} rupees each. A 20% discount applies to every unit, with sales volume unchanged. By how many rupees does total contribution fall?", [('original contribution', F(n*(price-cost))), ('discounted price', discounted), ('discounted contribution', profit), ('reduction', reduction)], n*price*discount, [(F(0), 'Forgets the discount.'), (profit, 'Reports contribution after the discount rather than the reduction.'), (n*cost*discount, 'Applies the discount to cost rather than selling price.')], (3, 3, 3)
    # Burn and runway: a fractional month assumes uniform cash flows.
    s = 'fnd_burn_rate_and_runway'
    cash, spend, revenue = 200+20*k, 40+5*k, 10
    net = spend-revenue
    yield s, f"has cash of {cash}, monthly spending of {spend}, and monthly revenue of {revenue}, all in thousands of rupees. What is monthly net burn in thousands?", [('net burn', F(net))], F(spend-revenue), [(F(spend), 'Uses gross burn.'), (F(spend+revenue), 'Adds revenue to spending.'), (F(revenue), 'Uses revenue as burn.')], (1, 1, 1)
    floor = 20
    available = cash-floor
    value = F(available, net)
    yield s, f"has cash {cash}, a cash floor {floor}, monthly spending {spend}, and monthly revenue {revenue}, all in thousands of rupees. Cash flows evenly. How many months until the floor?", [('net burn', F(net)), ('cash above floor', F(available)), ('months', value)], F(cash-floor, spend-revenue), [(F(cash, net), 'Ignores the cash floor.'), (F(available, spend), 'Uses gross instead of net burn.'), (F(available, spend+revenue), 'Adds revenue to spending.')], (2, 2, 2)
    hire = 5+5*k
    cash, floor, spend, revenue = 200+20*k, 20, 40, 10
    cells = runway_sheet(cash, floor, spend, revenue, hire)
    value = cells['months']
    yield s, f"has cash {cash}, a floor {floor}, monthly spending {spend}, and monthly revenue {revenue}, in thousands of rupees. A hire adds {hire} per month from the start of month three. Cash flows evenly. How many months until the floor?", list(cells.items()), simulate(cash, floor, spend, revenue, hire), [(F(cash-floor, spend-revenue), 'Ignores the hire.'), (F(cash-floor, spend-revenue+hire), 'Charges the hire from the start.'), (F(cash-floor, spend+hire), 'Ignores revenue and charges the hire from the start.')], (3, 3, 3)
    cash, floor, users, price, cost, spend = 300+20*k, 20, 10, 10+k, 4, 100
    revenue = users*price
    burn = spend+users*cost-revenue
    # A price cut reduces revenue but leaves customers and variable cost fixed.
    new_revenue = users*price*F(4, 5)
    new_burn = spend+users*cost-new_revenue
    value = F(cash-floor, 1)/new_burn
    yield s, f"has cash {cash}, a floor {floor}, {users} customers, price {price} per customer per month, variable cost {cost} per customer per month, and other monthly spending {spend}; money figures are in thousands of rupees. Price falls 20%, with customer count and costs unchanged. Cash flows evenly. How many months until the floor?", [('new revenue', new_revenue), ('new burn', new_burn), ('available', F(cash-floor)), ('months', value)], F(5*(cash-floor), 5*(spend+users*cost)-4*users*price), [(F(cash-floor, burn), 'Forgets the price cut.'), (F(cash, 1)/new_burn, 'Ignores the cash floor.'), (F(cash-floor, spend+users*cost), 'Ignores customer revenue.')], (3, 3, 3)
    # Retention and cohort metrics.
    s = 'fnd_retention_and_cohorts'
    initial, remain, price = 100+20*k, 80+10*k, 10
    rate = F(remain, initial)
    yield s, f"starts with {initial} subscribers, has {remain} of them left after one month, and charges {price} rupees monthly. What percentage of the original cohort was retained?", [('retention percent', 100*rate)], F(100*remain, initial), [(100*(1-rate), 'Reports churn instead of retention.'), (F(remain), 'Reports the retained count.'), (F(initial), 'Reports the starting count.')], (1, 1, 2)
    initial, retention, months = 1000+100*k, F(4, 5), 2
    cohort = initial*retention**months
    yield s, f"starts with {initial} subscribers. Each month 20% of those present churn, no one joins, and the pattern holds for {months} months. How many original subscribers remain?", [('after one month', initial*retention), ('after two months', cohort)], initial*F(16, 25), [(initial*(1-F(2, 5)), 'Subtracts churn twice from the original cohort.'), (initial*retention, 'Applies retention for only one month.'), (initial*F(1, 5)**2, 'Keeps churners instead of retained subscribers.')], (2, 2, 3)
    initial, price, months = 1000+100*k, 10+k, 2
    first = initial*F(4, 5)
    second = first*F(4, 5)
    revenue = price*(first+second)
    yield s, f"starts with {initial} subscribers. At the start of each of the next {months} months, 20% of those present churn; survivors each pay {price} rupees for that month. No one joins. What is total cohort revenue over those months, in rupees?", [('month one users', first), ('month two users', second), ('cohort revenue', revenue)], initial*price*F(36, 25), [(initial*price*2, 'Ignores churn.'), (price*(initial+first), 'Charges before each churn event.'), (price*second*2, 'Uses the final cohort for both months.')], (3, 3, 3)
    start, added, lost, price = 100+10*k, 30, 10, 20+k
    old = start*price
    new = (start+added-lost)*price
    growth = F(100*(new-old), old)
    yield s, f"starts a month with {start} subscribers paying {price} rupees monthly. It gains {added} subscribers and loses {lost}; all pay the same price. What is the percentage growth in MRR from the start to the end of the month?", [('starting MRR', F(old)), ('ending MRR', F(new)), ('growth percent', growth)], F(100*(added-lost), start), [(F(100*added, start), 'Ignores churned subscribers.'), (F(100*lost, start), 'Reports the lost-subscriber rate.'), (F(100*(added+lost), start), 'Adds gains and losses.')], (3, 3, 3)
    # Acquisition, activation and paid channels.
    s = 'fnd_aarrr_funnel'
    visitors, activated, paying = 1000+100*k, 200+20*k, 40+10*k
    rate = F(100*activated, visitors)
    yield s, f"has {visitors} visitors, {activated} activated users, and {paying} paying users. What percentage of visitors activated?", [('activation percent', rate)], 100*F(activated, visitors), [(F(100*paying, visitors), 'Uses paying users instead of activated users.'), (F(100*paying, activated), 'Measures conversion from activation to payment.'), (F(100*(visitors-activated), visitors), 'Reports the non-activation rate.')], (1, 1, 2)
    visitors, activation, payment = 1000+100*k, F(1, 2), F(1, 5)
    active = visitors*activation
    buyers = active*payment
    yield s, f"gets {visitors} visitors; 50% activate, and 20% of activated users pay. No other users pay. How many paying users result?", [('activated users', active), ('paying users', buyers)], F(visitors, 10), [(visitors*payment, 'Applies payment conversion to all visitors.'), (active, 'Treats every activated user as paying.'), (visitors*(activation+payment), 'Adds the stage conversion rates.')], (2, 2, 2)
    target, activation, payment = 100+10*k, F(1, 2), F(1, 5)
    active_needed = target/payment
    top = active_needed/activation
    yield s, f"wants {target} paying users. It expects 50% of visitors to activate and 20% of activated users to pay. Assuming exact rates, how many visitors are needed?", [('combined conversion', activation*payment), ('activated users needed', active_needed), ('visitors needed', top)], target*10, [(target/payment, 'Forgets the activation stage.'), (target/activation, 'Forgets the payment stage.'), (target/(activation+payment), 'Adds the conversion rates instead of multiplying them.')], (3, 3, 3)
    spend1, users1, spend2, users2 = 1000+100*k, 20, 600+100*k, 10
    total_spend, total_users = spend1+spend2, users1+users2
    blended = F(total_spend, total_users)
    yield 'fnd_unit_economics_cac', f"spends {spend1} rupees for {users1} customers on one channel and {spend2} rupees for {users2} customers on another. What is blended CAC in rupees per customer?", [('total spend', F(total_spend)), ('total customers', F(total_users)), ('blended CAC', blended)], (F(spend1, users1)*users1+F(spend2, users2)*users2)/(users1+users2), [(F(spend1, users1), 'Uses only the first channel.'), (F(spend2, users2), 'Uses only the second channel.'), ((F(spend1, users1)+F(spend2, users2))/2, 'Averages channel CAC without weighting by customers.')], (3, 3, 3)
    # Market sizes are annual revenue, not numbers of customers.
    s = 'fnd_tam_sam_som'
    buyers, price, share = 1000+100*k, 100, F(1, 5)
    tam = buyers*price
    yield s, f"estimates {buyers} potential buyers, each spending {price} rupees per year. Its reachable segment is 20% of buyers. What is annual bottom-up TAM in rupees?", [('TAM', F(tam))], buyers*price, [(tam*share, 'Reports the reachable segment rather than the total market.'), (F(buyers), 'Reports buyers rather than annual revenue.'), (F(price), 'Reports one buyer’s annual spending.')], (1, 1, 1)
    total, segment, attainable = 100000+10000*k, F(1, 2), F(1, 5)
    sam = total*segment
    yield s, f"estimates {1000+100*k} potential buyers spending 100 rupees each per year; 50% are serviceable, and it expects to capture 20% of that serviceable market. What is annual SAM in rupees?", [('SAM', sam)], F(total, 2), [(total*segment*attainable, 'Reports SOM rather than SAM.'), (F(total), 'Reports all of TAM.'), (total*attainable, 'Applies the capture share directly to TAM.')], (2, 2, 2)
    total, segment, capture = 100000+10000*k, F(1, 2), F(1, 5)
    sam, som = total*segment, total*segment*capture
    yield s, f"estimates annual TAM at {total} rupees; 50% is serviceable, and it can capture 20% of that serviceable market. What is annual SOM in rupees?", [('SAM', sam), ('SOM', som)], F(total, 10), [(total*capture, 'Applies capture to all TAM instead of SAM.'), (sam, 'Reports SAM instead of SOM.'), (total*(segment+capture), 'Adds the two percentages.')], (3, 3, 2)
    market, share, buyers, price = 100000+10000*k, F(1, 2), 600+100*k, 100
    top = market*share
    bottom = buyers*price
    gap = bottom-top
    yield s, f"estimates a total market of {market} rupees annually, with 50% in its segment. A bottom-up estimate uses {buyers} segment buyers spending {price} rupees annually each. By how many rupees does the bottom-up estimate exceed the top-down segment estimate?", [('top-down segment', top), ('bottom-up segment', F(bottom)), ('difference', gap)], F(2*buyers*price-market, 2), [(F(bottom-market), 'Compares the segment estimate with total market.'), (F(bottom), 'Ignores the top-down estimate.'), (F(bottom)+top, 'Adds the two estimates instead of comparing them.')], (3, 3, 3)
    # RICE score and expected-value comparisons.
    s = 'fnd_prioritising_rice'
    reach, impact, confidence, effort = 100+20*k, 2, F(1, 2), 10
    score = reach*impact*confidence/effort
    yield s, f"is considering a feature with reach {reach}, impact {impact}, confidence 50%, and effort {effort}. Using RICE = reach × impact × confidence / effort, what is its score?", [('RICE', score)], F(reach, effort), [(F(reach*impact, effort), 'Ignores confidence.'), (reach*impact*confidence*effort, 'Multiplies by effort instead of dividing.'), (F(reach, effort), 'Ignores impact and confidence.')], (1, 1, 2)
    # Alternative score inputs avoid equal plausible slips.
    reach, impact, effort = 120+20*k, 3, 10
    numerator = reach*impact*F(1, 2)
    score = numerator/effort
    yield s, f"estimates reach {reach}, impact {impact}, confidence 50%, and effort {effort} for a feature. Using RICE = reach × impact × confidence / effort, what score does it get?", [('confidence-adjusted impact', numerator), ('RICE', score)], F(reach*3, 20), [(F(reach*impact, effort), 'Ignores confidence.'), (F(reach, effort), 'Ignores impact and confidence.'), (numerator, 'Forgets to divide by effort.')], (2, 2, 2)
    # Three initiatives: select the highest expected net return.
    p1, p2, p3 = F(1, 2), F(1, 4), F(3, 4)
    gain1, gain2, gain3, cost = 90+20*k, 160, 80, 10
    values = [p1*gain1-cost, p2*gain2-cost, p3*gain3-cost]
    best = values.index(max(values)) + 1
    independent_values = [F(gain1, 2)-cost, F(gain2, 4)-cost, F(3*gain3, 4)-cost]
    slips = [(n, 'This initiative has a lower expected net return.') for n in (1, 2, 3) if n != best]
    slips.append((0, 'There is a unique highest expected return.'))
    yield 'fnd_impact_vs_effort', f"compares initiatives 1, 2 and 3. Their success probabilities are 50%, 25% and 75%; success gains are {gain1}, {gain2} and {gain3} thousand rupees, respectively. Each costs {cost} thousand rupees regardless of outcome; failure yields no gain. Which initiative number has the highest expected net return? A tie is represented by 0.", [('option 1 EV', values[0]), ('option 2 EV', values[1]), ('option 3 EV', values[2]), ('best initiative', best)], independent_values.index(max(independent_values))+1, slips, (3, 3, 3)
    reach, impact, confidence, effort, cost = 100+20*k, 4, F(3, 4), 10, 2
    base = reach*impact*confidence/effort
    improved = reach*impact*confidence/(effort-cost)
    change = improved-base
    yield s, f"has a feature with reach {reach}, impact {impact}, confidence 75%, and effort {effort}. A tool reduces effort by {cost} without changing the other inputs. Using RICE = reach × impact × confidence / effort, how much does its score increase?", [('original RICE', base), ('new effort', F(effort-cost)), ('new RICE', improved), ('increase', change)], reach*impact*confidence*cost/(effort*(effort-cost)), [(improved, 'Reports the new score instead of the increase.'), (base, 'Reports the original score.'), (reach*impact*confidence/cost, 'Uses the effort reduction as the new effort.')], (3, 3, 3)

    s = 'fnd_ltv_cac_ratio'
    spend, customers, monthly, variable = 1200+120*k, 20, 50, 20
    cac = F(spend, customers)
    contribution = monthly-variable
    payback = cac/contribution
    yield 'fnd_payback_period', f"spends {spend} rupees to acquire {customers} customers. Each customer pays {monthly} rupees monthly and costs {variable} rupees monthly to serve. Assuming constant contribution, what is CAC payback in months?", [('CAC', cac), ('monthly contribution', F(contribution)), ('payback', payback)], F(spend, customers*(monthly-variable)), [(cac/monthly, 'Uses revenue instead of contribution.'), (cac, 'Reports CAC rather than months.'), (F(spend, customers*variable), 'Uses variable cost instead of contribution.')], (3, 3, 3)
    variable, target, units = 40+10*k, F(1, 5), 100
    price = variable/(1-target)
    yield 'fnd_gross_margin', f"has a variable cost of {variable} rupees per unit and expects to sell {units} units. It wants contribution margin of 20% of selling price. What price per unit in rupees achieves that margin?", [('revenue share after margin', 1-target), ('target price', price)], F(variable*5, 4), [(variable*(1+target), 'Adds 20% of cost rather than targeting 20% of price.'), (F(variable), 'Sets price equal to variable cost.'), (variable/target, 'Uses the target margin as the cost share.')], (2, 2, 2)
    spend, customers, arpu, margin, churn = 1200+120*k, 20, 50, F(3, 5), F(1, 10)
    cac, ltv = F(spend, customers), arpu*margin/churn
    ratio = ltv/cac
    yield s, f"spends {spend} rupees to acquire {customers} customers. Monthly revenue per customer is {arpu} rupees, contribution margin is 60%, and monthly churn is 10%. Using LTV = margin × monthly revenue / monthly churn, what is LTV divided by CAC?", [('CAC', cac), ('monthly contribution', arpu*margin), ('LTV', ltv), ('LTV:CAC', ratio)], F(arpu*3*10*customers, 5*spend), [(arpu/churn/cac, 'Uses revenue instead of contribution for LTV.'), (cac/ltv, 'Inverts the ratio.'), (ltv, 'Reports LTV without dividing by CAC.')], (3, 3, 3)

    spend, leads, rate = 1200+200*k, 200, F(1, 5)
    acquired = leads*rate
    cac = spend/acquired
    yield 'fnd_unit_economics_cac', f"spends {spend} rupees on a campaign that produces {leads} leads; 20% become customers. What is the acquisition cost per customer in rupees?", [('customers', acquired), ('CAC', cac)], F(spend*5, leads), [(F(spend, leads), 'Uses leads rather than customers.'), (F(spend), 'Uses total spending.'), (acquired/F(spend), 'Inverts customers and spending.')], (2, 2, 2)
    monthly, churn, price = 30+10*k, F(1, 10), 100
    ltv = monthly/churn
    yield 'fnd_unit_economics_ltv', f"earns {monthly} rupees of monthly contribution per customer, charges {price} rupees monthly, and has 10% monthly churn. Using contribution divided by churn, what is contribution LTV in rupees?", [('LTV', ltv)], monthly*10, [(F(price, 1)/churn, 'Uses revenue rather than contribution.'), (F(monthly), 'Uses only one month of contribution.'), (monthly*churn, 'Multiplies by churn.')], (1, 1, 2)
    price, cost, churn = 100+10*k, 20, F(1, 10)
    new_price = price*F(4, 5)
    monthly = new_price-cost
    ltv = monthly/churn
    yield 'fnd_unit_economics_ltv', f"charges {price} rupees monthly and spends {cost} rupees monthly per customer. It cuts its price by 20%; monthly churn stays at 10%. Using monthly contribution divided by churn, what is the new contribution LTV in rupees?", [('discounted price', new_price), ('monthly contribution', monthly), ('LTV', ltv)], (price*4-cost*5)*2, [((price-cost)/churn, 'Ignores the discount.'), (new_price/churn, 'Ignores customer costs.'), (monthly, 'Uses one month rather than the expected lifetime.')], (3, 3, 3)
    price, cost, units = 100+10*k, 40, 10
    contribution = price-cost
    yield 'fnd_gross_margin', f"sells each unit for {price} rupees, with {cost} rupees variable cost per unit, and sells {units} units. What is the contribution per unit in rupees?", [('unit contribution', F(contribution))], price-cost, [(F(price), 'Ignores variable cost.'), (F(cost), 'Uses cost as contribution.'), (F(price+cost), 'Adds cost to price.')], (1, 1, 1)
    cac, contribution, customers = 120+20*k, 20, 10
    payback = F(cac, contribution)
    yield 'fnd_payback_period', f"has CAC of {cac} rupees per customer, earns {contribution} rupees monthly contribution per customer, and has {customers} customers. Assuming constant contribution, what is CAC payback in months?", [('payback', payback)], F(cac, contribution), [(F(cac), 'Reports CAC instead of months.'), (F(contribution, cac), 'Inverts contribution and CAC.'), (F(cac, contribution*customers), 'Divides a per-customer CAC by all customers’ contribution.')], (1, 1, 2)
    cac, revenue, cost = 120+20*k, 50, 20
    contribution = revenue-cost
    payback = F(cac, contribution)
    yield 'fnd_payback_period', f"has CAC of {cac} rupees per customer, monthly revenue of {revenue} rupees per customer, and monthly serving cost of {cost} rupees per customer. What is CAC payback in months?", [('monthly contribution', F(contribution)), ('payback', payback)], F(cac, revenue-cost), [(F(cac, revenue), 'Uses revenue instead of contribution.'), (F(cac, cost), 'Uses cost instead of contribution.'), (F(cac), 'Reports CAC rather than months.')], (2, 2, 2)
    impact, effort, cost = 100+10*k, 20, 5
    net = impact-effort
    yield 'fnd_impact_vs_effort', f"estimates that an initiative produces {impact} units of impact and takes {effort} units of effort; a separate review takes {cost} units and is excluded. What is impact minus the initiative’s effort?", [('net impact', F(net))], impact-effort, [(F(impact), 'Ignores effort.'), (F(impact+effort), 'Adds effort instead of subtracting it.'), (F(impact-effort-cost), 'Includes the excluded review.')], (1, 1, 1)
    impact1, effort1, impact2, effort2 = 100+10*k, 10, 60, 10
    score1, score2 = F(impact1, effort1), F(impact2, effort2)
    diff = score1-score2
    yield 'fnd_impact_vs_effort', f"compares two initiatives with impact {impact1} and {impact2}, and effort {effort1} and {effort2}, respectively. Using impact divided by effort as the score, how much higher is the first score?", [('first score', score1), ('second score', score2), ('difference', diff)], F(impact1*effort2-impact2*effort1, effort1*effort2), [(score1, 'Reports the first score rather than the difference.'), (score2, 'Reports the second score rather than the difference.'), (F(impact1-impact2), 'Compares impact without dividing by effort.')], (2, 2, 2)
    ltv, cac, price = 300+30*k, 30, 100
    ratio = F(ltv, cac)
    yield 'fnd_ltv_cac_ratio', f"estimates LTV of {ltv} rupees per customer and CAC of {cac} rupees per customer; its monthly price is {price} rupees. What is LTV divided by CAC?", [('ratio', ratio)], F(ltv, cac), [(F(cac, ltv), 'Inverts the ratio.'), (F(ltv), 'Reports LTV instead of the ratio.'), (F(ltv, price), 'Uses price instead of CAC.')], (1, 1, 2)
    contribution, churn, cac = 30+10*k, F(1, 10), 50
    ltv = contribution/churn
    ratio = ltv/cac
    yield 'fnd_ltv_cac_ratio', f"earns {contribution} rupees monthly contribution per customer, has monthly churn of 10%, and CAC of {cac} rupees. Using LTV = monthly contribution / churn, what is LTV divided by CAC?", [('LTV', ltv), ('ratio', ratio)], F(contribution*10, cac), [(contribution/cac, 'Uses one month of contribution as LTV.'), (cac/ltv, 'Inverts the ratio.'), (ltv, 'Reports LTV without dividing by CAC.')], (2, 2, 2)


def decimal(value, places):
    """Round exact values half away from zero and preserve the requested places."""
    value = F(value)
    scale = 10 ** places
    whole, remainder = divmod(abs(value.numerator) * scale, value.denominator)
    whole += 2 * remainder >= value.denominator
    sign = '-' if value < 0 and whole else ''
    if places:
        return f'{sign}{whole // scale}.{whole % scale:0{places}d}'
    return f'{sign}{whole}'


def rounding(index):
    if index in (0, 1, 3, 10, 15, 16, 17, 18, 19, 25, 27, 28, 29, 30):
        return 0, 'the nearest rupee'
    if index in (9, 13, 14, 22):
        return 0, 'the nearest whole number'
    return 1, '1 decimal place'


def generate(seed=0):
    rng = Random(seed)
    items = []
    key_offset = rng.randrange(4)
    mcq_number = 0
    names = ('Velqora', 'Nuvetra')
    for k in (1, 2):
        reference = independent_answers(k)
        for index, (skill, prompt, cells, independent, slips, features) in enumerate(definitions(k)):
            value = F(cells[-1][1])
            if value != independent or value != reference[index]:
                continue
            concepts, insight, arithmetic = features
            # Large inputs add a calculation step; the rule is independent of band.
            import re
            large = any(int(n) >= 1000 for n in re.findall(r'\d+', prompt))
            parts = {'concepts': concepts, 'length': min(4, len(cells)),
                     'insight': insight, 'calculation': min(4, arithmetic + large)}
            number = len(items)
            places, rounding_description = rounding(index)
            extra = ('fnd_metrics_activation' if index in (12, 13, 14) else
                     'fnd_bottom_up_sizing' if index in (16, 17, 19) else None)
            skills = [skill, extra] if extra else [skill]
            item = {'id': f'g_numbers_cases_{number+1:04d}', 'family': 'numbers_cases',
                    'solution': ('Intermediate values are shown to 4 decimal places; calculations use unrounded values. '
                                 + '; '.join(f'{name} = {decimal(v, places if n == len(cells)-1 else 4)}'
                                             for n, (name, v) in enumerate(cells)) + '.'),
                    'tests': [{'skill': s, 'w': 1 / len(skills)} for s in skills], 'difficulty_parts': parts,
                    'difficulty_raw': sum(parts.values()),
                    'checked_by': 'exact sheet and independent formula or cash-flow simulation'}
            options = [(decimal(value, places), '')]
            for wrong, reason in slips:
                wrong = decimal(wrong, places)
                if wrong not in [v for v, _ in options]:
                    options.append((wrong, reason))
            if number % 2 and len(options) >= 4:
                wrong = options[1:4]
                rng.shuffle(wrong)
                key = (key_offset + mcq_number) % 4
                wrong.insert(key, options[0])
                item.update(format='mcq', question_text=f'{names[k-1]} {prompt} Choices are rounded to {rounding_description}.',
                            options=[v for v, _ in wrong],
                            answer='ABCD'[key], distractor_reasons=[reason for _, reason in wrong])
                mcq_number += 1
            else:
                answer = decimal(value, places)
                item.update(format='numeric', question_text=f'{names[k-1]} {prompt} Round your answer to {rounding_description}.',
                            answer=answer, answer_value=float(answer), tolerance=0.5 * 10 ** -places)
            items.append(item)
    return items


if __name__ == '__main__':
    write_items('numbers_cases', generate())
