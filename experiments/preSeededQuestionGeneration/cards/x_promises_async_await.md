# Skill Card: Promises, async/await, and fetch() (`x_promises_async_await`)

Status: approved (human-verified on 2026-11-29; added AbortController cancellation, thenable unwrapping, and branched-vs-chained catch behavior)

## [c1] Definition and Scope Boundary
A JavaScript **Promise** represents the eventual completion (fulfillment) or failure (rejection) of an asynchronous operation. `async`/`await` is syntactic sugar built on Promises, and `fetch()` is the standard Promise-based HTTP request API.
- **In scope**: Promise lifecycle states (`pending`, `fulfilled`, `rejected`), executor synchronous execution, `.then`/`.catch`/`.finally` chaining and error recovery, combinators (`Promise.all`, `Promise.allSettled`, `Promise.race`, `Promise.any`), `async`/`await` semantics, sequential vs parallel awaits, and `fetch()` two-step response parsing and HTTP status handling.
- **Out of scope**: deep microtask vs macrotask event-loop scheduling details (`x_event_loop`) and HTTP protocol headers/methods (`x_http_https`).

## [c2] Promise States and Chaining Rules
- A Promise starts in `pending` and transitions **at most once** to either `fulfilled` (with a value) or `rejected` (with a reason). Once settled, subsequent `resolve()` or `reject()` calls are ignored.
- The executor function `new Promise((resolve, reject) => { ... })` executes **synchronously** when the Promise is constructed.
- `.then(onFulfilled, onRejected)` always returns a **new Promise**:
  - Returning a plain value `v` fulfills the new Promise with `v`.
  - Returning another Promise `p` adopts `p`'s state and value (flattening).
  - Throwing an error `e` rejects the new Promise with `e`.
- `.catch(fn)` is equivalent to `.then(undefined, fn)`. If `fn` returns a normal value (without throwing), the chain **recovers** to fulfilled state.
- `.finally(fn)` runs on both fulfillment and rejection, receives **no arguments**, and passes through the previous value or rejection reason unless `fn` throws or returns a rejected Promise.

## [c3] Canonical Patterns (`async`/`await` and `fetch()`)
An `async` function **always** returns a Promise (wrapping non-Promise return values in `Promise.resolve(...)` and turning thrown errors into rejected Promises).
`await expr` pauses only the enclosing `async` function until `Promise.resolve(expr)` settles; code before the first `await` runs synchronously.

Canonical `fetch()` with HTTP status check:
```js
async function loadJson(url) {
  const res = await fetch(url);
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  return await res.json();
}
```
Parallel vs sequential awaits:
- Sequential (`await f1(); await f2();`) takes `t1 + t2`.
- Parallel (`await Promise.all([f1(), f2()])`) starts both immediately and takes `max(t1, t2)`.

## [c4] Combinators and `fetch()` Edge Cases
- **`Promise.all(iterable)`**: fulfills with an array of values in **input order** (not completion order) when all fulfill; rejects immediately with the **first** rejection (fail-fast). For an empty array `[]`, fulfills with `[]`.
- **`Promise.allSettled(iterable)`**: never rejects; fulfills when all settle with objects `{ status: "fulfilled", value }` or `{ status: "rejected", reason }`.
- **`Promise.race(iterable)`**: settles with the first Promise to settle (whether fulfilled or rejected). For `[]`, stays **pending forever**.
- **`Promise.any(iterable)`**: fulfills with the first Promise to **fulfill**; rejects with an `AggregateError` only if **all** input Promises reject (including `[]`).
- **`fetch()` rejection rule**: `fetch()` rejects **only** on network failure, DNS error, CORS block, or aborted request (`AbortController.abort()`, which rejects with an `AbortError`). HTTP error statuses like `404` or `500` **resolve** with `response.ok === false` (`response.ok` is `true` for statuses `200..299`).
- **Response body single-use**: `res.json()` and `res.text()` consume the response body stream; calling `res.json()` twice on the same `Response` rejects unless `res.clone()` was used before reading.

## [c5] Worked Example
Trace this Promise chain:
```js
Promise.resolve(2)
  .then(x => x * 3)                     // 6
  .then(() => { throw new Error("e"); }) // rejects
  .then(x => x + 100)                   // skipped on rejection
  .catch(() => 10)                      // recovers with 10
  .finally(() => 999)                   // return value ignored; passes 10
  .then(x => console.log(x));           // logs 10
```
The third `.then` is skipped, `.catch` recovers the chain to `10`, `.finally` does not overwrite `10`, and the final `.then` logs `10`.
Note that if `.finally(() => { throw new Error("f"); })` throws or returns a rejected Promise, that new rejection **overrides** the prior fulfillment or rejection.

## [c6] Subtle `async`/`await` Behaviors
- `return promise` vs `return await promise`: inside a `try { ... } catch (e) { ... }` block, `return promise` returns the Promise without awaiting it inside the `try`, so rejections **bypass** the local `catch` block; `return await promise` catches rejections inside the `try/catch`.
- **Thenable assimilation**: `await obj` where `obj = { then(resolve) { resolve(42); } }` invokes `obj.then` and resolves to `42`.
- **Branched vs chained handlers**: calling `const p = fetch(...); p.then(fn1); p.catch(fn2);` attaches two **separate** branches to `p` — if `fn1` throws, `fn2` will **NOT** catch `fn1`'s error! Only chaining `p.then(fn1).catch(fn2)` catches errors thrown inside `fn1`.
- `forEach(async item => { await work(item); })` does **not** await each iteration; `forEach` ignores returned Promises and finishes immediately. Use `for...of` for sequential awaits or `Promise.all(items.map(...))` for parallel awaits.
- Passing a non-function to `.then(42)` is ignored (value passes through unchanged to the next `.then`).

## [c7] Common Student Misconceptions
1. **Assuming `fetch()` rejects on HTTP 404 or 500**: it resolves with `res.ok === false`.
2. **Assuming `.finally(() => x)` changes the resolved value to `x`**: `.finally` ignores normal return values and forwards the prior value.
3. **Assuming `Promise.all` returns results in completion order**: it preserves the input iterable's order.
4. **Assuming `new Promise(fn)` defers `fn` to a microtask**: the executor `fn` runs synchronously.
5. **Assuming `.catch()` stops the rest of the chain**: unless `.catch()` rethrows, subsequent `.then()` handlers execute with the recovery value.
6. **Using `await` inside `Array.prototype.forEach`**: `forEach` does not await async callbacks.

## [c8] Quick Reference Table
| Combinator | Settles when | Result on fulfill | Rejects when | Empty `[]` |
| --- | --- | --- | --- | --- |
| `Promise.all` | All fulfill or 1 rejects | Array of values (input order) | First rejection | Fulfills `[]` |
| `Promise.allSettled` | All settle | Array of `{status, value/reason}` | Never | Fulfills `[]` |
| `Promise.race` | First settles | First value (if fulfilled) | First settles as rejected | Pending forever |
| `Promise.any` | First fulfills or all reject | First fulfilled value | All reject (`AggregateError`) | Rejects `AggregateError` |
