"""Original verbal aptitude questions.

Difficulty parts score concepts, steps, contextual inference, and comparison of
alternatives (each 1-4). Higher scores require more interacting constraints.
"""
from random import Random
from bank.common import write_items

FAMILY = 'gate_verbal'


def item(question, correct, wrong, skill, anchor, parts):
    return (question, correct, wrong, skill, anchor, parts)


# Each incorrect option has a specific explanation; anchors are original rules.
ITEMS = [
    item('Choose the grammatical sentence.', 'The list of repairs is on the desk.', [('The list of repairs are on the desk.', 'The singular subject list takes is.'), ('The list of repairs were on the desk.', 'The singular subject also conflicts with were.'), ('The list of repairs have on the desk.', 'Have lacks a matching past participle and agreement.')], 'sentence_construction_agreement', 'A singular head noun takes a singular verb, regardless of a following plural phrase.', (1,1,1,1)),
    item('Complete: Each of the parcels ___ a label.', 'has', [('have', 'Each is singular.'), ('are having', 'The subject is singular, and possession is not expressed this way here.'), ('were', 'A linking verb cannot take a label as its direct object.')], 'sentence_construction_agreement', 'Each is singular even before an of-phrase with a plural noun.', (1,1,1,2)),
    item('Complete: Neither the assistants nor the manager ___ available.', 'is', [('are', 'The nearest subject manager is singular.'), ('were', 'The nearest subject is singular and the sentence is present.'), ('have', 'Have cannot link the subject to available.')], 'sentence_construction_agreement', 'With neither/nor, agreement commonly follows the nearer subject.', (1,1,2,2)),
    item('Choose the sentence with correct article use.', 'She waited for an hour outside the lab.', [('She waited for a hour outside the lab.', 'Hour begins with a vowel sound.'), ('She waited for an university tour.', 'University begins with a consonant sound.'), ('She waited for a hour at an university.', 'Both articles conflict with their following sounds.')], 'sentence_construction_agreement', 'Choose a or an by the following sound, not the written initial.', (1,2,2,2)),
    item('Complete: The committee, together with its advisers, ___ revised the proposal.', 'has', [('have', 'The parenthetical phrase does not change the singular head.'), ('were', 'Were does not form this present perfect.'), ('are', 'Are does not form this present perfect.')], 'sentence_construction_agreement', 'A supplementary together-with phrase does not change the number of the subject.', (2,2,2,2)),
    item('Choose the standard sentence.', 'The results of the trial are consistent with the report.', [('The results of the trial is consistent with the report.', 'Results is plural.'), ('The results of the trial are consistent to the report.', 'The usual construction is consistent with.'), ('The results of the trial is consistent to the report.', 'Both agreement and preposition are wrong.')], 'sentence_construction_agreement', 'Agree with the head results and use the construction consistent with.', (2,2,2,3)),
    item('Complete: A number of the sensors ___ faulty, but the number of failed units ___ small.', 'are; is', [('is; are', 'The two phrases have opposite agreement patterns.'), ('is; is', 'A number of plural sensors takes a plural verb.'), ('are; are', 'The number is a singular quantity.')], 'sentence_construction_agreement', 'A number of plural things takes a plural verb; the number of them takes a singular verb.', (3,3,3,3)),
    item('Choose the sentence that preserves agreement and parallel structure.', 'The analyst reviews the data, checks the labels, and files the report.', [('The analyst review the data, checks the labels, and files the report.', 'Review disagrees with the singular subject.'), ('The analyst reviews the data, checking the labels, and files the report.', 'Checking breaks the parallel sequence of finite verbs.'), ('The analyst reviews the data, checks the labels, and filing the report.', 'Filing is not parallel to reviews and checks.')], 'sentence_construction_agreement', 'A singular subject takes matching finite verbs in a parallel series.', (3,3,4,4)),
    item('Complete: Yesterday the team ___ the prototype.', 'tested', [('tests', 'The explicit past time calls for past tense.'), ('will test', 'Will test describes a future event.'), ('has tested tomorrow', 'Tomorrow conflicts with yesterday.')], 'tenses', 'A completed action at a stated past time normally uses the simple past.', (1,1,1,1)),
    item('Complete: By the time the call began, the engineer ___ the file.', 'had sent', [('sends', 'The sending preceded a past event.'), ('will send', 'The sending is not future relative to the speaker.'), ('has sent tomorrow', 'Tomorrow conflicts with the past reference point.')], 'tenses', 'Past perfect locates an action before another past event.', (1,1,2,2)),
    item('Complete: She ___ here since April and still works here.', 'has worked', [('worked yesterday only', 'A single completed day conflicts with since April and still.'), ('will work', 'The sentence describes a period continuing to the present.'), ('had worked before April only', 'This ends before the stated continuing period.')], 'tenses', 'Present perfect can link an action beginning in the past to the present.', (2,2,2,2)),
    item('Complete: When the alarm rang, the technicians ___ the device.', 'were inspecting', [('will inspect', 'The event is located in the past.'), ('are inspecting tomorrow', 'The future time conflicts with the past alarm.'), ('had inspected next week', 'Next week is incompatible with this past perfect.')], 'tenses', 'Past progressive describes an action in progress at a past reference time.', (2,3,2,3)),
    item('Complete: By next Friday, the group ___ the first trial; the second will start afterward.', 'will have completed', [('has completed yesterday', 'Yesterday conflicts with the future deadline.'), ('had completed tomorrow', 'Past perfect cannot anchor the action to this future deadline.'), ('will complete last week', 'Last week conflicts with the future tense.')], 'tenses', 'Future perfect places completion before a future reference time.', (3,3,3,3)),
    item('Complete: If the sample had arrived earlier, the team ___ it before the instrument failed.', 'could have analysed', [('can analyse', 'The condition refers to an unreal past.'), ('will analyse', 'The outcome is counterfactual and earlier than a past failure.'), ('had analysed tomorrow', 'Tomorrow conflicts with the past counterfactual.')], 'tenses', 'A past counterfactual condition can pair had plus participle with could have plus participle.', (3,3,3,4)),
    item('Choose the passive equivalent of “The team sealed the box.”', 'The box was sealed by the team.', [('The box seals the team.', 'This reverses the action.'), ('The team was sealed by the box.', 'This reverses agent and recipient.'), ('The box will be sealed by the team.', 'This changes past to future.')], 'active_passive_voice', 'Move the object to subject position and preserve the past tense.', (1,1,1,1)),
    item('Choose the active equivalent of “The forms were checked by the clerk.”', 'The clerk checked the forms.', [('The forms checked the clerk.', 'The forms were acted upon.'), ('The clerk checks the forms tomorrow.', 'The time and tense have changed.'), ('The clerk was checked by the forms.', 'The agent and recipient are reversed.')], 'active_passive_voice', 'In the active form, the named agent becomes the subject and the tense is retained.', (1,1,2,2)),
    item('Choose the passive equivalent of “The lab is testing the samples.”', 'The samples are being tested by the lab.', [('The samples were tested by the lab.', 'This loses the present ongoing aspect.'), ('The lab is being tested by the samples.', 'This reverses the roles.'), ('The samples have been tested by the lab.', 'This changes the aspect to completed.')], 'active_passive_voice', 'Present progressive passive uses am/is/are being plus a past participle.', (2,2,2,2)),
    item('Choose the active equivalent of “The plan has been approved by the board.”', 'The board has approved the plan.', [('The board had approved the plan.', 'This shifts present perfect to past perfect.'), ('The plan has approved the board.', 'This reverses the roles.'), ('The board approves the plan tomorrow.', 'This changes the tense and time.')], 'active_passive_voice', 'Present perfect passive and active preserve has/have and the completed aspect.', (2,2,2,3)),
    item('Choose the passive equivalent of “The team must review every entry before release.”', 'Every entry must be reviewed by the team before release.', [('Every entry must review the team before release.', 'The agent and object are reversed.'), ('Every entry was reviewed by the team before release.', 'The modal requirement is lost.'), ('Every entry might be reviewed by the team after release.', 'Both modality and timing change.')], 'active_passive_voice', 'Keep the modal and time condition while moving the object into passive subject position.', (3,3,3,3)),
    item('Choose the active equivalent of “The samples should have been labelled by the assistant before dispatch.”', 'The assistant should have labelled the samples before dispatch.', [('The assistant labelled the samples after dispatch.', 'This loses the modal and reverses the time condition.'), ('The samples should have labelled the assistant before dispatch.', 'This reverses agent and object.'), ('The assistant must label the samples tomorrow.', 'This changes the modal and time reference.')], 'active_passive_voice', 'A perfect modal passive becomes modal plus have plus past participle in the active voice.', (3,3,3,4)),
]


def generate(seed=0):
    rng = Random(seed)
    offset = rng.randrange(4)
    result = []
    for index, (question, correct, wrong, skill, anchor, scores) in enumerate(ITEMS):
        choices = list(wrong)
        rng.shuffle(choices)
        key = (offset + index) % 4
        choices.insert(key, (correct, ''))
        parts = dict(zip(('concepts', 'length', 'insight', 'calculation'), scores))
        result.append(dict(id=f'g_{FAMILY}_{index+1:04}', family=FAMILY, format='mcq', question_text=question,
                           options=[x for x, _ in choices], answer='ABCD'[key], distractor_reasons=[why for _, why in choices],
                           solution=f'{correct} {anchor}', tests=[{'skill': skill, 'w': 1.0}],
                           source=dict(title='our own item', url='', licence='ours', quote=False, anchor=anchor, attribution='Funda'),
                           difficulty_parts=parts, difficulty_raw=sum(scores), checked_by='anchor'))
    return result


if __name__ == '__main__':
    print(write_items(FAMILY, generate()))
