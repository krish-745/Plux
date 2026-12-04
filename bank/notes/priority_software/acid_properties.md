---
id: note_priority_software_acid_properties
title: Reasoning about ACID guarantees
graph: cs
course_code: CSX12
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: acid_properties, w: 1.0}
sources:
  - title: PostgreSQL Documentation, Transactions
    url: https://www.postgresql.org/docs/current/tutorial-transactions.html
    licence: PostgreSQL License
  - title: PostgreSQL Documentation, Transaction Isolation
    url: https://www.postgresql.org/docs/current/transaction-iso.html
    licence: PostgreSQL License
---

A database transaction groups operations into a logical unit. Its guarantees are easier to use when you identify the exact failure they are supposed to prevent. Start by writing down the original state, the writes, whether the transaction commits, and what other transactions can observe. If there is a failure, add the ordering of the failure and the commit acknowledgement. These details tell you which guarantee is relevant.

## Four guarantees

Atomicity gives a transaction a single outcome. A successful transfer changes both accounts. A failed transfer can roll back both changes. If the debit survives when the matching credit is aborted in the same transaction, inspect the transaction boundaries and the atomicity guarantee.

Consistency means that a correct transaction takes a state satisfying its invariants to another state satisfying them. Invariants might come from declared database constraints or from rules the application must enforce. For example, a booking program can require that its remaining capacity is nonnegative. A database gives the program mechanisms to enforce a precise constraint. The program needs to express the relevant rules and account for concurrent transactions when choosing how to enforce them.

Isolation controls how concurrent transactions can interact and what they can observe. The strongest standard level, serializable, requires a successful concurrent execution to behave like some serial ordering. Weaker isolation may offer a different set of guarantees. A report that reads a different transaction's uncommitted change experiences a dirty read. Serializable isolation can also reject a transaction when a concurrent execution would otherwise have no equivalent serial ordering.

Durability means a successful commit persists through the failures covered by the database's durability guarantee. A crash between submission and acknowledgement leaves a client with uncertainty about whether a transaction took effect. A crash after acknowledged commit has a stronger recovery expectation. Use the scenario's stated commit and recovery assumptions when choosing the guarantee.

## Worked example

Clinic scheduling requires at least one clinician on duty. Both clinicians start on duty. Each runs a transaction that reads the other's row and updates only their own row to go off duty if the other person is available. Both transactions read the original state, update separate rows and commit. Both updates survive recovery. The combined state leaves nobody on duty.

Try the two serial orderings. If the first clinician goes off duty first, the second clinician sees that fact and stays. If the second goes first, the first stays. Neither serial ordering yields the observed result, so serializable isolation can prevent this execution from committing both transactions. Each transaction may still need application-level retry handling when the database reports a serialization failure.

## Check yourself

A customer sees confirmation for an order and later the server crashes. Recovery has every earlier transaction but loses this order, with no later cancellation. Which requirement would you investigate first? Durability concerns the survival of an acknowledged commit. If instead half the order's writes had remained while the transaction aborted, the evidence would point to atomicity.
