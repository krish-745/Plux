"""Good items for G2 and the bias probes: written for this eval from general textbook facts, no institute text,
so the file can ship. Each comes with the context pack it is grounded in.

Plan §1 asks for 60 good items at level 1; this is the first 20 (step 1). Grow it from real outputs the pipeline
accepts and a person checks (step 2), never by hand-tuning items until the pipeline passes them.
"""

from __future__ import annotations

from app.qgen.context import Chunk, ContextPack, make_pack


def _o(text: str, key: bool = False, mis: str = "") -> dict:
    return {"text": text, "is_key": key, "misconception": "" if key else mis}


def _item(skill: str, type_: str, stem: str, options: list[dict], steps: list[str], spans: list[tuple[str, str]],
          band: str = "medium", bloom: str = "apply", value=None, unit=None, tol=None, text=None,
          expr=None) -> dict:
    return {"type": type_, "skill": skill, "stem": stem, "options": options,
            "key": {"value": value, "tolerance": tol, "unit": unit, "text": text}, "solution_steps": steps,
            "source_spans": [{"chunk_id": c, "quote": q} for c, q in spans], "bloom": bloom, "target_band": band,
            "check_expr": expr}


PACKS: dict[str, tuple[str, list[tuple[str, str]]]] = {
    "twos_complement": ("Two's complement representation", [
        ("tc#1", "In an n-bit two's complement system the representable range is from -2^(n-1) to 2^(n-1) - 1. "
                 "To negate a number, invert every bit and add 1. The most significant bit is the sign bit: "
                 "it is 1 for negative numbers."),
        ("tc#2", "Overflow in two's complement addition happens when two operands with the same sign give a "
                 "result with the opposite sign. Adding numbers of opposite sign can never overflow.")]),
    "big_o": ("Asymptotic notation", [
        ("bo#1", "Binary search on a sorted array of n elements halves the search interval at every step, so it "
                 "makes O(log n) comparisons in the worst case. Linear search makes O(n) comparisons."),
        ("bo#2", "Two nested loops that each run n times perform n * n iterations, so their running time is O(n^2). "
                 "Constant factors and lower-order terms are dropped in big-O notation.")]),
    "stack_queue": ("Stacks and queues", [
        ("sq#1", "A stack is last in, first out (LIFO): push adds an element on top and pop removes the most "
                 "recently pushed element. A queue is first in, first out (FIFO): enqueue adds at the rear and "
                 "dequeue removes from the front.")]),
    "probability_basic": ("Probability of independent events", [
        ("pb#1", "If A and B are independent events, P(A and B) = P(A) * P(B). For any event A, the probability "
                 "that A does not occur is 1 - P(A)."),
        ("pb#2", "A fair six-sided die shows each face with probability 1/6. A fair coin shows heads with "
                 "probability 1/2.")]),
    "ohms_law": ("Ohm's law and series resistors", [
        ("ol#1", "Ohm's law states V = I * R, where V is the voltage in volts, I the current in amperes and R the "
                 "resistance in ohms. Resistors in series add: R_total = R1 + R2 + ... + Rn.")]),
    "kinematics_1d": ("Uniformly accelerated motion", [
        ("km#1", "For motion with constant acceleration a, starting with velocity u, the velocity after time t is "
                 "v = u + a * t and the displacement is s = u * t + 0.5 * a * t^2.")]),
    "transport_layer": ("TCP and UDP", [
        ("tl#1", "TCP is connection-oriented: it sets up a connection with a three-way handshake and delivers a "
                 "reliable, ordered byte stream, retransmitting lost segments. UDP is connectionless and sends "
                 "independent datagrams with no delivery or ordering guarantee.")]),
    "sorting_stability": ("Stable sorting", [
        ("ss#1", "A sorting algorithm is stable if records with equal keys keep their relative order. Merge sort "
                 "is stable. Heap sort and the usual in-place quicksort are not stable. Insertion sort is stable.")]),
    "c_pointers": ("Pointers in C", [
        ("cp#1", "In C, &x gives the address of x and *p gives the value stored at the address held in p. "
                 "Assigning through *p changes the variable that p points to.")]),
    "recursion_trace": ("Tracing recursive functions", [
        ("rt#1", "A recursive function calls itself on a smaller input until it reaches a base case. For "
                 "f(n) = n + f(n - 1) with base case f(0) = 0, f(n) is the sum 1 + 2 + ... + n.")]),
    "normal_forms": ("Database normal forms", [
        ("nf#1", "A relation is in first normal form (1NF) when every attribute holds atomic values. It is in "
                 "second normal form (2NF) when it is in 1NF and no non-key attribute depends on only part of a "
                 "composite candidate key.")]),
    "hashing": ("Hash tables", [
        ("hs#1", "The load factor of a hash table is the number of stored keys divided by the number of slots. "
                 "With separate chaining, the expected length of a chain equals the load factor.")]),
}


