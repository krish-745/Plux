"""Applied design-law and usability-heuristic questions."""

from pathlib import Path
import json


def law(title, slug, anchor):
    return dict(title=title, url=f'https://lawsofux.com/{slug}/',
                licence='lawsofux.com: cited, not quoted', quote=False,
                anchor=anchor, attribution='Laws of UX, lawsofux.com')


def heuristic(anchor):
    return dict(title='10 Usability Heuristics for User Interface Design',
                url='https://www.nngroup.com/articles/ten-usability-heuristics/',
                licence='NN/g copyright: cited, not quoted', quote=False,
                anchor=anchor,
                attribution='Jakob Nielsen, 10 Usability Heuristics for User Interface Design, nngroup.com/articles/ten-usability-heuristics')


def item(question, choices, skill, source, difficulty, solution):
    concepts, length, insight = difficulty
    return dict(question_text=question, choices=choices,
                tests=[dict(skill=skill, w=1.0)], source=source,
                concepts=concepts, length=length, insight=insight,
                solution=solution, checked_by='anchor')


# Every scenario, choice, reason, and source anchor below is independently worded.
ITEMS_LAWS = [
    # Easy: one clear principle to apply.
    item('On a phone checkout, people frequently miss the tiny Pay button. Which change best supports accurate tapping?',
         [('Enlarge the Pay target and leave space around it', ''), ('Add more payment choices above it', 'More choices do not enlarge the target.'), ('Move Pay farther from the thumb area', 'Greater travel can make pointing slower.'), ('Make the existing target paler', 'Lower contrast does not improve target size.')],
         'des_fitts_s_law', law('Fitts’s law (Fitts 1954)', 'fittss-law', 'Larger, nearer targets generally take less pointing effort.'), (1, 1, 1), 'A larger, reachable target reduces pointing difficulty.'),
    item('A service menu presents many equally prominent actions, so visitors pause before choosing. What is the best first change?',
         [('Group related actions and reveal relevant choices progressively', ''), ('Shrink each action to fit more in view', 'Smaller targets do not simplify the decision.'), ('Randomise the order at each visit', 'Changing order makes choices harder to locate.'), ('Add decorative motion to every action', 'Motion does not reduce the decision set.')],
         'des_hick_s_law', law('Hick’s law (Hick 1952)', 'hicks-law', 'Choice time tends to rise as the decision set becomes more complex.'), (1, 1, 1), 'Meaningful grouping reduces the choices considered at one step.'),
    item('A long reference code must be read aloud between screens. Which presentation most helps people retain it briefly?',
         [('Separate the code into meaningful short groups', ''), ('Require the whole code to be memorised as one string', 'One long string places more demand on working memory.'), ('Hide the code after one second', 'Less viewing time does not support retention.'), ('Replace every digit with an unrelated icon', 'Unfamiliar symbols add translation work.')],
         'des_miller_s_law', law('Miller’s law (Miller 1956)', 'millers-law', 'Organising information into chunks can reduce demands on working memory.'), (1, 1, 1), 'Chunking helps people handle a long sequence without imposing a fixed menu limit.'),
    item('A new shopping site uses a basket icon for deleting the whole order. Shoppers expect it to open their basket. What should the team change?',
         [('Use the basket for the basket and label deletion separately', ''), ('Keep the icon and rely on a launch tutorial', 'A tutorial does not remove the conflicting expectation.'), ('Make the delete action automatic', 'Automation does not clarify the icon and can cause loss.'), ('Use a different unexpected icon for deletion', 'Another unfamiliar mapping preserves the problem.')],
         'des_jakob_s_law', law('Jakob’s law', 'jakobs-law', 'People bring expectations from other interfaces to a new one.'), (1, 1, 1), 'A familiar basket control matches expectations formed elsewhere.'),
    item('A form asks every customer to manually calculate a required tax amount from a known rate and subtotal. Which redesign best handles unavoidable complexity?',
         [('Calculate the amount in the system and show it for review', ''), ('Remove the tax amount from the transaction', 'A required amount cannot simply be discarded.'), ('Ask customers to use a separate calculator', 'This shifts the work to the customer.'), ('Hide the calculation and prevent corrections', 'Concealing the result removes a useful review opportunity.')],
         'des_user_flows', law('Tesler’s law', 'teslers-law', 'Some task complexity must be handled either by the system or by the user.'), (1, 1, 1), 'The system can absorb the calculation while leaving the result visible.'),
    item('During a test, an attractive booking page receives praise even though several participants cannot finish booking. What should the team conclude?',
         [('Visual appeal may soften first impressions, but task failures still need repair', ''), ('A polished look proves the booking flow is usable', 'Visual appeal does not establish task success.'), ('Remove all styling before examining the flow', 'The booking failure can be investigated without removing all styling.'), ('Count praise as completed bookings', 'Preference and task completion are different observations.')],
         'des_aesthetic_usability_effect', law('Aesthetic-usability effect', 'aesthetic-usability-effect', 'Attractive interfaces may be perceived as easier even when usability problems remain.'), (1, 1, 1), 'Positive visual impressions do not resolve observed task failures.'),
    dict(
        question_text='A settings page places a label near the wrong switch, and users change the wrong preference. What adjustment best clarifies the relationship?',
        choices=[
            ('Place each label closer to its own switch than to neighbouring switches', ''),
            ('Use identical spacing between every label and every switch', 'Equal spacing leaves the association ambiguous.'),
            ('Move all switches into a separate column without row alignment', 'Separation without alignment can weaken the association.'),
            ('Use the same colour for every label and switch', 'Colour alone does not establish which label belongs to which switch.'),
        ],
        tests=[dict(skill='des_visual_hierarchy_proximity', w=0.7), dict(skill='des_gestalt_principles', w=0.3)],
        source=law('Law of proximity', 'law-of-proximity', 'Nearby elements tend to be perceived as belonging together.'),
        concepts=1,
        length=1,
        insight=1,
        solution='Closer labels make the intended grouping clearer.',
        checked_by='anchor',
    ),
    item('A long export starts after a click and takes several seconds. The screen looks unchanged, so users repeatedly click Export. What should appear immediately?',
         [('A visible in-progress state that prevents duplicate exports', ''), ('A success message before the export finishes', 'Premature success misrepresents the operation.'), ('Only the final download after processing', 'The silent delay leaves users unsure whether anything happened.'), ('A longer animation unrelated to export status', 'Decoration does not communicate actual progress.')],
         'des_doherty_threshold', law('Doherty threshold', 'doherty-threshold', 'Prompt feedback helps maintain a responsive interaction; long work needs a clear waiting state.'), (1, 1, 1), 'Immediate feedback acknowledges the action without falsely claiming completion.'),
    item('A delivery flow ends on a blank page after the order is placed. Which improvement targets the final moment of the experience?',
         [('Show a clear confirmation with delivery details and next steps', ''), ('Add more choices to the first screen', 'The first screen does not repair the unclear ending.'), ('Remove the final confirmation entirely', 'An absent ending leaves the outcome uncertain.'), ('Make every intermediate screen visually identical', 'Uniform styling alone does not clarify completion.')],
         'des_user_flows', law('Peak-end rule', 'peak-end-rule', 'People may judge an experience disproportionately by intense moments and its ending.'), (1, 1, 1), 'A useful ending makes the outcome understandable at a salient moment.'),
    item('A list of setup instructions is often skimmed. Where should an essential safety warning appear?',
         [('Prominently before the risky step, not buried in the middle', ''), ('Only in the middle of an unrelated list', 'The warning may be overlooked before the risky action.'), ('Only after the risky step has completed', 'A warning after the action arrives too late.'), ('In a decorative footer with no label', 'A decorative placement weakens discovery and meaning.')],
         'des_visual_hierarchy_contrast', law('Serial position effect', 'serial-position-effect', 'Items near the beginning and end of a sequence can be easier to recall.'), (1, 1, 1), 'Place safety guidance where it is seen before it matters; position is not a substitute for clarity.'),
    item('A dashboard uses one border around a chart and its controls, while another border encloses a different chart. What helps people see which controls belong together?',
         [('The shared enclosing regions', ''), ('Using the same font for every label', 'Uniform type does not explain which controls belong to each chart.'), ('Aligning every control in a single column', 'Alignment alone may group controls across the two charts.'), ('Giving every control the same accent colour', 'A shared colour across both cards does not distinguish their groups.')],
         'des_gestalt_principles', law('Law of common region', 'law-of-common-region', 'Elements inside the same visible boundary tend to be grouped.'), (1, 1, 1), 'A shared boundary signals a relationship between enclosed elements.'),
    item('A search box returns results after a noticeable pause. Which response best tells a person that their search was accepted?',
         [('Show a loading state immediately and replace it with results', ''), ('Display old results as if they answer the new query', 'Stale results misrepresent the current request.'), ('Leave the screen unchanged until results arrive', 'Silence makes the request status unclear.'), ('Show an error before the request has failed', 'An unearned error is misleading.')],
         'des_doherty_threshold', law('Doherty threshold', 'doherty-threshold', 'Fast acknowledgement makes an interaction feel responsive while work continues.'), (1, 1, 1), 'Immediate acknowledgement and eventual results communicate both stages.'),

    # Medium: distinguish the principle from a tempting simplification.
    item('A team proposes limiting every navigation menu to seven items because of a memory study. Which critique is strongest?',
         [('The finding is not a universal menu cap; group and label choices for the task', ''), ('Seven is a hard maximum for every person and task', 'The research does not prescribe a universal menu limit.'), ('Memory has no role in interface design', 'Memory demands still matter even without a fixed cap.'), ('A menu becomes usable whenever it contains exactly seven items', 'Item count alone does not guarantee usability.')],
         'des_miller_s_law', law('Miller’s law (Miller 1956)', 'millers-law', 'Chunking can help working memory, but a fixed menu-item limit does not follow.'), (2, 3, 2), 'The appropriate structure depends on recognition, labels, and task context.'),
    item('A phone toolbar has two equally common actions: one tiny and close, the other large but far away. Which evaluation best applies the pointing principle?',
         [('Consider both distance and target size, then test representative use', ''), ('Compare target size alone and ignore travel', 'Distance also influences pointing effort.'), ('Always place the larger action farther away', 'Distance and size must be considered together.'), ('Count toolbar items but ignore their placement', 'Choice count is not the whole pointing problem.')],
         'des_fitts_s_law', law('Fitts’s law (Fitts 1954)', 'fittss-law', 'Pointing effort depends on target distance and effective target size.'), (2, 3, 2), 'Both target width and travel distance matter; usage context decides the trade-off.'),
    item('An account setup offers twelve languages in one labelled selector. A proposal splits it into six screens with two languages each. What should the team assess first?',
         [('Whether grouping or search helps selection without adding needless steps', ''), ('Assume fewer options per screen always makes the complete task faster', 'Additional screens can offset any local choice benefit.'), ('Randomise the language pairs on each screen', 'Unstable grouping makes finding a language harder.'), ('Remove all but two languages', 'Reducing availability does not preserve the task requirements.')],
         'des_hick_s_law', law('Hick’s law (Hick 1952)', 'hicks-law', 'Reducing choice complexity helps decisions, but extra navigation also has a cost.'), (2, 3, 2), 'Compare the full task, including added steps, rather than counting choices alone.'),
    item('A familiar search icon is reused for an irreversible delete action. A designer argues that originality outweighs convention. Which response is best?',
         [('Use a recognisable delete label and reserve the search icon for search', ''), ('Keep the icon and explain the new meaning after deletion', 'An explanation after an irreversible action is too late.'), ('Make the delete icon smaller so it looks less familiar', 'A smaller misleading target still communicates the wrong action.'), ('Hide the action label to keep the design distinctive', 'Removing the label makes the mismatch harder to detect.')],
         'des_jakob_s_law', law('Jakob’s law', 'jakobs-law', 'Established interaction conventions shape what users expect controls to do.'), (2, 3, 2), 'A conventional mapping helps users predict the result before acting.'),
    item('A scheduling tool must account for time zones and daylight changes. Which approach best respects unavoidable complexity?',
         [('Convert times automatically while showing the selected zone and allowing correction', ''), ('Ask users to compute every conversion mentally', 'This transfers avoidable calculation work to users.'), ('Remove zone information from the interface', 'Hiding the zone makes the result difficult to verify.'), ('Always assume every appointment uses the same zone', 'A single assumption can give incorrect times.')],
         'des_user_flows', law('Tesler’s law', 'teslers-law', 'A system can absorb necessary complexity while preserving user control over important inputs.'), (2, 3, 2), 'Automatic conversion reduces work while visible zones support review.'),
    item('A polished app gets excellent appearance ratings but many people abandon its payment form. Which next step avoids misusing the aesthetic-usability effect?',
         [('Investigate the payment failures as well as retaining useful visual polish', ''), ('Treat the appearance ratings as proof that payment works', 'Appearance ratings cannot establish successful payment.'), ('Remove the payment form and keep the visual design', 'Removing the core task does not fix its usability.'), ('Reject all positive comments because failures occurred', 'Both preference and observed task outcomes provide useful evidence.')],
         'des_aesthetic_usability_effect', law('Aesthetic-usability effect', 'aesthetic-usability-effect', 'Appearance can influence perceived usability without eliminating functional obstacles.'), (2, 3, 2), 'Separate perceived quality from observed task completion.'),
    item('Two invoice fields are close together, but a visible card border places one inside a different section. What should the designer do to remove conflicting grouping signals?',
         [('Align the border and spacing so both indicate the intended field group', ''), ('Rely on proximity and leave the contradictory border', 'The boundary may signal a competing group.'), ('Rely on the border while putting the label next to the other field', 'The misplaced label remains ambiguous.'), ('Use smaller type for both fields', 'Reducing type size does not resolve the conflicting group cues.')],
         'des_gestalt_principles', law('Law of common region', 'law-of-common-region', 'Shared boundaries and spacing both influence perceived grouping.'), (2, 3, 2), 'Consistent proximity and enclosure reinforce the intended relationship.'),
    item('A trip-planning flow has a severe mid-flow failure but ends with a friendly message. What is the best use of the peak-end rule?',
         [('Fix the severe failure and make the ending informative', ''), ('Polish the ending and ignore the failure', 'A pleasant ending does not remove the severe problem.'), ('Focus only on average screen colour', 'Average colour does not address salient task moments.'), ('Assume all users remember only the ending', 'The rule does not imply that other moments are never remembered.')],
         'des_user_flows', law('Peak-end rule', 'peak-end-rule', 'A salient peak and the ending can shape later judgments of an experience.'), (2, 3, 2), 'Address the salient failure as well as the completion experience.'),

    item('An upload button stays enabled and nothing changes while a file is being sent. Which change best addresses the missing status?',
         [('Show upload progress and confirm when the upload finishes', ''), ('Show a success badge as soon as the button is pressed', 'The transfer might still fail.'), ('Replace the button label with a generic icon permanently', 'An icon alone does not communicate the transfer state.'), ('Explain upload architecture in a manual', 'A manual does not give timely feedback on the current transfer.')],
         'des_micro_interactions', heuristic('Keep people informed about ongoing operations with timely feedback.'), (2, 3, 2), 'The progress and completion states communicate what is happening now.'),
    item('A returns form asks shoppers for an internal warehouse exception code they were never given. Which change makes the form match the user’s world?',
         [('Ask for the reason in ordinary language and map it to the internal code', ''), ('Show every internal code with no explanation', 'Unexplained internal terms remain unfamiliar.'), ('Require shoppers to infer the code from a log', 'A technical log adds unnecessary translation work.'), ('Replace the code with a shorter internal abbreviation', 'A shorter abbreviation can still be meaningless to shoppers.')],
         'des_content_first_design', heuristic('Use concepts and language familiar to the people doing the task.'), (2, 3, 2), 'The form can translate a familiar answer into the system’s internal category.'),
    item('An accidental archive action removes a project from a list. Which response best supports user control?',
         [('Offer a clearly labelled Undo after archiving', ''), ('Require a support ticket for every accidental archive', 'A support dependency makes simple recovery slow.'), ('Permanently delete the project immediately', 'Irreversible deletion removes an escape route.'), ('Hide the archive action from keyboard users', 'Removing access for some users does not provide recovery.')],
         'des_confirm_and_undo', heuristic('Provide clear ways to reverse unintended actions and leave unwanted states.'), (2, 3, 2), 'Undo provides a direct exit from the accidental action.'),
    item('A product labels the same saved collection as a folder on one screen and a shelf on another. Which change best addresses the inconsistency?',
         [('Use one established term for the same collection throughout', ''), ('Alternate the terms to make screens feel varied', 'Varied names obscure that the object is the same.'), ('Keep both terms but remove the collection label', 'Removing labels can make recognition harder.'), ('Introduce a third term in the help article', 'Another term increases inconsistency.')],
         'des_content_first_design', heuristic('Use consistent terms and follow relevant platform conventions.'), (2, 3, 2), 'One consistent name reduces needless interpretation between screens.'),
    item('A booking form accepts an impossible date and rejects the entire form only after submission. What is the best preventive improvement?',
         [('Constrain the date control to valid dates and explain the constraint', ''), ('Display a more prominent error after final submission', 'A clearer late error helps recovery but does not prevent the invalid entry.'), ('Erase the whole form after an invalid date', 'Erasing valid work increases the cost of the error.'), ('Allow the invalid date and silently change it', 'An unannounced change may produce the wrong booking.')],
         'des_error_identification', heuristic('Reduce opportunities for errors before they occur.'), (2, 3, 2), 'Prevent an invalid date while making the constraint understandable.'),
    item('To repeat a saved search, people must remember and retype several filters. Which change most reduces recall?',
         [('Show previously saved searches with their filter labels', ''), ('Ask users to memorise filter codes', 'Codes increase rather than reduce recall demands.'), ('Hide filter names until the search is submitted', 'Hidden labels do not help users recognise their saved settings.'), ('Add a guide explaining how to remember the filters', 'A memory guide still requires the person to recall the filters.')],
         'des_information_architecture', heuristic('Make relevant options visible so people can recognise rather than remember them.'), (2, 3, 2), 'Visible saved searches let users recognise the intended combination.'),

    # Hard: compare partly useful alternatives or diagnose a subtle failure.
    item('A report export announces “started” immediately, then shows an unchanged spinner for ten minutes even if the export fails. Which change most directly repairs the status problem?',
         [('Show meaningful progress when available and replace it with a success or failure state', ''), ('Show the spinner sooner but keep it running indefinitely', 'Immediate acknowledgement helps, but the eventual outcome remains hidden.'), ('Show an estimated time only before export begins', 'An estimate does not communicate failure or completion.'), ('Keep the spinner and add export instructions to help', 'Documentation does not reveal the current operation’s state.')],
         'des_micro_interactions', heuristic('Communicate the current state and outcome of an operation at useful times.'), (3, 4, 4), 'An initial acknowledgement and a truthful final state cover different parts of the operation.'),
    item('A finance app calls incoming payments “credits” and outgoing payments “debits”, but customers in testing reverse their meanings. What is the best change without losing accounting accuracy?',
         [('Use “money in” and “money out”, with accounting terms available as supporting detail', ''), ('Keep the accounting terms and add a one-time tutorial', 'A tutorial may help but leaves unfamiliar terms in the main task.'), ('Replace both terms with the same arrow icon', 'A shared icon does not distinguish incoming from outgoing funds.'), ('Remove the direction labels and rely on colour', 'Colour alone can be ambiguous and inaccessible.')],
         'des_content_first_design', heuristic('Express system concepts using familiar language while preserving useful precision.'), (3, 4, 4), 'Plain directional labels support the task while optional detail preserves precision.'),
    item('A bulk edit can be reversed for a short time, but its Undo link disappears when users navigate to the result page. Which redesign best supports control?',
         [('Keep a visible undo option on the result page for the full reversal window', ''), ('Add a confirmation before the edit but leave the disappearing Undo', 'Confirmation helps before the action, but recovery after it remains hidden.'), ('Keep Undo only on the original page and document it', 'Users on the result page may not find the recovery path in time.'), ('Lengthen the undo window without exposing the control', 'More time does not help people who cannot find the action.')],
         'des_confirm_and_undo', heuristic('Make reversal or exit available and discoverable after an unintended action.'), (3, 4, 4), 'A reachable undo control matters throughout the period when recovery is possible.'),
    item('Two screens use the same trash icon: one archives a record and the other permanently deletes it. Both actions have text labels. What is the strongest fix?',
         [('Use distinct labels and visual treatments that reflect archive versus permanent deletion', ''), ('Keep the icon but add a longer explanation only to the help centre', 'Help text does not resolve conflicting meanings at the point of action.'), ('Add a confirmation to both while keeping their meanings ambiguous', 'Confirmation helps prevent mistakes but leaves the inconsistent mapping.'), ('Use the same label for both actions', 'The actions have different outcomes and should not be named alike.')],
         'des_component_libraries', heuristic('Keep action meanings consistent and distinguish operations with different outcomes.'), (3, 4, 4), 'Distinct outcomes need distinguishable, consistent controls.'),
    item('A transfer form warns about a wrong account number only after money is sent. A confirmation dialog repeats the number but gives no recipient identity. Which change best prevents errors?',
         [('Verify the recipient and show their identity for review before the transfer', ''), ('Add a brighter warning after the transfer', 'A late warning helps awareness but cannot prevent the sent transfer.'), ('Repeat the raw account number in a larger confirmation dialog', 'Repeating an unfamiliar number alone may not reveal the wrong recipient.'), ('Remove the confirmation to make the task faster', 'Removing the review opportunity increases the chance of an unnoticed mistake.')],
         'des_error_identification', heuristic('Prevent consequential mistakes by checking inputs and supporting review before commitment.'), (3, 4, 4), 'Recipient verification gives the user meaningful information before the irreversible step.'),
    item('A filter drawer remembers selections but closes with no summary. Users must reopen it to remember which filters are active. Which redesign best supports recognition?',
         [('Show labelled active-filter chips outside the drawer, with a way to remove them', ''), ('Remember the filters silently between visits', 'Persistence alone still requires the user to recall the hidden settings.'), ('Add an article listing possible filters', 'A general article does not expose the active filters.'), ('Show only the number of active filters', 'A count signals activity but not which filters are active.')],
         'des_information_architecture', heuristic('Expose relevant current choices rather than requiring users to recall hidden state.'), (3, 4, 4), 'Visible labels identify the active settings and support direct adjustment.'),
    item('An expert processes many records with a keyboard; new users rely on labelled buttons. Which design best supports both?',
         [('Keep labelled controls and add discoverable keyboard shortcuts for frequent actions', ''), ('Replace all labelled buttons with undocumented shortcuts', 'Shortcuts alone make the interface harder for new users to discover.'), ('Remove keyboard support to keep the interface simple', 'Removing an efficient input method excludes keyboard workflows.'), ('Give every shortcut the same key combination', 'Conflicting shortcuts cannot reliably distinguish actions.')],
         'des_keyboard_navigation', heuristic('Support efficient paths for experienced users while retaining usable paths for newcomers.'), (3, 4, 4), 'Discoverable shortcuts supplement rather than replace the visible controls.'),
    item('A dashboard contains helpful metrics, but decorative cards compete with the critical overdue balance. Which revision best applies minimalist design?',
         [('Emphasise the overdue balance and remove decoration that competes with it', ''), ('Remove every secondary metric regardless of user need', 'Minimalism does not require deleting information users need.'), ('Keep all decoration and use a smaller balance label', 'The critical information becomes even harder to notice.'), ('Hide the balance until a user opens help', 'Hiding the critical value obstructs the task.')],
         'des_visual_hierarchy_contrast', heuristic('Remove competing or irrelevant content so important information remains clear.'), (3, 4, 4), 'Reduce visual competition while preserving information needed for the task.'),
    item('A form says “invalid input” after a failed address submission and clears every field. Which recovery experience is best?',
         [('Keep entered values, identify the problematic field, and explain how to correct it', ''), ('Show the same message in red but still clear the fields', 'More visual emphasis does not identify the problem or preserve work.'), ('Prevent all edits after submission', 'Locking the form removes the user’s path to correction.'), ('Show a technical error code with no explanation', 'An unexplained code does not tell users how to recover.')],
         'des_error_identification', heuristic('Explain errors in understandable terms and help people correct them without unnecessary loss.'), (3, 4, 4), 'Specific guidance plus preserved inputs supports efficient recovery.'),
    item('A rare import format needs special preparation. Most users never encounter it, but those who do can get stuck. Which help design best fits?',
         [('Provide concise contextual guidance at the import step and link to detailed instructions', ''), ('Force every user through the full import manual at sign-in', 'Mandatory generic documentation interrupts users who do not need it.'), ('Rely only on a searchable help centre without a link from import', 'A separate help centre can be hard to find at the point of need.'), ('Hide the preparation requirement until the import fails', 'Delayed guidance causes avoidable failed attempts.')],
         'des_design_systems_documentation', heuristic('Provide task-focused, findable help when the interface cannot make every detail self-evident.'), (3, 4, 4), 'Contextual guidance supports the rare task without burdening unrelated flows.'),
    item('A background sync displays a green check as soon as it starts, while failed items are listed only in a separate history page. Which change best distinguishes status from success?',
         [('Show a syncing state first, then report any failed items in the completion result', ''), ('Keep the green check and add a help article about sync', 'Help cannot make an inaccurate success state truthful.'), ('Remove the check and show nothing until the next visit', 'Silence hides both progress and failure.'), ('Keep the check but make it animate', 'Animation does not correct the false success signal.')],
         'des_micro_interactions', heuristic('Represent progress and outcome accurately rather than implying success prematurely.'), (3, 4, 4), 'Separate in-progress, complete, and failed states so users know what happened.'),
    item('A destructive bulk delete has a clear confirmation, but the screen lists only internal record IDs. People cannot tell whether they selected the right records. What best reduces the risk?',
         [('Show recognisable record names and the deletion consequence in the confirmation', ''), ('Add a second identical confirmation containing only IDs', 'Repeating unrecognisable IDs adds friction without improving identification.'), ('Keep the confirmation and add a general deletion policy link', 'A policy explains rules but does not identify the selected records.'), ('Remove the record list to shorten the dialog', 'Removing context makes selection review harder.')],
         'des_confirm_and_undo', heuristic('Before a consequential action, make the selected objects and outcome recognisable.'), (3, 4, 4), 'Recognisable names make the confirmation a meaningful review rather than a ritual.'),
    item('A contact form marks an invalid phone number, but its error colour is the only clue and the message does not state the expected format. Which change best supports recovery?',
         [('Add a text error beside the field and show an example of an accepted format', ''), ('Increase the red saturation without adding text', 'Colour alone can be missed and does not explain the required format.'), ('Move a generic error banner to the top of the page', 'A generic banner may not identify the field or the correction.'), ('Erase the phone number and ask the user to start again', 'Erasing the value loses context without explaining the expected format.')],
         'des_error_identification', heuristic('Identify the error accessibly and explain a specific route to correction.'), (3, 4, 4), 'A field-specific text message and example show what to fix.'),
    item('A shortcut saves time for experienced users, but it conflicts with a standard browser shortcut and cannot be changed. What is the best redesign?',
         [('Choose a non-conflicting shortcut, document it near the action, and keep the visible control', ''), ('Retain the conflict and put the shortcut in a tutorial', 'Documentation does not resolve the browser shortcut conflict.'), ('Remove the visible control and leave the shortcut unchanged', 'The conflict remains and discoverability worsens.'), ('Assign the shortcut to several actions depending on hidden state', 'Hidden context makes the shortcut outcome unpredictable.')],
         'des_keyboard_navigation', heuristic('Provide efficient shortcuts that remain predictable, discoverable, and compatible with conventions.'), (3, 4, 4), 'An available shortcut and visible control support efficient and discoverable use.'),
]


if __name__ == '__main__':
    skills = {row['id'] for row in json.loads((Path(__file__).resolve().parents[3] / 'seed_data/kg/design/kg_skills.json').read_text(encoding='utf-8'))}
    assert len(ITEMS_LAWS) == 40
    assert len({entry['question_text'] for entry in ITEMS_LAWS}) == 40
    for entry in ITEMS_LAWS:
        choices = entry['choices']
        assert len(choices) == 4 and len({text for text, _ in choices}) == 4
        assert choices[0][1] == '' and all(reason for _, reason in choices[1:])
        assert 1 <= len(entry['tests']) <= 3 and all(test['skill'] in skills for test in entry['tests'])
        assert all(1 <= entry[part] <= 4 for part in ('concepts', 'length', 'insight'))
