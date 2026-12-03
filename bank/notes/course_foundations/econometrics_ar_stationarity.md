---
id: note_course_econometrics_ar_stationarity
title: Persistence and stationarity in an AR(1) model
graph: econ
course_code: HSX44
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: ar_process, w: 0.60}
  - {skill: unit_root_process, w: 0.40}
sources:
  - title: Forecasting Principles and Practice, third edition, autoregressive models
    url: https://otexts.com/fpp3/AR.html
    licence: OTexts (reference link)
  - title: Forecasting Principles and Practice, third edition, stationarity and differencing
    url: https://otexts.com/fpp3/stationarity.html
    licence: OTexts (reference link)
---

An autoregression predicts an observed value using its own earlier values. In an AR(1) model write $y_t=c+\phi y_{t-1}+\varepsilon_t$, with an innovation $\varepsilon_t$ of mean zero and constant variance $\sigma^2$, uncorrelated with the past. The coefficient $\phi$ describes persistence. A positive value passes part of the previous deviation forward. A negative value reverses the sign of that contribution. The intercept does not by itself give the long-run mean.

## Separate a stable process from a unit root

With $|\phi|<1$, the stationary solution has mean $\mu=c/(1-\phi)$. Rearranging gives $y_t-\mu=\phi(y_{t-1}-\mu)+\varepsilon_t$. Repeated substitution shows that a shock of size one at time $t$ changes the level by $\phi^h$ after $h$ periods. Since $|\phi|<1$, the effect decays. For a stationary solution with a finite innovation variance, the unconditional variance solves $\operatorname{Var}(y_t)=\phi^2\operatorname{Var}(y_t)+\sigma^2$. The result is $\sigma^2/(1-\phi^2)$. A series started at a fixed arbitrary value needs time for the influence of that initial condition to decay.

At $\phi=1$ the level follows a random walk with possible drift $c$. A shock stays in the level, so the equation for a stable long-run mean breaks down. With a fixed initial value the level variance increases by $\sigma^2$ each period. First differencing produces $\Delta y_t=c+\varepsilon_t$ in this simple case. Differencing a stationary series can remove useful level information and introduce moving-average behaviour, so choose the transformation based on evidence. Persistence close to one in a small sample can resemble a unit root. A plot, a time-series model and a unit-root test answer different parts of the question.

## Worked example

Let $c=2$, $\phi=0.6$ and $y_t=8$. The stationary mean is $2/(1-0.6)=5$. A one-step forecast is $2+0.6(8)=6.8$. Forecasting two steps gives $2+0.6(6.8)=6.08$. Equivalently, after two periods the forecast deviation from the mean is $0.6^2(8-5)=1.08$. These are conditional means. Future shocks still contribute uncertainty, even though the forecasts converge to 5. Under the stated model a two-step forecast error is the next innovation times 0.6 plus the following innovation. Its variance is therefore 4(1+0.36) = 5.44 when the innovation variance is 4.

If the innovation variance is $4$ in squared units, the stationary level variance is $4/(1-0.36)=6.25$. This exceeds the innovation variance because some effects of previous shocks remain in each observation.

## Check yourself

With $\phi=-0.6$ and $c=8$, the stationary mean is still 5. If $y_t=8$, the next two forecast deviations are $-1.8$ and $1.08$. The direction alternates while the amplitude shrinks. If the estimated coefficient were exactly 1 instead, decide what information would be required before interpreting a first difference as stationary.

Further reading [autoregressive models](https://otexts.com/fpp3/AR.html) and [stationarity and differencing](https://otexts.com/fpp3/stationarity.html).
