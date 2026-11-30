"""Harder and multi-criterion design_mcq items (medium and hard tiers)."""
from bank.families.design_mcq.items_laws import law, heuristic

W3C = 'Copyright (c) World Wide Web Consortium. https://www.w3.org/copyright/document-license-2023/'
BASE = 'https://www.w3.org/WAI/WCAG22/Understanding/'
GOV = 'Contains public sector information licensed under the Open Government Licence v3.0.'


def wcag_source(page, title, anchor):
    return dict(
        title=title,
        url=BASE + page + '.html',
        licence='W3C Document License 2023',
        quote=False,
        anchor=anchor,
        attribution=W3C,
    )


def gov_source(page, title, anchor):
    return dict(
        title=title,
        url='https://www.gov.uk/service-manual/user-research/' + page,
        licence='Open Government Licence v3.0',
        quote=False,
        anchor=anchor,
        attribution=GOV,
    )


def nng_source(title, slug, anchor):
    return dict(
        title=title,
        url=f'https://www.nngroup.com/articles/{slug}/',
        licence='NN/g copyright: cited, not quoted',
        quote=False,
        anchor=anchor,
        attribution=f'{title}, nngroup.com/articles/{slug}',
    )


def wcag_item(stem, correct, wrong, skill, page, title, anchor, parts, solution=None):
    concepts, length, insight, calc = parts
    return dict(
        question_text=stem,
        choices=[(correct, '')] + wrong,
        tests=[dict(skill=skill, w=0.7), dict(skill='des_wcag_guidelines', w=0.3)]
        if skill != 'des_wcag_guidelines'
        else [dict(skill=skill, w=1.0)],
        source=wcag_source(page, title, anchor),
        concepts=concepts,
        length=length,
        insight=insight,
        calculation=calc,
        solution=solution or correct,
        checked_by='anchor',
    )


def research_item(stem, correct, wrong, skill, page, title, anchor, parts, solution=None, second_skill='des_research_planning'):
    concepts, length, insight, calc = parts
    tests = (
        [dict(skill=skill, w=0.7), dict(skill=second_skill, w=0.3)]
        if skill != second_skill
        else [dict(skill=skill, w=1.0)]
    )
    return dict(
        question_text=stem,
        choices=[(correct, '')] + wrong,
        tests=tests,
        source=gov_source(page, title, anchor),
        concepts=concepts,
        length=length,
        insight=insight,
        calculation=calc,
        solution=solution or correct,
        checked_by='anchor',
    )


def flow_item(stem, correct, wrong, src, parts, solution):
    concepts, length, insight, calc = parts
    return dict(
        question_text=stem,
        choices=[(correct, '')] + wrong,
        tests=[dict(skill='des_user_flows', w=1.0)],
        source=src,
        concepts=concepts,
        length=length,
        insight=insight,
        calculation=calc,
        solution=solution,
        checked_by='anchor',
    )


def contrast_multi_item(stem, pairs, wrong_labels, page, title, anchor, parts):
    concepts, length, insight, calc = parts
    return dict(
        question_text=stem,
        numeric=('contrast_multi', pairs, wrong_labels),
        tests=[dict(skill='des_wcag_contrast_ratios', w=0.7), dict(skill='des_wcag_guidelines', w=0.3)],
        source=wcag_source(page, title, anchor),
        concepts=concepts,
        length=length,
        insight=insight,
        calculation=calc,
        checked_by='anchor+code',
    )


