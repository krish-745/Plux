"""Accessibility MCQs, written against WCAG 2.2, GOV.UK Service Manual, and design laws.

Difficulty: concepts counts the principles combined (1 to 4); length counts the
decisions needed (1 to 4); insight distinguishes recall from application and
trade-offs (1 to 4); calculation is 2 for a single contrast or target check,
3 to 4 for multi-pair contrast checks, and 1 otherwise. Scores are not
calibrated to users yet.
"""
import random

from bank.common import write_items
from bank.families.design_mcq.items_harder import ITEMS_HARDER
from bank.families.design_mcq.items_laws import ITEMS_LAWS
from bank.families.design_mcq.items_gaps import ITEMS_GAPS

W3C = 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/'
BASE = 'https://www.w3.org/WAI/WCAG22/Understanding/'


def source(page, title, anchor):
    return dict(title=title, url=BASE + page + '.html', licence='W3C Document License 2023',
                quote=False, anchor=anchor, attribution=W3C)


BROADER = {
    'des_error_identification': 'des_wcag_guidelines',
    'des_alt_text': 'des_wcag_guidelines',
    'des_keyboard_navigation': 'des_wcag_guidelines',
    'des_focus_order': 'des_wcag_guidelines',
    'des_wcag_contrast_ratios': 'des_wcag_guidelines',
    'des_target_size': 'des_wcag_guidelines',
    'des_recruiting_and_sampling': 'des_research_planning',
    'des_research_ops': 'des_research_planning',
    'des_test_scripts': 'des_avoiding_leading_questions',
    'des_think_aloud': 'des_avoiding_leading_questions',
    'des_synthesis_and_affinity_mapping': 'des_synthesising_findings',
    'des_synthesis_across_methods': 'des_synthesising_findings',
}


def concentrated(skill):
    broader = BROADER.get(skill)
    if broader and broader != skill:
        return [dict(skill=skill, w=0.7), dict(skill=broader, w=0.3)]
    return [dict(skill=skill, w=1.0)]


