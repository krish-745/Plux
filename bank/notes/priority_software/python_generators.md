---
id: note_priority_software_python_generators
title: Following Python generator state
graph: cs
course_code: x_l1_languages
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: x_python_generators, w: 1.0}
sources:
  - title: Python Tutorial, Generators and Generator Expressions
    url: https://docs.python.org/3/tutorial/classes.html#generators
    licence: Python Software Foundation License
---

A generator is an iterator that produces values as they are requested. A generator expression forms one without building a full list of its outputs. In a generator function, a yield suspends execution and sends a value to the caller. Later requests resume execution with the local state that was held when the generator suspended. Once it runs to completion, it is exhausted.

## Consumption changes what is available

A call to next advances the generator and returns its next value, or raises StopIteration if the generator is exhausted. A for loop repeatedly requests values. Functions such as sum and list consume a generator's remaining outputs. If you pass the same generator to sum twice, the first call uses up the remaining outputs and the second sees an empty iteration. Creating a fresh generator expression produces a new iterator that starts from its beginning.

To reason about a layered expression, trace a request from whichever iterator the caller actually consumes. If the outer iterator filters values, it can pull several outputs from the source while it searches for one match. The rejected values are consumed too. This is important when another piece of code holds a reference to the same source iterator. Its next request starts after the values that the filter already examined.

Compared with building a list, a generator often reduces memory use when each value can be handled immediately. A list supports multiple passes and indexed lookup. Use a list if those operations are important and the data fits, or create another fresh generator if the source can be replayed. To estimate cost, count the work of producing and examining values, including values a filter discards.

## Worked example

Create g as the generator expression that yields the squares of zero through five. Pass g to another generator h that keeps only even squares. The first request from h yields zero. The next request rejects one and yields four. At that point the source has already produced the squares of zero, one and two. Calling sum on h now rejects nine, uses sixteen and rejects twenty-five. The sum is sixteen, and both h and g are then exhausted.

A list of source values would be zero, one, four, nine, sixteen and twenty-five. Marking the values already inspected gives an independent way to check the trace. At intermediate points, record source consumption and outer outputs in separate columns.

## Check yourself

Start a fresh generator of squares from zero through five. Call next twice, then call sum on the same generator. The first two values were zero and one. The remaining values sum to fifty-four. If you call sum again on that exhausted generator, the result is zero.
