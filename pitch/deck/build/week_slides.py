"""Appendix: how the weekly plan is built, end to end.

Four slides. build.py places them, with the two existing split slides, in one run after Adobe's cases:
overview → split rule → split example → topics → packing → days.
Facts come from the code on v2-final-demo, read 11 Dec:
experiments/core_loop_final/planner/weekly.py (_build, _targets, _study_blocks, _course_queues, _fit_study),
experiments/core_loop_final/planner/split_allocator.py, experiments/core_loop_final/engine.py (plan_week),
prototype/api/core_loop_planner.py (sync, fingerprint, replan_after_answer),
prototype/api/calendar_student.py (day_budgets, ramp_targets, adjust_week, allocate_sessions),
prototype/api/calendar_rules.py (day weights). The 93 and 45 items are Adobe's case 1 (slide "Adobe's 8 cases").
"""
import html as _h

TITLES = [
    'How a week is built, from the student’s facts to tonight’s step.',
    'Which topics come into the week, and in what order.',
    'Minutes fill in a fixed order, so required work is never squeezed.',
    'Each day gets a target, and blocks go into free windows in order.',
]


def M(*lines):
    return '<div class="math">' + '\n'.join(_h.escape(l) for l in lines) + '</div>'


def steps(items):
    return '<ol class="algo-steps">' + ''.join(f'<li>{i}</li>' for i in items) + '</ol>'


def build(ap, tile, table):
    def two(left, right, lf=1.25):
        return (f'<div class="row grow" style="gap:var(--gap)"><div class="col" style="flex:{lf};gap:var(--gap)">{left}</div>'
                f'<div class="col" style="flex:1;gap:var(--gap)">{right}</div></div>')

    def box(label, inner, style='flex:1'):
        return tile(f'<div class="label">{label}</div>{inner}', 'glass', style)

    # 1 · the whole pipeline
    ap(TITLES[0], two(
        box('Seven steps, every time', table(['', 'Step', 'What happens'], [
            ['1', 'Read the student', 'This semester’s courses from the semester plan, the main goal, weekly hours, CPI and SPI, dated exams and work, every skill’s state.'],
            ['2', 'Set the budget', 'Weekly hours × 60, minus what was already studied this week. A session is 25 minutes unless the student sets their own.'],
            ['3', 'Split it', 'Each day gets a coursework share; the rest goes to the goal (next two slides).'],
            ['4', 'Pick topics', 'Goal and course skills, prerequisites first. A skill waiting on an unproven prerequisite is held.'],
            ['5', 'Fill the minutes', 'Required work, due reviews, coursework, then the goal. A question is 5 minutes, a note 10.'],
            ['6', 'Lay it on days', 'Each day gets a target; blocks go into the student’s free windows in plan order.'],
            ['7', 'Save and show', 'Saved as a new version with what was added and removed. Today shows the first block for today.'],
        ]), 'flex:1;padding:28px 34px'),
        box('When the week is re-planned', steps([
            'After every graded answer, once per answer.',
            'When weekly hours, a day’s free time, the goal, grades or semester change, or the student picks a preset.',
            'On a new day. Same facts, same answers, same day: the saved plan comes back unchanged.',
            'Each build also previews the week under Protect CPI, Balanced and Goal Sprint, so the student can compare before switching.',
            'Adobe’s case 1, computer science student: 8 hours a week planned 93 items in 480 minutes. Cut to 4 hours, it planned 45 items in 240.',
        ])), lf=1.5))

    # 2 · which topics
    ap(TITLES[1], two(
        box('The topic list', M(
            'targets = goal skills, weighted 0.2, 0.4, 0.7 or 1.0',
            '        + this semester’s course skills',
            '        + every prerequisite not yet proven,',
            '          carrying the higher weight back',
            '',
            'held    = a target with a prerequisite not proven',
            '          (never planned; shown as waiting)',
            '',
            'order   1  reviews due, soonest first',
            '        2  prerequisites that unblock a held skill',
            '        3  the rest, highest goal weight first',
            '',
            'question  unseen by this student; a review',
            '          may repeat one. Picked by the core loop.')),
        box('What each topic becomes', table(['Block', 'When', 'Size'], [
            ['Review', 'The memory model says it is due', '5 min, aimed at 90%'],
            ['Proof check', 'Enough evidence to try for Proven', '5 min, fresh, alone'],
            ['Check', 'A prerequisite that unblocks a held skill', '5 min'],
            ['Practice', 'A ready topic', '5 min, aimed at 70%; up to 5 a week'],
            ['Lesson', 'No unseen question, but a note', '10 min note'],
            ['Not planned', 'No question and no note', 'listed as no material'],
        ]), 'flex:1;padding:28px 34px'), lf=1.1))

    # 3 · packing order
    ap(TITLES[2], two(
        box('The order minutes are given out', steps([
            'Work the student entered, nearest deadline first, cut into sessions.',
            'Exam preparation, from 10 days before a dated exam.',
            'Every review that is due.',
            'Optional work the student added, if it fits.',
            'Coursework, up to the coursework share. Courses take turns: each gets its first block, then the least-served course goes next. Inside a course, prerequisites first.',
            'Goal work with what is left, highest goal weight first. A course block over the course share that also serves the goal moves here, and counts once.',
            'Spare minutes: one more question per ready topic per round, up to 5 per topic.',
        ])),
        box('Checked on every build', steps([
            'Never over the budget.',
            'No block longer than one session.',
            'No held topic. The build stops rather than ship one.',
            'Nothing dropped silently: work that did not fit is listed with its reason and tried again at the next re-plan.',
            'Every week is marked comfortable, tight (under an hour spare) or overloaded.',
        ]))))

    # 4 · onto days
    ap(TITLES[3], two(
        box('Each day’s target', M(
            'day target = weekly minutes ÷ 7 × day weight',
            '',
            'normal 1.0     mid-semester break 1.2',
            'vacation 1.0   exam day or exam window 0.6',
            'events: light 0.9, medium 0.7, heavy 0.4',
            'holiday 0.3 (1.0 if the student opts in)',
            'classes over 2 h: −0.1 per extra hour,',
            '                  never below 0.3',
            'fest weekend: at most half its usual minutes',
            '',
            'exam ramp, 10 days before a dated exam:',
            '  goal time ×1 → ×0.5, course time ×1 → ×1.5',
            'in the exam window: no new goal topics,',
            '  revision of topics already practised',
            '3 days after: back to normal')),
        box('Placing the blocks', steps([
            'Blocks go in plan order, earliest day first, into the student’s free windows, around their classes. A block is never split.',
            'No free windows set yet: evening windows from 7 pm, sized from weekly hours.',
            'Planning midweek spreads the rest of the week over the days left. Lighter and busy days keep their caps.',
            'If a block does not fit, it and every block after it wait, in order, with the reason shown.',
            'Today shows one step: the first block placed today.',
            'These weights are our design choice, not fitted to data.',
        ])), lf=1.1))