def item(stem, correct, wrong, skill, page, title, anchor, concepts=1, length=1, insight=2):
    return dict(question_text=stem, choices=[(correct, '')] + wrong, tests=concentrated(skill),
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
item('A chart conveys sales trends not stated elsewhere. What should its alternative provide?', 'An equivalent description of the trend', [('Only the file extension', 'It does not communicate the trend.'), ('An empty alternative in all cases', 'The chart contains information.'), ('A description of its border colour alone', 'The border does not convey the data.')], 'des_alt_text', 'non-text-content', 'Non-text Content', 'Non-text content needs a text alternative serving an equivalent purpose, with special handling for complex content.', 2, 1, 2),
item('A search icon is the only content of a search button. What alternative best identifies its purpose?', 'Search', [('Magnifying glass icon in blue', 'Appearance alone does not state the action.'), ('image01.svg', 'The filename does not state the action.'), ('Decoration', 'The icon is part of a control.')], 'des_alt_text', 'non-text-content', 'Non-text Content', 'Text alternatives for non-text content serving as a control or input identify its purpose.'),
item('A photo illustrates a news story with a relevant event. What should its alternative do?', 'Convey the relevant information from the photo', [('Repeat the image file path', 'The path does not convey the image information.'), ('List arbitrary pixels', 'Pixels do not communicate the relevant meaning.'), ('Always be empty', 'The image is informative in this context.')], 'des_alt_text', 'non-text-content', 'Non-text Content', 'Non-text content needs a text alternative serving an equivalent purpose.'),
item('A form input shows its purpose only as placeholder text that disappears. What is a better approach?', 'Provide a persistent visible label associated with the input', [('Remove all text from the field', 'Users still need to know the input purpose.'), ('Use colour alone to identify it', 'Colour does not give an input label.'), ('Put the label on an unrelated button', 'The label would not identify the input.')], 'des_wcag_guidelines', 'labels-or-instructions', 'Labels or Instructions', 'Labels or instructions are provided when content requires user input.'),
item('A date field requires a particular format. What should appear with the field?', 'A label and an instruction showing the expected format', [('Only an unexplained date icon', 'The expected format remains unclear.'), ('A blank label', 'It does not describe the input.'), ('Instructions shown only after the session ends', 'They arrive too late to guide input.')], 'des_wcag_guidelines', 'labels-or-instructions', 'Labels or Instructions', 'Labels or instructions are provided when content requires user input.', 2, 1, 2),
item('A form has two fields with identical labels though one asks for a first name and one for a surname. What improves it?', 'Give each field a label describing its own purpose', [('Keep the identical labels and change their colours', 'Colour does not clarify the distinct purposes.'), ('Delete both labels', 'Users lose the field purposes.'), ('Label both fields as submit', 'That does not describe either input.')], 'des_wcag_guidelines', 'labels-or-instructions', 'Labels or Instructions', 'Labels or instructions are provided when content requires user input.', 2, 2, 2),
item('A mandatory phone field is marked only with an unexplained symbol. What should the form add?', 'An explanation that the field is required', [('A second unexplained symbol', 'It does not explain the requirement.'), ('A background pattern', 'It does not explain the requirement.'), ('A decorative divider', 'It does not explain the requirement.')], 'des_wcag_guidelines', 'labels-or-instructions', 'Labels or Instructions', 'Labels or instructions are provided when content requires user input.'),
item('A form asks users to enter an amount in a currency. Which instruction helps them enter it correctly?', 'Identify the currency beside the labelled input', [('Use an unexplained icon only', 'It may not identify the expected currency.'), ('Hide the currency until after submission', 'It is unavailable during input.'), ('Label the field solely as next', 'It does not identify the amount input.')], 'des_wcag_guidelines', 'labels-or-instructions', 'Labels or Instructions', 'Labels or instructions are provided when content requires user input.'),
item('A menu can be opened with a mouse but not with a keyboard. What change is needed?', 'Make its functionality operable through a keyboard', [('Make the menu brighter', 'Colour does not add keyboard operation.'), ('Make the pointer larger', 'Pointer size does not add keyboard operation.'), ('Remove its visible heading', 'This does not add keyboard operation.')], 'des_keyboard_navigation', 'keyboard', 'Keyboard', 'Functionality is operable through a keyboard interface without requiring specific timings, subject to the path-dependent exception.'),
item('A custom button reacts to mouse clicks only. What should a keyboard user be able to do?', 'Focus and activate the button using the keyboard', [('Only read its colour', 'Reading colour does not operate the button.'), ('Use a mouse instead', 'That does not provide keyboard operation.'), ('Wait for automatic activation', 'Waiting does not provide a keyboard control.')], 'des_keyboard_navigation', 'keyboard', 'Keyboard', 'Functionality is operable through a keyboard interface without requiring specific timings, subject to the path-dependent exception.'),
item('A filter dropdown opens with a keyboard but its choices cannot be selected without a pointer. What should be fixed?', 'Allow the choices to be selected using the keyboard', [('Make the dropdown wider', 'Width does not enable keyboard selection.'), ('Change the dropdown colour', 'Colour does not enable keyboard selection.'), ('Remove the filter label', 'Removing the label does not enable selection.')], 'des_keyboard_navigation', 'keyboard', 'Keyboard', 'Functionality is operable through a keyboard interface without requiring specific timings, subject to the path-dependent exception.'),
item('A keyboard user can enter a dialog but cannot move focus out of it even after closing it. What is needed?', 'A keyboard-operable way to move focus away', [('A brighter dialog border', 'A border does not release focus.'), ('A longer page title', 'A title does not release focus.'), ('An instruction to use a mouse', 'The exit must be available by keyboard.')], 'des_keyboard_navigation', 'no-keyboard-trap', 'No Keyboard Trap', 'If focus can move to a component using a keyboard, it can also be moved away using a keyboard.', 2, 1, 2),
item('A video player has a pause action available only by clicking. Which change supports keyboard use?', 'Make pause operable from the keyboard', [('Increase the video resolution', 'Resolution does not provide keyboard operation.'), ('Change the poster image', 'The poster does not provide keyboard operation.'), ('Play at a lower volume', 'Volume does not provide keyboard operation.')], 'des_keyboard_navigation', 'keyboard', 'Keyboard', 'Functionality is operable through a keyboard interface without requiring specific timings, subject to the path-dependent exception.'),
item('Tabbing through a form jumps from the name field to submit and then back to the address field. What should be changed?', 'Use a focus order that preserves the meaning of the form', [('Randomise focus on each visit', 'Random order may undermine meaning.'), ('Skip the address field entirely', 'Skipping a control prevents keyboard access.'), ('Focus only the page footer', 'The form controls remain inaccessible.')], 'des_focus_order', 'focus-order', 'Focus Order', 'When sequence affects meaning or operation, focusable components receive focus in an order preserving meaning and operability.'),
item('A dialog opens, but keyboard focus stays on a control hidden behind it. What should the dialog do?', 'Move focus into the dialog when it opens', [('Move focus to a hidden background link', 'The user cannot operate the dialog from there.'), ('Remove the dialog title', 'This does not make focus usable.'), ('Change the background colour only', 'Colour does not move focus.')], 'des_focus_order', 'focus-order', 'Focus Order', 'Focus order must preserve meaning and operability when sequence affects meaning or operation.', 2, 1, 2),
item('A multi-step form places its next button before the current step fields in keyboard order. What is the better order?', 'Reach the current step fields before the next button', [('Reach the next button and skip the fields', 'Skipping fields prevents completing the step.'), ('Cycle forever on the heading', 'This traps focus and blocks the form.'), ('Visit controls randomly', 'Random order can disrupt the task sequence.')], 'des_focus_order', 'focus-order', 'Focus Order', 'Focus order must preserve meaning and operability when sequence affects meaning or operation.', 2, 1, 2),
item('When a dialog closes, focus disappears to an unpredictable location. What is a useful focus destination?', 'The control that opened the dialog, when it still exists', [('A random hidden control', 'It does not preserve a usable sequence.'), ('The browser address bar on every close', 'It needlessly leaves the task context.'), ('A control removed from the page', 'A removed control cannot receive focus.')], 'des_focus_order', 'focus-order', 'Focus Order', 'Focus order must preserve meaning and operability when sequence affects meaning or operation.', 2, 2, 2),
item('An error summary links to fields, but selecting a link sends focus to an unrelated footer. What should happen?', 'Move focus to the field identified by the link', [('Move focus to a different field', 'That breaks the link between summary and error.'), ('Move focus to the footer', 'The footer is unrelated to the identified error.'), ('Remove all fields', 'Users cannot correct their input.')], 'des_focus_order', 'focus-order', 'Focus Order', 'Focus order must preserve meaning and operability when sequence affects meaning or operation.', 2, 2, 2),
item('A text label has poor contrast against its background. What change directly improves contrast?', 'Increase the luminance difference between text and background', [('Make the text flash', 'Flashing does not establish sufficient contrast.'), ('Add more surrounding whitespace only', 'Whitespace alone does not change the text contrast ratio.'), ('Change an unrelated icon', 'The label contrast remains unchanged.')], 'des_wcag_contrast_ratios', 'contrast-minimum', 'Contrast (Minimum)', 'Normal text generally requires a contrast ratio of at least 4.5 to 1, with exceptions.'),
item('A chart uses colour alone to distinguish two categories. What should be added?', 'A non-colour cue such as distinct patterns', [('A third similar colour', 'Colour alone still carries the distinction.'), ('A decorative border', 'It does not distinguish the categories.'), ('An unrelated caption', 'It does not identify the categories.')], 'des_wcag_guidelines', 'use-of-color', 'Use of Color', 'Colour is not used as the only visual means of conveying information or distinguishing a visual element.'),
item('A form marks required fields only in red. What should it add?', 'A text or symbol cue identifying required fields', [('A different shade of red', 'Colour remains the only cue.'), ('A red page border', 'It does not identify individual required fields.'), ('A larger logo', 'It does not identify required fields.')], 'des_wcag_guidelines', 'use-of-color', 'Use of Color', 'Colour is not used as the only visual means of conveying information.'),
item('A keyboard user cannot tell which control has focus. What should the page provide?', 'A visible focus indicator', [('A hidden focus indicator', 'A hidden indicator cannot show focus visually.'), ('A cursor that appears only on mouse movement', 'It does not indicate keyboard focus.'), ('An unrelated page animation', 'It does not identify the focused control.')], 'des_keyboard_navigation', 'focus-visible', 'Focus Visible', 'A keyboard-operable user interface has a mode in which the keyboard focus indicator is visible.'),
item('A keyboard user tabs to a button and its outline is removed with no replacement. What change helps?', 'Restore a visible indicator for the focused button', [('Remove all button labels', 'This does not reveal focus.'), ('Change the logo', 'This does not reveal focus.'), ('Display a tooltip only on hover', 'Hover alone does not indicate keyboard focus.')], 'des_keyboard_navigation', 'focus-visible', 'Focus Visible', 'A keyboard-operable user interface has a mode in which the keyboard focus indicator is visible.'),
]


