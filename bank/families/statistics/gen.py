"""Statistics questions, checked using NumPy and independent Python formulas.

Difficulty rule: concepts, solution steps and insight are scored for the
specific statistical method. Calculation starts at 1; add one for at least 6
observations, one for at least 9, and one if the observations total at least 50
in absolute value. Cap at 4. Paired observations count as one observation each;
pooled samples count all observations. The input values determine this score.
"""
import math
import random
import re
from fractions import Fraction

import numpy as np
from bank.common import write_items

FAMILY = 'statistics'
TOPICS = ('mean', 'median', 'variance', 'sd', 'z', 'ci', 'test', 'correlation', 'regression', 'mle')
SKILLS = ('descriptive_statistics', 'descriptive_statistics', 'descriptive_statistics', 'descriptive_statistics',
          'descriptive_statistics', 'confidence_intervals', 'test_normal_mean', 'correlation_covariance',
          'correlation_covariance', 'maximum_likelihood')


# (concepts, work steps, insight) for the method used by each template.
METHODS = {
    'mean': (1, 1, 1), 'median': (1, 2, 1), 'variance': (2, 2, 1),
    'sd': (2, 2, 1), 'z': (2, 2, 1), 'ci': (2, 2, 2),
    'test': (2, 2, 2), 'correlation': (2, 2, 2),
    'regression': (2, 2, 2), 'mle': (1, 2, 2),
}
HARD_METHODS = {
    'mean': (3, 3, 4), 'median': (3, 3, 4), 'variance': (3, 4, 3),
    'sd': (3, 3, 4), 'z': (3, 3, 4), 'ci': (3, 4, 3),
    'test': (4, 3, 3), 'correlation': (3, 3, 4),
    'regression': (3, 4, 3), 'mle': (3, 4, 3),
}


def difficulty(topic, level, stem):
    """Score the method and actual size and arithmetic load of the sample."""
    groups = re.findall(r'\[([^\]]+)\]', stem)
    # The second list is another sample only in the pooled interval problem.
    if not (topic == 'ci' and level == 2):
        groups = groups[:1]
    values = [int(v) for group in groups for v in re.findall(r'-?\d+', group)]
    count = len(values) // 2 if topic in ('correlation', 'regression') else len(values)
    calculation = min(4, 1 + (count >= 6) + (count >= 9) + (sum(map(abs, values)) >= 50))
    method = HARD_METHODS[topic] if level == 2 else METHODS[topic]
    return dict(zip(('concepts', 'length', 'insight', 'calculation'), (*method, calculation)))


