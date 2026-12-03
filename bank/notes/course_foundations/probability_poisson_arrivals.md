---
id: note_course_probability_poisson_arrivals
title: Poisson arrivals, waiting times and splitting an arrival stream
graph: econ
course_code: HSX39
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: poisson_process_definition, w: 0.40}
  - {skill: exponential_interarrival_times, w: 0.35}
  - {skill: poisson_superposition_thinning, w: 0.25}
sources:
  - title: MIT OpenCourseWare Discrete Stochastic Processes, Poisson processes
    url: https://ocw.mit.edu/courses/6-262-discrete-stochastic-processes-spring-2011/
    licence: CC BY-NC-SA 4.0 (reference link)
  - title: Poisson point process, homogeneous process and thinning
    url: https://en.wikipedia.org/wiki/Poisson_point_process
    licence: CC BY-SA 4.0
---

A counting process $N(t)$ records how many events have arrived from time zero through time $t$. A homogeneous Poisson process has constant rate $\lambda>0$. Counts over disjoint intervals are independent. The count over an interval of length $t$ has a Poisson distribution with mean $\lambda t$. The rate has units of events per time. Convert the interval into the same time units before multiplying. A model fitted in arrivals per hour gives the wrong mean when minutes are substituted directly.

## Choose between a count and a waiting time

For the probability of exactly $k$ arrivals in an interval of length $t$, use $P(N(t)=k)=e^{-\lambda t}(\lambda t)^k/k!$. The probability of one or more arrivals is one minus the probability of a zero count. This complement avoids summing infinitely many terms. The survival function of the waiting time $T$ to the first arrival is $P(T>t)=P(N(t)=0)=e^{-\lambda t}$. Thus $T$ is exponential with mean $1/\lambda$. Successive interarrival times under this model are independent and exponential with the same rate.

If every arrival is independently assigned to a category with fixed probability $p$, that category has a Poisson process with rate $p\lambda$. Its complement has rate $(1-p)\lambda$. The split processes are independent under those assumptions. Conversely, merging independent Poisson streams adds their rates. This can fail when the streams respond to the same event or when the category depends on earlier arrivals. A constant mean arrival rate is also insufficient by itself to justify independent increments.

## Worked example

Help requests arrive as a homogeneous Poisson process at six per hour. In a ten-minute interval the expected count is $6(10/60)=1$. The probability of no requests is $e^{-1}\approx 0.368$. The probability of two or more is $1-e^{-1}-e^{-1}\approx 0.264$. The waiting time to the next request has mean one sixth of an hour, which is ten minutes. A mean wait of ten minutes leaves a substantial probability of waiting longer. It does not imply a request every ten minutes.

Suppose each request is independently marked urgent with probability one third. Urgent requests arrive at rate two per hour and other requests at rate four per hour. The chance of at least one urgent request in one hour is $1-e^{-2}\approx 0.865$.

## Check yourself

What is the chance of an urgent request in the next thirty minutes, under the same assumptions? The Poisson mean is $2(1/2)=1$, so the answer is $1-e^{-1}$. To test whether independent thinning is plausible, look for blocks of urgency that coincide with outages or times of day.

Further reading [discrete stochastic processes](https://ocw.mit.edu/courses/6-262-discrete-stochastic-processes-spring-2011/) and [Poisson point processes](https://en.wikipedia.org/wiki/Poisson_point_process).
