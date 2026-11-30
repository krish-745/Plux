# Skill Card: DOM Manipulation (`x_dom_manipulation`)

Status: approved (human-verified on 2026-11-29; added dataset camelCase mapping, attribute vs property reflection, and replaceChild/replaceWith)

## [c1] Definition and Scope Boundary
The **Document Object Model (DOM)** represents an HTML document as a live tree of **Nodes** (Document, Element, Text, Comment, DocumentFragment) that JavaScript can query, create, move, clone, and remove.
- **In scope**: Node vs Element distinctions, `children` vs `childNodes`, `querySelector`/`querySelectorAll` (static NodeList) vs `getElementsByTagName`/`getElementsByClassName` (live HTMLCollection), `createElement`, `appendChild`, `append`, `insertBefore`, `remove`, `cloneNode(deep)`, `DocumentFragment`, `textContent` vs `innerHTML`, `classList`, and `setAttribute`/`getAttribute`.
- **Out of scope**: DOM event propagation and listeners (`x_javascript_and_dom_events`), CSS Flexbox/Grid layout (`x_css_flexbox_grid`), and React virtual DOM (`x_react_next_js_hooks`).

## [c2] Tree Collections and Node Types
- **Node types**: `Element` (`nodeType === 1`), `Text` (`nodeType === 3`), `Comment` (`nodeType === 8`), `Document` (`nodeType === 9`), `DocumentFragment` (`nodeType === 11`).
- **`Element.children`** returns a **live `HTMLCollection`** containing **Element nodes only** (ignores whitespace text nodes and comments).
- **`Node.childNodes`** returns a **live `NodeList`** containing **all child nodes** (Elements, Text nodes including indentation whitespace, and Comments).
- **`querySelectorAll(selector)`** returns a **static (non-live) `NodeList`**: mutating the DOM afterward does NOT change its `.length` or items.
- **`getElementsByTagName(tag)` / `getElementsByClassName(cls)`** return a **live `HTMLCollection`**: inserting or removing matching elements immediately updates the collection.

## [c3] Canonical Mutation Operations
- **Single-parent rule**: a DOM Node can exist in **at most one place** in the tree. Calling `parent2.appendChild(existingNode)` **moves** `existingNode` from `parent1` to `parent2` — it does NOT copy it!
- **`appendChild(node)` vs `append(...nodesOrStrings)`**:
  - `appendChild` accepts a single `Node`, rejects raw strings, and returns the appended node.
  - `append` accepts multiple `Node`s and/or strings (converting strings to `Text` nodes) and returns `undefined`.
- **`insertBefore(newNode, refNode)`**: inserts `newNode` immediately before `refNode`; if `refNode` is `null`, appends to the end.
- **`node.cloneNode(deep)`**: `cloneNode(false)` (default) performs a **shallow** clone (element + attributes only, NO child nodes or text); `cloneNode(true)` performs a **deep** clone including all descendant nodes. Neither copies `addEventListener` listeners.
- **`DocumentFragment`**: an off-DOM container (`nodeType === 11`). Appending a fragment to an element **moves** all of the fragment's children into the target in one step and leaves `fragment.childNodes.length === 0`.

## [c4] `textContent` vs `innerHTML` and Edge Cases
- **`el.textContent`**: gets/sets raw text of `el` and all descendants. Setting `el.textContent = "<b>hi</b>"` inserts a **literal text node** (`<b>hi</b>` is NOT parsed as HTML), making it safe against HTML/XSS injection. Setting `textContent` removes all existing child nodes.
- **`el.innerHTML`**: parses the assigned string as HTML, replacing all children. Unsafe with untrusted user input (XSS risk) and destroys existing child references/listeners.
- **`el.remove()`**: detaches `el` from its parent (no-op if already detached). `parent.replaceChild(newNode, oldNode)` (or `oldNode.replaceWith(newNode)`) replaces `oldNode` in place and detaches `oldNode`.
- **`el.closest(selector)`**: walks upward starting from **`el` itself** through ancestors and returns the first matching Element (or `null`).
- **`classList`**: `add`, `remove`, `contains`, `toggle(cls, force)` (returns `true` if class is now present, `false` if removed).
- **Attributes vs Properties and `dataset`**:
  - `el.getAttribute("id")` reads the HTML attribute string (`null` if absent); `el.setAttribute(name, val)` converts `val` to a string. For form controls like `<input value="init">`, typing changes the live DOM property `input.value`, while `input.getAttribute("value")` still returns the initial markup attribute `"init"`.
  - `el.dataset` maps `data-*` attributes by converting hyphenated names to **camelCase**: `data-user-id="42"` is accessed as `el.dataset.userId === "42"` (always a string).

## [c5] Worked Example
```js
const boxA = document.createElement("div");
const boxB = document.createElement("div");
const p = document.createElement("p");
p.textContent = "hello";
boxA.appendChild(p);
boxB.appendChild(p);          // moves p from boxA to boxB
const copy = p.cloneNode(false); // shallow clone: <p></p> with no text
boxA.appendChild(copy);
console.log(boxA.children.length, boxB.children.length, copy.textContent.length);
```
- After `boxB.appendChild(p)`, `boxA` has 0 children and `boxB` has 1 (`p`).
- `p.cloneNode(false)` does NOT copy the child Text node `"hello"`, so `copy.textContent` is `""` (length 0).
- Output: `1 1 0`.

## [c6] Live Collection Pitfall and Fragment Batching
- Iterating forward over a **live `HTMLCollection`** while removing elements (`for (let i = 0; i < live.length; i++) live[i].remove();`) **skips every second element** because removing index `0` shifts index `1` into index `0` while `i` increments to `1`. Fix: iterate backwards, use `while (live.length > 0) live[0].remove()`, or snapshot with `[...live]` / `querySelectorAll`.
- Adding `N` elements via a `DocumentFragment` mutates the live DOM once instead of `N` times.

## [c7] Common Student Misconceptions
1. **Assuming `appendChild(existingEl)` duplicates `existingEl`**: it moves the node, removing it from its old parent.
2. **Assuming `cloneNode()` copies children by default**: `deep` defaults to `false` (shallow clone).
3. **Confusing `children` with `childNodes`**: `children` has only Elements; `childNodes` includes Text and Comment nodes.
4. **Assuming `querySelectorAll` is live**: it returns a static snapshot `NodeList`.
5. **Assuming `DocumentFragment` retains its children after being appended**: its children are moved out, leaving `fragment.childNodes.length === 0`.
6. **Assuming `textContent` parses HTML tags**: it treats tags as plain text characters.

## [c8] Quick Reference Table
| API | Return type | Live? | Includes Text nodes? |
| --- | --- | --- | --- |
| `el.children` | `HTMLCollection` | Yes | No (Elements only) |
| `el.childNodes` | `NodeList` | Yes | Yes |
| `querySelectorAll(sel)` | `NodeList` | No (static) | No (Elements only) |
| `getElementsByTagName(t)` | `HTMLCollection` | Yes | No (Elements only) |
| `cloneNode(false)` | `Node` | — | Shallow (no children) |
| `cloneNode(true)` | `Node` | — | Deep (with descendants) |