# Distractors reflect common partial fixes, not unrelated design changes.
DISTRACTORS = [
 [('A red border without text', 'Colour alone does not describe the error.'), ('A generic error summary without the field name', 'The affected field is not identified.'), ('An icon without a text description', 'The error is not described in text.')],
 [('Say only that submission failed', 'The affected field is not identified.'), ('Mark the postal code field in red without text', 'Colour alone does not describe the error.'), ('Move focus to the field without identifying the problem', 'Focus movement alone does not describe the error.')],
 [('Something went wrong', 'The missing field is not identified.'), ('Please try again', 'The error is not described.'), ('Mark the name field red without text', 'Colour alone does not describe the error.')],
 [('Highlight the date field in red without a message', 'Colour alone does not describe the error.'), ('Show a generic error summary without the field name', 'The field in error is not identified.'), ('Move focus to the field without an error description', 'Focus alone does not describe the error.')],
 [('Describe only the first error', 'The second detected error is not identified.'), ('Use one generic message without field names', 'Neither affected field is identified.'), ('Mark both fields in red without text', 'Colour alone does not describe the errors.')],
 [('Describe the visual appearance only', 'Appearance does not identify the link destination.'), ('Repeat the nearby product category heading', 'The heading may not identify the linked product.'), ('Use empty alternative text', 'The image is the only content naming the link.')],
 [('Describe the decorative shape in detail', 'That adds information that serves no purpose.'), ('Repeat the adjacent heading', 'This duplicates nearby text.'), ('Use the image filename', 'The filename adds no useful information.')],
 [('Use an empty alternative because it is a chart', 'The chart conveys information.'), ('Describe only its visual style', 'The sales trend remains unavailable.'), ('Repeat its title without the data trend', 'The title does not convey the trend.')],
 [('Describe the magnifying glass appearance', 'Appearance does not state the action.'), ('Use the image filename', 'The filename does not state the action.'), ('Use an empty alternative', 'The image is the only content naming the button.')],
 [('Repeat the adjacent caption without the additional event information', 'The relevant image information remains unavailable.'), ('Describe only the photograph style', 'The relevant event is not conveyed.'), ('Use empty alternative text because a caption exists', 'The image adds information not in the caption.')],
 [('Keep the placeholder as the only label', 'The prompt disappears as the user types.'), ('Add an accessible name but no visible label', 'Sighted users still lose the instruction when typing.'), ('Use a tooltip shown only on hover', 'The instruction is not persistently available.')],
 [('Use the format only as placeholder text', 'The example disappears during input.'), ('Label it Date without explaining the required format', 'The expected format is missing.'), ('Show the format only after a validation error', 'The instruction is unavailable before entry.')],
 [('Keep identical labels and use placeholders to distinguish the fields', 'The distinguishing text disappears during input.'), ('Use labels First and First for both fields', 'The surname purpose remains unclear.'), ('Use one shared Name label with no individual labels', 'The individual field purposes remain ambiguous.')],
 [('Use the symbol without explaining it', 'The required status remains ambiguous.'), ('Explain the symbol only after submission', 'The instruction arrives too late.'), ('Use red text alone to indicate the requirement', 'Colour alone does not explain required status.')],
 [('Use a currency symbol only as placeholder text', 'The information disappears during input.'), ('Show the currency only in the confirmation step', 'It is unavailable when entering the amount.'), ('Label the field Amount without identifying the currency', 'The expected currency remains unclear.')],
 [('Make only the menu trigger keyboard operable', 'The menu items still need keyboard operation.'), ('Add keyboard access to the first menu item only', 'The remaining functionality is unavailable.'), ('Rely on browser zoom to make pointer use easier', 'Zoom does not add keyboard operation.')],
 [('Make the button focusable without keyboard activation', 'Focus alone does not activate the control.'), ('Add keyboard activation without making it reachable by tab', 'Keyboard users may not reach the control.'), ('Support pointer click and hover only', 'Neither supplies keyboard activation.')],
 [('Make only the dropdown trigger keyboard accessible', 'The choices remain inaccessible.'), ('Allow focus on choices but not selection', 'Focus alone does not operate the filter.'), ('Provide pointer selection for all choices', 'Pointer access does not supply keyboard selection.')],
 [('Allow escape only by clicking the close icon', 'A pointer-only exit does not release keyboard users.'), ('Keep focus within the closed dialog', 'Focus cannot move away.'), ('Offer a keyboard exit only after a timed sequence', 'The exit must not depend on an undisclosed timing sequence.')],
 [('Make the player focusable but leave pause pointer-only', 'Focus alone does not operate pause.'), ('Make only play keyboard operable', 'Pause remains unavailable.'), ('Expose a pause label without an activation mechanism', 'A label alone cannot pause playback.')],
 [('Follow the visual layout but skip the address field', 'Skipping the field prevents keyboard access.'), ('Keep submit before address in the tab sequence', 'The sequence interrupts the form task.'), ('Use a logical order for the first field only', 'The remaining order still interrupts the task.')],
 [('Leave focus on the background control', 'The open dialog is not reached.'), ('Move focus to the dialog only after a mouse click', 'Keyboard users cannot start interacting directly.'), ('Move focus to a background link beside the trigger', 'The dialog is still not reached.')],
 [('Put Next first but keep fields reachable afterwards', 'The task sequence puts progression before input.'), ('Skip optional fields in the tab order', 'Optional controls still need to be operable.'), ('Place Next between the current step fields', 'The progression control interrupts the form sequence.')],
 [('Move focus to the top of the page on every close', 'This loses the user task context.'), ('Leave focus inside the now-hidden dialog', 'The focus location is no longer operable.'), ('Move focus to the next unrelated navigation item', 'This loses the point where the dialog was opened.')],
 [('Focus the first form field regardless of which error was selected', 'The selected error may refer to a different field.'), ('Focus the summary heading again', 'This does not take the user to the selected field.'), ('Scroll to the field but leave focus in the summary', 'Keyboard focus does not follow the selected destination.')],
 [('Increase font size while keeping the same colours', 'The contrast ratio is unchanged, although large text has a different threshold.'), ('Apply the non-text 3:1 threshold to normal text', 'Normal text generally needs 4.5:1.'), ('Add a heavier border around the text container', 'The text-to-background ratio remains unchanged.')],
]
for entry, wrong in zip(ITEMS, DISTRACTORS):
    entry['choices'][1:] = wrong


