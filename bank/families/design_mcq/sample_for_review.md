# Design MCQ review sample

Seed 2026; four items sampled from each area. Review each key and source anchor.

## Accessibility

### g_design_mcq_0004

A field contains an impossible date and validation detects it. What should the interface provide?

A. Highlight the date field in red without a message
B. Text identifying the date field and the error
C. Move focus to the field without an error description
D. Show a generic error summary without the field name

Key: B

Anchor: Detected input errors must identify the affected item and describe the error in text.

Source: https://www.w3.org/WAI/WCAG22/Understanding/error-identification.html

### g_design_mcq_0011

A form input shows its purpose only as placeholder text that disappears. What is a better approach?

A. Provide a persistent visible label associated with the input
B. Use a tooltip shown only on hover
C. Add an accessible name but no visible label
D. Keep the placeholder as the only label

Key: A

Anchor: Labels or instructions are provided when content requires user input.

Source: https://www.w3.org/WAI/WCAG22/Understanding/labels-or-instructions.html

### g_design_mcq_0017

A custom button reacts to mouse clicks only. What should a keyboard user be able to do?

A. Make the button focusable without keyboard activation
B. Add keyboard activation without making it reachable by tab
C. Support pointer click and hover only
D. Focus and activate the button using the keyboard

Key: D

Anchor: Functionality is operable through a keyboard interface without requiring specific timings, subject to the path-dependent exception.

Source: https://www.w3.org/WAI/WCAG22/Understanding/keyboard.html

### g_design_mcq_0021

Tabbing through a form jumps from the name field to submit and then back to the address field. What should be changed?

A. Follow the visual layout but skip the address field
B. Use a focus order that preserves the meaning of the form
C. Use a logical order for the first field only
D. Keep submit before address in the tab sequence

Key: B

Anchor: When sequence affects meaning or operation, focusable components receive focus in an order preserving meaning and operability.

Source: https://www.w3.org/WAI/WCAG22/Understanding/focus-order.html

## UX research

### g_design_mcq_0058

A team stores research notes containing personal details. What is a suitable operational practice?

A. Post the raw notes in a public project channel
B. Share the notes with everyone for convenience
C. Keep identifiable notes indefinitely by default
D. Restrict access to people who need the notes and follow the retention plan

Key: D

Anchor: Protect participant data, limit access and retain it only as needed for the stated purpose.

Source: https://www.gov.uk/service-manual/user-research/using-personal-data-in-user-research

### g_design_mcq_0034

A team needs to decide whether people can find a renewal form. Which study activity is most directly aligned?

A. Ask participants whether they like the logo
B. Count the number of pages in the service
C. Ask the team to predict where users will click
D. Observe participants trying to find the form

Key: D

Anchor: Plan research around what the team needs to learn and the decisions it needs to make.

Source: https://www.gov.uk/service-manual/user-research/planning-user-research-for-your-service

### g_design_mcq_0059

Before a session, a participant asks what happens to their recording. What should the researcher provide?

A. Only the prototype version number
B. A statement that participation automatically means public release
C. A clear explanation of its use, access and retention before consent
D. A promise to decide later without informing them

Key: C

Anchor: Explain what participant data will be collected, how it will be used and who can access it.

Source: https://www.gov.uk/service-manual/user-research/using-personal-data-in-user-research

### g_design_mcq_0038

A service is used by people with and without assistive technology. How should a team recruit for usability research?

A. Test only with the team using simulated needs
B. Recruit only expert screen reader users for every possible need
C. Include participants with relevant access needs and technology use
D. Exclude assistive technology users until launch

Key: C

Anchor: Include people with access needs in research and make participation accessible.

Source: https://www.gov.uk/service-manual/user-research/making-user-research-inclusive

## Laws and heuristics

### g_design_mcq_0105

A contact form marks an invalid phone number, but its error colour is the only clue and the message does not state the expected format. Which change best supports recovery?

A. Move a generic error banner to the top of the page
B. Erase the phone number and ask the user to start again
C. Add a text error beside the field and show an example of an accepted format
D. Increase the red saturation without adding text

Key: C

Anchor: Identify the error accessibly and explain a specific route to correction.

Source: https://www.nngroup.com/articles/ten-usability-heuristics/

### g_design_mcq_0106

A shortcut saves time for experienced users, but it conflicts with a standard browser shortcut and cannot be changed. What is the best redesign?

A. Assign the shortcut to several actions depending on hidden state
B. Choose a non-conflicting shortcut, document it near the action, and keep the visible control
C. Remove the visible control and leave the shortcut unchanged
D. Retain the conflict and put the shortcut in a tutorial

Key: B

Anchor: Provide efficient shortcuts that remain predictable, discoverable, and compatible with conventions.

Source: https://www.nngroup.com/articles/ten-usability-heuristics/

### g_design_mcq_0102

A rare import format needs special preparation. Most users never encounter it, but those who do can get stuck. Which help design best fits?

A. Provide concise contextual guidance at the import step and link to detailed instructions
B. Hide the preparation requirement until the import fails
C. Rely only on a searchable help centre without a link from import
D. Force every user through the full import manual at sign-in

Key: A

Anchor: Provide task-focused, findable help when the interface cannot make every detail self-evident.

Source: https://www.nngroup.com/articles/ten-usability-heuristics/

### g_design_mcq_0093

A report export announces “started” immediately, then shows an unchanged spinner for ten minutes even if the export fails. Which change most directly repairs the status problem?

A. Keep the spinner and add export instructions to help
B. Show meaningful progress when available and replace it with a success or failure state
C. Show the spinner sooner but keep it running indefinitely
D. Show an estimated time only before export begins

Key: B

Anchor: Communicate the current state and outcome of an operation at useful times.

Source: https://www.nngroup.com/articles/ten-usability-heuristics/
