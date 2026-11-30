"""Accessibility MCQs, written against WCAG 2.2.

Difficulty: concepts counts the principles combined; length counts the decisions
needed; insight distinguishes recall from application; calculation is 2 for a
contrast calculation and 1 otherwise. Scores are not calibrated to users yet.
"""
import random

from bank.common import write_items

W3C = 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/'
BASE = 'https://www.w3.org/WAI/WCAG22/Understanding/'


def source(page, title, anchor):
    return dict(title=title, url=BASE + page + '.html', licence='W3C Document License 2023',
                quote=False, anchor=anchor, attribution=W3C)


def item(stem, correct, wrong, skill, page, title, anchor, concepts=1, length=1, insight=2):
    return dict(question_text=stem, choices=[(correct, '')] + wrong, tests=[dict(skill=skill, w=1.0)],
                source=source(page, title, anchor), concepts=concepts, length=length, insight=insight,
                solution=correct, checked_by='anchor')


ITEMS = [
item('A form reports an invalid email only by turning the field border red. What should it add?', 'A text message identifying the email error', [('A red background alone', 'Colour alone does not describe the error.'), ('A decorative icon alone', 'An icon alone does not identify the error in text.'), ('An unrelated success message', 'It does not identify the error.')], 'des_error_identification', 'error-identification', 'Error Identification', 'When an input error is detected automatically, the item in error is identified and the error is described in text.'),
item('A checkout rejects a postal code. Which feedback identifies the problem?', 'Tell the user that the postal code is invalid', [('Say only that submission failed', 'This does not identify the field.'), ('Clear every field', 'Clearing fields does not explain the error.'), ('Move focus without a message', 'Focus movement alone does not describe the error.')], 'des_error_identification', 'error-identification', 'Error Identification', 'Detected input errors must identify the affected item and describe the error in text.'),
item('A registration page detects a missing name. Which message is most useful for identifying the error?', 'Name is required', [('Something went wrong', 'It does not identify the missing input.'), ('Please try again', 'It does not identify the error.'), ('Form incomplete, shown only in red', 'The colour does not identify the field.')], 'des_error_identification', 'error-identification', 'Error Identification', 'Detected input errors must identify the affected item and describe the error in text.'),
item('A field contains an impossible date and validation detects it. What should the interface provide?', 'Text identifying the date field and the error', [('An animation on the submit button', 'It does not identify or describe the date error.'), ('A sound with no text', 'Sound alone does not describe the error in text.'), ('A green check beside the field', 'It suggests success rather than identifying the error.')], 'des_error_identification', 'error-identification', 'Error Identification', 'Detected input errors must identify the affected item and describe the error in text.'),
item('An order form detects two invalid fields. What should its feedback do?', 'Identify both fields and describe their errors in text', [('Describe only the first error and hide the other', 'The other detected error is not identified.'), ('Change the page background', 'This does not identify either field.'), ('Delete both values silently', 'This does not describe the errors.')], 'des_error_identification', 'error-identification', 'Error Identification', 'Detected input errors must identify the affected item and describe the error in text.', 2, 2, 2),
item('A product image is the only content of a link to the product. What should its text alternative convey?', 'The destination or purpose of the link', [('The image filename', 'A filename may not convey the link purpose.'), ('The camera settings', 'These do not explain the link.'), ('Nothing in every case', 'An image-only link needs an accessible purpose.')], 'des_alt_text', 'non-text-content', 'Non-text Content', 'Text alternatives for non-text content serving as a control or input identify its purpose.'),
item('A purely decorative flourish adds no information. What text alternative is appropriate?', 'An empty alternative so it can be ignored', [('A long account of the flourish', 'This adds noise without information.'), ('The file path', 'The path adds no useful information.'), ('The word image repeated', 'This adds noise without conveying content.')], 'des_alt_text', 'non-text-content', 'Non-text Content', 'Pure decoration is implemented so assistive technology can ignore it.'),
item('A chart conveys sales trends not stated elsewhere. What should its alternative provide?', 'An equivalent description of the trend', [('Only the file extension', 'It does not communicate the trend.'), ('An empty alternative in all cases', 'The chart contains information.'), ('A description of its border colour alone', 'The border does not convey the data.')], 'des_alt_text', 'non-text-content', 'Non-text Content', 'Non-text content needs a text alternative serving an equivalent purpose, with special handling for complex content.'),
item('A search icon is the only content of a search button. What alternative best identifies its purpose?', 'Search', [('Magnifying glass icon in blue', 'Appearance alone does not state the action.'), ('image01.svg', 'The filename does not state the action.'), ('Decoration', 'The icon is part of a control.')], 'des_alt_text', 'non-text-content', 'Non-text Content', 'Text alternatives for non-text content serving as a control or input identify its purpose.'),
item('A photo illustrates a news story with a relevant event. What should its alternative do?', 'Convey the relevant information from the photo', [('Repeat the image file path', 'The path does not convey the image information.'), ('List arbitrary pixels', 'Pixels do not communicate the relevant meaning.'), ('Always be empty', 'The image is informative in this context.')], 'des_alt_text', 'non-text-content', 'Non-text Content', 'Non-text content needs a text alternative serving an equivalent purpose.'),
item('A form input shows its purpose only as placeholder text that disappears. What is a better approach?', 'Provide a persistent visible label associated with the input', [('Remove all text from the field', 'Users still need to know the input purpose.'), ('Use colour alone to identify it', 'Colour does not give an input label.'), ('Put the label on an unrelated button', 'The label would not identify the input.')], 'des_wcag_guidelines', 'labels-or-instructions', 'Labels or Instructions', 'Labels or instructions are provided when content requires user input.'),
item('A date field requires a particular format. What should appear with the field?', 'A label and an instruction showing the expected format', [('Only an unexplained date icon', 'The expected format remains unclear.'), ('A blank label', 'It does not describe the input.'), ('Instructions shown only after the session ends', 'They arrive too late to guide input.')], 'des_wcag_guidelines', 'labels-or-instructions', 'Labels or Instructions', 'Labels or instructions are provided when content requires user input.'),
item('A form has two fields with identical labels though one asks for a first name and one for a surname. What improves it?', 'Give each field a label describing its own purpose', [('Keep the identical labels and change their colours', 'Colour does not clarify the distinct purposes.'), ('Delete both labels', 'Users lose the field purposes.'), ('Label both fields as submit', 'That does not describe either input.')], 'des_wcag_guidelines', 'labels-or-instructions', 'Labels or Instructions', 'Labels or instructions are provided when content requires user input.'),
item('A mandatory phone field is marked only with an unexplained symbol. What should the form add?', 'An explanation that the field is required', [('A second unexplained symbol', 'It does not explain the requirement.'), ('A background pattern', 'It does not explain the requirement.'), ('A decorative divider', 'It does not explain the requirement.')], 'des_wcag_guidelines', 'labels-or-instructions', 'Labels or Instructions', 'Labels or instructions are provided when content requires user input.'),
item('A form asks users to enter an amount in a currency. Which instruction helps them enter it correctly?', 'Identify the currency beside the labelled input', [('Use an unexplained icon only', 'It may not identify the expected currency.'), ('Hide the currency until after submission', 'It is unavailable during input.'), ('Label the field solely as next', 'It does not identify the amount input.')], 'des_wcag_guidelines', 'labels-or-instructions', 'Labels or Instructions', 'Labels or instructions are provided when content requires user input.'),
item('A menu can be opened with a mouse but not with a keyboard. What change is needed?', 'Make its functionality operable through a keyboard', [('Make the menu brighter', 'Colour does not add keyboard operation.'), ('Make the pointer larger', 'Pointer size does not add keyboard operation.'), ('Remove its visible heading', 'This does not add keyboard operation.')], 'des_keyboard_navigation', 'keyboard', 'Keyboard', 'Functionality is operable through a keyboard interface without requiring specific timings, subject to the path-dependent exception.'),
item('A custom button reacts to mouse clicks only. What should a keyboard user be able to do?', 'Focus and activate the button using the keyboard', [('Only read its colour', 'Reading colour does not operate the button.'), ('Use a mouse instead', 'That does not provide keyboard operation.'), ('Wait for automatic activation', 'Waiting does not provide a keyboard control.')], 'des_keyboard_navigation', 'keyboard', 'Keyboard', 'Functionality is operable through a keyboard interface without requiring specific timings, subject to the path-dependent exception.'),
item('A filter dropdown opens with a keyboard but its choices cannot be selected without a pointer. What should be fixed?', 'Allow the choices to be selected using the keyboard', [('Make the dropdown wider', 'Width does not enable keyboard selection.'), ('Change the dropdown colour', 'Colour does not enable keyboard selection.'), ('Remove the filter label', 'Removing the label does not enable selection.')], 'des_keyboard_navigation', 'keyboard', 'Keyboard', 'Functionality is operable through a keyboard interface without requiring specific timings, subject to the path-dependent exception.'),
item('A keyboard user can enter a dialog but cannot move focus out of it even after closing it. What is needed?', 'A keyboard-operable way to move focus away', [('A brighter dialog border', 'A border does not release focus.'), ('A longer page title', 'A title does not release focus.'), ('An instruction to use a mouse', 'The exit must be available by keyboard.')], 'des_keyboard_navigation', 'no-keyboard-trap', 'No Keyboard Trap', 'If focus can move to a component using a keyboard, it can also be moved away using a keyboard.'),
item('A video player has a pause action available only by clicking. Which change supports keyboard use?', 'Make pause operable from the keyboard', [('Increase the video resolution', 'Resolution does not provide keyboard operation.'), ('Change the poster image', 'The poster does not provide keyboard operation.'), ('Play at a lower volume', 'Volume does not provide keyboard operation.')], 'des_keyboard_navigation', 'keyboard', 'Keyboard', 'Functionality is operable through a keyboard interface without requiring specific timings, subject to the path-dependent exception.'),
item('Tabbing through a form jumps from the name field to submit and then back to the address field. What should be changed?', 'Use a focus order that preserves the meaning of the form', [('Randomise focus on each visit', 'Random order may undermine meaning.'), ('Skip the address field entirely', 'Skipping a control prevents keyboard access.'), ('Focus only the page footer', 'The form controls remain inaccessible.')], 'des_focus_order', 'focus-order', 'Focus Order', 'When sequence affects meaning or operation, focusable components receive focus in an order preserving meaning and operability.'),
item('A dialog opens, but keyboard focus stays on a control hidden behind it. What should the dialog do?', 'Move focus into the dialog when it opens', [('Move focus to a hidden background link', 'The user cannot operate the dialog from there.'), ('Remove the dialog title', 'This does not make focus usable.'), ('Change the background colour only', 'Colour does not move focus.')], 'des_focus_order', 'focus-order', 'Focus Order', 'Focus order must preserve meaning and operability when sequence affects meaning or operation.'),
item('A multi-step form places its next button before the current step fields in keyboard order. What is the better order?', 'Reach the current step fields before the next button', [('Reach the next button and skip the fields', 'Skipping fields prevents completing the step.'), ('Cycle forever on the heading', 'This traps focus and blocks the form.'), ('Visit controls randomly', 'Random order can disrupt the task sequence.')], 'des_focus_order', 'focus-order', 'Focus Order', 'Focus order must preserve meaning and operability when sequence affects meaning or operation.'),
item('When a dialog closes, focus disappears to an unpredictable location. What is a useful focus destination?', 'The control that opened the dialog, when it still exists', [('A random hidden control', 'It does not preserve a usable sequence.'), ('The browser address bar on every close', 'It needlessly leaves the task context.'), ('A control removed from the page', 'A removed control cannot receive focus.')], 'des_focus_order', 'focus-order', 'Focus Order', 'Focus order must preserve meaning and operability when sequence affects meaning or operation.'),
item('An error summary links to fields, but selecting a link sends focus to an unrelated footer. What should happen?', 'Move focus to the field identified by the link', [('Move focus to a different field', 'That breaks the link between summary and error.'), ('Move focus to the footer', 'The footer is unrelated to the identified error.'), ('Remove all fields', 'Users cannot correct their input.')], 'des_focus_order', 'focus-order', 'Focus Order', 'Focus order must preserve meaning and operability when sequence affects meaning or operation.'),
item('A text label has poor contrast against its background. What change directly improves contrast?', 'Increase the luminance difference between text and background', [('Make the text flash', 'Flashing does not establish sufficient contrast.'), ('Add more surrounding whitespace only', 'Whitespace alone does not change the text contrast ratio.'), ('Change an unrelated icon', 'The label contrast remains unchanged.')], 'des_wcag_contrast_ratios', 'contrast-minimum', 'Contrast (Minimum)', 'Normal text generally requires a contrast ratio of at least 4.5 to 1, with exceptions.'),
item('A chart uses colour alone to distinguish two categories. What should be added?', 'A non-colour cue such as distinct patterns', [('A third similar colour', 'Colour alone still carries the distinction.'), ('A decorative border', 'It does not distinguish the categories.'), ('An unrelated caption', 'It does not identify the categories.')], 'des_wcag_guidelines', 'use-of-color', 'Use of Color', 'Colour is not used as the only visual means of conveying information or distinguishing a visual element.'),
item('A form marks required fields only in red. What should it add?', 'A text or symbol cue identifying required fields', [('A different shade of red', 'Colour remains the only cue.'), ('A red page border', 'It does not identify individual required fields.'), ('A larger logo', 'It does not identify required fields.')], 'des_wcag_guidelines', 'use-of-color', 'Use of Color', 'Colour is not used as the only visual means of conveying information.'),
item('A keyboard user cannot tell which control has focus. What should the page provide?', 'A visible focus indicator', [('A hidden focus indicator', 'A hidden indicator cannot show focus visually.'), ('A cursor that appears only on mouse movement', 'It does not indicate keyboard focus.'), ('An unrelated page animation', 'It does not identify the focused control.')], 'des_keyboard_navigation', 'focus-visible', 'Focus Visible', 'A keyboard-operable user interface has a mode in which the keyboard focus indicator is visible.'),
item('A keyboard user tabs to a button and its outline is removed with no replacement. What change helps?', 'Restore a visible indicator for the focused button', [('Remove all button labels', 'This does not reveal focus.'), ('Change the logo', 'This does not reveal focus.'), ('Display a tooltip only on hover', 'Hover alone does not indicate keyboard focus.')], 'des_keyboard_navigation', 'focus-visible', 'Focus Visible', 'A keyboard-operable user interface has a mode in which the keyboard focus indicator is visible.'),
]


