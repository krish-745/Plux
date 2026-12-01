---
id: note_priority_software_process_threads
title: Thread stacks and shared process memory
graph: cs
course_code: x_l1_core_cs
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: x_processes_and_threads, w: 1.0}
sources:
  - title: Linux man-pages, POSIX threads
    url: https://man7.org/linux/man-pages/man7/pthreads.7.html
    licence: GNU General Public License v2 or later
---

A process provides an execution environment with its own address space. A thread is an execution stream inside a process. A process can contain several threads. Its threads share the process's global data and heap under the ordinary process model. Each thread also has execution state specific to it, including its own stack and registers. In exercises, make the process boundary explicit before deciding what another worker can access.

## Draw the boundaries

Start with one box for each process. Place its threads inside that box. The contents of ordinary global memory belong to whichever process allocates them. Threads inside that process can address the shared allocation. A thread in a different process needs a mechanism such as a shared-memory mapping or interprocess communication to work with that data. Two processes can also use the same numerical virtual address while referring to different underlying memory.

A thread's stack is associated with its own execution and typically contains frames for active function calls. That allocation does not establish a separate protected address space from other threads in the same process. A pointer can still expose stack memory to a peer thread in the same process if the program intentionally shares it and its lifetime and synchronization permit access. When counting stacks or threads in a simple exercise, retain the distinction between ownership and addressability.

Shared addressability also leaves open questions about synchronization and timing. Two threads may both reach an object, but concurrent writes require the rules appropriate to the language and runtime. Process separation changes which sharing mechanism is needed. It does not eliminate the need to reason about concurrency when that mechanism is used.

## Worked example

Suppose one process has three threads, a second has two, and a third has one. Each thread gets a stack. There are six stacks in total. A regular global allocated by the first process can be addressed by its three threads. The second and third processes have different address spaces in this model.

How many unordered pairs of distinct threads share an address space? The first process gives three pairs. The second gives one. The third gives zero. The total is four pairs. One independent check is to name the threads A, B and C in the first process, D and E in the second, and F in the third. The valid pairs are AB, AC, BC and DE.

## Check yourself

A process moves two worker threads into a separate process, leaving one thread behind. The number of stacks stays the same if all three workers still exist. The worker in the original process can no longer directly address ordinary variables allocated by the new process. The two workers together in that new process can address its shared variables.
