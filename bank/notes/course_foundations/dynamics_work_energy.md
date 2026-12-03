---
id: note_course_dynamics_work_energy
title: Forces, work and the energy balance
graph: me
course_code: MEX05
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: particle_newton_second_law, w: 0.20}
  - {skill: work_variable_force_power, w: 0.30}
  - {skill: potential_energy_conservation, w: 0.35}
  - {skill: conservation_principle_choice, w: 0.15}
sources:
  - title: OpenStax University Physics Volume 1, chapter 7 Work and Kinetic Energy
    url: https://openstax.org/books/university-physics-volume-1/pages/7-introduction
    licence: CC BY 4.0
  - title: OpenStax University Physics Volume 1, chapter 8 Potential Energy and Conservation of Energy
    url: https://openstax.org/books/university-physics-volume-1/pages/8-introduction
    licence: CC BY 4.0
---

A free-body diagram starts with a boundary around the body and an arrow for each external force. Write Newton's second law along useful directions. A block sliding down a straight ramp moves along the ramp, even though gravity points vertically. The normal reaction is needed to determine the contact force and possibly friction. If the surface is fixed, the normal reaction is perpendicular to the block's displacement and does zero work.

## Choose equations for the quantity you need

Newton's second law relates forces to instantaneous acceleration. If the question gives positions and asks for a speed, integrate the force component along the displacement. The work of a force is $W=\int\mathbf F\cdot d\mathbf r$, and total work is the change in kinetic energy. The total is a signed scalar. A force that points against the displacement does negative work, so dropping the sign can predict a speed-up instead of a slowdown. A varying force, such as a spring force, generally needs an integral.

For gravity near Earth's surface use $U_g=mgh$ relative to any convenient zero. For an ideal linear spring use $U_s=kx^2/2$, where $x$ is the displacement from the relaxed length. Changes in these potential energies already represent the corresponding conservative work. If you put gravity or the spring on the potential-energy side of the equation, leave it out of the separate list of work terms. Sliding friction can be included as negative work on the body when the ramp is outside the system. In a larger system with the ramp included, that transfer appears as increasing thermal energy.

Instantaneous power is $\mathbf F\cdot\mathbf v$. A force with zero power at one instant can still change the direction of velocity. A force perpendicular to the velocity over the whole motion changes the direction without directly changing the speed.

## Worked example

A 2 kg slider starts from rest and descends a fixed ramp by a vertical height of 3 m. The ramp is 5 m long. A constant friction force of 4 N opposes sliding. Choose the bottom as zero gravitational potential. Taking $g=9.8\,\mathrm{m/s^2}$, the gravitational potential falls by 58.8 J and friction contributes $-20$ J. The final kinetic energy is 38.8 J, so the speed is $\sqrt{38.8}\approx 6.23\,\mathrm{m/s}$.

For a cross-check, the downslope gravity component is $mg(3/5)=11.76$ N. Subtracting friction leaves 7.76 N, giving acceleration $3.88\,\mathrm{m/s^2}$. The constant-acceleration relation $v^2=2as$ gives the same squared speed.

## Check yourself

If the same ramp is frictionless, the kinetic energy at the bottom is 58.8 J. The speed is about $7.67\,\mathrm{m/s}$. For a different frictionless ramp with the same height drop and identical starting speed, conservation of energy gives the same final speed even if the travel time differs.

Further reading [work and kinetic energy](https://openstax.org/books/university-physics-volume-1/pages/7-introduction) and [potential energy](https://openstax.org/books/university-physics-volume-1/pages/8-introduction).