def contrast(foreground, background):
    def luminance(colour):
        channels = [int(colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        linear = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in channels]
        return sum(a * b for a, b in zip(linear, (0.2126, 0.7152, 0.0722)))
    a, b = sorted((luminance(foreground), luminance(background)))
    return (b + 0.05) / (a + 0.05)


# These four numerical cases replace four qualitative cases above.
ITEMS[-4:] = [
    dict(question_text='Normal text is #777777 on #ffffff. Which decision and reason are correct for the 4.5:1 minimum? Assume no exception applies.',
         numeric=('contrast', '777777', 'ffffff'), tests=concentrated('des_wcag_contrast_ratios'),
         source=source('contrast-minimum', 'Contrast (Minimum)', 'Normal text generally requires at least 4.5 to 1 contrast, subject to exceptions.'), concepts=1, length=2, insight=2),
    dict(question_text='Normal text is #595959 on #ffffff. Which decision and reason are correct for the 4.5:1 minimum? Assume no exception applies.',
         numeric=('contrast', '595959', 'ffffff'), tests=concentrated('des_wcag_contrast_ratios'),
         source=source('contrast-minimum', 'Contrast (Minimum)', 'Normal text generally requires at least 4.5 to 1 contrast, subject to exceptions.'), concepts=1, length=2, insight=2),
    dict(question_text='A square target is 20 by 20 CSS pixels. Which decision and reason are correct for the 24 by 24 CSS pixel minimum? Assume no exception applies.',
         numeric=('target', 20, 20), tests=concentrated('des_target_size'),
         source=source('target-size-minimum', 'Target Size (Minimum)', 'Pointer targets generally must contain a 24 by 24 CSS pixel square, subject to exceptions.'), concepts=1, length=1, insight=2),
    dict(question_text='A square target is 28 by 28 CSS pixels. Which decision and reason are correct for the 24 by 24 CSS pixel minimum? Assume no exception applies.',
         numeric=('target', 28, 28), tests=concentrated('des_target_size'),
         source=source('target-size-minimum', 'Target Size (Minimum)', 'Pointer targets generally must contain a 24 by 24 CSS pixel square, subject to exceptions.'), concepts=1, length=1, insight=2),
]


def contrast_subset_label(subset, total):
    if not subset:
        return 'None — all pairs pass'
    if len(subset) == total:
        return 'Both Pair A and Pair B fail' if total == 2 else 'All three pairs fail'
    if len(subset) == 1:
        return f'Only {subset[0]} fails'
    return f'{subset[0]} and {subset[1]} fail'


def numeric_choices(spec):
    if spec[0] == 'contrast':
        ratio = contrast(*spec[1:])
        passes = ratio >= 4.5
        explanation = f'The contrast ratio is {ratio:.2f}:1, so it {"meets" if passes else "does not meet"} 4.5:1.'
    elif spec[0] == 'contrast_multi':
        pairs = spec[1]
        results = [(lbl, fg, bg, thresh, contrast(fg, bg)) for lbl, fg, bg, thresh in pairs]
        failing = [lbl for lbl, _, _, thresh, ratio in results if ratio < thresh]
        explanation = '; '.join(
            f'{lbl} (#{fg} on #{bg}) = {ratio:.2f}:1 (threshold {thresh:.1f}:1, {"pass" if ratio >= thresh else "fail"})'
            for lbl, fg, bg, thresh, ratio in results
        ) + '.'
        labels = [lbl for lbl, _, _, _, _ in results]
        if len(labels) == 2:
            subsets = [[], [labels[0]], [labels[1]], labels]
        else:
            all_subsets = [
                [],
                [labels[0]],
                [labels[1]],
                [labels[2]],
                [labels[0], labels[1]],
                [labels[0], labels[2]],
                [labels[1], labels[2]],
                labels,
            ]
            subsets = [failing] + [s for s in all_subsets if s != failing][:3]
        options = [(contrast_subset_label(s, len(labels)), s == failing) for s in subsets]
        return [(text, '' if ok else 'This contrast evaluation is incorrect. ' + explanation)
                for text, ok in options], explanation
    else:
        passes = min(spec[1:]) >= 24
        explanation = f'The target is {spec[1]} by {spec[2]} CSS pixels, so it {"contains" if passes else "cannot contain"} a 24 by 24 square.'
    if spec[0] == 'contrast':
        options = [('Yes: it meets 4.5:1', passes), ('No: it is below 4.5:1', not passes),
                   ('Yes: normal text only needs 3:1', False), ('No: all normal text must meet 7:1 at AA', False)]
    else:
        options = [('Yes: it contains a 24 by 24 square', passes), ('No: it cannot contain a 24 by 24 square', not passes),
                   ('Yes: every 20 by 20 target passes on size alone', False), ('No: 44 by 44 is always the AA minimum', False)]
    return [(text, '' if is_correct else 'This decision or its stated threshold is incorrect. ' + explanation)
            for text, is_correct in options], explanation



GOV = 'Contains public sector information licensed under the Open Government Licence v3.0.'

def research(stem, correct, wrong, skill, page, title, anchor, concepts=1, length=1, insight=2):
    return dict(question_text=stem, choices=[(correct, '')] + wrong, tests=concentrated(skill),
                source=dict(title=title, url='https://www.gov.uk/service-manual/user-research/' + page,
                            licence='Open Government Licence v3.0', quote=False, anchor=anchor, attribution=GOV),
                concepts=concepts, length=length, insight=insight, solution=correct, checked_by='anchor')


ITEMS += [
research('A team wants to test a new application flow. What should its research plan state first?', 'The question the research needs to answer', [('The colours to use in the report', 'Report styling does not set a research objective.'), ('A conclusion the team wants confirmed', 'A predetermined conclusion biases the study.'), ('A list of preferred interface solutions', 'Solutions do not define what the team needs to learn.')], 'des_research_planning', 'planning-user-research-for-your-service', 'Planning user research for your service', 'Plan research around what the team needs to learn and the decisions it needs to make.'),
research('A team can observe either payment or search this week. How should it choose?', 'Select the topic tied to the most urgent unanswered decision', [('Choose whichever screen looks most polished', 'Visual polish does not identify the most urgent uncertainty.'), ('Choose the feature the lead already likes', 'Preference does not establish the research need.'), ('Run both without a question for either', 'A session needs a clear learning objective.')], 'des_research_planning', 'planning-user-research-for-your-service', 'Planning user research for your service', 'Plan research around what the team needs to learn and the decisions it needs to make.'),
research('A study objective says ?prove our checkout is easy?. Which rewrite makes the study more useful?', 'Find where people encounter difficulty completing checkout', [('Show that participants enjoy the checkout', 'This still assumes a positive outcome.'), ('Confirm that the team made the right choice', 'Confirmation is not an open research objective.'), ('Measure only whether people like the colours', 'Colour preference does not address checkout difficulties.')], 'des_research_planning', 'planning-user-research-for-your-service', 'Planning user research for your service', 'Plan research around what the team needs to learn and the decisions it needs to make.'),
research('A team needs to decide whether people can find a renewal form. Which study activity is most directly aligned?', 'Observe participants trying to find the form', [('Ask the team to predict where users will click', 'Team predictions are not observations of users.'), ('Count the number of pages in the service', 'Page count does not show whether users can find the form.'), ('Ask participants whether they like the logo', 'Logo preference does not test findability.')], 'des_research_planning', 'planning-user-research-for-your-service', 'Planning user research for your service', 'Plan research around what the team needs to learn and the decisions it needs to make.'),
research('A plan lists interview questions but no intended decision. What should the team add?', 'The decision the findings will inform and the uncertainty behind it', [('More questions about preferred colours', 'More questions do not establish the decision.'), ('The desired positive result', 'A desired result can bias interpretation.'), ('The prototype version without any objective', 'A version alone does not explain what the research should inform.')], 'des_research_planning', 'planning-user-research-for-your-service', 'Planning user research for your service', 'Plan research around what the team needs to learn and the decisions it needs to make.'),
research('A benefits service will be used by people with varied digital confidence. Who should be recruited?', 'Participants representing the range of people who use the service', [('Only frequent app users', 'This excludes people with lower digital confidence.'), ('Only members of the design team', 'Colleagues may not represent service users.'), ('Only people who completed the current flow', 'This omits people who could not complete it.')], 'des_recruiting_and_sampling', 'recruiting-user-research-participants', 'Recruiting user research participants', 'Recruit participants who reflect the range of people who use the service.'),
research('A recruitment screener only accepts existing users who successfully completed an application. What is a likely limitation?', 'It excludes people who struggled or abandoned the application', [('It guarantees the sample covers all access needs', 'Successful completion does not establish coverage of access needs.'), ('It removes the need for a research objective', 'Recruitment does not replace an objective.'), ('It makes observation unnecessary', 'A screener does not reveal task behaviour.')], 'des_recruiting_and_sampling', 'recruiting-user-research-participants', 'Recruiting user research participants', 'Recruit participants who reflect the range of people who use the service.'),
research('A service is used by people with and without assistive technology. How should a team recruit for usability research?', 'Include participants with relevant access needs and technology use', [('Test only with the team using simulated needs', 'Simulation alone does not represent users lived experience.'), ('Recruit only expert screen reader users for every possible need', 'One group does not represent all access needs.'), ('Exclude assistive technology users until launch', 'That delays discovery of barriers affecting them.')], 'des_recruiting_and_sampling', 'making-user-research-inclusive', 'Making user research inclusive', 'Include people with access needs in research and make participation accessible.', 2, 1, 2),
research('A researcher recruits from a single office for a service used across regions. What is the main concern?', 'The group may miss important differences among service users', [('The office sample automatically represents every region', 'A single site does not establish representative coverage.'), ('Regional differences never matter for digital services', 'Context can affect users and their needs.'), ('Recruitment location proves task success', 'Recruitment location does not measure task success.')], 'des_recruiting_and_sampling', 'recruiting-user-research-participants', 'Recruiting user research participants', 'Recruit participants who reflect the range of people who use the service.'),
research('A team wants to test a service for carers. What is the best screening criterion?', 'Experience relevant to caring and the service task', [('Employment at the same company as the researchers', 'Employment there does not establish relevant experience.'), ('A preference for the proposed design', 'Preference for the design can bias the sample.'), ('Prior knowledge of the intended answer', 'Prior knowledge does not establish relevant service experience.')], 'des_recruiting_and_sampling', 'recruiting-user-research-participants', 'Recruiting user research participants', 'Recruit participants who reflect the range of people who use the service.'),
research('A team has time for a small usability round. What should it do after observing several participants?', 'Review the findings, improve the design and test again', [('Treat the first round as proof that no other problems exist', 'A small round cannot establish that no problems remain.'), ('Assume every user shares the same experience', 'A small group cannot establish universal behaviour.'), ('Replace observation with the team opinion', 'Team opinion does not validate the change with users.')], 'des_research_planning', 'planning-user-research-for-your-service', 'Planning user research for your service', 'Plan research iteratively and use findings to inform the next round.', 2, 1, 2),
research('A colleague says five usability participants guarantees discovery of every problem. What is the best response?', 'A small round can reveal issues, but coverage depends on users, tasks and context', [('Five is a guarantee for every service', 'No fixed small sample guarantees complete discovery.'), ('One round establishes population-wide success rates', 'A small qualitative round cannot estimate population success reliably.'), ('Participant selection does not matter if the count is five', 'Relevant user characteristics still matter.')], 'des_recruiting_and_sampling', 'recruiting-user-research-participants', 'Recruiting user research participants', 'Choose participants and research rounds to reflect the people using the service and what the team needs to learn.', 2, 2, 2),
research('Two user groups use a service in very different ways. How should that affect a small usability study?', 'Include relevant participants from both groups and plan further rounds as needed', [('Recruit the full small sample from just one group', 'That leaves the other group unobserved.'), ('Treat each participant as representing both groups', 'One person cannot establish both groups experiences.'), ('Skip recruitment and use staff predictions', 'Predictions do not replace observing relevant users.')], 'des_recruiting_and_sampling', 'recruiting-user-research-participants', 'Recruiting user research participants', 'Recruit participants who reflect the range of people who use the service.', 2, 2, 2),
research('A team has tested one prototype with a handful of people and fixed a navigation problem. What next?', 'Test the changed navigation with relevant users', [('Declare the fix successful without testing it', 'A change can create new issues or fail to solve the original.'), ('Use the original findings as proof of the new version', 'The original findings concern the earlier design.'), ('Ask only the designer whether the fix works', 'The designer does not replace observing relevant users.')], 'des_research_planning', 'planning-user-research-for-your-service', 'Planning user research for your service', 'Plan research iteratively and use findings to inform the next round.', 2, 1, 2),
research('A team needs a reliable estimate of a population success rate. Is a handful of qualitative sessions enough?', 'No; select a method and sample appropriate to estimation', [('Yes; any five people give a precise population estimate', 'A handful of sessions cannot support that precision.'), ('Yes; qualitative observations always give a representative percentage', 'Qualitative recruitment does not automatically yield a representative estimate.'), ('No; instead use the team estimate as the population rate', 'An internal estimate is not a population measurement.')], 'des_research_planning', 'planning-user-research-for-your-service', 'Planning user research for your service', 'Choose research methods that answer the question the team needs to investigate.', 2, 2, 2),
research('Which usability task avoids telling the participant which control to use?', 'You need to renew your permit. Show how you would begin.', [('Use the Renew button to renew your permit.', 'It gives away the control being tested.'), ('The Renew button is easy to find, right?', 'It suggests both the control and the desired response.'), ('Click the blue button and tell us it works.', 'It directs the participant and prescribes the outcome.')], 'des_test_scripts', 'using-interviews-in-user-research', 'Using interviews in user research', 'Ask open questions and avoid leading participants towards an answer.'),
research('Which interview question is most neutral when exploring an existing process?', 'Tell me about the last time you renewed a permit.', [('How much easier was our new permit flow?', 'It assumes the new flow is easier.'), ('You would use our new flow, wouldnt you?', 'It suggests an affirmative answer.'), ('Why is our flow better than the old one?', 'It assumes the flow is better.')], 'des_avoiding_leading_questions', 'using-interviews-in-user-research', 'Using interviews in user research', 'Ask open questions and avoid leading participants towards an answer.'),
research('A facilitator asks ?Was the search button easy to find?? immediately after a task. What is a more neutral follow-up?', 'How did you go about finding what you needed?', [('Wasnt the search button obvious?', 'This suggests the button was obvious.'), ('Did our improved search solve your problem?', 'This assumes an improvement and prompts agreement.'), ('Would you say the search was quick and easy?', 'This suggests a positive assessment.')], 'des_avoiding_leading_questions', 'using-interviews-in-user-research', 'Using interviews in user research', 'Ask open questions and avoid leading participants towards an answer.'),
research('A participant pauses on a form. What should the facilitator say to understand the pause without directing them?', 'What are you thinking about at this point?', [('Have you noticed the Continue button?', 'This directs attention to a specific control.'), ('The instructions are clear, arent they?', 'This suggests a positive judgement.'), ('You should enter your address next, correct?', 'This tells the participant the intended next step.')], 'des_think_aloud', 'using-interviews-in-user-research', 'Using interviews in user research', 'Use open prompts that let participants describe their own experience without leading them.'),
research('A task says ?Go to Settings and choose notifications?. What is its main weakness if the study tests findability?', 'It reveals the navigation path being tested', [('It avoids specifying the control', 'It explicitly names the control and section.'), ('It lets the participant choose any route without a hint', 'It gives a specific route.'), ('It measures an unaided search for notifications', 'The path has already been supplied.')], 'des_test_scripts', 'using-interviews-in-user-research', 'Using interviews in user research', 'Avoid leading participants towards an answer when asking them to carry out a task.'),
research('Several participants struggle to find eligibility information. How should the team synthesise observations?', 'Group related observations and trace the pattern back to the sessions', [('Keep only the observation that supports the proposed fix', 'Selective evidence can conceal contradictory findings.'), ('Treat each observation as proof of every user experience', 'Individual observations do not establish universality.'), ('Discard observations that do not fit the first explanation', 'Contradictory evidence can change the interpretation.')], 'des_synthesis_and_affinity_mapping', 'analysing-user-research', 'Analysing user research', 'Bring observations together to identify patterns and use evidence to develop findings.'),
research('Two participants describe the same screen differently. What should the researcher do during analysis?', 'Retain both observations and investigate the difference', [('Keep only the first response', 'The second response may reveal a different need.'), ('Average the descriptions into a single invented quote', 'An invented quote misrepresents the evidence.'), ('Discard both because they disagree', 'Differences can be meaningful findings.')], 'des_synthesising_findings', 'analysing-user-research', 'Analysing user research', 'Analyse observations for patterns and differences rather than assuming all users behave alike.'),
research('A synthesis board contains many notes on form errors. Which action best supports a defensible finding?', 'Group related notes and check their original context', [('Group by sticky-note colour alone', 'Note colour does not establish a shared user need.'), ('Write a conclusion before examining notes', 'This can impose a conclusion on the evidence.'), ('Remove notes that mention successful completion', 'Success observations may qualify the finding.')], 'des_synthesis_and_affinity_mapping', 'analysing-user-research', 'Analysing user research', 'Bring observations together to identify patterns and use evidence to develop findings.'),
research('A researcher observes confusion but is unsure whether the label or page layout caused it. How should the finding be recorded?', 'Describe the observed confusion and label the cause as uncertain', [('State the label caused it as a proven fact', 'The cause is not established by the observation alone.'), ('Omit the observation until the cause is known', 'The observed difficulty is still useful evidence.'), ('Attribute the cause to every user', 'The evidence does not establish a universal cause.')], 'des_synthesising_findings', 'analysing-user-research', 'Analysing user research', 'Separate observations from interpretation and use evidence to develop findings.', 2, 1, 2),
research('A team is deciding between two research findings. Which evidence handling is strongest?', 'Compare supporting and conflicting observations in their original context', [('Count only notes that support the favoured design', 'This excludes potentially important contrary evidence.'), ('Treat the loudest stakeholder view as a participant observation', 'Stakeholder preference is not a participant observation.'), ('Merge all notes without preserving their context', 'The team can no longer trace the interpretation to evidence.')], 'des_synthesis_across_methods', 'analysing-user-research', 'Analysing user research', 'Bring observations together, consider patterns and differences, and use evidence to develop findings.', 2, 2, 2),
research('A researcher wants to reuse interview recordings for a different study. What should happen first?', 'Check the consent and purpose originally agreed and seek further consent if needed', [('Assume consent for one study covers any future use', 'Consent can be limited to the original purpose.'), ('Share recordings with the whole organisation by default', 'Access should be restricted and consistent with consent.'), ('Remove the session date and assume consent is unnecessary', 'Removing one detail does not establish permission for reuse.')], 'des_research_ops', 'using-personal-data-in-user-research', 'Using personal data in user research', 'Explain how participant data will be used and handle it in line with the agreed purpose.', 2, 2, 2),
research('A participant agrees to take part but declines recording. What should the team do?', 'Respect the choice and use an agreed alternative such as notes', [('Record anyway for analysis quality', 'The participant did not agree to recording.'), ('Assume participation implies recording consent', 'Taking part does not automatically authorise recording.'), ('Ask a colleague to record without telling them', 'This bypasses the participant choice.')], 'des_research_ops', 'using-personal-data-in-user-research', 'Using personal data in user research', 'Tell participants how data will be collected and used and respect their choices.'),
research('A team stores research notes containing personal details. What is a suitable operational practice?', 'Restrict access to people who need the notes and follow the retention plan', [('Share the notes with everyone for convenience', 'Broad access exposes unnecessary personal information.'), ('Keep identifiable notes indefinitely by default', 'Retention should be limited by the agreed plan.'), ('Post the raw notes in a public project channel', 'This exposes participant information unnecessarily.')], 'des_research_ops', 'using-personal-data-in-user-research', 'Using personal data in user research', 'Protect participant data, limit access and retain it only as needed for the stated purpose.', 2, 1, 2),
research('Before a session, a participant asks what happens to their recording. What should the researcher provide?', 'A clear explanation of its use, access and retention before consent', [('A promise to decide later without informing them', 'The participant cannot make an informed choice.'), ('Only the prototype version number', 'That does not explain how their data will be handled.'), ('A statement that participation automatically means public release', 'This does not provide an appropriate informed choice.')], 'des_research_ops', 'using-personal-data-in-user-research', 'Using personal data in user research', 'Explain what participant data will be collected, how it will be used and who can access it.', 2, 1, 2),
research('A participant wants to stop a research session halfway through. What should the facilitator do?', 'Respect the decision and explain any agreed next steps for their data', [('Require them to finish because they accepted an incentive', 'Participation should not be forced.'), ('Continue recording while negotiating', 'Continuing without agreement ignores their decision.'), ('Tell them withdrawal changes their service eligibility', 'Research participation should not be presented as a condition of service access.')], 'des_research_ops', 'using-personal-data-in-user-research', 'Using personal data in user research', 'Explain participation and data use clearly and respect a participant decision to withdraw.', 2, 2, 2),
]


# Multi-criterion scenarios score each principle and decision explicitly.
HARDER = [
    item('A form has a missing email and an impossible date. It marks both in red and gives one generic error. Which revision addresses both detected errors?',
         'Identify each field and describe its error in text',
         [('Keep the generic summary but give each field a red border', 'The affected fields and errors are not identified in text.'),
          ('Explain the email error in text but leave the date marked only in red', 'The detected date error is still not described in text.'),
          ('List both field names but do not describe either error', 'The descriptions of the errors are missing.')],
         'des_error_identification', 'error-identification', 'Error Identification',
         'Detected input errors must identify the affected item and describe the error in text.', 2, 3, 3),
    item('A form has a date field requiring day, month and year. The placeholder gives an example but vanishes on typing. Which revision is best?',
         'Keep a visible date label and format instruction outside the field',
         [('Keep the example only in the placeholder and add an accessible name', 'The visible format instruction still disappears.'),
          ('Add a visible date label but leave the format only in the placeholder', 'The format instruction disappears while typing.'),
          ('Show a format instruction only after an invalid submission', 'The instruction is unavailable before entry.')],
         'des_wcag_guidelines', 'labels-or-instructions', 'Labels or Instructions',
         'Labels or instructions are provided when content requires user input.', 2, 2, 3),
    item('A product photo is the only content of a product link. A separate decorative flourish follows it. Which alternatives suit both images?',
         'Name the linked product for the photo and leave the flourish alternative empty',
         [('Name the linked product and describe the flourish in detail', 'A decorative image should be ignorable rather than add redundant content.'),
          ('Leave both alternatives empty', 'The image-only link needs a purpose.'),
          ('Describe the photo colours and leave the flourish alternative empty', 'The link purpose remains unclear.')],
         'des_alt_text', 'non-text-content', 'Non-text Content',
         'Alternatives identify the purpose of image controls, while pure decoration can be ignored.', 2, 3, 3),
    item('A menu trigger is keyboard accessible, but arrowing through its choices stops at the last item and focus cannot leave. Which fix addresses the whole problem?',
         'Make all choices keyboard operable and provide a keyboard way to leave',
         [('Enable all choices but provide no keyboard way to leave', 'The keyboard trap remains.'),
          ('Allow focus to leave but leave choices pointer-only', 'The choices remain inoperable by keyboard.'),
          ('Keep only the trigger keyboard operable', 'The choices and exit remain inaccessible.')],
         'des_keyboard_navigation', 'no-keyboard-trap', 'No Keyboard Trap',
         'Keyboard users must be able to move focus away from a component; functionality must also be keyboard operable.', 2, 3, 3),
    research('A study tests whether first-time and returning users can find a renewal form. Which plan avoids both a recruitment gap and a leading task?',
             'Recruit both groups and ask participants to show how they would renew',
             [('Recruit both groups and tell them which renewal link to click', 'The task reveals the control being tested.'),
              ('Recruit only returning users and ask how they would renew', 'The study omits first-time users.'),
              ('Recruit only first-time users and tell them which link to click', 'The sample omits returning users and the task leads participants.')],
             'des_research_planning', 'recruiting-user-research-participants', 'Recruiting user research participants',
             'Recruit participants reflecting the range of users and use tasks that do not lead them to a desired answer.', 2, 3, 3),
    research('A participant agrees to notes but declines recording. A colleague wants to use the session in a separate study. Which plan respects both constraints?',
             'Take agreed notes, and check the consent and purpose before any reuse',
             [('Take agreed notes and reuse them for any study without checking', 'Permission to take notes does not automatically cover other purposes.'),
              ('Record the session but check consent before later reuse', 'The participant declined recording.'),
              ('Record the session and reuse it because participation was agreed', 'Participation does not imply recording or reuse consent.')],
             'des_research_ops', 'using-personal-data-in-user-research', 'Using personal data in user research',
             'Explain collection and use of participant data and respect the purposes and choices agreed.', 2, 3, 3),
]
ITEMS.extend(HARDER)
ITEMS.extend(ITEMS_LAWS)
ITEMS.extend(ITEMS_HARDER)
ITEMS.extend(ITEMS_GAPS)


def generate(seed=0):
    rng = random.Random(seed)
    rows = []
    for index, entry in enumerate(ITEMS, 1):
        choices, explanation = numeric_choices(entry['numeric']) if 'numeric' in entry else (list(entry['choices']), entry['solution'])
        rng.shuffle(choices)
        calc = entry.get('calculation', 2 if 'numeric' in entry else 1)
        parts = dict(concepts=entry['concepts'], length=entry['length'], insight=entry['insight'], calculation=calc)
        rows.append(dict(id=f'g_design_mcq_{index:04}', family='design_mcq', format='mcq',
                         question_text=entry['question_text'], options=[c[0] for c in choices],
                         answer='ABCD'[next(i for i, c in enumerate(choices) if not c[1])],
                         distractor_reasons=[c[1] for c in choices], solution=explanation,
                         tests=entry['tests'], source=entry['source'], checked_by='anchor+code' if 'numeric' in entry else entry['checked_by'],
                         difficulty_parts=parts, difficulty_raw=sum(parts.values())))
    return rows


if __name__ == '__main__':
    print(write_items('design_mcq', generate()))