def hard_problem(topic, variant, seed):
    rng = random.Random(f'hard:{seed}:{topic}:{variant}')
    x = [rng.randrange(1, 12) for _ in range(6)]
    n=len(x); mean=sum(x)/n; array=np.array(x,dtype=float)
    data=', '.join(map(str,x))
    rounding = ' Round to 3 decimal places.'
    if topic == 'mean':
        extra=[rng.randrange(1,12) for _ in range(4)]
        target=Fraction(sum(x)+sum(extra),n+len(extra))
        value=float(target*(n+len(extra))-sum(x)-sum(extra[:-1]))
        check=extra[-1]
        stem=f'Group A has {n} observations totalling {sum(x)}. Group B has 4 observations, three totalling {sum(extra[:-1])} and one unknown. The combined mean of all 10 observations is {target}. Find the unknown observation.'+rounding
        solution=f'Multiply the combined mean by 10 to get the combined sum, then subtract both known sums: the unknown is {value:.6g}.'
    elif topic == 'median':
        ordered=sorted(x); trimmed=ordered[1:-1]
        value=sum(trimmed)/len(trimmed); check=np.mean(np.sort(array)[1:-1])
        stem=f'For [{data}], discard one smallest and one largest observation, then calculate the mean of the remaining observations.'+rounding
        solution=f'Sort and trim the extremes; the remaining values are {trimmed}, whose mean is {value:.6g}.'
    elif topic == 'variance':
        extra=variant+12; values=x+[extra]; m=sum(values)/len(values)
        value=sum((a-m)**2 for a in values)/(len(values)-1); check=np.var(values,ddof=1)
        stem=f'The sample [{data}] receives one additional observation, {extra}. Recompute its sample variance using denominator n-1.'+rounding
        solution=f'First recompute the mean as {m:.6g}; sum the new squared deviations and divide by {len(values)-1}.'
    elif topic == 'sd':
        factor=variant+2
        variance=sum((a-mean)**2 for a in x)/(n-1)
        value=factor*math.sqrt(variance); check=np.std(factor*array+3,ddof=1)
        stem=f'For sample [{data}], transform every value using y = {factor}x + 3. Find the sample standard deviation of y, with denominator n-1.'+rounding
        solution=f'The shift does not affect spread; multiply the original sample standard deviation by {factor}.'
    elif topic == 'z':
        sigma=variant+2; a=x[0]; b=x[-1]
        value=(a-mean)/sigma-(b-mean)/sigma
        check=(array[0]-np.mean(array))/sigma-(array[-1]-np.mean(array))/sigma
        stem=f'The reference mean is the mean of [{data}], and the known standard deviation is {sigma}. Find the z-score of {a} minus the z-score of {b}.'+rounding
        solution=f'Compute both z-scores relative to the same mean; subtraction cancels the mean, leaving ({a}-{b})/{sigma}.'
    elif topic == 'ci':
        extra=[rng.randrange(1,12) for _ in range(4)]; sigma=variant+2; combined=x+extra
        value=sum(combined)/len(combined)-2*sigma/math.sqrt(len(combined))
        check=np.mean(combined)-2*sigma/np.sqrt(len(combined))
        stem=f'Two independent samples [{data}] and [{", ".join(map(str,extra))}] come from one population with known standard deviation {sigma}. Pool the observations and use critical value 2. Find the lower endpoint of the two-sided confidence interval for the population mean.'+rounding
        solution=f'Combine the samples, then subtract 2 times {sigma}/sqrt({len(combined)}) from the pooled mean.'
    elif topic == 'test':
        sigma=3; null=variant+4; critical=2
        lower=mean-critical*sigma/math.sqrt(n); upper=mean+critical*sigma/math.sqrt(n)
        value=int(not lower<=null<=upper)
        check=int(abs((np.mean(array)-null)/(sigma/np.sqrt(n)))>critical)
        stem=f'For sample [{data}], a population has known standard deviation {sigma}. Form a two-sided confidence interval for its mean using critical value 2, then test H0: mean = {null} at that same threshold. Enter 1 if the interval excludes {null} and 0 otherwise.'
        solution=f'The interval is [{lower:.6g}, {upper:.6g}]; {null} is {"outside" if value else "inside"} it, so the decision is {value}.'
    elif topic in ('correlation','regression'):
        y=[2*v+rng.randrange(-3,4) for v in x]; ym=sum(y)/n
        cross=sum((a-mean)*(b-ym) for a,b in zip(x,y)); xx=sum((a-mean)**2 for a in x); yy=sum((b-ym)**2 for b in y)
        if not xx or not yy: return None
        pairs=', '.join(f'({a}, {b})' for a,b in zip(x,y))
        if topic == 'correlation':
            value=-cross/math.sqrt(xx*yy); check=np.corrcoef(3*array+2,-2*np.array(y)+1)[0,1]
            stem=f'For paired observations (x, y): [{pairs}], define u = 3x + 2 and v = -2y + 1. Find the Pearson correlation of u and v.'+rounding
            solution='The positive scaling of x preserves correlation; the negative scaling of y reverses its sign.'
        else:
            slope=cross/xx; intercept=ym-slope*mean; observed=y[0]; prediction=intercept+slope*x[0]
            value=observed-prediction; coeff=np.polyfit(array,y,1); check=y[0]-np.polyval(coeff,x[0])
            stem=f'For paired observations (x, y): [{pairs}], fit the least-squares line of y on x with intercept. Find the residual y minus predicted y for the first observation.'+rounding
            solution=f'The fitted slope is {slope:.6g} and intercept {intercept:.6g}; subtract the first prediction {prediction:.6g} from {observed}.'
    else:
        cutoff=1; maximum=max(x)
        value=cutoff/maximum; check=cutoff/float(np.max(array))
        stem=f'Independent observations [{data}] come from a uniform distribution on [0, theta], with theta unknown. Find the plug-in probability that a new observation is at most {cutoff}, using the maximum-likelihood estimate of theta.'+rounding
        solution=f'The MLE of theta is the sample maximum {maximum}; the plug-in uniform CDF at {cutoff} is {cutoff}/{maximum}.'
    if not math.isclose(float(value),float(check),rel_tol=1e-9,abs_tol=1e-9): return None
    return stem,float(value),solution


