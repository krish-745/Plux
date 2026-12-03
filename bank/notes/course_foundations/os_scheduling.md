---
id: note_course_os_scheduling
title: Process scheduling and response time
graph: cs
course_code: CSX19
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: process_concept, w: 0.10}
  - {skill: context_switching, w: 0.10}
  - {skill: scheduling_criteria, w: 0.20}
  - {skill: fcfs_sjf_srtf, w: 0.30}
  - {skill: priority_round_robin, w: 0.30}
sources:
  - title: Scheduling (computing)
    url: https://en.wikipedia.org/wiki/Scheduling_(computing)
    licence: CC BY-SA 4.0
  - title: Context switch
    url: https://en.wikipedia.org/wiki/Context_switch
    licence: CC BY-SA 4.0
---

A process can be ready to use a CPU, running on it, or blocked while it waits for an event. The ready queue holds runnable work. A blocked process re-enters the ready queue when that event occurs. If the operating system preempts a running process, it saves the process's execution state so that the process can resume later. A process control block holds metadata used to track the process. A context switch can add real overhead, even when an exercise tells you to omit it.

## Compare scheduling policies

First come, first served (FCFS) dispatches the earliest arrival among ready jobs and lets that job finish its current CPU burst. It is simple, and one long job can delay short ones. Nonpreemptive shortest job first (SJF) chooses the smallest available burst whenever the CPU becomes free. Shortest remaining time first (SRTF) can preempt when a newly ready job has less work left than the current job. An exercise may give exact burst lengths. A real scheduler generally needs an estimate.

Round robin rotates jobs through a ready queue. When a time quantum expires, an unfinished running job returns to the queue. A shorter quantum gives ready jobs more frequent turns and can increase switching cost. A quantum greater than every burst makes this simplified round robin behave like FCFS. A priority scheduler can postpone low-priority jobs indefinitely if higher-priority work keeps arriving. Aging addresses this by increasing priority as a job waits.

For a single-burst exercise, turnaround is finish minus arrival, response is first start minus arrival, and waiting is turnaround minus the burst. The waiting shortcut assumes there is no separate blocked time. Draw a timeline with every arrival and completion before averaging anything.

## Worked example

A arrives at time 0 with burst 6, B arrives at 1 with burst 2, and C arrives at 3 with burst 1. Assume one CPU and zero switching overhead. SRTF runs A from 0 to 1, then B from 1 to 3. At 3, B finishes and C arrives, so C runs until 4. A has five units left and finishes at 9.

The turnaround times for A, B and C are 9, 2 and 1. Their average is 4. Their waiting times are 3, 0 and 0, for an average of 1. Each job starts immediately on arrival, so all three response times are zero. The first dispatch therefore says little about when a preempted job finally completes.

## Check yourself

Under FCFS, when does each job first run? A starts at 0, B at 6, and C at 8. Their response times are 0, 5 and 5. FCFS makes fewer switches in this example, while SRTF yields quicker first responses for B and C.
