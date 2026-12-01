---
id: note_priority_software_closures
title: JavaScript closures and captured bindings
graph: cs
course_code: x_l1_languages
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: x_javascript_typescript_closures, w: 1.0}
sources:
  - title: MDN JavaScript Guide, Closures
    url: https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Closures
    licence: CC BY-SA 2.5
---

A function can refer to variables from the scope in which it was created. JavaScript uses lexical scope. The surrounding source structure determines which binding a name refers to. A closure combines the function with access to the relevant enclosing bindings. This is how a function returned by a factory can keep using a variable after the factory call itself has finished.

## Track which binding a call reaches

Each invocation of a function creates its own bindings for local variables and parameters. If you call the same factory twice, its two returned functions can each retain a separate local state. If the factory creates two functions inside a single call and both refer to the same local variable, they share that binding. Draw one box for each invocation and put the local variables into that box. Draw an arrow from each returned function to the box where it was created.

A closure can read the current value of a captured binding or assign a new value when the declaration allows it. Later calls observe that updated value. Where a captured value is an object, a mutation of the object and a reassignment of the binding are separate operations. Follow the operation you actually see in the source. When evaluating a snippet, distinguish the creation of a function from invocation of that function. Creating an arrow function does not run its body.

Closures also let you build reusable functions with different configured values. In a function that takes a number and returns a new function adding that number to its argument, each call supplies a distinct parameter binding. Storing those functions in an array retains the bindings and lets you invoke them later.

## Worked example

Define a function make that creates a local variable total equal to four and returns an arrow function that adds its argument to total and returns the new total. Call make twice and assign the returned functions to first and second. Each function starts with its own total equal to four.

Call first with three. Its total becomes seven. Call second with ten. Its total becomes fourteen. Call first with two. Its total becomes nine. The difference between the two totals is negative five. One invocation's writes never changed the other's local variable.

## Check yourself

Suppose one invocation returns a pair of functions, one to add an amount to total and one to read total. Both were created inside the same factory call. What does the reader see after the writer adds six? It sees the updated binding. If total starts at four, the read now returns ten. Test that behavior by writing a short snippet with a second factory call and checking that the other pair still reads four.