def contrast(foreground, background):
    def luminance(colour):
        channels = [int(colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        linear = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in channels]
        return sum(a * b for a, b in zip(linear, (0.2126, 0.7152, 0.0722)))
    a, b = sorted((luminance(foreground), luminance(background)))
    return (b + 0.05) / (a + 0.05)


# These four numerical cases replace four qualitative cases above.
ITEMS[-4:] = [
    dict(question_text='Normal text is #777777 on #ffffff. Does it meet the 4.5:1 minimum? Assume no exception applies.',
         numeric=('contrast', '777777', 'ffffff'), tests=[dict(skill='des_wcag_contrast_ratios', w=1.0)],
         source=source('contrast-minimum', 'Contrast (Minimum)', 'Normal text generally requires at least 4.5 to 1 contrast, subject to exceptions.'), concepts=1, length=2, insight=2),
    dict(question_text='Normal text is #595959 on #ffffff. Does it meet the 4.5:1 minimum? Assume no exception applies.',
         numeric=('contrast', '595959', 'ffffff'), tests=[dict(skill='des_wcag_contrast_ratios', w=1.0)],
         source=source('contrast-minimum', 'Contrast (Minimum)', 'Normal text generally requires at least 4.5 to 1 contrast, subject to exceptions.'), concepts=1, length=2, insight=2),
    dict(question_text='A square target is 20 by 20 CSS pixels. Does its size alone meet the 24 by 24 CSS pixel minimum? Assume no exception applies.',
         numeric=('target', 20, 20), tests=[dict(skill='des_target_size', w=1.0)],
         source=source('target-size-minimum', 'Target Size (Minimum)', 'Pointer targets generally must contain a 24 by 24 CSS pixel square, subject to exceptions.'), concepts=1, length=1, insight=2),
    dict(question_text='A square target is 28 by 28 CSS pixels. Does its size alone meet the 24 by 24 CSS pixel minimum? Assume no exception applies.',
         numeric=('target', 28, 28), tests=[dict(skill='des_target_size', w=1.0)],
         source=source('target-size-minimum', 'Target Size (Minimum)', 'Pointer targets generally must contain a 24 by 24 CSS pixel square, subject to exceptions.'), concepts=1, length=1, insight=2),
]


def numeric_choices(spec):
    if spec[0] == 'contrast':
        ratio = contrast(*spec[1:])
        passes = ratio >= 4.5
        explanation = f'The contrast ratio is {ratio:.2f}:1, so it {"meets" if passes else "does not meet"} 4.5:1.'
    else:
        passes = min(spec[1:]) >= 24
        explanation = f'The target is {spec[1]} by {spec[2]} CSS pixels, so it {"contains" if passes else "cannot contain"} a 24 by 24 square.'
    correct = 'Yes' if passes else 'No'
    return [(correct, ''), ('No' if passes else 'Yes', explanation),
            ('Only if the page has a title', 'A page title does not determine this requirement.'),
            ('Only if the user has a mouse', 'The requirement does not depend on owning a mouse.')], explanation


def generate(seed=0):
    rng = random.Random(seed)
    rows = []
    for index, entry in enumerate(ITEMS, 1):
        choices, explanation = numeric_choices(entry['numeric']) if 'numeric' in entry else (list(entry['choices']), entry['solution'])
        rng.shuffle(choices)
        parts = dict(concepts=entry['concepts'], length=entry['length'], insight=entry['insight'], calculation=2 if 'numeric' in entry else 1)
        rows.append(dict(id=f'g_design_mcq_{index:04}', family='design_mcq', format='mcq',
                         question_text=entry['question_text'], options=[c[0] for c in choices],
                         answer='ABCD'[next(i for i, c in enumerate(choices) if not c[1])],
                         distractor_reasons=[c[1] for c in choices], solution=explanation,
                         tests=entry['tests'], source=entry['source'], checked_by='anchor+code' if 'numeric' in entry else entry['checked_by'],
                         difficulty_parts=parts, difficulty_raw=sum(parts.values())))
    return rows


if __name__ == '__main__':
    print(write_items('design_mcq', generate()))
