"""Deterministic founder finance and growth questions using exact arithmetic."""
from fractions import Fraction as F
from random import Random

from bank.common import write_items

FAMILY = 'founder_numeric'


def generate(seed=0):
    rng = Random(seed)
    items = []

    def add(skills, level, stem, answer, wrong, explanation, unit, *, mcq=False):
        value = F(answer)
        parts = dict(zip(('concepts', 'length', 'insight', 'calculation'),
                         ((1, 1, 1, 2), (2, 2, 2, 2), (3, 3, 3, 3))[level]))
        item = {'id': f'g_{FAMILY}_{len(items)+1:04d}', 'family': FAMILY,
                'question_text': stem, 'tests': [{'skill': s, 'w': 1 / len(skills)} for s in skills],
                'difficulty_parts': parts, 'difficulty_raw': sum(parts.values()),
                'solution': explanation + f'\nThe result is {value} {unit}.',
                'checked_by': 'exact fractions; independent regression cases'}
        if mcq:
            options = [(str(value), '')] + [(str(F(v)), why) for v, why in wrong]
            if len(options) != 4 or len({x[0] for x in options}) != 4:
                raise ValueError((stem, options))
            rng.shuffle(options)
            item.update(format='mcq', question_text=stem + f' Give the exact value in {unit}.',
                        options=[x[0] for x in options],
                        answer='ABCD'[[x[1] for x in options].index('')],
                        distractor_reasons=[x[1] for x in options])
        else:
            item.update(format='numeric', question_text=stem + f' Give the exact value in {unit}; do not round.',
                        answer=str(value), answer_value=float(value), tolerance=0)
        items.append(item)

    for v in (1, 2):
        # Each level adds a distinct step; repeated versions change the amounts.
        a = 2 * v
        for level in range(3):
            if level == 0:
                add(['fnd_pre_post_money_valuation'], level,
                    f'Velqora has a pre-money valuation of {4*a} million rupees and raises {a} million rupees. What is the post-money valuation?', 5*a,
                    [(4*a, 'Omits the investment.'), (a, 'Reports the investment alone.'), (3*a, 'Subtracts the investment.')],
                    f'Post-money equals pre-money plus investment: {4*a} + {a}.', 'million rupees', mcq=v == 2)
            elif level == 1:
                add(['fnd_pre_post_money_valuation'], level,
                    f'Nuvetra is valued at {4*a} million rupees before a {a} million rupee priced round. What percentage belongs to the new investor after the round?', 20,
                    [(25, 'Divides investment by pre-money value.'), (80, 'Reports the existing owners’ share.'), (5, 'Inverts the post-money ratio.')],
                    f'The post-money value is {5*a} million; divide {a} by {5*a} and multiply by 100.', 'percent', mcq=v == 2)
            else:
                add(['fnd_pre_post_money_valuation'], level,
                    f'Calvero has {4*a} million shares and raises {2*a} million rupees for 20% in a priced round. What was the pre-money price per share?', 2,
                    [(F(5,2), 'Divides post-money rather than pre-money value by old shares.'), (F(1,2), 'Divides the investment by old shares.'), (F(2,5), 'Inverts post-money valuation and shares.')],
                    f'Post-money is {2*a}/0.20 = {10*a} million rupees; pre-money is {8*a} million. Divide by {4*a} million shares.', 'rupees per share', mcq=v == 2)

        for level in range(3):
            skills = ['fnd_cap_tables', 'fnd_term_sheets_dilution']
            if level == 0:
                add(skills, level, f'At Virelo, founders hold {80*a} shares and an employee pool holds {20*a}. A priced round issues {25*a} shares to an investor. What percentage do founders own afterwards?', 64,
                    [(80, 'Ignores newly issued shares.'), (20, 'Reports the new investor share.'), (16, 'Reports the pool share.')],
                    f'After issuance there are {125*a} shares; founders retain {80*a}.', 'percent', mcq=v == 2)
            elif level == 1:
                add(skills, level, f'Mevoria has {80*a} founder shares and {20*a} pool shares. Before a round, it tops up the pool by issuing {25*a} shares (a pre-money pool top-up), then issues {25*a} investor shares. What percentage do founders own after the round?', F(160,3),
                    [(64, 'Omits the pool top-up.'), (80, 'Ignores both issuances.'), (F(50,3), 'Reports the investor share.')],
                    f'Total shares are {80*a}+{20*a}+{25*a}+{25*a} = {150*a}; divide founder shares by the total and multiply by 100.', 'percent', mcq=v == 2)
            else:
                add(skills, level, f'Zelvona starts with {80*a} founder and {20*a} pool shares. It issues {25*a} shares in round one, then tops up the pool by {25*a} shares before round two (a pre-money top-up), and issues {50*a} shares in round two. What percentage do the founders own after both rounds?', 40,
                    [(64, 'Stops after the first round.'), (F(160,3), 'Omits the second round.'), (F(320,7), 'Omits the pool top-up.')],
                    f'The final total is {80*a}+{20*a}+{25*a}+{25*a}+{50*a} = {200*a}; founders still hold {80*a}.', 'percent', mcq=v == 2)

        for level in range(3):
            skills = ['fnd_term_sheets_safes' if level == 0 else 'fnd_convertible_notes']
            principal = 100*a
            if level == 0:
                add(skills, level, f'A SAFE in Lurveta converts at the better (lower) of a cap price of 2 rupees per share and a discounted round price of 3 rupees per share. Its investment is {principal} rupees. How many shares does it receive?', principal//2,
                    [(F(principal,3), 'Uses the higher discounted price.'), (principal, 'Treats the price as one rupee.'), (2*principal, 'Multiplies by price instead of dividing.')],
                    f'The lower price is 2 rupees; divide {principal} by 2.', 'shares', mcq=v == 2)
            elif level == 1:
                add(skills, level, f'At Qelvona a convertible note has principal {principal} rupees and simple interest of 10% per year for one year. It converts at the better (lower) of a cap price of 3 rupees and a discounted price of 2 rupees per share. How many shares are issued?', F(11*principal,20),
                    [(F(principal,2), 'Omits interest.'), (F(11*principal,30), 'Uses the higher cap price.'), (F(11*principal,10), 'Reports the accrued balance as shares.')],
                    f'Accrued principal is {principal} × 1.10; the lower conversion price is 2 rupees.', 'shares', mcq=v == 2)
            else:
                add(skills, level, f'At Roventa a note of {principal} rupees earns 10% simple interest for one year. It converts at the better (lower) of 3 rupees cap price and 2 rupees discounted price. Before conversion there are {principal} shares, and the priced investor then receives {F(principal,2)} new shares. What percentage of the final shares does the note holder own?', F(1100,41),
                    [(F(110,3), 'Omits the priced investor shares.'), (25, 'Omits interest.'), (F(275,14), 'Uses the higher cap price despite the better discounted price.')],
                    f'The note converts into {F(11*principal,20)} shares at 2 rupees. The final total is {principal} + {F(11*principal,20)} + {F(principal,2)} shares.', 'percent', mcq=v == 2)

        for level, months in enumerate((6, 18, 42)):
            total = 4800*a
            vested = 0 if months < 12 else total*months//48
            add(['fnd_term_sheets_vesting'], level, f'Kervona grants {total} shares, vesting monthly over 48 months with a 12-month cliff. At the cliff all first-year shares vest; afterwards one forty-eighth vests each month. How many shares are vested after {months} completed months?', vested,
                ([(total//8, 'Vests monthly before the cliff.'), (total//4, 'Treats the cliff as already reached.'), (total, 'Treats the whole grant as vested.')] if level == 0 else
                 [(total*(months-12)//48, 'Starts counting vesting only after the cliff.'), (total//4, 'Counts only the cliff tranche.'), (total, 'Treats the whole grant as vested.')]),
                f'{"The cliff has not been reached, so no shares vest" if months < 12 else f"The cliff has passed; {months}/48 of the grant has vested"}.', 'shares', mcq=v == 2)

        for level in range(3):
            skills = ['fnd_top_down_sizing']
            population = 1000*a
            if level == 0:
                add(skills, level, f'Javelo estimates {population} potential customers, each spending 100 rupees per year. What is annual TAM?', population*100,
                    [(population, 'Omits the annual spend.'), (population*10, 'Uses one tenth of annual spend.'), (population*200, 'Doubles the price.')],
                    f'Multiply {population} customers by 100 rupees per customer per year.', 'rupees per year', mcq=v == 2)
            elif level == 1:
                add(skills, level, f'Tavilo estimates {population} potential customers, spending 100 rupees per year each. Its reachable segment is 40% of them. What is annual SAM?', population*40,
                    [(population*100, 'Reports TAM instead of SAM.'), (population*60, 'Uses the unreachable share.'), (population*4, 'Uses 4% rather than 40%.')],
                    f'TAM is {population} × 100; SAM is 40% of TAM.', 'rupees per year', mcq=v == 2)
            else:
                add(skills, level, f'Varnelo estimates {population} potential customers spending 100 rupees per year each. Its reachable segment is 40%, and it expects to win 10% of that segment. What is annual SOM?', population*4,
                    [(population*40, 'Reports SAM and omits capture share.'), (population*10, 'Applies capture directly to TAM.'), (population*100, 'Reports TAM.')],
                    f'TAM is {population} × 100; multiply by 40% for SAM and by 10% for SOM.', 'rupees per year', mcq=v == 2)

        for level in range(3):
            if level == 0:
                add(['fnd_referral_loops'], level, f'Pelvona users each invite {4*v} people and {F(25,v)}% of invitees join. What is the viral coefficient k?', 1,
                    [(4*v, 'Ignores conversion.'), (F(1,4*v), 'Reports conversion alone.'), (16*v*v, 'Divides invitations by conversion.')],
                    f'Multiply {4*v} invitations by conversion of {F(1,4*v)}.', 'new users per user', mcq=v == 2)
            elif level == 1:
                add(['fnd_referral_loops'], level, f'Gevora starts with {100*a} users. Each user invites 4 people, 25% join, and only new users invite in the next cycle. How many new users join in cycle two? Assume no overlap.', 100*a,
                    [(200*a, 'Adds both cycles rather than reporting cycle two.'), (400*a, 'Ignores conversion and stops after one cycle.'), (25*a, 'Applies conversion only once without invitations.')],
                    'Each cycle produces 4 × 0.25 = 1 new user per inviting user; apply that twice.', 'users', mcq=v == 2)
            else:
                add(['fnd_referral_loops'], level, f'Devora starts with {100*a} users. Each user invites 3 people, 50% join, and only new users invite in the next cycle. With no overlap, how many total users are there after two cycles, including the initial users?', 475*a,
                    [(225*a, 'Counts only the second cycle.'), (250*a, 'Omits the second cycle.'), (400*a, 'Uses two identical cycles rather than compounding.')],
                    f'The coefficient is 3 × 0.5 = 1.5; sum {100*a} × (1 + 1.5 + 1.5²).', 'users', mcq=v == 2)

        for level in range(3):
            p = 10*a
            if level == 0:
                stem = f'Melvora has survey crossing table (crossing | rupees): too cheap / expensive | {p}; too expensive / cheap | {3*p}; too cheap / too expensive | {2*p}. Using the first two as the acceptable range, what is its lower endpoint?'
                value, wrong, explain = p, [(2*p, 'Uses the optimal price point.'), (3*p, 'Uses the upper endpoint.'), (4*p, 'Adds the two endpoints.')], 'The lower endpoint is the too cheap / expensive crossing.'
            elif level == 1:
                stem = f'Kelvona survey crossing table (crossing | rupees): too cheap / expensive | {p}; too expensive / cheap | {3*p}; too cheap / too expensive | {2*p}. Using the first two as the acceptable range, what is its width?'
                value, wrong, explain = 2*p, [(p, 'Reports the lower endpoint.'), (3*p, 'Reports the upper endpoint.'), (4*p, 'Adds the endpoints instead of subtracting.')], 'Subtract the lower endpoint from the upper endpoint.'
            else:
                stem = f'Nelvora survey crossing table (crossing | rupees): too cheap / expensive | {p}; too expensive / cheap | {3*p}; too cheap / too expensive | {2*p}. The latter is the optimal price point. What is its distance above the lower acceptable endpoint?'
                value, wrong, explain = p, [(2*p, 'Reports the optimal price rather than its distance.'), (3*p, 'Reports the upper endpoint.'), (4*p, 'Adds the endpoints.')], 'Subtract the lower endpoint from the optimal price point.'
            add(['fnd_van_westendorp_survey'], level, stem, value, wrong, explain, 'rupees', mcq=v == 2)

        for level in range(3):
            if level == 0:
                add(['fnd_pricing_models_freemium_subscription_usage'], level, f'Ferova has {100*a} free users; 10% upgrade and each pays 20 rupees per month. What monthly revenue comes from these upgrades?', 200*a,
                    [(2000*a, 'Charges every free user.'), (10*a, 'Reports the number of paying users.'), (20*a, 'Uses a 1% conversion rate.')],
                    f'{100*a} × 10% users pay 20 rupees each.', 'rupees per month', mcq=v == 2)
            elif level == 1:
                add(['fnd_pricing_models_freemium_subscription_usage'], level, f'Wenora has {10*a} basic subscribers paying 20 rupees monthly and {5*a} premium subscribers paying 40 rupees monthly. What is total monthly subscription revenue?', 400*a,
                    [(300*a, 'Charges both groups the basic price.'), (600*a, 'Charges both groups the premium price.'), (200*a, 'Counts just one tier.')],
                    'Multiply each tier count by its price and add the two revenues.', 'rupees per month', mcq=v == 2)
            else:
                add(['fnd_pricing_models_freemium_subscription_usage'], level, f'Xelvora has {10*a} subscribers paying 20 rupees each monthly. Each also uses 30 units, of which 10 are included; extra units cost 2 rupees each. What is total monthly revenue?', 600*a,
                    [(800*a, 'Charges for included units too.'), (200*a, 'Omits usage revenue.'), (400*a, 'Counts only usage revenue.')],
                    'Each subscriber pays 20 + (30 − 10) × 2 = 60 rupees; multiply by the subscriber count.', 'rupees per month', mcq=v == 2)

        for level in range(3):
            views=1000*a
            clicks=(100, 150, 200)[level]*a
            if level < 2:
                add(['fnd_fake_door_tests'], level, f'At Ruveta a fake-door button is shown {views} times and clicked {clicks} times. What is its click-through rate?', F(100*clicks,views),
                    [(F(100*(views-clicks),views), 'Reports the non-click rate.'), (F(100*views,clicks), 'Inverts clicks and impressions.'), (F(clicks,views), 'Reports a fraction instead of a percent.')],
                    f'Divide {clicks} clicks by {views} impressions and multiply by 100.', 'percent', mcq=v == 2)
            else:
                add(['fnd_fake_door_tests'], level, f'At Lovetra a fake-door button is shown {views} times and clicked {clicks} times. A result clears its threshold only if its click-through rate is at least 15%. By how many percentage points does it exceed that threshold?', 5,
                    [(20, 'Reports the click-through rate rather than the excess.'), (15, 'Reports the threshold.'), (F(1,20), 'Reports a fraction instead of percentage points.')],
                    f'The click-through rate is {clicks}/{views} × 100 = 20%; subtract 15%.', 'percentage points', mcq=v == 2)

        # Dashboard north-star decisions use multiple choice in every band.
        for level in range(3):
            n=100*a*(level+1)+v
            options = [('Weekly users completing a project', ''), ('Total sign-ups', 'Uses cumulative sign-ups rather than completed projects.'),
                       ('Page views', 'Uses views rather than completed projects.'), ('Social impressions', 'Uses promotional exposure rather than completed projects.')]
            rng.shuffle(options)
            parts = dict(zip(('concepts', 'length', 'insight', 'calculation'), ((1,1,1,2),(2,2,2,2),(3,3,3,3))[level]))
            stem = (f'Kavelo defines its north star as weekly users completing a project. This week versus last week: completed-project users {n} to {2*n}; '
                    f'total sign-ups {5*n} to {6*n}; page views {8*n} to {12*n}; social impressions {20*n} to {30*n}. '
                    + ('Active users rose from '+str(4*n)+' to '+str(10*n)+'. Which metric is the defined north star and doubled even though its share of active users fell?' if level == 2 else 'Which metric is the defined north star and doubled?'))
            items.append({'id': f'g_{FAMILY}_{len(items)+1:04d}', 'family': FAMILY, 'format': 'mcq',
                          'question_text': stem, 'options': [x[0] for x in options],
                          'answer': 'ABCD'[[x[1] for x in options].index('')],
                          'distractor_reasons': [x[1] for x in options],
                          'solution': f'The defined north star counts weekly users completing a project.\nIt rose from {n} to {2*n}, a factor of two.' + (' The share of active users fell from 25% to 20%.' if level == 2 else ''),
                          'tests': [{'skill':'fnd_north_star_metric','w':1}],
                          'difficulty_parts': parts, 'difficulty_raw': sum(parts.values()),
                          'checked_by': 'definition and arithmetic in dashboard'})
    for v in (1, 2):
        a = 2*v
        principal = 100*a
        add(['fnd_convertible_notes'], 0,
            f'At Zurveta a note of {principal} rupees has no accrued interest at conversion. It converts at the lower of a 2 rupee cap price and a 4 rupee discounted price. How many shares does it receive?', F(principal,2),
            [(F(principal,4), 'Uses the higher discounted price.'), (principal, 'Treats the price as one rupee.'), (principal*2, 'Multiplies by price rather than dividing.')],
            f'The lower price is 2 rupees and the balance is {principal} rupees.', 'shares', mcq=v == 2)
        add(['fnd_term_sheets_safes'], 1,
            f'A SAFE in Horveta has invested {principal} rupees. Before conversion there are {principal} shares; the valuation cap is {2*principal} rupees, so the cap price is cap divided by those shares. The round price is 5 rupees and the SAFE receives a 40% discount. It converts at the lower of cap and discount prices. How many shares does it receive?', F(principal,2),
            [(F(principal,3), 'Uses the higher discounted price.'), (F(principal,5), 'Ignores the discount and cap.'), (principal, 'Treats the price as one rupee.')],
            f'The cap price is {2*principal}/{principal} = 2 rupees; the discounted price is 5 × 60% = 3 rupees. Divide the investment by the lower price.', 'shares', mcq=v == 2)
        add(['fnd_term_sheets_safes'], 2,
            f'At Surveta a SAFE of {principal} rupees converts at the lower of a 2 rupee cap price and a 3 rupee discounted price. Before conversion there are {principal} shares; the priced investor also receives {principal//2} new shares. What percentage of the final shares belongs to the SAFE holder?', 25,
            [(F(100,3), 'Omits the priced investor shares.'), (50, 'Treats the investment as a share count and omits the priced investor.'), (F(200,11), 'Uses the higher discounted price.')],
            f'The SAFE receives {principal}/2 = {principal//2} shares. Divide these by the final total {principal}+{principal//2}+{principal//2} and multiply by 100.', 'percent', mcq=v == 2)

    def decision(skills, stem, correct, errors, solution, level):
        options = [(correct, '')] + errors
        rng.shuffle(options)
        parts = dict(zip(('concepts', 'length', 'insight', 'calculation'), ((1,1,1,2),(2,2,2,2),(3,3,3,3))[level]))
        items.append({'id': f'g_{FAMILY}_{len(items)+1:04d}', 'family': FAMILY, 'format': 'mcq',
                      'question_text': stem, 'options': [x[0] for x in options],
                      'answer': 'ABCD'[[x[1] for x in options].index('')],
                      'distractor_reasons': [x[1] for x in options], 'solution': solution,
                      'tests': [{'skill': s, 'w': 1 / len(skills)} for s in skills],
                      'difficulty_parts': parts, 'difficulty_raw': sum(parts.values()),
                      'checked_by': 'independent arithmetic and stated definitions'})

    for v in (1, 2):
        for level in range(3):
            population_error = (10, 20, 30)[level] + v
            price_error = (3, 5, 7)[level]
            decision(['fnd_sanity_checking_an_estimate'],
                     f'Navora estimates annual revenue as population × annual price. The population estimate may be {population_error}% too high or low; price may be {price_error}% too high or low. Holding the other input fixed, which uncertainty creates the larger percentage change in revenue?',
                     'Population', [('Price', 'Treats the smaller price uncertainty as larger.'), ('Both equally', 'Ignores the different percentage uncertainties.'), ('Neither input', 'Treats multiplied inputs as irrelevant.')],
                     f'With the other input fixed, revenue changes by the same percentage as the varied input.\n{population_error}% is greater than {price_error}%.', level)
            n = 100*v*(level+1)+v
            decision(['fnd_vanity_vs_actionable_metrics'],
                     f'Zavora wants to improve onboarding. Its dashboard shows sign-ups {n} to {2*n}, social impressions {10*n} to {20*n}, and seven-day project-completion rate 20% to 30%. Which metric is vanity for judging the onboarding outcome?',
                     'Social impressions', [('Seven-day completion rate', 'Discards the metric tied to completed onboarding.'), ('Completion rate change', 'Treats the change in the outcome as vanity.'), ('Completed users divided by sign-ups', 'Treats the actionable completion rate as vanity.')],
                     'Social impressions measure exposure rather than onboarding completion.\nThe completion rate rose by 10 percentage points.', level)
    decision(['fnd_sanity_checking_an_estimate'],
             'Pavelo estimates market revenue as population × annual price. Population could be 80% to 120% of its estimate; price could be 95% to 105% of its estimate. Vary one input at a time. Which uncertainty creates the larger percentage error in revenue?',
             'Population', [('Price', 'Treats a 5% range as larger than 20%.'), ('Both equally', 'Ignores the different percentage ranges.'), ('Neither changes revenue', 'Treats the multiplied inputs as irrelevant.')],
             'Revenue changes in proportion to either input when the other is held fixed.\nPopulation varies by 20%, compared with 5% for price.', 1)
    decision(['fnd_referral_loops'],
             'Havelo users invite 3 people each and 20% of invitees join. Assume only new users invite, no overlap, and no other acquisition. Is this referral loop self-sustaining?',
             'No: k = 0.6, below 1', [('Yes: k = 3', 'Ignores the 20% conversion.'), ('Yes: k = 1.2', 'Doubles the calculated coefficient.'), ('No: k = 0.2', 'Uses conversion without invitations.')],
             'The coefficient is 3 × 0.20 = 0.6.\nEach generation is smaller because k is below 1.', 1)
    decision(['fnd_vanity_vs_actionable_metrics'],
             'Varqela tracks the percentage of new users who complete a project within seven days to improve onboarding. This week sign-ups rose from 100 to 200, social impressions rose from 1,000 to 4,000, and completion rose from 20% to 30%. Which measure is a vanity metric for the stated onboarding decision?',
             'Social impressions', [('Seven-day completion rate', 'Discards the metric tied to the onboarding outcome.'), ('Completed users divided by new users', 'Treats the actionable completion rate as vanity.'), ('Completion rate change', 'Treats the improvement in the target outcome as vanity.')],
             'Social impressions measure exposure, not the stated onboarding outcome.\nSeven-day completion increased by 10 percentage points.', 1)
    return items


if __name__ == '__main__':
    write_items(FAMILY, generate())
