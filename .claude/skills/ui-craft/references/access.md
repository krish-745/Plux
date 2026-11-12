# Accessibility

The floor is WCAG 2.2 AA. Below it is a bug, not a polish item.

## Controls

- Use `<button>` for actions and `<a href>` for navigation. Never `<div onClick>`, and never a link that only runs script.
- An icon-only button is named for its action (`aria-label="Close"`), not for its glyph.
- Use native `disabled` for a control that is unavailable. Use `aria-disabled="true"` only when it must stay focusable, for example to explain why it's off.
- Hit areas are at least 24×24 px (WCAG 2.5.8). Aim for 44×44 on touch and 40×40 on desktop. Pad small icons out to size; don't shrink them.
- Keep about 12 px between adjacent bordered controls.
- Every drag has a single-pointer alternative (2.5.7).

## Focus and keyboard

- Style `:focus-visible`, not `:focus`. A custom ring needs 3:1 contrast against what's next to it.
- Never use a `tabindex` above 0. Composite widgets (tabs, chip groups, the board's slots) use a roving tabindex with the arrow keys.
- Dialogs: prefer `<dialog>` with `showModal()`. Trap focus inside, close on Esc, and return focus to the trigger on close. Overlays get `overscroll-behavior: contain`.
- Reading order follows visual order.

## Forms

- Every field has a visible `<label>`. A placeholder shows an example of the format; it is never the label.
- Add `autocomplete`, and never block paste.
- Validate on submit, not by disabling the submit button. Mark a failing field `aria-invalid="true"`, link its error with `aria-describedby`, show the error beside the field, and focus the first invalid field.
- Inputs are 16 px on phones, or iOS zooms in on focus.

## Changes the student didn't trigger

- Polite updates such as "Card moved to Proven" go in `role="status"`. `role="alert"` is for urgent errors only. Keep the empty region in the DOM before you write into it.
- A toast that carries an action or an error stays until dismissed.

## Colour and zoom

- Text contrast is 4.5:1, or 3:1 for large text (24 px, or 18.67 px bold). UI boundaries and icons that carry meaning are 3:1. Measure the colours as rendered.
- Colour never carries meaning alone: pair it with a word, an icon or a shape (proof states have names).
- Text survives 200% zoom and reflows at 320 px. Never set `maximum-scale=1` or `user-scalable=no`.
- Decorative images get `alt=""`. A meaningful SVG gets a `<title>` or `aria-label`.