def problem(topic, level, variant, seed):
    if level == 2:
        return hard_problem(topic, variant, seed)
    rng = random.Random(f'{seed}:{topic}:{level}:{variant}')
    n = (4, 9, 16)[level]
    # Keep the short paired samples small enough for hand calculation.
    limit = 6 if topic in ('correlation', 'regression') and level == 0 else 12
    x = [rng.randrange(1, limit) for _ in range(n)]
    while topic in ('correlation', 'regression') and len(set(x)) == 1:
        x = [rng.randrange(1, limit) for _ in range(n)]
    xtext = ', '.join(map(str, x))
    mean = sum(x)/n
    np_x = np.array(x, dtype=float)
    if topic == 'mean':
        value, check = mean, np.mean(np_x)
        stem = f'For the sample [{xtext}], find the arithmetic mean.'
        solution = f'The sum is {sum(x)}; divide by {n}.'
    elif topic == 'median':
        ordered = sorted(x)
        value = (ordered[(n-1)//2] + ordered[n//2])/2
        check = np.median(np_x)
        stem = f'For the sample [{xtext}], find the median.'
        solution = f'Sort the observations; the middle value or average of the two middle values is {value}.'
    elif topic in ('variance', 'sd'):
        variance = sum((v-mean)**2 for v in x)/(n-1)
        value = variance if topic == 'variance' else math.sqrt(variance)
        check = np.var(np_x, ddof=1) if topic == 'variance' else np.std(np_x, ddof=1)
        stem = f'For the sample [{xtext}], find the sample {"variance" if topic == "variance" else "standard deviation"}, using denominator n-1. Round to 3 decimal places.'
        solution = f'The sample mean is {mean:.6g}; sum squared deviations and divide by {n-1}' + ('.' if topic == 'variance' else ', then take the square root.')
    elif topic == 'z':
        sigma = variant + 2
        observation = x[0]
        value, check = (observation-mean)/sigma, (np_x[0]-np.mean(np_x))/sigma
        stem = f'The reference mean is the mean of [{xtext}] and the known population standard deviation is {sigma}. Find the z-score of {observation}. Round to 3 decimal places.'
        solution = f'Subtract the sample mean {mean:.6g} from {observation}, then divide by {sigma}.'
    elif topic == 'ci':
        sigma = variant + 2
        value = mean + 2*sigma/math.sqrt(n)
        check = np.mean(np_x) + 2*sigma/np.sqrt(n)
        stem = f'A sample is [{xtext}]. The population standard deviation is known to be {sigma}. Using critical value 2, find the upper endpoint of the two-sided confidence interval for the population mean. Round to 3 decimals.'
        solution = f'Upper endpoint = sample mean + 2 x {sigma}/sqrt({n}) = {value:.6g}.'
    elif topic == 'test':
        sigma = 3
        null = variant + 4
        z = (mean-null)/(sigma/math.sqrt(n))
        value = int(abs(z) > 2)
        check = int(abs((np.mean(np_x)-null)/(sigma/np.sqrt(n))) > 2)
        stem = f'For sample [{xtext}], test H0: mean = {null} with known population standard deviation {sigma}. Use a two-sided z test with critical values -2 and 2; reject only outside those bounds. Enter 1 for reject and 0 for do not reject.'
        solution = f'The test statistic is ({mean:.6g}-{null})/({sigma}/sqrt({n})) = {z:.6g}; the decision is {value}.'
    elif topic in ('correlation', 'regression'):
        y = [2*v + rng.randrange(-3, 4) for v in x]
        ym = sum(y)/n
        cross = sum((a-mean)*(b-ym) for a,b in zip(x,y))
        xx = sum((a-mean)**2 for a in x)
        yy = sum((b-ym)**2 for b in y)
        if not xx or not yy:
            return None
        value = cross / math.sqrt(xx*yy) if topic == 'correlation' else cross/xx
        check = np.corrcoef(np_x, y)[0,1] if topic == 'correlation' else np.polyfit(np_x, y, 1)[0]
        pairs = ', '.join(f'({a}, {b})' for a,b in zip(x,y))
        stem = f'For paired observations (x, y): [{pairs}], find the {"Pearson correlation" if topic == "correlation" else "least-squares slope of y on x with an intercept"}. Round to 3 decimals.'
        solution = 'Center both variables; divide the sum of cross-products by ' + ('the square root of the product of their sums of squares.' if topic == 'correlation' else 'the sum of squared x deviations.')
    else:
        x = [rng.randrange(2) for _ in range(n)]
        value, check = sum(x)/n, np.mean(np.array(x))
        stem = f'Independent Bernoulli observations are [{", ".join(map(str, x))}]. Find the maximum-likelihood estimate of the success probability.'
        solution = f'The Bernoulli maximum-likelihood estimate is successes divided by trials: {sum(x)}/{n}.'
    if not math.isclose(float(value), float(check), rel_tol=1e-9, abs_tol=1e-9):
        return None
    return stem, float(value), solution


def distractors(topic, level, variant, seed):
    """Calculate plausible answers from specific mistakes on the same sample."""
    rng = random.Random(f'{seed}:{topic}:{level}:{variant}')
    n = (4, 9, 16)[level]
    # Keep the short paired samples small enough for hand calculation.
    limit = 6 if topic in ('correlation', 'regression') and level == 0 else 12
    x = [rng.randrange(1, limit) for _ in range(n)]
    while topic in ('correlation', 'regression') and len(set(x)) == 1:
        x = [rng.randrange(1, limit) for _ in range(n)]
    mean = sum(x)/n
    ordered = sorted(x)
    median = (ordered[(n-1)//2] + ordered[n//2])/2
    variance = sum((a-mean)**2 for a in x)/(n-1)
    if topic == 'mean':
        return [(median, 'Uses the median instead of the mean.'),
                (sum(x)/(n-1), 'Divides the sum by n-1 instead of n.'),
                (sum(x)/(n+1), 'Divides the sum by n+1 instead of n.'),
                (sum(x), 'Reports the sum without dividing by n.')]
    if topic == 'median':
        return [(mean, 'Uses the mean instead of the median.'),
                (ordered[(n-1)//2], 'Uses only the lower middle observation.'),
                (ordered[n//2], 'Uses only the upper middle observation.'),
                ((min(x)+max(x))/2, 'Uses the midrange instead of the median.')]
    if topic == 'variance':
        return [(variance*(n-1)/n, 'Uses n instead of n-1 in the variance denominator.'),
                (math.sqrt(variance), 'Reports the standard deviation instead of the variance.'),
                (sum(abs(a-mean) for a in x)/n, 'Uses the mean absolute deviation instead of variance.')]
    if topic == 'sd':
        return [(variance, 'Reports variance without taking its square root.'),
                (math.sqrt(variance*(n-1)/n), 'Uses n rather than n-1 before taking the square root.'),
                (sum(abs(a-mean) for a in x)/n, 'Uses mean absolute deviation instead of standard deviation.')]
    if topic == 'z':
        sigma = variant + 2
        return [(x[0]/sigma, 'Divides by the standard deviation without subtracting the mean.'),
                ((mean-x[0])/sigma, 'Reverses the sign by subtracting the observation from the mean.'),
                ((x[0]-mean)/sigma**2, 'Divides by variance instead of standard deviation.'),
                ((x[0]-mean)/math.sqrt(sigma), 'Takes an extra square root of the standard deviation.')]
    if topic == 'ci':
        sigma = variant + 2
        return [(mean+2*sigma/n, 'Uses sigma/n rather than sigma/sqrt(n) for the standard error.'),
                (mean+1.645*sigma/math.sqrt(n), 'Uses a one-sided 1.645 critical value instead of 2.'),
                (mean-2*sigma/math.sqrt(n), 'Reports the lower endpoint rather than the upper endpoint.'),
                (mean+sigma/math.sqrt(n), 'Omits the critical-value multiplier.')]
    if topic in ('correlation', 'regression'):
        y = [2*v + rng.randrange(-3, 4) for v in x]
        ym = sum(y)/n
        cross = sum((a-mean)*(b-ym) for a,b in zip(x,y))
        xx = sum((a-mean)**2 for a in x)
        yy = sum((b-ym)**2 for b in y)
        if topic == 'regression':
            return [(cross/yy, 'Regresses x on y instead of y on x.'),
                    (cross/math.sqrt(xx*yy), 'Reports correlation rather than the regression slope.'),
                    (yy/xx, 'Uses the ratio of variances instead of covariance over x variance.'),
                    (cross/(n-1), 'Reports sample covariance instead of the slope.')]
        r = cross/math.sqrt(xx*yy)
        return [(r*r, 'Reports the coefficient of determination rather than correlation.'),
                (cross/(n-1), 'Reports sample covariance rather than correlation.'),
                (cross/xx, 'Reports the regression slope rather than correlation.'),
                (-r, 'Reverses the sign of the correlation.')]
    if topic == 'mle':
        x = [rng.randrange(2) for _ in range(n)]
        successes = sum(x)
        return [((n-successes)/n, 'Estimates the failure probability rather than success probability.'),
                ((successes+1)/(n+2), 'Uses a smoothed estimate rather than the maximum-likelihood estimate.'),
                (successes/(n-1), 'Divides the number of successes by n-1 instead of n.'),
                (successes, 'Reports the success count rather than a probability.')]
    return []


def hard_distractors(topic, variant, seed):
    rng=random.Random(f'hard:{seed}:{topic}:{variant}')
    x=[rng.randrange(1,12) for _ in range(6)]; n=len(x); mean=sum(x)/n
    if topic == 'mean':
        extra=[rng.randrange(1,12) for _ in range(4)]; target=Fraction(sum(x)+sum(extra),10)
        return [(float(target*10-sum(x)), 'Forgets to subtract the three known observations in group B.'),
                (float(target*10-sum(extra[:-1])), 'Forgets to subtract the sum of group A.'),
                (float(target*6-sum(x)-sum(extra[:-1])), 'Uses only group A size when converting the combined mean back to a total.'),
                (float(target*10-sum(x)-sum(extra)), 'Subtracts the unknown observation along with the known ones.')]
    if topic == 'median':
        ordered=sorted(x)
        return [(mean, 'Finds the original mean without trimming the extreme observations.'),
                (sum(ordered[1:])/(n-1), 'Removes only the minimum and forgets to remove the maximum.'),
                (sum(ordered[:-1])/(n-1), 'Removes only the maximum and forgets to remove the minimum.'),
                ((ordered[2]+ordered[3])/2, 'Finds the median instead of the trimmed mean.')]
    if topic == 'variance':
        extra=variant+12; values=x+[extra]; m=sum(values)/len(values); ss=sum((v-m)**2 for v in values)
        return [(sum((v-mean)**2 for v in x)/(n-1), 'Leaves out the new observation entirely.'),
                (ss/len(values), 'Uses n instead of n-1 for the new sample variance.'),
                (math.sqrt(ss/(len(values)-1)), 'Reports the updated standard deviation instead of variance.'),
                (sum((v-mean)**2 for v in values)/(len(values)-1), 'Uses the old mean after adding the observation.')]
    if topic == 'sd':
        factor=variant+2; sd=math.sqrt(sum((a-mean)**2 for a in x)/(n-1))
        return [(sd, 'Ignores the scaling of every observation.'),
                (factor**2*sd, 'Scales standard deviation by the square of the multiplier.'),
                (factor*sd+3, 'Adds the shift to the standard deviation even though shifts do not affect spread.'),
                ((factor*sd)**2, 'Reports the transformed variance instead of standard deviation.')]
    if topic == 'z':
        sigma=variant+2; a=x[0]; b=x[-1]
        return [((b-a)/sigma, 'Reverses the order of the two z-scores.'),
                ((a-mean)/sigma, 'Finds only the first z-score.'),
                ((b-mean)/sigma, 'Finds only the second z-score.'),
                ((a+b-2*mean)/sigma, 'Adds the two z-scores instead of subtracting them.')]
    if topic == 'ci':
        extra=[rng.randrange(1,12) for _ in range(4)]; sigma=variant+2; combined=x+extra; m=sum(combined)/len(combined)
        return [(m+2*sigma/math.sqrt(len(combined)), 'Reports the upper rather than lower confidence endpoint.'),
                (m-2*sigma/len(combined), 'Uses sigma/n instead of sigma/sqrt(n) for standard error.'),
                (m-1.645*sigma/math.sqrt(len(combined)), 'Uses 1.645 rather than the specified critical value 2.'),
                (mean-2*sigma/math.sqrt(n), 'Ignores the second sample when forming the interval.')]
    if topic in ('correlation','regression'):
        y=[2*v+rng.randrange(-3,4) for v in x]; ym=sum(y)/n
        cross=sum((a-mean)*(b-ym) for a,b in zip(x,y)); xx=sum((a-mean)**2 for a in x); yy=sum((b-ym)**2 for b in y)
        slope=cross/xx
        if topic == 'correlation':
            r=cross/math.sqrt(xx*yy)
            return [(r, 'Forgets that negative scaling reverses the correlation sign.'),
                    (r*r, 'Reports the original coefficient of determination instead of transformed correlation.'),
                    (slope, 'Reports the regression slope instead of the transformed correlation.'),
                    (cross/(n-1), 'Reports the original covariance instead of transformed correlation.')]
        intercept=ym-slope*mean; prediction=intercept+slope*x[0]; residual=y[0]-prediction
        return [(prediction, 'Reports the prediction rather than the residual.'),
                (-residual, 'Subtracts the observation from the prediction rather than the reverse.'),
                (y[0], 'Reports the observation without subtracting its prediction.'),
                (slope, 'Reports the fitted slope rather than the residual.')]
    if topic == 'mle':
        maximum=max(x); estimate=1/maximum
        return [(maximum, 'Reports the MLE of theta rather than the requested plug-in probability.'),
                (1-estimate, 'Finds the complementary probability above the cutoff.'),
                (1/mean, 'Uses the sample mean as theta rather than the uniform MLE, the sample maximum.'),
                (1/(maximum+1), 'Adds one to the maximum instead of using the MLE.')]
    return []


def generate(seed=0):
    rng = random.Random(seed)
    rows = []
    key_positions = []
    for ti, topic in enumerate(TOPICS):
        for level in range(3):
            for variant in range(3):
                item_seed = seed
                result = problem(topic, level, variant, item_seed)
                if result is None:
                    continue
                while any(row['question_text'].split(' Round to 3')[0] == result[0].split(' Round to 3')[0] for row in rows):
                    item_seed += 1000003
                    result = problem(topic, level, variant, item_seed)
                    if result is None:
                        break
                if result is None:
                    continue
                stem, value, solution = result
                if level != 2 and topic in ('mean', 'median', 'mle'):
                    stem += ' Round to 3 decimal places if needed.'
                answer = str(int(value)) if topic == 'test' else f'{value:.3f}'
                if answer == '-0.000':
                    answer = '0.000'
                parts = difficulty(topic, level, stem)
                item = dict(id=f'g_statistics_{len(rows)+1:04}', family=FAMILY, question_text=stem,
                            solution=solution, tests=[{'skill': SKILLS[ti], 'w': 1.0}],
                            difficulty_parts=parts, difficulty_raw=sum(parts.values()), checked_by='python+numpy')
                choices = [(answer, '')]
                if len(rows) % 2 == 0 and topic != 'test':
                    candidates = hard_distractors(topic, variant, item_seed) if level == 2 else distractors(topic, level, variant, item_seed)
                    for wrong, reason in candidates:
                        formatted = f'{wrong:.3f}'
                        if formatted == '-0.000':
                            formatted = '0.000'
                        if float(formatted) not in [float(a) for a, _ in choices]:
                            choices.append((formatted, reason))
                        if len(choices) == 4:
                            break
                if len(choices) < 4:
                    item.update(format='numeric', answer=answer, answer_value=float(answer),
                                tolerance=0 if topic == 'test' else 0.0005)
                else:
                    item['question_text'] = stem.split(' Round to 3')[0].split(' Enter 1')[0]
                    rng.shuffle(choices)
                    correct = next(i for i, (_, why) in enumerate(choices) if not why)
                    if not key_positions:
                        key_positions = list(range(4))
                        rng.shuffle(key_positions)
                    target = key_positions.pop()
                    choices[correct], choices[target] = choices[target], choices[correct]
                    item.update(format='mcq', options=[a for a,_ in choices],
                                answer='ABCD'[next(i for i,(_,why) in enumerate(choices) if not why)],
                                distractor_reasons=[why for _,why in choices])
                rows.append(item)
    return rows


if __name__ == '__main__':
    print(write_items(FAMILY, generate()))