ITEMS_HARDER = [
    # -----------------------------------------------------------------------
    # 1. WCAG CONTRAST MULTI-PAIR (3 medium, 3 hard)
    # -----------------------------------------------------------------------
    contrast_multi_item(
        'Evaluate WCAG 2.2 AA contrast for two light-theme pairs (no exceptions apply): '
        '(A) 15px regular body text `#777777` on `#ffffff` (needs 4.5:1); '
        '(B) 24px regular heading `#949494` on `#ffffff` (large text, needs 3.0:1). '
        'Which decision is correct?',
        [('Pair A', '777777', 'ffffff', 4.5), ('Pair B', '949494', 'ffffff', 3.0)],
        'only_a_fails',
        'contrast-minimum',
        'Contrast (Minimum)',
        'Normal text requires at least 4.5:1 while large text (at least 24px regular or 18.67px bold) requires 3:1.',
        (2, 3, 2, 3),  # raw 10 (medium)
    ),
    contrast_multi_item(
        'Evaluate WCAG 2.2 AA contrast for two dark-theme pairs (no exceptions apply): '
        '(A) 14px regular caption `#64748b` on `#0f172a` (needs 4.5:1); '
        '(B) 16px regular body text `#94a3b8` on `#0f172a` (needs 4.5:1). '
        'Which decision is correct?',
        [('Pair A', '64748b', '0f172a', 4.5), ('Pair B', '94a3b8', '0f172a', 4.5)],
        'only_a_fails',
        'contrast-minimum',
        'Contrast (Minimum)',
        'Dark-mode normal text must still reach at least 4.5:1 against its dark surface.',
        (2, 3, 3, 3),  # raw 11 (medium)
    ),
    contrast_multi_item(
        'Evaluate WCAG 2.2 AA contrast for two banner pairs (no exceptions apply): '
        '(A) 14px regular warning text `#d97706` on `#fffbeb` (needs 4.5:1); '
        '(B) 14px regular alert text `#e53935` on `#ffffff` (needs 4.5:1). '
        'Which decision is correct?',
        [('Pair A', 'd97706', 'fffbeb', 4.5), ('Pair B', 'e53935', 'ffffff', 4.5)],
        'both_fail',
        'contrast-minimum',
        'Contrast (Minimum)',
        'Every normal-text warning or error state must reach at least 4.5:1 against its background.',
        (2, 3, 2, 3),  # raw 10 (medium)
    ),
    contrast_multi_item(
        'Check WCAG 2.2 AA contrast across three UI pairs (no exceptions apply): '
        '(A) 16px regular link `#1e88e5` on `#ffffff` (needs 4.5:1); '
        '(B) 14px regular label `#767676` on `#ffffff` (needs 4.5:1); '
        '(C) 24px regular heading `#969696` on `#ffffff` (large text, needs 3.0:1). '
        'Which pairs fail WCAG 2.2 AA?',
        [('Pair A', '1e88e5', 'ffffff', 4.5), ('Pair B', '767676', 'ffffff', 4.5), ('Pair C', '969696', 'ffffff', 3.0)],
        'ac_fail',
        'contrast-minimum',
        'Contrast (Minimum)',
        'Check each element against its own threshold: 4.5:1 for normal text and 3:1 for large text.',
        (3, 4, 3, 4),  # raw 14 (hard)
    ),
    contrast_multi_item(
        'Check WCAG 2.2 AA contrast across three dashboard tokens (no exceptions apply): '
        '(A) 14px regular metadata `#64748b` on `#f8fafc` (needs 4.5:1); '
        '(B) 14px regular warning `#b45309` on `#fffbeb` (needs 4.5:1); '
        '(C) active focus border `#1e88e5` on `#ffffff` (non-text UI component, needs 3.0:1). '
        'Which pairs fail WCAG 2.2 AA?',
        [('Pair A', '64748b', 'f8fafc', 4.5), ('Pair B', 'b45309', 'fffbeb', 4.5), ('Pair C', '1e88e5', 'ffffff', 3.0)],
        'none_fail',
        'non-text-contrast',
        'Non-text Contrast',
        'Normal text must reach 4.5:1 while active user-interface components and graphical boundaries require at least 3:1.',
        (4, 4, 3, 4),  # raw 15 (hard)
    ),
    contrast_multi_item(
        'Check WCAG 2.2 AA contrast across three error and icon tokens (no exceptions apply): '
        '(A) 18px regular subheading `#e53935` on `#ffffff` (still normal text under 24px, needs 4.5:1); '
        '(B) 14px regular error `#d32f2f` on `#ffffff` (needs 4.5:1); '
        '(C) 20px input border `#969696` on `#ffffff` (non-text UI component, needs 3.0:1). '
        'Which pairs fail WCAG 2.2 AA?',
        [('Pair A', 'e53935', 'ffffff', 4.5), ('Pair B', 'd32f2f', 'ffffff', 4.5), ('Pair C', '969696', 'ffffff', 3.0)],
        'ac_fail',
        'non-text-contrast',
        'Non-text Contrast',
        '18px regular text is below the 24px (18pt) large-text threshold so it requires 4.5:1, and UI borders require 3:1.',
        (4, 4, 4, 4),  # raw 16 (hard)
    ),

    # -----------------------------------------------------------------------
    # 2. FOCUS ORDER (2 medium, 2 hard)
    # -----------------------------------------------------------------------
    wcag_item(
        'A disclosure panel opens directly below a "Filter options" button, but the panel markup is appended to the end of the document body. When keyboard users expand it and press Tab, focus jumps to the footer instead of the filters. What is the best fix?',
        'Insert or move the panel in the DOM immediately after its trigger button so tab order follows the visual layout',
        [('Add a high positive tabindex to every checkbox inside the panel', 'Positive tabindex values brittlely override natural order across the rest of the page.'),
         ('Automatically focus the browser address bar when the panel opens', 'Leaving the page removes the user from the filter task.'),
         ('Make the panel non-focusable so tabbing skips straight to the footer', 'Skip-over prevents keyboard users from reaching the filters.')],
        'des_focus_order',
        'focus-order',
        'Focus Order',
        'DOM order of dynamically revealed content should match its visual position so tabbing preserves meaning and operability.',
        (2, 3, 3, 1),  # raw 9 (medium)
        'Placing the expanded panel right after its trigger in DOM order keeps keyboard navigation aligned with visual layout without brittle tabindex overrides.',
    ),
    wcag_item(
        'A checkout page visually displays a two-column layout: shipping address on the left and order summary on the right. In HTML, the order summary is placed first and floated right, so keyboard focus visits the entire summary before reaching any shipping input. Which revision best respects focus order?',
        'Order the DOM so shipping inputs come before the summary sidebar, matching the left-to-right reading flow',
        [('Keep the summary first in the DOM and ask users to press Shift+Tab backwards', 'Requiring backwards navigation breaks predictable task sequence.'),
         ('Remove the shipping inputs from the tab order to shorten navigation', 'Removing form inputs blocks keyboard completion.'),
         ('Duplicate the summary controls inside the shipping section', 'Duplicate controls add clutter and conflicting tab stops.')],
        'des_focus_order',
        'focus-order',
        'Focus Order',
        'When CSS layout reorders columns, keyboard sequence must still preserve logical meaning and task flow.',
        (2, 4, 3, 1),  # raw 10 (medium)
        'Matching DOM order to the primary left-to-right workflow keeps tab traversal aligned with the visual task sequence.',
    ),
    wcag_item(
        'A product table lets users delete rows via a button on each row. Pressing Delete opens a confirmation dialog; after confirming, that row is removed from the DOM. Where should focus move when the dialog closes?',
        'Move focus to the next surviving row action, the previous row if it was last, or a clear table-level heading/container if empty',
        [('Return focus to the deleted button element without checking if it still exists', 'Focus on a removed element falls back unpredictably to the document body.'),
         ('Always send focus back to the main site logo at the top of the page', 'Jumping to the top forces keyboard users to tab through the whole header again.'),
         ('Leave focus inside the hidden closed dialog container', 'Hidden controls cannot receive meaningful interaction.')],
        'des_focus_order',
        'focus-order',
        'Focus Order',
        'When a trigger is deleted as part of an action, focus must move to a predictable surviving context rather than getting lost.',
        (3, 4, 4, 1),  # raw 12 (hard)
        'Because the original trigger was deleted, placing focus on an adjacent row or fallback heading preserves location context.',
    ),
    wcag_item(
        'A single-page application changes views when a user selects a project card, updating the main heading and content without a full page reload. Keyboard focus remains on the old navigation state or resets randomly. Which combination best preserves focus order and orientation?',
        'Update the document title and move focus cleanly to the new view heading or main landmark after navigation completes',
        [('Focus the last footer link on every route change', 'Placing focus at the bottom forces users to reverse-tab through the page.'),
         ('Prevent client-side links from receiving focus so the URL changes silently', 'Silencing focus traps keyboard users on the previous view.'),
         ('Set positive tabindex values on every paragraph in the new view', 'Non-interactive paragraphs should not become tab stops; positive tabindex breaks global order.')],
        'des_focus_order',
        'focus-order',
        'Focus Order',
        'Client-side route transitions should manage focus to a predictable landmark or main heading so keyboard users do not lose their place.',
        (4, 4, 4, 1),  # raw 13 (hard)
        'Managing focus to the new view heading or main container after a client-side transition keeps navigation predictable.',
    ),

    # -----------------------------------------------------------------------
    # 3. KEYBOARD NAVIGATION (2 medium, 1 hard)
    # -----------------------------------------------------------------------
    wcag_item(
        'A calendar widget allows keyboard users to tab onto the month grid, then uses arrow keys to move across days and Enter to pick a date. However, pressing Tab inside the grid advances cell-by-cell through all 31 days before reaching the "Apply" button. What is the best improvement?',
        'Use a roving tabindex so the grid is one Tab stop, arrow keys move between days, and Tab exits straight to "Apply"',
        [('Remove keyboard arrow navigation so users only press Tab 31 times', 'Making users tab through 31 days makes the widget tedious rather than efficient.'),
         ('Trap Tab inside the calendar until a date is chosen and disallow Escape', 'Trapping focus violates No Keyboard Trap.'),
         ('Require clicking the Apply button with a mouse after choosing a date by arrow keys', 'Partial pointer dependency breaks full keyboard operability.')],
        'des_keyboard_navigation',
        'keyboard',
        'Keyboard',
        'Composite widgets should stay keyboard operable with predictable entry and exit without forcing excessive tab stops.',
        (2, 4, 3, 1),  # raw 10 (medium)
        'A roving tabindex keeps every day reachable by arrow keys while letting Tab move efficiently past the grid to the Apply button.',
    ),
    wcag_item(
        'A Kanban board lets mouse users drag task cards between "To Do" and "Done" columns, but has no keyboard equivalent. A designer argues dragging is path-dependent and exempt from keyboard rules. Why is that argument flawed, and what fixes it?',
        'Moving a card between columns depends only on the end column, not a continuous freehand path; add a keyboard move menu or reorder buttons',
        [('Dragging any UI card is exempt from WCAG keyboard rules because a mouse drag has a trajectory', 'Freehand drawing is path-dependent; moving an item between discrete columns is not.'),
         ('Keep drag-only behaviour and add an instruction telling keyboard users to use touch', 'Instructing users to switch devices does not satisfy keyboard operability.'),
         ('Allow keyboard focus on the card without any way to change its column', 'Focus without a move action leaves the functionality inoperable.')],
        'des_keyboard_navigation',
        'dragging-movements',
        'Dragging Movements',
        'Actions using dragging must offer a single-pointer or keyboard-operable alternative unless the path itself is essential.',
        (3, 3, 3, 1),  # raw 10 (medium)
        'Reordering or moving cards between columns depends on the destination rather than the drag path, so a keyboard action menu or move control is required.',
    ),
    wcag_item(
        'A web email client triggers "Archive" whenever the user presses the single letter "a" anywhere outside a text input. Voice-dictation users report accidentally archiving emails while speaking commands containing the word "a". Which WCAG-compliant redesign solves the problem?',
        'Allow users to turn off single-character shortcuts, remap them to include a modifier key like Alt/Ctrl, or limit them to when a specific control has focus',
        [('Keep the bare "a" shortcut active globally and show an undo toast for two seconds', 'An undo toast helps recovery after error, but SC 2.1.4 still requires a way to turn off, remap, or scope single-key shortcuts.'),
         ('Disable all keyboard shortcuts permanently across the entire email client', 'Shortcuts with modifier keys are safe for speech users and preserve power-user efficiency.'),
         ('Move the global shortcut from "a" to "e" so fewer words trigger it', 'Any single-letter global shortcut can still be triggered inadvertently by speech input.')],
        'des_keyboard_navigation',
        'character-key-shortcuts',
        'Character Key Shortcuts',
        'Single-character keyboard shortcuts must be disableable, remappable with a non-printable modifier, or active only on focus.',
        (4, 4, 4, 1),  # raw 13 (hard)
        'WCAG 2.2 SC 2.1.4 requires that single-character shortcuts can be turned off, remapped to include a modifier key, or restricted to component focus.',
    ),

    # -----------------------------------------------------------------------
    # 4. ALT TEXT (2 medium, 2 hard)
    # -----------------------------------------------------------------------
    wcag_item(
        'A button contains an SVG trash icon alongside the visible text "Delete draft". Adding alt/aria-label "trash can icon" causes screen readers to announce "trash can icon Delete draft button". What is the cleanest fix?',
        'Hide the decorative icon from assistive technology (e.g., aria-hidden="true") so the button announces simply as "Delete draft"',
        [('Give the icon aria-label="Delete draft" as well so both icon and text match', 'Duplicating the visible text makes screen readers announce "Delete draft Delete draft".'),
         ('Remove the visible "Delete draft" text and rely only on the icon label', 'Removing visible labels harms sighted users who may misread the icon.'),
         ('Describe the SVG stroke width and colour inside the accessible name', 'Visual styling details add noise rather than purpose.')],
        'des_alt_text',
        'non-text-content',
        'Non-text Content',
        'When an icon accompanies visible text that already names the control, the redundant icon should be hidden from assistive technology.',
        (2, 3, 3, 1),  # raw 9 (medium)
        'Because the visible text already labels the button, hiding the accompanying icon prevents duplicate or noisy announcements.',
    ),
    wcag_item(
        'A product card wraps both a thumbnail image and the heading "Merino Wool Scarf" inside two adjacent links to the same product page. Screen reader users hear the link announced twice in a row. Which approach keeps the thumbnail clickable while fixing the redundancy?',
        'Combine image and heading into one link and give the thumbnail an empty alt="" because the link text already names the destination',
        [('Put alt="Merino Wool Scarf" on the separate image link and keep both links', 'Keeping two adjacent links with identical text creates repetitive tab stops.'),
         ('Put alt="Product thumbnail" on the image link', 'Generic text like "Product thumbnail" does not identify which product the link opens.'),
         ('Remove the product heading text and leave only the thumbnail image link', 'Removing visible product titles hurts scanning for all users.')],
        'des_alt_text',
        'non-text-content',
        'Non-text Content',
        'Combining an adjacent image and text pointing to the same destination allows empty alt text on the image without losing link purpose.',
        (3, 3, 3, 1),  # raw 10 (medium)
        'Wrapping image and text in a single link with alt="" on the image eliminates duplicate tab stops and repetitive announcements.',
    ),
    wcag_item(
        'An analytics report displays a multi-series scatter plot comparing 400 clinics across cost and wait time, with clusters and outliers discussed in the report. What combination of text alternatives satisfies WCAG 2.2 SC 1.1.1?',
        'Provide a short alt text naming the chart subject plus an adjacent data table or structured long description conveying the clusters, outliers, and values',
        [('Pack all 400 clinic data points into the alt attribute string', 'Screen readers read alt attributes as one uninterrupted block without table navigation or structure.'),
         ('Give the chart alt="" because the report prose mentions two of the outliers', 'Omitting an alternative leaves the full trend and remaining data unavailable.'),
         ('Set alt="Scatter plot image" without any table or long description', 'A generic label identifies the medium, not the equivalent data meaning.')],
        'des_alt_text',
        'non-text-content',
        'Non-text Content',
        'Complex charts need both a concise identifying alt text and a structured long alternative such as an accessible data table or prose summary.',
        (3, 4, 4, 1),  # raw 12 (hard)
        'Complex data visualisations require a short alt label paired with a navigable data table or thorough text equivalent.',
    ),
    wcag_item(
        'A status table displays a green circle icon in the "Compliance" column with no visible text, and uses alt="green circle" on the image. What is wrong with this alternative, and what fixes both alt text and non-colour clarity?',
        'Saying "green circle" describes appearance rather than status meaning; replace it with visible text or an icon paired with meaningful status text like "Compliant"',
        [('Change the alt text to "circle icon" so colour is not mentioned', '"circle icon" still fails to convey whether the row is compliant or failing.'),
         ('Leave alt="green circle" and add a hover tooltip only', 'Hover tooltips do not appear for keyboard or touch users, and alt text still lacks status meaning.'),
         ('Set alt="" on the green circle so screen readers skip the column', 'Hiding the only indicator in the cell removes the compliance status completely.')],
        'des_alt_text',
        'non-text-content',
        'Non-text Content',
        'Text alternatives must convey the same information or status meaning as the image, not merely its visual shape or colour.',
        (4, 4, 4, 1),  # raw 13 (hard)
        'An informative status icon must convey its meaning ("Compliant") rather than its appearance ("green circle"), and visible text also avoids colour-only reliance.',
    ),

    # -----------------------------------------------------------------------
    # 5. ERROR IDENTIFICATION (1 medium, 1 hard)
    # -----------------------------------------------------------------------
    wcag_item(
        'On form submission, two fields fail validation: "Start date" is in the past and "Discount code" is expired. The page inserts a top summary banner listing both errors, but moves focus nowhere and leaves the fields unmarked. Which revision best meets error identification and recovery?',
        'Move focus to the linked error summary, show inline text errors next to each marked field, and keep the user’s entered values',
        [('Keep only the top summary banner without inline field messages or links', 'Users must hunt down which fields failed and cannot jump straight to them.'),
         ('Clear both fields automatically and highlight their borders in red', 'Clearing inputs destroys context and red borders alone do not describe the errors in text.'),
         ('Show an alert popup listing "2 errors found" without naming the fields', 'A count without field names or descriptions does not identify what to fix.')],
        'des_error_identification',
        'error-identification',
        'Error Identification',
        'Pair a focusable error summary linking to affected inputs with field-level text descriptions while preserving user input.',
        (3, 3, 3, 1),  # raw 10 (medium)
        'Focusing an error summary with links plus inline text error messages makes both errors discoverable and straightforward to repair.',
    ),
    wcag_item(
        'A password-creation field rejects "sunnyday" and shows "Password invalid" in text. Users repeatedly fail because the rule (minimum 12 characters with one number) is hidden until after launch support calls. Which change satisfies both Error Identification and Error Suggestion?',
        'Identify the password field in text and state the exact rule it missed (e.g., "Use at least 12 characters including one number") without clearing the field',
        [('Keep "Password invalid" because naming the field satisfies Error Identification and rules risk security', 'Stating length and character requirements does not compromise security and prevents repeated failed guesses.'),
         ('Turn the border red and show an empty password strength bar', 'Colour and an empty bar do not describe the specific fix in text.'),
         ('Wait until the entire multi-page wizard finishes before mentioning the password rule', 'Delayed validation forces users to backtrack across completed steps.')],
        'des_error_identification',
        'error-suggestion',
        'Error Suggestion',
        'When an input error is detected and suggestions for correction are known, describe how to fix the error unless doing so compromises security.',
        (4, 4, 4, 1),  # raw 13 (hard)
        'Stating the missing length and number requirements directly beside the field combines clear error identification with actionable correction guidance.',
    ),

    # -----------------------------------------------------------------------
    # 6. WCAG GUIDELINES GENERAL / COMBINED (2 medium, 2 hard)
    # -----------------------------------------------------------------------
    wcag_item(
        'A compact icon toolbar places 20 by 20 CSS pixel edit buttons directly beside each other with 0px gap between buttons. A developer claims they pass WCAG 2.2 SC 2.5.8 because 20px is close to 24px. Why does this fail?',
        'Each 20x20 target fails the 24x24 minimum and has 0px spacing, so a 24px circle centred on one target overlaps its neighbour',
        [('20x20 buttons always pass as long as they have a visible tooltip', 'Tooltips do not enlarge target hit area or satisfy spacing exceptions.'),
         ('Adjacent buttons qualify as inline text links and are exempt', 'Standalone toolbar icon buttons are not inline links inside a sentence of text.'),
         ('Doubling screen brightness compensates for target spacing under WCAG 2.2', 'Brightness affects display output, not pointer target geometry.')],
        'des_wcag_guidelines',
        'target-size-minimum',
        'Target Size (Minimum)',
        'Undersized targets under 24 by 24 CSS pixels only pass the spacing exception if 24px-diameter circles centred on them do not intersect another target.',
        (3, 3, 3, 1),  # raw 10 (medium)
        'With 20x20 targets and 0px spacing, centres are only 20px apart so 24px spacing circles overlap; either enlarge targets to 24x24 or add at least 4px gap.',
    ),
    wcag_item(
        'A form uses placeholder text "MM/YY" inside an expiry input with no external visible label, and adds an aria-label="Expiry date". Why does this still fail WCAG 2.2 guidance for sighted and cognitive accessibility?',
        'The placeholder vanishes as soon as the user starts typing, removing the visible label and format hint during entry and review',
        [('Adding aria-label satisfies all users because assistive technology ignores placeholders', 'Sighted users and people with memory difficulties still lose the visible label once they type.'),
         ('Placeholders fail only when their contrast is above 4.5:1', 'Disappearing context while typing is a label persistence issue regardless of contrast.'),
         ('Replacing "MM/YY" with an asterisk solves the missing visible label', 'An unexplained asterisk does not tell users what the field expects.')],
        'des_wcag_guidelines',
        'labels-or-instructions',
        'Labels or Instructions',
        'Visible labels and format instructions should remain persistently visible rather than disappearing when a user enters text.',
        (3, 3, 3, 1),  # raw 10 (medium)
        'An aria-label helps screen readers, but a vanishing placeholder still leaves sighted users without a label or format clue after typing.',
    ),
    wcag_item(
        'An authentication step blocks password pasting ("onpaste=return false") and requires retyping a 6-digit code within 30 seconds from an email app. Which two WCAG 2.2 barriers does this create?',
        'It blocks password managers and copy-paste (Accessible Authentication) and imposes a tight time limit without extend/disable controls (Timing Adjustable)',
        [('It violates only Use of Color because 6-digit codes appear in grey', 'The primary barriers are cognitive transcription/paste blocking and an unadjustable short timeout.'),
         ('Blocking paste improves accessibility by preventing accidental double-entry', 'Blocking paste forces transcription from memory or switching windows, hurting cognitive and motor access.'),
         ('A 30-second code window is exempt because authentication never falls under Timing Adjustable', 'Security flows should still avoid arbitrary short timeouts or provide accessible alternatives/longer windows.')],
        'des_wcag_guidelines',
        'accessible-authentication-minimum',
        'Accessible Authentication (Minimum)',
        'Avoid cognitive function tests such as memorising or transcribing codes without copy-paste support, and avoid tight unadjustable time limits.',
        (4, 4, 4, 1),  # raw 13 (hard)
        'Disabling paste prevents password managers and copy-paste recovery, while a strict 30-second window leaves users insufficient time to switch apps and complete entry.',
    ),
    wcag_item(
        'A live notification badge updates inside a dashboard using `aria-live="assertive"` every 5 seconds with stock ticker prices, while errors on a form below use no live region at all. What is the best accessibility fix?',
        'Remove assertive live announcements from the frequent ticker updates and use polite status announcements for meaningful form errors',
        [('Set `aria-live="assertive"` on both the ticker and every paragraph on the page', 'Assertive announcements on frequent updates continuously interrupt screen reader speech.'),
         ('Remove all live regions everywhere so screen readers stay quiet during form errors', 'Without status messages or focus management, form error feedback can go unnoticed.'),
         ('Hide the ticker visually with CSS `opacity: 0` while keeping `aria-live="assertive"`', 'Opacity zero leaves assistive technology announcing disruptive updates.')],
        'des_wcag_guidelines',
        'status-messages',
        'Status Messages',
        'Status messages should notify assistive technology appropriately without stealing focus or flooding users with assertive interruptions.',
        (4, 4, 4, 1),  # raw 13 (hard)
        'Frequent non-critical updates must not interrupt with assertive live regions, whereas important status changes benefit from polite announcements.',
    ),

    # -----------------------------------------------------------------------
    # 7. RESEARCH PLANNING (2 medium, 3 hard)
    # -----------------------------------------------------------------------
    research_item(
        'A product team has two weeks before redesigning an appeal flow. Stakeholders disagree on whether users abandon because they cannot understand eligibility rules or because the upload widget crashes. Which staged research plan best resolves both questions?',
        'Check server/analytics error logs for upload failures first, then run moderated usability sessions with realistic appeal tasks to observe comprehension',
        [('Send a 20-question Likert survey asking users whether they like the appeal flow', 'Satisfaction scores will not isolate upload crashes versus rule comprehension.'),
         ('Skip discovery and A/B test two new button colours on the final screen', 'Button colour tests do not diagnose rule comprehension or technical failure.'),
         ('Hold one focus group with internal customer-support managers only', 'Internal opinions cannot substitute for observing real users attempting the flow.')],
        'des_research_planning',
        'planning-user-research-for-your-service',
        'Planning user research for your service',
        'Combine existing behavioural evidence with targeted research methods matched to the team’s unanswered questions.',
        (3, 3, 3, 1),  # raw 10 (medium)
        'Checking logs separates technical upload crashes from comprehension issues, while moderated task sessions reveal where eligibility wording breaks down.',
    ),
    research_item(
        'A team wants to validate a brand-new expense policy tool with 5 unmoderated sessions, and plans to treat an 80% task completion rate as statistical proof that launch risk is low. What is the strongest methodological critique?',
        'Five sessions are suited to uncovering major qualitative usability issues, not estimating a reliable population completion percentage',
        [('Unmoderated sessions require at least 2 tasks per minute to be valid', 'Task pacing does not turn 5 sessions into a statistically reliable benchmark.'),
         ('Qualitative tests should always use 3 participants rather than 5', 'Reducing the sample further worsens both issue coverage and estimation.'),
         ('Completion rate should be replaced with asking participants if they would buy the tool', 'Hypothetical purchase questions do not measure task usability.')],
        'des_research_planning',
        'planning-user-research-for-your-service',
        'Planning user research for your service',
        'Choose sample sizes and research methods aligned with whether the decision requires qualitative discovery or quantitative measurement.',
        (3, 3, 3, 1),  # raw 10 (medium)
        'A 5-user round is valuable for spotting qualitative friction, but 5 observations have huge sampling variance and cannot justify a quantitative launch-rate claim.',
    ),
    research_item(
        'A team is deciding whether to replace a 3-step tax filing flow with a single long page. Half the team wants a generative interview study; the other half wants an unmoderated click-test. What is the best research plan for this specific decision?',
        'Run moderated comparative usability tests using realistic tax scenarios across both prototypes, counterbalancing order across participants',
        [('Run open discovery interviews without showing either flow and ask which layout sounds faster', 'Asking users to imagine speed without using the interface yields unreliable preference data.'),
         ('Show every participant the single-page prototype first, then tell them why the team prefers it', 'Fixed order plus researcher endorsement creates strong order and acquiescence bias.'),
         ('Measure only time-on-page in production analytics without checking error rates', 'Faster completion with higher filing errors indicates misunderstanding rather than success.')],
        'des_research_planning',
        'planning-user-research-for-your-service',
        'Planning user research for your service',
        'Select comparative task observation with counterbalanced exposure when evaluating two competing interaction structures.',
        (3, 4, 4, 1),  # raw 12 (hard)
        'Moderated, counterbalanced task testing measures both completion accuracy and friction across the two structures while controlling learning-order effects.',
    ),
    research_item(
        'A team wants to understand why rural claimants struggle with a digital identity check. Their draft plan proposes 10 remote video sessions over high-speed Wi-Fi with desktop prototypes only. What two planning flaws most threaten validity?',
        'Testing only on desktop over fast Wi-Fi excludes the mobile devices and patchy connectivity rural claimants actually face in context',
        [('Ten participants is far too many for any qualitative study', 'Ten sessions is a reasonable qualitative sample; the device and connectivity mismatch is the fatal flaw.'),
         ('Remote video sessions should be replaced by asking staff to fill out the form themselves', 'Internal staff testing does not capture real rural claimants’ constraints.'),
         ('The plan needs a System Usability Scale score before any participant starts the task', 'Administering SUS before tasks measures expectations rather than observed experience.')],
        'des_research_planning',
        'making-user-research-inclusive',
        'Making user research inclusive',
        'Plan research environments, devices, and methods so they reflect the real contexts and constraints of the users being studied.',
        (4, 4, 4, 1),  # raw 13 (hard)
        'Testing on desktop over fast Wi-Fi masks mobile-screen and slow-network failures that drive abandonment in rural contexts.',
    ),
    research_item(
        'Stakeholders ask the research team to run a single 60-minute study that simultaneously (1) discovers unmet needs for next year’s roadmap, (2) benchmarks task completion against a competitor, and (3) tests microcopy on a footer modal. What should the research lead plan instead?',
        'Separate the objectives by decision urgency: run focused usability testing for the immediate modal/flow decisions and schedule separate discovery interviews for roadmap needs',
        [('Cram all three methods into the 60-minute session by giving each topic 15 minutes', 'Mixing generative interviews, competitive benchmarking, and fine-grained copy checks in one hour compromises all three.'),
         ('Run only the footer modal microcopy test with 30 participants to satisfy every goal', 'Modal copy tests cannot uncover broad unmet roadmap needs.'),
         ('Ask participants during a survey to write a 5-year product roadmap', 'Users are experts in their problems, not in designing multi-year product roadmaps.')],
        'des_research_planning',
        'planning-user-research-for-your-service',
        'Planning user research for your service',
        'Scope each study round around aligned learning objectives and the decisions that must be made next.',
        (4, 4, 4, 1),  # raw 13 (hard)
        'Generative discovery and evaluative usability testing require different mindsets, samples, and session structures and should be separated by decision priority.',
    ),

    # -----------------------------------------------------------------------
    # 8. RECRUITING AND SAMPLING (3 medium, 3 hard)
    # -----------------------------------------------------------------------
    research_item(
        'A team testing an employee leave-request portal recruits 6 volunteers from the HR software team because they are available immediately. Why is this sample flawed, and who should replace them?',
        'HR software staff know the system structure and jargon; recruit non-HR employees across departments who only request leave occasionally',
        [('Recruit HR directors instead because they approve leave requests daily', 'Frequent approvers are still domain experts, not occasional leave submitters.'),
         ('Keep the 6 software staff and ask them to pretend they have never seen the portal', 'Experts cannot reliably unlearn internal mental models by pretending.'),
         ('Double the sample to 12 HR software staff to reduce variance', 'Larger samples from the wrong population still produce biased findings.')],
        'des_recruiting_and_sampling',
        'recruiting-user-research-participants',
        'Recruiting user research participants',
        'Avoid recruiting internal staff or domain experts as substitutes for the actual target users of a service.',
        (2, 3, 3, 1),  # raw 9 (medium)
        'Internal tool builders carry hidden mental models and workarounds; occasional submitters from other departments reveal real discoverability issues.',
    ),
    research_item(
        'To investigate why applicants drop out halfway through a mortgage form, a researcher posts a recruitment banner on the final "Application Submitted" confirmation page. What sampling error does this introduce?',
        'Survivorship bias — people who dropped out mid-form never reach the confirmation page, so only completers are sampled',
        [('Acquiescence bias — people on the confirmation page are too polite to critique', 'The primary error is structural exclusion of dropouts from the sampling frame.'),
         ('Recall bias — confirmation-page visitors took the test months ago', 'They just finished, so recall is fresh; the problem is they are all successful completers.'),
         ('Order bias — the banner appears after the form instead of before it', 'Order is irrelevant when the page itself filters out everyone who failed.')],
        'des_recruiting_and_sampling',
        'recruiting-user-research-participants',
        'Recruiting user research participants',
        'Recruit across outcomes, including people who struggled or abandoned, rather than sampling only users who completed the flow.',
        (2, 4, 3, 1),  # raw 10 (medium)
        'Sampling from the completion screen systematically excludes everyone who abandoned, hiding the exact drop-off barriers under study.',
    ),
    research_item(
        'A public transit app serves commuters, tourists, and riders with low vision. A team recruits only from an online panel of frequent tech-beta testers who sign up for paid surveys weekly. What is the main limitation of this screener?',
        'Professional panel testers and early adopters are unrepresentative of occasional riders, tourists, and assistive-technology users',
        [('Online panels are too expensive compared to testing with coworkers', 'Cost is secondary to representativeness; coworkers are also biased.'),
         ('Paid participants automatically give honest feedback regardless of digital skill', 'Compensation does not supply missing accessibility or domain diversity.'),
         ('Tourists never use public transit apps, so excluding them improves focus', 'Tourists are an explicit target group who rely heavily on clear wayfinding.')],
        'des_recruiting_and_sampling',
        'recruiting-user-research-participants',
        'Recruiting user research participants',
        'Screen out professional testers when needed and recruit across the real diversity of target users and access needs.',
        (3, 3, 3, 1),  # raw 10 (medium)
        'Frequent tech-beta testers learn UI conventions fast and under-represent tourists and low-vision riders.',
    ),
    research_item(
        'A team designing an eldercare portal cannot schedule seniors easily, so a stakeholder suggests interviewing only the product’s own customer-support agents as "proxies for seniors". When are proxy interviews acceptable, and what is the risk of stopping there?',
        'Support agents can give secondary context on common call themes, but they cannot reveal how seniors navigate the interface firsthand; include actual older adults and carers',
        [('Support agents are complete substitutes for older adults because they hear complaints daily', 'Hearing second-hand call summaries does not capture unspoken hesitation, reading strain, or navigation barriers.'),
         ('Never talk to support agents at all because internal knowledge contaminates research', 'Support logs and staff insights are helpful background context as long as they do not replace direct user observation.'),
         ('Interviewing 2 support agents is enough to validate accessibility compliance', 'Accessibility and usability must be tested with real users and assistive technologies.')],
        'des_recruiting_and_sampling',
        'making-user-research-inclusive',
        'Making user research inclusive',
        'Staff or carers can provide supporting context, but direct research with the actual target audience and people with access needs remains essential.',
        (3, 4, 4, 1),  # raw 12 (hard)
        'Support teams provide useful context on recurring tickets, yet direct observation with seniors is required to uncover live comprehension and interaction barriers.',
    ),
    research_item(
        'A recruitment screener asks "Are you comfortable using technology?" (Yes/No) and rejects everyone answering "No", while setting a quota only by age bracket. Why is this screener weak for an inclusive public service?',
        'A binary self-rating misses varied digital confidence and access needs, and age alone does not capture assistive-technology use or literacy barriers',
        [('It should recruit only people who answer "No" and exclude confident users completely', 'A public service needs to observe the full range of digital confidence, not only one extreme.'),
         ('Age brackets already predict screen-reader usage accurately without screening questions', 'Access needs and assistive-technology usage occur across all age groups.'),
         ('Self-reported comfort with technology is always more reliable than behavioural screening questions', 'Asking about specific tasks and tools people actually use is more reliable than vague self-ratings.')],
        'des_recruiting_and_sampling',
        'making-user-research-inclusive',
        'Making user research inclusive',
        'Screen using concrete behaviours, context, and access needs rather than relying solely on age or broad self-rated tech comfort.',
        (4, 4, 4, 1),  # raw 13 (hard)
        'Behavioural screening questions (devices, tasks, assistive tools) capture real variation across digital confidence and access needs far better than a yes/no self-rating.',
    ),
    research_item(
        'A team building an enterprise procurement platform needs to recruit for usability testing of a new invoice-matching flow. Which sampling plan best balances depth and coverage?',
        'Recruit both small-team bookkeepers who process occasional invoices and high-volume finance clerks, using a brief screener on recent invoicing tasks',
        [('Recruit solely from the company’s top 1% largest enterprise accounts', 'Enterprise-only power users have custom workflows that miss smaller-team pain points.'),
         ('Recruit anyone willing to attend from a university student mailing list', 'Students without invoicing experience lack the domain context needed to evaluate invoice matching.'),
         ('Recruit 20 participants from a single company department', 'Twenty users from one organisation share local processes and hide cross-company variation.')],
        'des_recruiting_and_sampling',
        'recruiting-user-research-participants',
        'Recruiting user research participants',
        'Sample key behavioural segments based on actual task context rather than a single organisation, student pool, or top-percentile cohort.',
        (4, 4, 4, 1),  # raw 13 (hard)
        'Sampling both occasional bookkeepers and high-volume clerks based on recent task behaviour covers the core workflows without over-fitting to one organisation.',
    ),

    # -----------------------------------------------------------------------
    # 9. RESEARCH OPS (2 medium, 2 hard)
    # -----------------------------------------------------------------------
    research_item(
        'After usability sessions, a product manager asks the researcher to upload all full raw video recordings (showing participants’ names and banking screens) to a company-wide public Slack channel so everyone can watch. What is the right Research Ops response?',
        'Share anonymised findings and short, redacted clips only with consented scope, while keeping raw identifiable recordings restricted to the research team',
        [('Upload the full videos to Slack because internal employees count as one team', 'Broad internal posting violates minimal access and exposes participants’ personal financial details.'),
         ('Delete all research notes immediately so nobody can verify the findings', 'Deleting everything destroys traceability; restrict access and redact personal details instead.'),
         ('Ask participants retroactively by email after posting the videos in Slack', 'Consent and access boundaries must be respected before sharing, not after exposure.')],
        'des_research_ops',
        'using-personal-data-in-user-research',
        'Using personal data in user research',
        'Limit access to identifiable research data and share only anonymised summaries or appropriately redacted clips within agreed consent.',
        (2, 4, 3, 1),  # raw 10 (medium)
        'Keeping raw identifiable recordings restricted and sharing only anonymised findings or redacted clips protects participant privacy while informing the team.',
    ),
    research_item(
        'During an interview about a medical benefits claim, a participant accidentally displays a family member’s full medical letter on screen while sharing their window. What should the researcher do right away and afterwards?',
        'Pause or stop screen recording immediately, ask them to close the document, and delete or crop that segment from any stored recording',
        [('Keep recording because the participant already signed a general session consent form', 'Consent from the participant does not cover capturing sensitive third-party medical data shown accidentally.'),
         ('Ask the family member to join the call at the end and sign retroactively', 'Retaining sensitive third-party data when unneeded breaches data minimisation.'),
         ('Keep the unedited video in the research repository as long as the file is password-protected', 'Unneeded sensitive third-party data should be removed or redacted rather than retained.')],
        'des_research_ops',
        'using-personal-data-in-user-research',
        'Using personal data in user research',
        'Minimise personal data captured, act immediately on accidental sensitive disclosures, and remove unneeded identifiable material.',
        (3, 3, 3, 1),  # raw 10 (medium)
        'Pausing capture and scrubbing the unintended third-party disclosure honours data minimisation and protects non-consenting third parties.',
    ),
    research_item(
        'Six months after a usability study, a researcher notices raw session transcripts containing full names and email addresses are still stored in a shared drive alongside anonymised synthesis boards. The consent form promised deletion of personal details within 30 days after synthesis. What should happen?',
        'Purge the identifiable raw transcripts according to the agreed 30-day retention schedule while keeping the anonymised synthesis insights',
        [('Keep the raw transcripts indefinitely in case someone wants to verify quotes next year', 'Retaining identifiable personal data past the promised retention window breaks the participant agreement.'),
         ('Delete both the raw transcripts and all anonymised synthesis insights', 'Anonymised findings without personal identifiers can be retained legitimately for product decisions.'),
         ('Replace names with initials only and keep full email addresses in the drive', 'Email addresses remain direct personal identifiers and still violate the deletion promise.')],
        'des_research_ops',
        'using-personal-data-in-user-research',
        'Using personal data in user research',
        'Follow agreed retention limits by deleting identifiable raw data on schedule while retaining anonymised research insights.',
        (3, 4, 4, 1),  # raw 12 (hard)
        'Honouring the 30-day retention commitment requires deleting identifiable transcripts and emails while preserving anonymised insights.',
    ),
    research_item(
        'A researcher runs a study with vulnerable applicants who receive a thank-you voucher. Halfway through the session, one participant becomes distressed and asks to stop, then asks whether they lose their voucher or benefit eligibility. What is the ethical response?',
        'Stop immediately, reassure them that stopping affects neither their benefit eligibility nor their thank-you voucher, and confirm how their partial data will be handled or deleted',
        [('Tell them they receive the voucher only if they answer the remaining two questions', 'Withholding an incentive mid-session pressures participants to continue against their wishes.'),
         ('Offer to pause the recording for one minute and require finishing the form before leaving', 'Withdrawal must be unconditional and respected immediately.'),
         ('Delete their contact record silently without telling them what happens to the partial recording', 'Participants have a right to know clearly how their partial data will be handled or deleted.')],
        'des_research_ops',
        'getting-users-consent-for-research',
        'Getting users’ consent for research',
        'Participation is voluntary; people can withdraw at any point without penalty, loss of service access, or pressure.',
        (4, 4, 4, 1),  # raw 13 (hard)
        'Ethical withdrawal means stopping without coercion, honouring the incentive, confirming service eligibility is unaffected, and clarifying partial-data handling.',
    ),

    # -----------------------------------------------------------------------
    # 10. AVOIDING LEADING QUESTIONS (3 medium, 3 hard)
    # -----------------------------------------------------------------------
    research_item(
        'During an interview, a researcher asks: "If we built an automatic weekly budget summary, would you use it every Monday?" Why is this question flawed, and what replaces it?',
        'It asks for an optimistic future prediction about an imagined feature; ask instead about the last time they reviewed their weekly budget',
        [('It names Monday instead of Sunday; changing the day makes the prediction reliable', 'People over-predict future usage regardless of which weekday is named.'),
         ('It is too short; adding a 1-to-5 likelihood scale makes the future forecast accurate', 'Rating scales on hypothetical features still suffer from optimism bias.'),
         ('It fails only because the researcher did not show a polished visual mockup first', 'Even with a mockup, hypothetical "would you use" questions invite polite agreement.')],
        'des_avoiding_leading_questions',
        'using-interviews-in-user-research',
        'Using interviews in user research',
        'Avoid hypothetical future-behaviour questions and anchor interviews in concrete recent past actions.',
        (2, 3, 3, 1),  # raw 9 (medium)
        'Asking about actual recent behaviour reveals real triggers and tools used, whereas hypothetical future questions invite optimistic guesses.',
    ),
    research_item(
        'A usability facilitator watches a participant hesitate for 15 seconds over the navigation menu, then says: "Have you tried looking under Account Settings in the top-right?" What is the impact of this prompt, and what should the facilitator say instead?',
        'It gives away the tested path and invalidates findability data; ask neutrally what they are looking for or expecting to see',
        [('It saves time without affecting results because the user would have found it eventually', 'Rescuing the participant conceals the exact navigation failure the test exists to measure.'),
         ('It is fine as long as the facilitator deducts 15 seconds from their completion score', 'Once hinted, subsequent behaviour no longer reflects independent user discovery.'),
         ('Say "Most people find it under Account Settings quickly" to put them at ease', 'Adding social pressure makes the participant feel tested rather than testing the design.')],
        'des_avoiding_leading_questions',
        'using-interviews-in-user-research',
        'Using interviews in user research',
        'Do not rescue or direct participants during tasks; use neutral open prompts to hear their mental model.',
        (2, 4, 3, 1),  # raw 10 (medium)
        'Pointing participants to Account Settings destroys findability evidence; neutral open prompts uncover what labels they expected instead.',
    ),
    research_item(
        'A research guide includes: "How frustrating was the old cluttered export menu, and how much cleaner does our redesigned panel feel?" Identify both leading flaws in this single prompt.',
        'It loads the old design with negative adjectives ("frustrating", "cluttered") and presupposes the redesign is "cleaner"',
        [('It asks about two screens in one session, which is always invalid', 'Comparing two designs is valid when questions are phrased neutrally without evaluative adjectives.'),
         ('It only fails because "how much" should be a yes/no question', 'Yes/no questions are often closed and still leading if they embed "cleaner".'),
         ('Only the word "frustrating" is leading; asking whether something feels cleaner is neutral', 'Calling the redesign "cleaner" primes positive bias toward the new version.')],
        'des_avoiding_leading_questions',
        'using-interviews-in-user-research',
        'Using interviews in user research',
        'Keep comparison questions free of loaded adjectives and presupposed outcomes.',
        (3, 3, 3, 1),  # raw 10 (medium)
        'Both negative framing of the old UI and positive presupposition ("cleaner") about the redesign push participants to validate the team’s preference.',
    ),
    research_item(
        'A founder runs 8 discovery calls to validate a paid study planner and asks: (1) "Would you pay $15/month for a smart planner?" (2) "Don’t you hate forgetting assignment deadlines?" (3) "Tell me about the last deadline you missed and what you used to track it." Which question gives reliable evidence, and why?',
        'Only (3) gives reliable evidence because it asks about an actual past event and existing behaviour, whereas (1) and (2) ask for hypothetical willingness to pay and lead with loaded framing',
        [('Question (1) gives the strongest demand proof because pricing numbers are quantitative', 'Hypothetical "would you pay" answers regularly overstate real purchase conversion.'),
         ('Question (2) is best because emotional words help participants open up honestly', '"Don’t you hate..." primes agreement with the interviewer’s assumed problem.'),
         ('All three are equally valid once averaged across 8 calls', 'Averaging biased answers produces a biased summary, not reliable evidence.')],
        'des_avoiding_leading_questions',
        'using-interviews-in-user-research',
        'Using interviews in user research',
        'Distinguish non-leading behavioural questions about the past from hypothetical pricing promises and presupposing prompts.',
        (3, 4, 4, 1),  # raw 12 (hard)
        'Past-behaviour questions surface real workflows and workarounds; hypothetical purchase questions and "don’t you hate" prompts manufacture false validation.',
    ),
    research_item(
        'A usability task reads: "Imagine you love our new AI summary card and want to share its helpful insights with your manager. Click Share and tell us how intuitive the experience is." Which combination of task-writing errors appears here?',
        'It tells the participant how to feel ("love", "helpful"), gives away the exact control ("Click Share"), and primes a positive judgement ("how intuitive")',
        [('Only naming the "Share" button is an error; positive scenario framing helps role-play', 'Instructing participants to "love" the feature and rate "how intuitive" it is suppresses critical feedback.'),
         ('It is valid because it asks participants to role-play a realistic manager scenario', 'Realistic scenarios describe a goal without dictating emotions, button names, or expected ease.'),
         ('The only problem is asking for a manager instead of a peer', 'Recipient role is minor compared with revealing the control and prescribing positive feelings.')],
        'des_avoiding_leading_questions',
        'using-interviews-in-user-research',
        'Using interviews in user research',
        'Write scenario tasks around user goals without naming the UI control or priming positive evaluations.',
        (4, 4, 4, 1),  # raw 13 (hard)
        'A neutral goal-based task lets participants find the sharing mechanism naturally and react honestly without primed praise.',
    ),
    research_item(
        'During concept testing, a participant criticises a prototype flow, and the designer replies: "Well, we designed it that way so advanced users save a click—does that make more sense now?" Why does this defence harm the session?',
        'Defending the design pressures the participant into agreeing politely, silencing further genuine critique for the rest of the session',
        [('Explaining the design rationale helps participants learn the system faster during the test', 'Testing evaluates whether the interface explains itself; coaching biases subsequent tasks.'),
         ('It is harmless if the researcher marks that one comment as "explained"', 'Participants who sense the facilitator defending work often soften later feedback too.'),
         ('The reply is only a problem if it lasts longer than 30 seconds', 'Even a brief defensive justification signals that critique is unwelcome.')],
        'des_avoiding_leading_questions',
        'using-interviews-in-user-research',
        'Using interviews in user research',
        'Remain neutral and avoid explaining or defending design choices during testing so participants stay candid.',
        (4, 4, 4, 1),  # raw 13 (hard)
        'Justifying design intent mid-session induces social desirability bias and suppresses honest critique across remaining tasks.',
    ),

    # -----------------------------------------------------------------------
    # 11. SYNTHESISING FINDINGS (3 medium, 3 hard)
    # -----------------------------------------------------------------------
    research_item(
        'In 6 usability sessions, 4 participants misclick the same secondary link thinking it is "Save", then immediately say at debrief "Everything felt super intuitive!" How should the synthesis handle this discrepancy?',
        'Prioritise the observed misclicks and trace why the link confused users, while noting self-reported praise separately as attitude rather than task ease',
        [('Average the 4 misclicks with the 6 positive quotes and report "moderately intuitive"', 'Averaging behaviour and polite debrief remarks hides a clear usability defect.'),
         ('Discard the 4 misclicks because participants themselves rated the interface intuitive', 'Participants often blame themselves or speak politely at debrief even after struggling.'),
         ('Exclude the 4 participants who misclicked from the report as outliers', 'Four out of six is a clear pattern, not an outlier.')],
        'des_synthesising_findings',
        'analysing-user-research',
        'Analysing user research',
        'Weight observed behaviour over polite post-test self-reports when synthesising usability findings.',
        (2, 3, 3, 1),  # raw 9 (medium)
        'Observed navigation errors are stronger evidence of interface friction than polite debrief remarks.',
    ),
    research_item(
        'While synthesising 10 interview transcripts, a researcher creates four affinity columns before reading any notes—matching the four features the product team already planned to build next quarter. What is the synthesis risk?',
        'Top-down pre-defined buckets force evidence into the team’s existing roadmap assumptions and obscure emergent user problems that cross categories',
        [('Pre-defined buckets guarantee faster synthesis with higher objectivity', 'Speed does not equal objectivity; pre-set buckets create confirmation bias.'),
         ('Affinity mapping only works when categories match engineering teams', 'Discovery synthesis should group by user behaviours and needs, not org-chart features.'),
         ('It is fine as long as every sticky note gets placed into one of the four columns', 'Forcing every note into predetermined buckets hides uncaptured pain points.')],
        'des_synthesising_findings',
        'analysing-user-research',
        'Analysing user research',
        'Let themes emerge bottom-up from observations rather than sorting notes into pre-defined team assumptions.',
        (2, 4, 3, 1),  # raw 10 (medium)
        'Inductive bottom-up grouping prevents roadmap assumptions from filtering out unexpected findings.',
    ),
    research_item(
        'A researcher notices three separate notes across sessions: one participant took a screenshot of a form, one copied totals into a spreadsheet, and one wrote values on paper before clicking Submit. How should these be synthesised?',
        'Group them under the shared underlying user need (needing a persistent summary to compare or retain before committing) rather than treating them as three unrelated quirks',
        [('Ignore all three because users successfully clicked Submit in the end', 'Workarounds reveal unmet needs and friction even when task completion succeeds.'),
         ('Recommend adding a built-in screenshot button because one user took a screenshot', 'Jumping straight to copying one workaround misses the broader need for reviewable summary data.'),
         ('Treat paper notes, spreadsheets, and screenshots as separate technical bugs', 'They are symptoms of the same underlying information-retention gap.')],
        'des_synthesising_findings',
        'analysing-user-research',
        'Analysing user research',
        'Look beyond surface differences in user workarounds to identify the shared underlying need.',
        (3, 3, 3, 1),  # raw 10 (medium)
        'Diverse workarounds—paper, spreadsheets, screenshots—point to a single underlying gap: users lack an accessible summary before committing.',
    ),
    research_item(
        'Across 8 sessions, 7 users briefly notice a minor footer typo (low impact), while 2 users are completely blocked from submitting an urgent grant because a required upload button vanishes on narrow screens (critical impact). How should synthesis prioritise these two findings?',
        'Rank severity by consequence and task blockage as well as frequency: the narrow-screen upload failure is critical despite lower count in the small sample',
        [('Rank the footer typo higher because 7 out of 8 participants noticed it', 'High frequency on a harmless detail should not outrank a complete task blocker.'),
         ('Treat both findings as equal priority until a 500-person survey confirms the upload issue', 'Waiting for a large survey leaves a known critical blocker unfixed.'),
         ('Drop the upload failure because 2 out of 8 is below a 50% majority threshold', 'Small qualitative samples are not majority votes; severe task failure in 2 users signals serious risk.')],
        'des_synthesising_findings',
        'analysing-user-research',
        'Analysing user research',
        'Prioritise findings by combining impact on task completion with observed frequency rather than frequency alone.',
        (3, 4, 4, 1),  # raw 12 (hard)
        'A complete submission blocker affecting 2 participants poses far greater user harm than a cosmetic typo noticed by 7.',
    ),
    research_item(
        'Analytics show high drop-off on Step 2 of a quote flow, while moderated sessions show users reach Step 2 confidently and pause only because an unexpected SSN request makes them distrust the form. How should a research report synthesise both sources?',
        'Connect the quantitative drop-off metric on Step 2 with the qualitative trust barrier explaining *why* users hesitate and abandon there',
        [('Report analytics and usability findings in separate contradictory appendices', 'Leaving mixed-method evidence disconnected misses the combined insight.'),
         ('Reject the usability sessions because they included only 6 users compared with 10,000 analytics events', 'Small moderated sessions complement large-scale analytics by explaining the reason behind the drop-off.'),
         ('Conclude Step 2 is broken because users cannot find the Continue button', 'Moderated observation showed trust in the SSN request, not button findability, was the barrier.')],
        'des_synthesising_findings',
        'analysing-user-research',
        'Analysing user research',
        'Combine quantitative patterns with qualitative observations so each explains what the other cannot show alone.',
        (4, 4, 4, 1),  # raw 13 (hard)
        'Analytics pinpoint where drop-off happens (Step 2) while qualitative sessions explain why (unexpected SSN request triggers distrust).',
    ),
    research_item(
        'A synthesis draft states: "Finding 1: Users want a dark-blue floating chat widget on the bottom right because 4 participants struggled with billing codes." Why is this poor synthesis, and how should it be rewritten?',
        'It leaps to a single unverified UI prescription and mixes observation with solution; rewrite it to state the observed billing-code confusion and evidence first, then frame design options separately',
        [('It is fine because researchers should always hand engineering a concrete widget colour and position', 'Prescribing unvalidated UI details inside a finding obscures the actual evidence and blocks better solutions.'),
         ('Remove the 4 participants count and keep only "Users want a floating chat widget"', 'Stripping the evidence leaves an unsupported feature request.'),
         ('Change the proposed colour from dark blue to green so it passes contrast checks', 'Changing the widget colour does not fix conflating user problems with unvalidated feature prescriptions.')],
        'des_synthesising_findings',
        'analysing-user-research',
        'Analysing user research',
        'Separate observed evidence and user needs from proposed interface solutions during synthesis.',
        (4, 4, 4, 1),  # raw 13 (hard)
        'Strong synthesis grounds findings in observed difficulty with billing codes first, leaving space to explore root fixes (clearer labels, inline help) rather than assuming a chat widget.',
    ),

    # -----------------------------------------------------------------------
    # 12. USER FLOWS (3 hard)
    # -----------------------------------------------------------------------
    flow_item(
        'A travel-expense flow auto-extracts currency and VAT from an uploaded receipt, saving typing (Tesler’s law), but locks the extracted fields as read-only so users cannot fix occasional OCR mistakes before submitting. What is the best redesign?',
        'Pre-fill the extracted values automatically while keeping them visible, editable, and clearly flagged for user review before final submission',
        [('Remove receipt scanning completely and force manual typing of all line items', 'Discarding automation shifts avoidable complexity back onto every user.'),
         ('Keep extracted values read-only and hide them until the reimbursement is paid', 'Preventing review and correction locks OCR errors into financial submissions.'),
         ('Require users to upload the receipt twice to verify OCR accuracy automatically', 'Re-uploading adds friction without letting the user fix a misread digit.')],
        law('Tesler’s law', 'teslers-law', 'Absorb routine complexity in the system while preserving visibility and human correction where stakes matter.'),
        (3, 4, 4, 1),  # raw 12 (hard)
        'Automated extraction reduces effort while editable pre-filled fields allow rapid correction of OCR errors before commitment.',
    ),
    flow_item(
        'A four-step permit application saves nothing until Step 4. If a user’s login expires on Step 3, signing back in drops them onto an empty Step 1 form with all entries lost. Which user-flow revision best improves resilience and the ending impression?',
        'Persist draft progress securely per step and return users straight to Step 3 after re-authentication, with an explicit save-state indicator',
        [('Add a friendly apology illustration on the wiped Step 1 screen', 'A polite apology does not recover lost work or prevent frustration at the peak failure.'),
         ('Lengthen the session timeout by 2 minutes without saving drafts', 'A slightly longer timeout still discards all work whenever expiration or a refresh occurs.'),
         ('Collapse all 4 steps onto one page without draft saving', 'A single long unsaved page still loses everything on session expiry.')],
        law('Peak-end rule', 'peak-end-rule', 'Prevent intense mid-flow loss and protect user progress across interruptions and authentication boundaries.'),
        (4, 4, 4, 1),  # raw 13 (hard)
        'Step-level draft persistence and post-login return to Step 3 eliminate catastrophic mid-flow loss rather than merely apologising for it.',
    ),
    flow_item(
        'An enterprise onboarding flow forces new visitors to configure 18 billing, tax, and webhook settings before they can view an empty workspace or test one core task. Most abandon on Step 2. Which flow change applies progressive complexity best?',
        'Let users reach a working workspace with sensible defaults first, and defer billing, tax, and webhook setup until the moment those capabilities are needed',
        [('Keep all 18 steps mandatory upfront but combine them into 3 denser screens', 'Compressing 18 premature decisions onto 3 screens still blocks early value and overwhelms newcomers.'),
         ('Delete billing and webhook configuration from the product permanently', 'Required operational settings should be deferred until relevant, not deleted entirely.'),
         ('Add a progress bar showing "Step 1 of 18" before any change to the flow', 'Making an 18-step upfront barrier more visible does not remove premature friction.')],
        law('Hick’s law (Hick 1952)', 'hicks-law', 'Defer non-essential setup choices until contextually needed so the initial flow stays focused.'),
        (4, 4, 4, 1),  # raw 13 (hard)
        'Deferring secondary setup until needed reduces upfront decision load and lets users experience core value before configuring edge settings.',
    ),
]