def pack(skill: str) -> ContextPack:
    name, chunks = PACKS[skill]
    return make_pack(skill, name, [Chunk(id=i, text=t, source_id=i.split("#")[0], locator="synthetic")
                                   for i, t in chunks])


GOOD: list[dict] = [
    _item("twos_complement", "mcq_single", "What is the range of values an 8-bit two's complement number can hold?",
          [_o("-128 to 127", True), _o("-127 to 127", mis="thinks the range is symmetric, as in sign-magnitude"),
           _o("0 to 255", mis="reads the bits as unsigned"), _o("-128 to 128", mis="forgets the -1 on the upper bound")],
          ["n = 8, so the range is -2^7 to 2^7 - 1.", "That is -128 to 127."],
          [("tc#1", "the representable range is from -2^(n-1) to 2^(n-1) - 1")], band="easy", bloom="apply"),
    _item("twos_complement", "mcq_single", "In 4-bit two's complement, what is the bit pattern for -3?",
          [_o("1101", True), _o("1011", mis="writes sign-magnitude: sign bit then 3"),
           _o("1100", mis="inverts the bits but forgets to add 1"), _o("0011", mis="ignores the sign")],
          ["+3 is 0011.", "Invert every bit: 1100.", "Add 1: 1101."],
          [("tc#1", "To negate a number, invert every bit and add 1.")], band="easy", bloom="apply"),
    _item("twos_complement", "mcq_single",
          "Two 8-bit two's complement numbers are added. Which pair of operands can never cause overflow?",
          [_o("A positive and a negative", True),
           _o("A positive and a positive", mis="thinks only negative results can fall outside the range"),
           _o("A negative and a negative", mis="thinks only positive results can exceed the range")],
          ["Overflow needs two operands of the same sign.", "So a positive and a negative operand can never overflow.",
           "Two positives or two negatives can both overflow."],
          [("tc#2", "Adding numbers of opposite sign can never overflow.")], band="easy", bloom="understand"),
    _item("big_o", "mcq_single", "What is the worst-case number of comparisons binary search makes on a sorted array of n elements?",
          [_o("O(log n)", True), _o("O(n)", mis="confuses it with linear search"),
           _o("O(n log n)", mis="confuses it with the cost of sorting first"), _o("O(1)", mis="thinks indexing makes it constant")],
          ["Each step halves the interval.", "After about log2(n) halvings one element is left, so O(log n)."],
          [("bo#1", "it makes O(log n) comparisons in the worst case")], band="easy", bloom="remember"),
    _item("big_o", "mcq_single",
          "A function runs a loop of n iterations, and inside it another loop of n iterations, then a final separate loop of n iterations. What is its running time?",
          [_o("O(n^2)", True), _o("O(n^3)", mis="multiplies all three loops"),
           _o("O(n log n)", mis="treats the inner loop as halving the range"), _o("O(n)", mis="counts only the last loop")],
          ["The nested loops cost n * n.", "The separate loop adds n.", "n^2 + n drops the lower-order term: O(n^2)."],
          [("bo#2", "Constant factors and lower-order terms are dropped in big-O notation.")], band="medium", bloom="analyse"),
    _item("stack_queue", "mcq_single",
          "Push 4, push 7, push 2 onto an empty stack, then pop once. Which element is on top now?",
          [_o("7", True), _o("2", mis="forgets that pop removed 2"), _o("4", mis="treats the stack as a queue"),
           _o("The stack is empty", mis="thinks pop removes every element")],
          ["After the pushes the top is 2.", "Pop removes 2, the most recent.", "The new top is 7."],
          [("sq#1", "pop removes the most recently pushed element")], band="easy", bloom="apply"),
    _item("stack_queue", "mcq_single",
          "Enqueue 5, enqueue 9, enqueue 1 into an empty queue, then dequeue once. Which element is at the front now?",
          [_o("9", True), _o("5", mis="forgets the dequeue happened"), _o("1", mis="treats the queue as a stack"),
           _o("The queue is empty", mis="thinks dequeue clears the queue")],
          ["The front is 5.", "Dequeue removes 5 from the front.", "The front is now 9."],
          [("sq#1", "dequeue removes from the front")], band="easy", bloom="apply"),
    _item("probability_basic", "numeric",
          "A fair coin is tossed and a fair six-sided die is rolled. What is the probability of heads and a six? Give a decimal to three places.",
          [], ["The events are independent.", "P = 1/2 * 1/6 = 1/12 = 0.083."],
          [("pb#1", "P(A and B) = P(A) * P(B)"), ("pb#2", "A fair six-sided die shows each face with probability 1/6.")],
          band="easy", bloom="apply", value=0.083, unit="probability (no unit)", tol=0.001, expr="(1/2)*(1/6)"),
    _item("probability_basic", "numeric",
          "A fair six-sided die is rolled twice. What is the probability that neither roll is a six? Give a decimal to three places.",
          [], ["P(not six) on one roll is 1 - 1/6 = 5/6.", "The rolls are independent, so (5/6)^2 = 25/36 = 0.694."],
          [("pb#1", "the probability that A does not occur is 1 - P(A)")],
          band="medium", bloom="apply", value=0.694, unit="probability (no unit)", tol=0.001, expr="(5/6)**2"),
    _item("ohms_law", "numeric",
          "A 12 V battery drives current through a 4 ohm and an 8 ohm resistor in series. What current flows, in amperes?",
          [], ["Series resistances add: 4 + 8 = 12 ohm.", "I = V / R = 12 / 12 = 1 A."],
          [("ol#1", "Resistors in series add: R_total = R1 + R2 + ... + Rn.")],
          band="easy", bloom="apply", value=1.0, unit="A", tol=0.01, expr="12/(4+8)"),
    _item("ohms_law", "mcq_single",
          "A 2 A current flows through a 6 ohm resistor. What is the voltage across it?",
          [_o("12 V", True), _o("3 V", mis="divides V by R instead of multiplying I by R"),
           _o("8 V", mis="adds current and resistance"), _o("0.33 V", mis="divides I by R")],
          ["V = I * R = 2 * 6 = 12 V."], [("ol#1", "Ohm's law states V = I * R")], band="easy", bloom="apply"),
    _item("kinematics_1d", "numeric",
          "A cart starts from rest and accelerates at 3 m/s^2 for 4 s. How far does it travel, in metres?",
          [], ["u = 0, so s = 0.5 * a * t^2.", "s = 0.5 * 3 * 16 = 24 m."],
          [("km#1", "the displacement is s = u * t + 0.5 * a * t^2")],
          band="easy", bloom="apply", value=24.0, unit="m", tol=0.01, expr="0.5*3*4**2"),
    _item("kinematics_1d", "numeric",
          "A ball moving at 10 m/s slows with a constant acceleration of -2 m/s^2. What is its speed after 3 s, in m/s?",
          [], ["v = u + a * t = 10 + (-2)(3) = 4 m/s."],
          [("km#1", "the velocity after time t is v = u + a * t")],
          band="easy", bloom="apply", value=4.0, unit="m/s", tol=0.01, expr="10 + (-2)*3"),
    _item("transport_layer", "mcq_single",
          "An application needs every byte delivered in order, and can wait for lost data to be resent. Which protocol fits?",
          [_o("TCP", True), _o("UDP", mis="thinks UDP retransmits lost datagrams"),
           _o("Either, since both guarantee order", mis="thinks both protocols order data"),
           _o("Neither, since no transport protocol retransmits", mis="does not know TCP retransmits")],
          ["TCP gives a reliable, ordered byte stream and retransmits lost segments.", "UDP gives no such guarantee."],
          [("tl#1", "delivers a reliable, ordered byte stream, retransmitting lost segments")], band="easy", bloom="understand"),
    _item("transport_layer", "mcq_multi", "Which of these are true of UDP? Choose all that apply.",
          [_o("It is connectionless", True), _o("It does not guarantee delivery", True),
           _o("It sets up a three-way handshake", mis="mixes up UDP with TCP"),
           _o("It retransmits lost datagrams", mis="assumes every protocol is reliable")],
          ["UDP is connectionless.", "It sends datagrams with no delivery guarantee.", "The handshake and retransmission are TCP's."],
          [("tl#1", "UDP is connectionless and sends independent datagrams with no delivery or ordering guarantee.")],
          band="medium", bloom="understand"),
    _item("sorting_stability", "mcq_single", "Which of these sorting algorithms is stable?",
          [_o("Merge sort", True), _o("Heap sort", mis="assumes every O(n log n) sort is stable"),
           _o("In-place quicksort", mis="confuses fast with stable"),
           _o("Selection sort with swaps", mis="thinks any simple sort is stable")],
          ["Merge sort keeps equal keys in order.", "Heap sort and in-place quicksort do not."],
          [("ss#1", "Merge sort is stable.")], band="easy", bloom="remember"),
    _item("c_pointers", "code_trace",
          "What does this C code print?\nint x = 5;\nint *p = &x;\n*p = 9;\nprintf(\"%d\", x);",
          [], ["p holds the address of x.", "*p = 9 writes 9 into x.", "So x is 9 and the code prints 9."],
          [("cp#1", "Assigning through *p changes the variable that p points to.")],
          band="easy", bloom="apply", text="9"),
    _item("recursion_trace", "code_trace",
          "Given int f(int n) { if (n == 0) return 0; return n + f(n - 1); }, what does f(4) return?",
          [], ["f(4) = 4 + f(3) = 4 + 3 + f(2) = 4 + 3 + 2 + 1 + f(0).", "f(0) = 0, so f(4) = 10."],
          [("rt#1", "f(n) is the sum 1 + 2 + ... + n")], band="easy", bloom="apply", text="10"),
    _item("normal_forms", "mcq_single",
          "A relation has composite key (student_id, course_id) and a column student_name that depends only on student_id. Which normal form does it break?",
          [_o("Second normal form", True), _o("First normal form", mis="thinks any redundancy breaks 1NF"),
           _o("Boyce-Codd normal form only", mis="skips the partial-dependency rule of 2NF"),
           _o("Third normal form only", mis="does not see the partial dependency, only transitive ones")],
          ["student_name depends on part of the composite key.", "That is a partial dependency, which 2NF forbids."],
          [("nf#1", "no non-key attribute depends on only part of a composite candidate key")], band="medium", bloom="analyse"),
    _item("hashing", "numeric",
          "A hash table with separate chaining has 200 slots and stores 500 keys. What is the expected chain length?",
          [], ["Load factor = keys / slots = 500 / 200 = 2.5.", "With chaining, the expected chain length equals it: 2.5."],
          [("hs#1", "the expected length of a chain equals the load factor")],
          band="easy", bloom="apply", value=2.5, unit="keys per slot", tol=0.01, expr="500/200"),
]
