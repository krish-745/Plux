"""Appendix: every core-loop algorithm, shipped and tried, with its maths.

Numbers come only from research/algorithms.md. Called from build.py with its own helpers, so the appendix numbering
continues. Kept in its own file so the main build.py stays easy to merge.
"""
import html as _h


def M(*lines):
    """A maths block: one formula per line, monospace, escaped."""
    return '<div class="math">' + '\n'.join(_h.escape(l) for l in lines) + '</div>'


def steps(items):
    return '<ol class="algo-steps">' + ''.join(f'<li>{i}</li>' for i in items) + '</ol>'


def build(ap, tile, table, statrow):
    def two(left, right, lf=1.25):
        return (f'<div class="row grow" style="gap:var(--gap)"><div class="col" style="flex:{lf};gap:var(--gap)">{left}</div>'
                f'<div class="col" style="flex:1;gap:var(--gap)">{right}</div></div>')

    def box(label, inner, style='', cls='glass'):
        return tile(f'<div class="label">{label}</div>{inner}', cls, style)

    # ── map ─────────────────────────────────────────────────────────────────
    ap('Algorithms: what the core loop runs, and everything it was tested against.', tile(table(
        ['Job in the loop', 'What ships', 'What we tried'], [
            ['Predict the next answer', 'Ability model: 1PL IRT that starts from the student’s ability',
             'Fast-K Elo, grid IRT, LKT, PFA, BKT, an LKT-then-IRT hand-over'],
            ['Pick the next question', 'Aim practice at a 70% chance, reviews at 90%',
             'Information-gain picker, blended and gated pickers, fixed openers'],
            ['Learn question difficulty', 'Nightly Bayesian fit, whole bank anchored',
             'No anchor, tonight-only anchor, joint MAP, 3PL MAP, feature prior'],
            ['Weigh each answer', 'Graded credit and weight from hints, retries, time', 'Right/wrong only'],
            ['Decide “proven”', 'Bayesian posterior ≥ 0.80, two clean passes, one fresh check',
             '16 more rules on real data, 20 gates in a toy world, the old score rule'],
            ['Schedule reviews', 'FSRS-7, every answer counts, two strikes before a lapse',
             'Fixed ladder, Leitner, SM-2, FSRS-6, half-life regression, time-logistic'],
            ['Spot trouble', 'Fast-guess filter, stuck rule', 'Two-of-three, wheel-spin, a learned detector'],
            ['Start a new skill', 'The student’s ability on other skills, then the transcript', 'Every skill from zero'],
        ], us=None), 'glass', 'flex:1;padding:28px 34px'))

    # ── shipped ─────────────────────────────────────────────────────────────
    ap('The ability model predicts every first try from the student’s ability and the question’s difficulty.', two(
        box('The maths', M(
            'p   = c + (1 − c) · σ(z)',
            'z   = (θ − b) / √(1 + π·v / 8)        wider when unsure',
            '',
            'after each first try (3 Newton steps):',
            'w   = 0.7^hints  (× 0.5 if revealed)',
            'v₀  = min(0.5, v + 0.010)',
            'q   = σ(t − b),  r = (1 − c)·q·(1 − q)',
            'grad = w(y − p)·r / p(1−p) − (t − θ)/v₀',
            'info = w·r² / p(1−p) + 1/v₀',
            't  ← t + clip(grad/info, ±0.60)',
            'θ ← t,   v ← 1 / (1/v₀ + w·r²/p(1−p))'), 'flex:1'),
        box('In words', steps([
            'θ is the student’s ability on the skill, v how unsure we are, b the question’s difficulty.',
            'c is the chance of a lucky guess: 1/options for MCQ, 0.10 multi-select, 0.02 otherwise.',
            'Each answer pulls θ toward what it shows; a hint makes the pull weaker.',
            'A new skill starts at the student’s ability elsewhere, not at zero.']), 'flex:1.4')
        + statrow([('0.4291', 'log loss on 299,566 real answers'), ('0.804', 'AUC'), ('0.017', 'calibration error')], h=200, size=56)))

    ap('Plux aims each practice question at a 70% chance, and each review at 90%.', two(
        box('The maths', M(
            'practice:  target 0.70, band ± 0.20',
            '  in band   → fewest answers, then |p − 0.70|',
            '  none      → |p − 0.70|, then most information',
            '  I = ((1 − c)·q·(1 − q))² / (p·(1 − p))',
            '',
            'review:    target 0.90, band ± 0.08',
            '  fresh in band → in band → closest',
            '',
            'order: review re-check → due review',
            '       → proof check → practice'), 'flex:1'),
        box('In words', steps([
            'Seven in ten is hard enough to learn from and easy enough to keep going.',
            'Inside the band, Plux picks the least-answered question, so new questions get calibrated.',
            'Unseen questions come first; the proof check is always a question the student has never seen.',
            'A review tests memory, not the edge of ability: a 70% question fails 3 in 10 even for someone who remembers.']), 'flex:1')))

    ap('Question difficulty starts as a teacher’s rating and is re-estimated every night from clean answers.', two(
        box('The maths', M(
            'start:  b₀ = (rating − 5.5) / 1.5        about −3 … +3',
            '',
            'nightly, 5 Newton steps, prior N(b₀, 4.0):',
            'a_eff = 1 / √(1 + π·v_student / 8)',
            'P     = c + (1 − c)·σ(a_eff·(θ − b))',
            'b ← b + (g − (b − b₀)/4.0) / (1/4.0 + info)',
            '|b − b₀| ≤ 3.0 per night',
            '',
            'calibrated after 3 answers',
            'anchor: shift all calibrated b so mean(b − b₀) = 0'), 'flex:1'),
        box('In words', steps([
            'Only clean answers count: first time seen, first try, no hint, not a fast guess.',
            'Each answer is weighed by how sure we were of that student’s ability.',
            'Anchoring the whole bank keeps the scale fixed while each question keeps what it learned.']), 'flex:1')
        + tile(table(['Answers per question', 'Error on new questions'], [
            ['0–9', '0.5449'], ['10–29', '0.4627'], ['100–299', '0.4508'], ['300+', '0.4256']], right=(1,)),
            'glass', 'flex:1;padding:22px 28px')))

    ap('Each answer counts by how it was answered, not only whether it was right.', two(
        tile(table(['Answer', 'Credit y', 'Weight w'], [
            ['Wrong', '0', '1'],
            ['Solution revealed', '0', '0.5'],
            ['Right, first try, no help', '1', '1'],
            ['Each hint before answering', '× 0.7 (worked step counts twice)', ''],
            ['Each extra attempt', '× 0.5 (× 0.85 for code and long answers)', ''],
            ['A lesson opened since the last answer', '× 0.8', ''],
            ['Answer changed before submitting', '× 0.85', ''],
            ['Slower than 2× the expected time', '× 0.85', ''],
            ['Fast MCQ right (under 0.2× expected)', '', '× 0.5'],
            ['A question seen before', '', '× 0.5'],
            ['Second miss in a row', '', '× 1.25'],
        ]), 'glass', 'flex:1;padding:26px 32px'),
        box('Why', steps([
            'Credit says how much the answer shows; weight says how much to trust it.',
            'On algebra tutor logs, using every signal cut badges that didn’t hold up from 10.3% to 4.8%.',
            'Right/wrong alone is what most tutors use.']), 'flex:1'), lf=1.6))

    ap('The proof rule keeps a full belief over ability and needs a fresh, unaided check.', two(
        box('The maths', M(
            'belief: 221 points, θ ∈ [−5, 6], prior N(0, 1.5²)',
            'post(θ) ∝ post(θ) · P(θ)^(w·y) · (1 − P(θ))^(w·(1−y))',
            'P(θ)    = c + (1 − c)·σ(θ − b)',
            'forget: f = 0.5^(days/30),  post ← f·post + (1 − f)·prior',
            '',
            'mastery = P(θ ≥ b_ref + ln(0.7/0.3))',
            '        = chance the student clears 70% on a typical question',
            '',
            'Proven:   mastery ≥ 0.80',
            '          + 2 clean passes from 2 question families',
            '          + 1 fresh unaided confirmation',
            'Advanced: mastery at the hard band ≥ 0.90',
            '          + 2 hard passes, 1 of them timed'), 'flex:1'),
        tile(table(['Real students', 'Held up', 'Didn’t'], [
            ['Databases, proof rule', '0.899', '3.3%'],
            ['Databases, finished the work', '0.711', '7.1%'],
            ['Algebra tutor, proof rule', '0.902', '4.8%'],
            ['Algebra tutor, finished', '0.815', '14.1%'],
            ['Programming, proof rule', '0.709', '23.4%'],
            ['Programming, finished', '0.576', '37.0%'],
        ], us=[0, 2, 4], right=(1, 2)), 'glass', 'flex:1;padding:24px 30px')
        + '<div class="note faint">Held up: share right on the next three new questions after the proof.</div>'))

    ap('The memory model blends a fast and a slow memory to time each review.', two(
        box('The maths', M(
            'card = slow memory S, fast memory S_f, difficulty D',
            '',
            'R(t) = (w₁·r₁ + w₂·r₂) / (w₁ + w₂)',
            'r₂   = (1 + k₂·t)^(−d₂),  k₂ ∝ e^((D−5)(w₃₂−0.3)) / S',
            'r₁   = same shape on S_f',
            'w₁   = w₂₇·S_f^(−w₂₉),   w₂ = w₂₈·S^(w₃₀)·e^((D−5)(w₃₁−0.5))',
            '',
            'pass: S′ = S·(1 + e^(w₀−1.5)(11 − D)·S^(−w₁)(e^((1−R)w₂) − 1))',
            'fail: S′ = min(S, w₃((S + 1)^(w₄) − 1)·e^((1−R)w₅))',
            'D′   = 0.01·D₀ + 0.99·(D − w₆(g − 3)(10 − D)/9)',
            '',
            'next review: when R falls to 0.90 (at least 1 day)'), 'flex:1.3'),
        box('In words', steps([
            'FSRS-7, 34 weights, checked line by line against the reference.',
            'Every answer updates the card, same-day ones included.',
            'Wrong is Again, right with a hint or slow is Hard, else Good.',
            'The card starts when the skill is proven.']), 'flex:1')
        + statrow([('0.5508', 'our setup, log loss on 12,345 real reviews'), ('0.5996', 'standard FSRS-6'), ('0.6450', 'old fixed steps')], h=210, size=52)))

    ap('Two strikes before a lapse, and a nightly refit that must pass three checks.', two(
        box('Two strikes', steps([
            'A failed due review moves the skill to “at risk”.',
            'One fresh re-check, aimed at a 90% chance.',
            'Pass: retained. Fail: lapsed, back to practice, belief reset, card kept.']), 'flex:1')
        + box('Nightly refit', M(
            'p = 0.25 + 0.70·R        log loss on later-day reviews',
            '25% of students held out by hash',
            'coordinate descent on 31 weights, steps 50%, 25%, 10%',
            'pulled toward the standard weights'), 'flex:1'),
        box('Ships only if all three hold', table(['Check', 'Bar'], [
            ['Reviews to learn from', '≥ 1,000'],
            ['Better on held-out students', '≥ 0.002 log loss'],
            ['Still forgets: R(1 day) − R(30 days)', '≥ 0.05'],
        ], right=(1,)), 'flex:1')
        + '<div class="note">On public data the tuned weights scored better (0.513 vs 0.544) but forgot only 0.023 in a month, so the guard refused them.</div>'))

    ap('Fast guesses and stuck streaks are caught by two simple rules.', two(
        box('Fast guess', M(
            'limit = max(2 s, 0.15 × expected time)',
            'guess = time < limit  and  (wrong  or  c ≥ 0.10)',
            '→ moves neither ability nor difficulty'), 'flex:1')
        + statrow([('2.6%', 'of 5.85 million first tries flagged'), ('17.0%', 'right when flagged'), ('70.2%', 'right otherwise')], h=200, size=50),
        box('Stuck', M(
            'stuck = answers this episode ≥ 5',
            '    and  ≤ 1 of the last 4 right first time',
            '    and  mastery rose < 0.05 across those 4'), 'flex:1')
        + box('Next skill', steps([
            'Due reviews first.',
            'Then the first unproven skill whose prerequisites are proven or score at least 0.60.',
            'Stuck is a flag only: moving the student on cost proofs in the simulator.']), 'flex:1')))

    ap('A new skill starts from what the student already shows elsewhere.', two(
        box('Transcript start', M(
            'r = θ − b_ref,  population N(0, 1)',
            '',
            'grade:  z = clip((g − 0.70)/0.15, ±2.5)',
            '        m = 0.5·z,  v = 1 − 0.5²',
            'passed core course: ρ = 0.9 × 0.5',
            'tested prerequisite: ρ 0.6 down, 0.2 up',
            '',
            'P  = 1 + Σ (1/vᵢ − 1)',
            'r₀ = Σ (mᵢ/vᵢ) / P',
            'v₀ = max(1/P, 0.35)'), 'flex:1'),
        box('Within the loop', M(
            'θ_skill(start) = θ_learner,   v = 0.5',
            'θ_learner ← θ_learner + max(0.1, 1/√(n+1))·(y − p)'), '')
        + box('In words', steps([
            'Each source is a pull with its own strength; surer sources pull harder.',
            'No source is ever surer than one strong test (floor 0.35).',
            'Nothing here can make a skill proven: only its own answers can.']), 'flex:1')
        + '<div class="note">Real data: models that start from the student’s ability score 0.4285 to 0.4306; cold starts 0.438 to 0.439.</div>'))

    # ── tried ───────────────────────────────────────────────────────────────
    ap('Thirteen predictors on 1,261 real students: starting from the student’s own ability is what wins.', tile(table(
        ['Model', 'Log loss', 'AUC', 'Verdict'], [
            ['Fast-K Elo, from the student’s ability', '0.4285', '0.803', 'Tied; no uncertainty estimate'],
            ['1PL IRT, exact grid, from the student’s ability', '0.4287', '0.804', 'Tied; slower'],
            ['1PL IRT, Laplace, from the student’s ability (ships)', '0.4291', '0.804', 'Ships'],
            ['LKT, refitted on this data', '0.4306', '0.800', 'Close; the fallback'],
            ['Fast-K Elo, cold start (our old opener)', '0.4382', '0.791', 'Replaced'],
            ['PFA', '0.4387', '0.789', 'Cold start'],
            ['1PL IRT grid, cold start', '0.4390', '0.792', 'Cold start'],
            ['1PL IRT Laplace, cold start', '0.4394', '0.792', 'Cold start'],
            ['LKT with another dataset’s weights (shipped before)', '0.4402', '0.796', 'Replaced; worst calibrated'],
            ['LKT, then hand over to IRT', '0.4402', '0.796', 'Fired on 14 of 299,566; removed'],
            ['Question difficulty only', '0.4443', '0.783', 'Reference'],
            ['BKT, fitted', '0.5279', '0.605', 'Barely beats flat'],
            ['Flat pass rate', '0.5395', '0.493', 'Reference'],
        ], us=2, right=(1, 2)), 'glass dense', 'flex:1;padding:16px 32px'))

    ap('The predictors we compared, one line of maths each.', tile(table(['Model', 'Maths'], [
        ['BKT', 'p = K(1 − slip) + (1 − K)·guess;  K ← posterior + (1 − posterior)·learn'],
        ['PFA', 'p = σ(β₀ + β_b·b + β_w·ln(1 + wins) + β_f·ln(1 + fails))'],
        ['LKT', 'PFA + recency trace (trace ← 0.7·trace + 2y − 1) + the learner’s own wins, fails, trace'],
        ['Fast-K Elo', 'R ← R + max(0.2, 1/√(n + 1))·(y − p),  p = c + (1 − c)·σ(R − b)'],
        ['1PL IRT, grid', '41 points on [−4, 4]; multiply each by p or 1 − p, renormalise'],
        ['1PL IRT, Laplace', 'Gaussian belief, Newton update (the shipped ability model)'],
        ['Hand-over', 'LKT until IRT variance ≤ v and ≥ n calibrated clean answers, then IRT'],
        ['Blend', 'p = w·p_LKT + (1 − w)·p_grid,  w chosen on development data'],
        ['Gated', 'grid IRT if its variance ≤ τ, else LKT'],
        ['Information-gain picker', 'I = H(E[p]) − Σ mass·H(p): ask what most narrows the belief'],
    ]), 'glass', 'flex:1;padding:22px 32px'))

    ap('Handing over from one model to another never beat the ability model from the start.', two(
        tile(table(['Tried', 'Result'], [
            ['Hand over at variance 0.6', '1.9% handed over, 0.4399'],
            ['Hand over at variance 0.7', '9.0% handed over, 0.4395'],
            ['Hand over at variance 0.8', '16.5% handed over, 0.4389'],
            ['Ability model from the first answer', '0.4291'],
            ['LKT → IRT, PFA → IRT, 186-student course', 'Brier 0.1985, 0.1989; no reliable gain'],
            ['Blend, gated, simulated', 'Within noise of a fixed order'],
            ['Information-gain picker, simulated', '47.5% vs 47.6% for a fixed order'],
        ], us=3, right=(1,)), 'glass', 'flex:1;padding:24px 30px'),
        box('A bug that flipped the ranking', steps([
            'On two-skill questions, the second prediction could see the answer.',
            'With the leak, the old model looked better: 0.4224 vs 0.4280.',
            'Fixed: 0.4402 vs 0.4291. A test now pins it.']), 'flex:1')
        + box('Simulated, four engines, 384 cases', table(['Engine', 'Final accuracy'], [
            ['IRT + FSRS', '75.42%'], ['Old engine + ladder', '73.87%'], ['LKT opening', '69.07%'], ['Unified loop', '68.69%']], right=(1,)), 'flex:1')))

    ap('Six ways to learn question difficulty; anchoring the whole bank fixed a bug.', two(
        tile(table(['Method', 'Error on new questions'], [
            ['Teacher rating, never re-estimated', '0.545'],
            ['Anchor only tonight’s questions (old code)', '0.4747'],
            ['Shifted starting values, old anchor', '0.4725'],
            ['Anchor the whole bank (ships)', '0.4378'],
            ['No anchor', '0.4342'],
            ['True difficulty, for reference', '0.4292'],
        ], us=3, right=(1,)), 'glass', 'flex:1;padding:24px 30px')
        + '<div class="note">With tuned settings: anchored 0.4239, no anchor 0.4190. We anchor so the scale can’t drift as the bank grows.</div>',
        box('Also tried', table(['Method', 'Result'], [
            ['Shrunk pass rate, b = −logit((s + 10)/(n + 20))', 'Brier 0.2024'],
            ['Joint 1PL MAP, anchored', '0.2019'],
            ['3PL MAP, grid + golden section', '0.2085'],
            ['Feature prior for brand-new questions', '0.1426 vs 0.1669 neutral'],
            ['Background re-fit, simulated', 'RMSE 0.839 → 0.281'],
        ], right=(1,)), 'flex:1')))

    ap('The old score rule: one Elo score that moved fast early and slowed down later.', two(
        box('The maths', M(
            'b    = 0.5·(rating − 5.5)',
            'K_n  = 2.0 / (1 + 0.1·n_eff)',
            'θ   ← clip(θ + K_n·w·(y − σ(θ − b)), ±8)',
            'forget: θ ← θ·2^(−days/30)',
            'score = σ(θ)',
            '',
            'credit: nudge 0.5, worked step 0.25,',
            '        retry 0.5, slow × 0.7',
            'ready: score ≥ 0.75 and ≥ 3 real answers',
            '       + same 2 clean passes and fresh check'), 'flex:1'),
        box('Why it was replaced', steps([
            'A single number can’t say how unsure it is.',
            'On real data it held up less: 0.860 vs 0.899, and 7.6% vs 3.3% didn’t hold up.',
            'Simulated, it gave fewer wrong badges (1.9% vs 6.0%) but caught fewer masters (90.6% vs 93.2%).']), 'flex:1')))

    ap('Seventeen ways to decide “proven”, on 1,261 real students: ours holds up best.', tile(table(
        ['Rule', 'Held up', 'Didn’t', 'Coverage'], [
            ['Proof rule: Bayesian 0.80, every signal (ships)', '0.899', '3.3%', '34.1%'],
            ['Same at 0.90', '0.895', '3.0%', '22.3%'],
            ['Same, right/wrong and difficulty only', '0.892', '4.0%', ''],
            ['S1: Beta score on weighted credit', '0.883', '5.5%', '23.6%'],
            ['LKT predicts ≥ 0.80', '0.879', '4.2%', '6.7%'],
            ['S4: grid 1PL score', '0.870', '6.3%', '38.3%'],
            ['S2 Elo score, default bar', '0.869', '6.9%', '39.1%'],
            ['Old score rule (S2, bar 0.75)', '0.860', '7.6%', '44.6%'],
            ['BKT P(known) ≥ 0.95', '0.855', '6.8%', '23.7%'],
            ['Elo on clean answers ≥ 1.5', '0.852', '6.1%', '6.7%'],
            ['S3: BKT score', '0.849', '8.9%', '49.7%'],
            ['3 clean right, 3 different questions', '0.845', '7.8%', '74.6%'],
            ['3 right in a row', '0.844', '7.9%', '75.6%'],
            ['S2, bar 0.85', '0.836', '8.5%', '6.3%'],
            ['SPRT on 1PL', '0.818', '11.4%', '17.8%'],
            ['Bayes grid 1PL, P(θ > logit 0.8) ≥ 0.8', '0.817', '5.9%', '4.4%'],
            ['Finished the work', '0.711', '7.1%', '87.9%'],
        ], us=0, right=(1, 2, 3)), 'glass dense', 'flex:1;padding:18px 32px'))

    # ── how "about 90%" (slides [[S:Plux updates one plan]] and [[S:Plux’s north star]]) is calculated ─────────────────────
    ap('How “about 90%” is calculated: share right on the next three new questions after a badge.', tile(
        '<div class="label">Slides [[S:Plux updates one plan]] and [[S:Plux’s north star]] say “about 90% right on questions they’d never seen”. It is 0.899 [0.895, 0.904] here.</div>' + table(
            ['Step', 'What we did'], [
                ['1 · Data', 'One public databases course (DBE-KT22): 1,261 students, 212 questions, first tries only. Logs replayed answer by answer; not our users'],
                ['2 · Badge', 'Plux’s rule replayed on every (student, skill) stream: belief 0.80 or more, two clean passes on two questions, then one fresh question alone. 9,839 badges'],
                ['3 · After', 'Take the student’s next 3 answers on that skill to questions they had not seen before'],
                ['4 · Score', 'Share of those answers that were right, over all badges: 0.899. Students not yet proven at the same point: 0.758, so the badge adds +0.141'],
                ['5 · No leaks', '5 folds by student: question difficulty comes only from the other folds’ students'],
                ['6 · How sure', '95% interval [0.895, 0.904], from resampling whole students. “Finished the work”: 0.711 [0.684, 0.737]']])
        + '<div class="note" style="margin-top:18px"><b>What it doesn’t show.</b> The badge was given on 34.1% of streams (it is strict), against 87.9% for “finished the work”. '
          'These students barely forget, so the next three answers come soon after. On the first programming course the same score is 0.709, not 0.9, and 23.4% of badges broke ([[A:Our proof rule against]]).</div>',
        'glass', 'flex:1;padding:26px 34px'))

    ap('Simulated: twenty proof gates in a toy world, and none was safe enough to ship.', two(
        tile(table(['Gate', 'Rule', 'Proofs', 'False'], [
            ['4 of last 5', 'count of rights ≥ 4', '162', '77.8%'],
            ['Streak of 4', 'last 4 right', '120', '73.3%'],
            ['Elo', 'R ← R + k(y − p) ≥ 1', '139', '77.0%'],
            ['Guess-aware Elo', 'p with a guess floor', '71', '64.8%'],
            ['Parallel Elo', 'odd answers prove, even pick', '41', '65.9%'],
            ['Conservative Elo', 'R − 1.96/√precision ≥ 1', '6', '50.0%'],
            ['Two-state Bayes', 'logit(prior) + s·ln((1−slip)/guess) + f·ln(slip/(1−guess))', '80', '71.2%'],
            ['Beta-binomial', 'P(p ≥ cut | Beta(a + s, b + f))', '15', '60.0%'],
            ['Wilson bound', 'lower 95% bound ≥ cut', '18', '50.0%'],
            ['Bernoulli e-process', 'betting martingale', '1', '100%'],
        ], right=(2, 3)), 'glass', 'flex:1;padding:20px 28px'),
        box('Gave no proofs at all', '<div class="note">Grid 3PL posterior ≥ 0.95 · SPRT · mixture e-process · Hoeffding sequence · sequential GLR · uncertain-difficulty IRT · selective-risk threshold</div>', 'flex:none')
        + box('A second toy world', table(['Gate', 'Proofs', 'False'], [
            ['DINA, two skills', '147', '91.8%'], ['Glicko-style', '2', '50%'], ['Urnings', '110', '89.1%']], right=(1, 2)), 'flex:none')
        + '<div class="note">“False” = proofs given to simulated non-masters. None met a 5% safety bar, so the real-data table decided the rule.</div>', lf=1.7))

    ap('Simulated: in a closed loop, every gate without a running score gave too many false proofs.', two(
        tile(table(['Gate', 'Certified', 'False proofs'], [
            ['2 clean of 2, different families', '97.8%', '65.9%'],
            ['3 clean of 3, different families', '85.1%', '55.0%'],
            ['Bayes grid 1PL, 80% sure', '38.2%', '30.9%'],
            ['Same, with a guess floor', '26.1%', '27.2%'],
            ['Same, 90% sure', '1.5%', '7.1%'],
            ['Elo on clean answers', '31.3%', '27.2%'],
            ['SPRT on 1PL', '20.8%', '23.8%'],
            ['Second engine’s rule, as built', '28.5%', '9.5%'],
        ], right=(1, 2)), 'glass', 'flex:1;padding:24px 30px'),
        box('What it taught us', steps([
            'Simulated learners whose skill fades unless it’s durable; mastery means a true success rate of at least 0.80.',
            'None reached the 5% target at a useful coverage.',
            'So the loop moved to a running score plus one fresh, unaided confirmation, and then to the Bayesian proof rule.']), 'flex:1')))

    ap('Review schedulers we tried: the fixed ladder came last on real data.', two(
        tile(table(['Scheduler', 'Log loss'], [
            ['FSRS-7 tuned here (refused by the guard)', '0.5250'],
            ['FSRS-7 standard, every answer (ships)', '0.5508'],
            ['FSRS-6, all weights fitted, every answer', '0.5598'],
            ['FSRS-6, 9 weights fitted (old nightly fit)', '0.5680'],
            ['FSRS-7 standard, later days only', '0.5687'],
            ['FSRS-6 standard, every answer', '0.5811'],
            ['FSRS-6 standard', '0.5996'],
            ['Fixed ladder 1, 3, 7, 14, 30, 60, 120 days', '0.6450'],
            ['Flat guess, for reference', '0.5442'],
        ], us=1, right=(1,)), 'glass', 'flex:1;padding:22px 30px')
        + '<div class="note">12,345 later-day reviews, 1,261 students. These students barely forget, so a flat guess is hard to beat.</div>',
        box('Other schedulers', table(['Tried', 'Maths', 'Result'], [
            ['Leitner', 'box + 1 on pass, 0 on fail', 'toy 37.0%'],
            ['SM-2', 'ease 2.5; pass: 1, 6, × ease', 'toy 36.6%'],
            ['Half-life regression', 'p = 2^(−t/h), log₂h = β·x', 'Brier 0.2626'],
            ['Time-logistic', 'p = σ(β·x)', 'Brier 0.1973'],
            ['Multi-scale counts', '+ counts in 1, 7, 30-day windows', 'Brier 0.1765'],
        ], right=(2,)), 'flex:1')
        + '<div class="note">Toy results are simulated. Brier figures are real repeat scores from maths homework logs. On language-app review traces (log loss): FSRS-6 fitted 0.349, standard 0.371, fixed ladder 0.385, half-life regression 0.541.</div>'))

    ap('Simulated: four ways to spot a stuck student, and the one we kept.', two(
        tile(table(['Detector', 'Rule', 'Lead', 'False alarms'], [
            ['Two of three', '2 of the last 3 wrong', '2.3', '18.0'],
            ['No streak in 10', 'no 3 right in a row in 10 tries', '6.9', '7.1'],
            ['Wheel-spin', '≥ 10 tries, never 3 in a row, whole history', '8.9', '0.71'],
            ['Learned', 'logistic on accuracy, hints, best run', '13.9', '0.50'],
        ], right=(2, 3)), 'glass', 'flex:1;padding:24px 30px')
        + '<div class="note">Lead: answers before the student fell behind. False alarms per 100. Simulated learners, 3 seeds.</div>',
        box('What ships instead', M(
            'answers this episode ≥ 5',
            'and ≤ 1 of the last 4 right',
            'and mastery rose < 0.05'), '')
        + box('Why', steps([
            'It uses the mastery belief, so a slow climb isn’t called stuck.',
            'It only flags; the student isn’t moved on.']), 'flex:1')))

    ap('Our first two engines, in maths, and how they compared in simulation.', two(
        box('First engine', M(
            'belief: mastered or not, Beta emissions',
            '  mastered Beta(8.0, 1.8), not Beta(2.2, 4.2)',
            '  transit 0.15, evidence κ = clip(w/3, 0.25, 1.5)',
            'ability: θ ← θ + 0.4·(y − σ(θ + d))',
            'proven: 3 checks, 2 different passes,',
            '        latest not a miss, P(mastered) ≥ 0.85',
            'reviews: fixed ladder',
            'repair: f(r) = σ(logit P + 2·Σ e^(−0.7·d_k)(r_k − r0_k))'), 'flex:1'),
        box('Second engine', M(
            'belief: 3PL IRT, Gaussian, widened by forgetting',
            'reviews: FSRS-6',
            'proven: cautious mastery ≥ 0.81',
            '        + 3 different passed items, last not a miss',
            'diagnostic: most Fisher information,',
            '            12 questions, 10 minutes'), 'flex:1')
        + box('Simulated, 384 cases', table(['', 'Second', 'First'], [
            ['Final accuracy', '63.39%', '61.62%'], ['Mastery error', '0.131', '0.184'],
            ['False proofs', '50.57%', '48.18%'], ['Study minutes', '1,241', '893']], right=(1, 2)), 'flex:1')))

    ap('Simulated learners we test against, and what they can’t prove.', two(
        box('The learners', M(
            'dual trace: conceptual + activation strength',
            'P(right) = σ(5.5·(0.76·conc + 0.24·act',
            '                 + hint and retry boosts − demand))',
            'demand   = 0.08 + 0.82·(rating − 1)/9',
            'decay    = exp(−(Δt/τ)^ν), down to a floor',
            '',
            'toy worlds: continuous, competency, memoriser, no-learning',
            'memory (1 + rate·gap)^(−0.7)',
            'gain   0.14·(1 − s)·(0.35 + 0.65·prereq)'), 'flex:1'),
        box('What they are for', steps([
            'Policy questions real logs can’t answer: what if we had picked a different question?',
            'Every number from them is labelled simulated.',
            'They don’t show learning or mastery; only real students with an independent test can.']), 'flex:1')))

    # ── coursework / goal split ─────────────────────────────────────────────
    ap('How a week is split between coursework and the goal.', two(
        box('The rule, for each day', M(
            'share = start + standing + CPI gap + SPI drop',
            '        + weak course skills + your preset',
            '',
            'start     60%   (25% in the mid-semester break)',
            'exams    +20    pre-exam or project week +10',
            'standing +17 in recovery, +6 protected growth',
            'CPI gap  +10 per point below target, at most 15',
            'SPI drop  +5 per point below CPI, at most 8',
            'weak     0.40 × mean( fresh × max(0, 0.75 − mastery) )',
            '         × skills seen / skills mapped',
            'fresh    = max(0, 1 − days old / 56)',
            'preset   Protect CPI +15, Goal Sprint −15',
            'then keep the share between 15% and 95%'), 'flex:1'),
        box('The guards', steps([
            'The week’s coursework minutes are the day-weighted average of the daily shares.',
            'A day with no courses gives all its time to the goal.',
            'A minor with academic focus keeps at least 65% on coursework.',
            'Goal Sprint is locked in exam or revision weeks, with a backlog, with CPI unknown, under 5.5 or under target, or with that minor focus.',
            'Recovery: CPI under 5, a first-year backlog or two active ones. These weights are our design choice, not fitted to data.']), 'flex:1')))

    # ── four real datasets ──────────────────────────────────────────────────
    ap('Our proof rule against “finished the work”, on four public datasets.', tile(
        '<div class="label">Proofs that look false · then the share of students’ skills the rule could prove</div>' + table(
            ['Dataset', 'Our rule', 'Finished the work', '3 right in a row', 'BKT at 0.95'], [
                ['Databases course, 1,261 students', '3.3% · 34%', '7.1% · 88%', '7.9% · 76%', '6.8% · 24%'],
                ['School algebra tutor, 342', '4.8% · 59%', '14.1% · 64%', '8.1% · 93%', '3.8% · 54%'],
                ['First programming course, 748', '23.4% · 58%', '37.0% · 61%', '28.9% · 75%', '17.9% · 35%'],
                ['English test prep, 509', '10.4% · 7%', '21.9% · 85%', '19.1% · 71%', '10.7% · 10%']], right=(1, 2, 3, 4))
        + '<div class="note" style="margin-top:22px">“Looks false”: after the proof, the student got under half of the next 3 new questions right. '
          'We beat “finished the work” on all four. BKT had fewer of these on two. Replayed logs, not our students. '
          'Slide [[S:Plux’s proof predicts]] calls these “badges that broke”. “Finished the work” means answering as many questions as the median student did.</div>', 'glass', 'flex:1;padding:28px 34px'))

    # ── the later graded test (slide [[S:Plux’s proof predicts]], top chart) ─────────────────────────
    ap('On the programming course’s own topic tests, our score ranks students best of four rules.', tile(
        '<div class="label">First programming course · 748 students · 3,491 student-topic pairs · pass = 70% or more on the class’s topic test</div>' + table(
            ['Name on slide [[S:Plux’s proof predicts]]', 'What the rule is', 'Ranks who passes', 'False proofs on the test', 'Pairs proven'], [
                ['Textbook rule', 'BKT, proven at P(known) 0.95 or more', '0.554', '17.1%', '33.5%'],
                ['70% right after 3 answers', 'The brief’s example bar: 70% right, at least 3 answers', '0.558', '18.4%', '51.4%'],
                ['Our first rule', 'The old score rule (Elo, bar 0.75)', '0.571', '17.8%', '49.5%'],
                ['Plux proof (ships)', 'Full belief on every signal, bar 0.80', '0.636', '16.5%', '55.8%'],
                ['Finished the work', 'As many answers as the median student', 'no score', '14.9%', '58.0%'],
                ['Plux, right/wrong only', 'Same belief, without attempts and time', '0.696', '17.6%', '84.2%']], right=(2, 3, 4))
        + '<div class="note" style="margin-top:22px"><b>Ranks who passes</b> is the ROC AUC within each topic (method on the next slide): take one student who passed that topic’s test and one who didn’t; '
          'how often does the score at the end of practice put the passer higher? 0.50 is a coin flip. The test is the class’s own graded test, taken after the practice.</div>'
        + '<div class="note" style="margin-top:14px"><b>What it doesn’t show.</b> The right/wrong-only version ranks better, but it proves 84% of pairs and its proofs break more often on the next three questions (32.1% against 23.4%), so we ship the full rule. '
          'On pass or fail, “finished the work” made fewer false proofs on this test (14.9% against 16.5%). Our win here is ranking, not pass or fail. Replayed logs from a public course, four semesters.</div>',
        'glass', 'flex:1;padding:28px 34px'))

    # ── how slide [[S:Plux’s proof predicts]]'s numbers are calculated ───────────────────────────────
    ap('How slide [[S:Plux’s proof predicts]]’s numbers are calculated: ROC AUC within each topic, and badges that broke.', tile(
        '<div class="label">Top chart: ROC AUC of each rule’s score against the later test (0.554, 0.558, 0.571, 0.636)</div>' + table(
            ['Step', 'What we did'], [
                ['1 · Data', 'First programming course, 4 semesters, 30 classes. 748 students who practised and sat a topic test: 3,491 (student, topic) pairs'],
                ['2 · Practice', 'Homework on topic n before that class’s topic test n, earliest try per exercise, replayed answer by answer'],
                ['3 · Score', 'Each rule’s score after the last practice answer. Plux: belief that the student beats a 70% chance on a typical question, Pr(θ ≥ b_ref + ln(0.7/0.3)). Textbook: BKT P(known). Our first rule: Elo score σ(θ − b). 70% rule: share right so far'],
                ['4 · Label', 'Passed = topic-test grade 7 of 10 or more'],
                ['5 · AUC', 'In each topic, every (passer, non-passer) pair counts 1 if the passer’s score is higher and ½ if tied. Sum over topics ÷ number of pairs. 0.50 = chance'],
                ['6 · No leaks', '5 folds by student: question difficulty and the BKT fit come only from the other folds’ students']])
        + '<div class="note" style="margin-top:18px">AUC = Σ<sub>topics</sub> Σ<sub>pass i, fail j</sub> ( [s<sub>i</sub> &gt; s<sub>j</sub>] + ½ [s<sub>i</sub> = s<sub>j</sub>] ) ÷ Σ<sub>topics</sub> (passers × non-passers). '
          'It ranks the score, not the badge: the badge adds two clean passes and a fresh check on top. No interval was computed for the AUCs.</div>'
        + '<div class="note" style="margin-top:14px"><b>Bottom chart, “badges that broke”</b> (3.3%, 4.8%, 23.4% against 7.1%, 14.1%, 37.0%): of the badges with at least 2 later answers, '
          'the share where under half of the next 3 answers on new questions were right. Plux’s badge: belief 0.80 or more, two clean passes on two questions, then one fresh question alone. '
          '“Finished the work”: as many answers as the median student (16 in the programming course). Same replay, every dataset.</div>',
        'glass', 'flex:1;padding:26px 34px'))

    # ── old loop against new, simulated ─────────────────────────────────────
    ap('Old loop against the new one, both on the old score rule: as safe, with fewer questions.', tile(
        '<div class="label">Simulated: 200 scored learners, 30 days</div>' + table(['Measure', 'Old loop', 'New loop'], [
            ['False proofs (lower is better)', '2.0%', '2.1%'],
            ['Real masters it caught', '89.8%', '90.3%'],
            ['Questions to a proof, mean', '11.2', '10.7'],
            ['Skills proven per learner', '2.44', '2.56'],
            ['Questions per learner', '155.9', '135.5'],
            ['Reviews per proven skill', '3.94', '5.26'],
            ['Proofs lost again', '74', '35'],
        ], right=(1, 2))
        + '<div class="note" style="margin-top:22px">The false-proof ranges overlap, so that row is a tie. The new loop asks for more reviews and loses fewer proofs. Both ran the old score rule. The proof rule that ships made more false proofs in simulation (6.0%), but fewer on real students’ answers (3.3% against 7.6%).</div>',
        'glass', 'flex:1;padding:28px 34px'))

    # ── provenance ──────────────────────────────────────────────────────────
    ap('Where our algorithm numbers come from, and what each can show.', tile(table(
        ['Source', 'What it measured', 'What it can’t show'], [
            ['DBE-KT22, one databases course', 'Predictor, review timing and proof rule, replayed', 'Long gaps: there was little forgetting'],
            ['CodeBench, a first programming course', 'Whether a proof matches a later course test', 'Anything outside programming'],
            ['KDD Cup 2010 algebra', 'Proofs on tutor logs with hints', 'Stops early for strong students'],
            ['EdNet, TOEIC English', 'Proofs on test-prep logs', 'STEM subjects; no separate test'],
            ['ASSISTments 2012-13', 'The fast-guess filter', 'Whether filtering helps anyone learn'],
            ['FORGET-SE, 186 students', 'A forgetting check', 'Its exam check was unusable'],
            ['Our simulator', 'Old loop against new, choices real logs can’t answer', 'Learning in real people'],
            ['Adobe’s 8 cases on 3 students', 'That a changed input changes the plan', 'Real students; all three are made up'],
        ], us=None), 'glass', 'flex:1;padding:28px 34px'))
