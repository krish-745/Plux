---
id: note_priority_software_promises
title: Tracing JavaScript promises and await
graph: cs
course_code: x_l1_languages
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: x_promises_async_await, w: 1.0}
sources:
  - title: MDN JavaScript Guide, Using promises
    url: https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Using_promises
    licence: CC BY-SA 2.5
  - title: MDN JavaScript Reference, Promise.all
    url: https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Promise/all
    licence: CC BY-SA 2.5
---

A promise represents the result of an operation that may settle later. Its final state is either fulfillment with a value or rejection with a reason. A handler attached with then can use a fulfillment value and return a new value. That return becomes the fulfillment value of the next promise in the chain. Throwing from the handler or returning a rejected promise sends the chain down its rejection path.

## Follow values through handlers

Draw one step for each callback and record which path reaches that step. When a promise rejects, a success-only handler is skipped and the rejection continues along the chain. A catch handler can recover by returning a value. After recovery the next success handler receives the returned value just as it would in a chain that fulfilled from the start. If catch throws, the next promise is rejected again.

An async function always returns a promise. Within that function, await yields the fulfillment value for an awaited promise. A rejection at await behaves like a thrown exception at that step and may be handled by try and catch. An unhandled throw rejects the async function's returned promise. Determine the outcome of the returned promise by tracking only the statements that are reached and the values their expressions produce.

Promise.all takes an iterable of inputs and fulfills with their values in input order when all fulfill. Fast and slow inputs still correspond to the original positions. If any input rejects, the aggregate promise rejects. This aggregate operation can model several independent results that a later step needs together. Timing and arithmetic ordering are different concerns, so write down the array positions when destructuring patterns can be confusing.

## Worked example

An initial promise rejects with five. Its first then handler would subtract two from a fulfillment value. That handler is skipped. Next, catch receives five and returns five plus three, so its promise fulfills with eight. A later then handler receives eight and doubles it, so the final promise fulfills with sixteen.

For a second trace, name two already created promises a and b. Suppose they fulfill with three and seven. Awaiting Promise.all with arguments in the array order b then a gives the array containing seven then three. Destructuring assigns seven to the first variable and three to the second. The expression first minus second gives four.

## Check yourself

What happens if the catch handler in the first trace throws a new error instead of returning a number? Its resulting promise rejects. The doubling handler is skipped. Unless another rejection handler runs, the final promise also rejects. This trace is a useful test case when replacing a chain of handlers with an async function.
