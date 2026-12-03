---
id: note_course_thermodynamics_first_law
title: Energy balances for closed systems and steady flow
graph: me
course_code: MEX12
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: thermo_control_volume, w: 0.25}
  - {skill: first_law_closed_energy_balance, w: 0.25}
  - {skill: first_law_control_volume, w: 0.35}
  - {skill: enthalpy_definition, w: 0.15}
sources:
  - title: OpenStax University Physics Volume 2, section 3.3 The First Law of Thermodynamics
    url: https://openstax.org/books/university-physics-volume-2/pages/3-3-first-law-of-thermodynamics
    licence: CC BY 4.0
  - title: First law of thermodynamics, energy balance for open systems
    url: https://en.wikipedia.org/wiki/First_law_of_thermodynamics
    licence: CC BY-SA 4.0
---

Start by drawing the system boundary around exactly what you want to analyse. A closed system follows a fixed mass. Its boundary can move, as in a piston-cylinder, and both heat and work may cross it. A control volume is a region through whose surface mass can flow, such as the region around a turbine or nozzle. Write a separate mass balance before an energy balance if the relation between the inlet and outlet flow rates is unclear.

## Match the balance to the boundary

Take heat into the system as positive and work done by the system as positive. Then a closed system obeys $\Delta U+\Delta E_k+\Delta E_p=Q-W$. Internal energy is a property of the state. Heat and work are ways energy crosses the chosen boundary during a process. Two processes connecting the same states can have different heat and work transfers, provided their difference is the same change in total energy.

When mass crosses a boundary, account for the work needed to push fluid through each opening. In the flow balance this is bundled with specific internal energy $u$ as specific enthalpy $h=u+pv$, where $v$ is specific volume. Velocity and elevation contribute specific kinetic and potential energy in addition to enthalpy. Work in the balance can include a turbine's shaft work. The inlet and outlet flow work is already in the enthalpy terms.

For steady operation with one inlet and one outlet, the inlet and outlet mass rates have the same value $\dot m$. With the same sign convention the balance is
$\dot Q-\dot W=\dot m[(h_2-h_1)+(V_2^2-V_1^2)/2+g(z_2-z_1)]$.
Keep all terms until the assumptions justify cancelling them. In a nozzle the kinetic-energy change may dominate. For a well-insulated device the heat term may be negligible. Use one unit system for the entire calculation.

## Worked example

A steady turbine passes 2 kg of steam per second. The inlet and exit enthalpies are 3,100 and 2,700 kJ/kg, respectively. Assume insulation and negligible differences in kinetic and potential energy. The right-hand side is $2(2700-3100)=-800$ kW. With zero heat transfer, $-\dot W=-800$ kW and the shaft produces 800 kW. If the same turbine also loses 20 kW of heat and the two measured enthalpies and flow rate stay the same, $\dot Q=-20$ kW and the shaft output is 780 kW.

## Check yourself

For a closed tank, 12 kJ of heat enters and an external motor does 4 kJ of work on the fluid. With negligible changes in kinetic and potential energy, the internal energy rises by 16 kJ. In the stated convention the motor's work is $W=-4$ kJ. Reversing the sign of that term would describe fluid powering the motor.

Further reading [the first law](https://openstax.org/books/university-physics-volume-2/pages/3-3-first-law-of-thermodynamics) and [the open-system energy balance](https://en.wikipedia.org/wiki/First_law_of_thermodynamics).
