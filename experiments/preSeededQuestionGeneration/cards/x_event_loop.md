# Skill Card: JavaScript Event Loop (`x_event_loop`)

Status: approved (human-verified on 2026-11-29; added interleaved async/await + Promise + setTimeout trace in [c6])

## [c1] Definition and Scope Boundary
JavaScript executes on a **single main thread** with a **call stack**, a **task (macrotask) queue**, and a **microtask queue**. The **event loop** coordinates execution by running the current synchronous task to completion, draining all queued microtasks, optionally rendering (in browsers), and then dequeuing the next task.
- **In scope**: call stack run-to-completion semantics, task (macrotask) vs microtask queues, execution ordering of `setTimeout`, `Promise.then`, `queueMicrotask`, `async`/`await` resumption, nested microtasks, microtask starvation, and `requestAnimationFrame` relative to tasks/microtasks.
- **Out of scope**: Promise combinator APIs and `fetch()` error semantics (`x_promises_async_await`), browser layout/paint internals (`x_browser_rendering`), and Web Workers.

## [c2] Event Loop Turn Algorithm
Each turn of the browser event loop executes in this strict order:
1. **Run one task (macrotask)** from a task queue until the **call stack is completely empty** (run-to-completion; no callback preempts running synchronous code).
2. **Drain the entire microtask queue (FIFO)**: dequeue and execute microtasks until the microtask queue is empty — including any **new microtasks enqueued while draining**!
3. **Update rendering** (in browsers, if a frame is due): run `requestAnimationFrame` callbacks, style/layout/paint.
4. Repeat from step 1 with the next ready task.

## [c3] Queue Classification
- **Synchronous (runs immediately on the call stack)**: top-level script body, function calls, `new Promise(executor)` body, code inside an `async` function **up to its first `await`**.
- **Microtask queue (higher priority, drained completely after each task)**:
  - `Promise.prototype.then`, `.catch`, `.finally` callbacks (once the Promise settles).
  - Continuation of an `async` function after `await expr` (equivalent to `Promise.resolve(expr).then(...)`).
  - `queueMicrotask(fn)`.
  - `MutationObserver` callbacks.
- **Task (macrotask) queue (one task per event-loop turn)**:
  - `setTimeout` / `setInterval` callbacks.
  - DOM event callbacks (when dispatched asynchronously by user interaction).
  - `MessageChannel` / `postMessage`.

## [c4] Invariants, Timer Semantics, and Edge Cases
- **`setTimeout(fn, 0)` is NOT immediate**: `0` ms specifies a **minimum** delay, not an exact execution time. The callback waits until the current synchronous script finishes AND all microtasks drain AND any earlier ready tasks finish.
- **Nested timer clamping**: in browsers, timers nested more than 5 levels deep are clamped to a minimum delay of **4 ms** even when `0` is passed.
- **Microtask starvation**: if a microtask recursively calls `queueMicrotask` or `Promise.resolve().then(...)` infinitely, the microtask queue never empties, so **no tasks (`setTimeout`, click handlers) or browser paints ever run**.
- **Await on a non-Promise** (`await 42`): still yields to the microtask queue! Code after `await 42` always runs asynchronously in a microtask, never synchronously.
- **Synchronous `dispatchEvent`**: calling `el.dispatchEvent(ev)` from JavaScript runs listeners **synchronously** on the call stack (not queued as a macrotask), unlike a real user click.

## [c5] Worked Example
Trace the console output:
```js
console.log("1");
setTimeout(() => console.log("2"), 0);
Promise.resolve().then(() => {
  console.log("3");
  queueMicrotask(() => console.log("4"));
});
console.log("5");
```
1. Synchronous script runs: logs `"1"`, registers timer `"2"` (task), queues microtask `"3"`, logs `"5"`.
2. Call stack empties; microtask queue drains: runs `"3"`, which queues microtask `"4"`. Because the microtask queue drains completely before the next task, `"4"` runs next.
3. Next task runs: logs `"2"`.
Exact output: `1, 5, 3, 4, 2`.

## [c6] Interleaved `async`/`await` and Chained Promises
When two Promise chains are started in the same synchronous turn:
```js
Promise.resolve().then(() => console.log("A1")).then(() => console.log("A2"));
Promise.resolve().then(() => console.log("B1")).then(() => console.log("B2"));
```
- Tick 1 microtasks: `A1` and `B1` are both queued synchronously.
- `A1` runs and fulfills its `.then` promise, queuing `A2` **behind** `B1`.
- `B1` runs and queues `B2` behind `A2`.
- Output: `A1, B1, A2, B2` (breadth-first interleaving across independent chains).

**Interleaved `async`/`await` + `Promise` + `setTimeout` trace**:
```js
async function foo() {
  console.log("foo1");
  await bar();
  console.log("foo2");
}
async function bar() {
  console.log("bar");
}
console.log("start");
setTimeout(() => console.log("timeout"), 0);
foo();
new Promise((resolve) => {
  console.log("promise1");
  resolve();
}).then(() => console.log("promise2"));
console.log("end");
```
1. Synchronous stack: logs `"start"`, schedules `"timeout"` (macrotask), calls `foo()` -> logs `"foo1"`, calls `bar()` -> logs `"bar"` and returns a resolved Promise; `await bar()` suspends `foo` and queues `"foo2"` in the microtask queue. Next, `new Promise` executor runs synchronously -> logs `"promise1"`, resolves, and queues `"promise2"` in the microtask queue. Logs `"end"`.
2. Microtask drain (FIFO): logs `"foo2"`, then `"promise2"`.
3. Next macrotask: logs `"timeout"`.
Exact order: `start, foo1, bar, promise1, end, foo2, promise2, timeout`.
Note: `return Promise.resolve(v)` inside a `.then()` takes **two** extra microtask ticks compared to returning a plain value `v` (Promise assimilation unwraps the returned thenable).

## [c7] Common Student Misconceptions
1. **Thinking `setTimeout(fn, 0)` runs before `Promise.resolve().then(fn)`**: microtasks always drain before the next macrotask.
2. **Thinking `await 5` runs the next line synchronously because `5` is not a Promise**: `await` always suspends the `async` function and resumes in a microtask.
3. **Thinking microtasks queued inside a microtask wait for the next event-loop turn**: the microtask queue drains to empty within the **same** turn.
4. **Thinking `setTimeout(fn, 100)` guarantees `fn` runs at exactly 100 ms**: heavy synchronous work blocks the single thread and delays `fn`.
5. **Thinking an `async` function delays its entire body**: everything before the first `await` executes synchronously when called.
6. **Assuming `A1, A2, B1, B2` for two independent Promise chains**: chains interleave level by level (`A1, B1, A2, B2`).

## [c8] Quick Reference Table
| Mechanism | Queue | Runs before next `setTimeout`? | Can starve rendering? |
| --- | --- | --- | --- |
| Top-level / `new Promise` executor | Call stack (sync) | Yes | Yes (if infinite loop) |
| `Promise.then` / `await` continuation | Microtask | Yes | Yes (if recursive) |
| `queueMicrotask` | Microtask | Yes | Yes (if recursive) |
| `setTimeout` / `setInterval` | Task (macrotask) | No (is a task) | No (yields between turns) |
