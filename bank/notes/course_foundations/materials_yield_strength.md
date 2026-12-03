---
id: note_course_materials_yield_strength
title: Tensile tests, dislocations and grain-size strengthening
graph: me
course_code: MEX14
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: tensile_yield_uts_elongation, w: 0.35}
  - {skill: grain_size_hall_petch, w: 0.30}
  - {skill: surface_defects_grain_boundaries, w: 0.15}
  - {skill: dislocation_edge_screw_burgers, w: 0.20}
sources:
  - title: OpenStax University Physics Volume 1, section 12.4 Elasticity and Plasticity
    url: https://openstax.org/books/university-physics-volume-1/pages/12-4-elasticity-and-plasticity
    licence: CC BY 4.0
  - title: Grain boundary strengthening, Hall–Petch relation
    url: https://en.wikipedia.org/wiki/Grain_boundary_strengthening
    licence: CC BY-SA 4.0
  - title: Dislocation, edge and screw types
    url: https://en.wikipedia.org/wiki/Dislocation
    licence: CC BY-SA 4.0
---

A tensile test pulls a specimen while measuring force and extension over a reference gauge length. Engineering stress is the force divided by the original cross-sectional area. Engineering strain is the extension divided by the original gauge length. Reporting that convention matters because the area shrinks during a tensile test, especially after necking. True stress uses the current area, so the two stresses can differ considerably near fracture.

## Relate the curve to the microstructure

In the initial linear range the slope of stress against strain is Young's modulus. It quantifies elastic stiffness. Yield strength identifies the onset of appreciable permanent deformation. When there is no sharp yield point, draw a line parallel to the initial slope, starting at strain 0.002, and use its intersection with the curve as the 0.2% offset yield strength. Ultimate tensile strength is the peak engineering stress. The strain measured after fracture over the gauge length, usually after fitting the two broken parts together, gives percent elongation. A high elastic modulus alone tells you little about the amount of permanent strain before fracture.

A dislocation is a line defect in a crystal. An edge dislocation has a Burgers vector perpendicular to the dislocation line. A screw dislocation has its Burgers vector parallel to the line. Real dislocations can have mixed character. Their movement on slip systems makes plastic deformation possible at stresses much lower than would be needed to shear every bond on an ideal slip plane together.

A grain boundary separates crystals of different orientations. It can impede slip between grains, meaning a smaller grain size often raises the yield stress of conventional polycrystalline metals. The Hall–Petch relation is $\sigma_y=\sigma_0+kd^{-1/2}$ with grain size $d$. It describes a measured trend for a given material and range of microstructures. It is unsafe to extrapolate it to every material, temperature or grain size.

## Worked example

Take a tensile specimen with a 40 mm original gauge length and a 50 square millimetre original cross-sectional area. If the load at the 0.2% offset intersection is 15 kN, the offset yield strength is $15000/50=300$ MPa. If the peak load is 21 kN, the ultimate tensile strength is 420 MPa. If the reassembled fracture gauge length is 46 mm, the engineering elongation is $(46-40)/40=15\%$.

Keep the area units explicit. One newton per square millimetre is one megapascal. The force from one specimen does not by itself establish the stress or make it comparable with another specimen of different size.

## Check yourself

If the average grain diameter falls by a factor of four, the $kd^{-1/2}$ contribution doubles under the same Hall–Petch parameters. The complete yield stress generally rises by less than a factor of two when $\sigma_0$ is positive. The calculation does not predict a corresponding change in elastic modulus.

Further reading [elastic and plastic response](https://openstax.org/books/university-physics-volume-1/pages/12-4-elasticity-and-plasticity), [grain boundary strengthening](https://en.wikipedia.org/wiki/Grain_boundary_strengthening) and [dislocations](https://en.wikipedia.org/wiki/Dislocation).
