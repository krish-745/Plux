"""Hints for the staged core-engineering problems, keyed by skill or variant."""

HINTS = {
    # MEX14
    "lever_rule_phase_fractions": (
        "Mark the bulk composition and the two phase compositions on the tie line.",
        "For the beta fraction, divide the distance from alpha to the bulk composition by the full tie-line length.",
    ),
    "iron_carbon_phase_diagram": (
        "Separate ferrite that formed before the eutectoid reaction from ferrite within pearlite.",
        "Use the tie line from ferrite to the eutectoid composition. For the proeutectoid ferrite fraction, take the arm opposite ferrite over the full tie line.",
    ),
    "grain_size_hall_petch": (
        "Yield strength is linear in inverse square root of grain size.",
        "Transform each grain size to its inverse square root. Use the two known points to find the slope and evaluate the line at the target size.",
    ),
    "slip_systems_crss": (
        "Schmid's law needs the angles between the loading axis and both vectors of the slip system.",
        "Find the cosine to the slip-plane normal and the cosine to the slip direction using normalized dot products. Multiply both cosines by the applied stress and take the magnitude.",
    ),
    "composite_rule_of_mixtures": (
        "Under longitudinal loading, the fibres and matrix have the same strain.",
        "Weight each constituent modulus by its volume fraction and add the two contributions.",
    ),
    "tensile_yield_uts_elongation": (
        "True stress uses the current cross-sectional area.",
        "With volume conserved during uniform stretching, divide the initial area by one plus the engineering strain. Divide the force by that current area.",
    ),
    "point_defects_vacancies_interstitials": (
        "Vacancy concentration depends exponentially on formation energy divided by thermal energy.",
        "Divide formation energy by the product of temperature and Boltzmann's constant in electronvolts per kelvin. Negate the ratio before exponentiating, then convert to the requested scale.",
    ),
    "phase_rule_gibbs": (
        "Count independent components and coexisting phases separately.",
        "With pressure fixed, add one to the component count and subtract the number of phases present at equilibrium.",
    ),
    # MEX18
    "conduction_fourier_law_1d": (
        "The steady heat flux depends on the temperature drop across the whole wall.",
        "Convert the thickness to metres. Divide the face temperature difference by the thickness, then multiply by the conductivity.",
    ),
    "conduction_resistance_network": (
        "The same steady heat flux passes through every resistance in series.",
        "Add the layer resistances, thickness divided by conductivity. When air temperatures are given, add the two surface convection resistances too. Divide the imposed temperature difference by the total resistance.",
    ),
    "fin_temperature_heat_loss": (
        "For an infinitely long fin, use the difference between the base and ambient temperatures.",
        "Calculate the fin perimeter and cross-sectional area from its diameter. Multiply the base temperature excess by the square root of the product of convection coefficient, perimeter, conductivity, and area.",
    ),
    "lumped_capacitance_biot": (
        "In the lumped model, the sphere's temperature excess above the air decays exponentially.",
        "Compute the time constant from thermal capacity divided by convection conductance. Multiply it by the natural logarithm of the initial-to-target ratio of temperature excesses.",
    ),
    "hx_lmtd_method": (
        "Use an energy balance to find the missing outlet temperature before computing the driving force.",
        "Use the heat lost by the oil to find the water outlet temperature. Pair each inlet with the other stream's outlet, use the logarithmic mean of those two temperature differences, and divide the duty by its product with U.",
    ),
    "hx_effectiveness_ntu": (
        "Identify the smaller heat-capacity rate first.",
        "Find both mass-flow times specific-heat rates. Use the parallel-flow effectiveness with NTU equal to UA over the smaller rate, then multiply effectiveness by the smaller rate and inlet temperature difference.",
    ),
    "radiation_network_analysis": (
        "Each gap between adjacent plates adds a resistance to the radiative exchange.",
        "For each gap, add the reciprocals of the two facing emissivities and subtract one. Add the gap resistances in series, then divide the blackbody emissive-power difference of the outer plates by the total.",
    ),
    "stefan_boltzmann_law": (
        "Use absolute temperature and calculate emitted power over the entire area.",
        "Raise the temperature in kelvin to the fourth power and multiply by the Stefan–Boltzmann constant, emissivity, and area.",
    ),
    # MEX20
    "first_order_time_constant": (
        "The exponential describes the fraction of the response still to come.",
        "Subtract the requested fraction from one. Take the negative natural logarithm of the remainder and multiply it by the time constant.",
    ),
    "second_order_natural_damping": (
        "Express the damping coefficient as a fraction of critical damping.",
        "Find the damping ratio by dividing the given coefficient by twice the square root of mass times stiffness. Use the underdamped step-response peak formula, then convert the overshoot fraction to percent.",
    ),
    "strain_torque_gauge_bridge": (
        "Treat the two sides of the Wheatstone bridge as separate voltage dividers.",
        "Convert microstrain to strain and multiply it by the gauge factor to find the fractional resistance change. Recalculate the divider with the active gauge, subtract the reference divider voltage, and convert to millivolts.",
    ),
    "temperature_thermocouple_rtd": (
        "The linear RTD model relates fractional resistance change to temperature change.",
        "Divide the measured resistance by the reference resistance, subtract one, and divide by the temperature coefficient.",
    ),
    "repeated_readings_statistics": (
        "The spread of the readings and the uncertainty of their mean differ.",
        "Compute the sample standard deviation using one less than the number of readings in the variance denominator. Divide that deviation by the square root of the sample size.",
    ),
    "uncertainty_propagation_expression": (
        "For independent uncertainties, add squared sensitivity contributions.",
        "For the relative power uncertainty, double the relative voltage contribution and leave the relative resistance contribution unchanged. Combine them in quadrature and multiply by the nominal power.",
    ),
    "aliasing_anti_aliasing": (
        "Fold the input frequency into the interval from zero to the Nyquist frequency.",
        "Find the closest integer multiple of the sampling frequency. The alias is the positive magnitude of the difference from that multiple.",
    ),
    "analog_to_digital_conversion": (
        "The bit depth determines the number of equally spaced output codes.",
        "Divide the voltage span by the number of codes to find the width of one step. Convert that width to millivolts if asked for resolution. For a truncating converter, divide the input voltage by the step width and round down.",
    ),
    "thread_three_wire_measurement": (
        "At the best size, the wire contacts the thread flank at the pitch line.",
        "Use the right triangle between the wire centre and the flank. The wire diameter is half the pitch divided by the cosine of half the included thread angle.",
    ),
    # MEX24
    "solidification_heat_transfer_phase_change": (
        "Compare the casting moduli of the plate and the cube.",
        "Compute volume divided by cooling surface area for each shape. Square the plate-to-cube modulus ratio and multiply by the cube's solidification time.",
    ),
    "fluidity_risers_chills_chaplets": (
        "The prescribed riser modulus is a multiple of the casting's volume-to-area ratio.",
        "Write the cylinder volume and cooling area in terms of the diameter using the stated height ratio. Include the lateral surface and both ends, then solve for the diameter that gives the required modulus.",
    ),
    "sprue_runner_gate_design": (
        "Convert the metal head into an ideal flow speed at the gate.",
        "Use the square root of twice gravity times head, with consistent length units. Multiply by the gate area to get volume per second, then divide the cavity volume by that rate.",
    ),
    "arc_welding_power_characteristics": (
        "The operating point satisfies both the arc voltage and the source's linear characteristic.",
        "Compute the arc voltage at the given length. Use it on the line connecting open circuit to short circuit to find current. For power, multiply voltage and current.",
    ),
    "resistance_seam_spot_projection_welding": (
        "Heat comes from resistive power accumulated over the weld pulse.",
        "Convert current to amperes and resistance to ohms. Multiply squared current by resistance and pulse duration.",
    ),
    "drawing_extrusion_processes": (
        "Base the true extrusion strain on the cross-sectional areas.",
        "Take the natural logarithm of the initial-to-final area ratio. Integrate the given flow stress over that strain range, or multiply the average flow stress by the final strain.",
    ),
    "plastic_deformation_flow_stress": (
        "Use the magnitude of the true compressive strain when averaging the flow curve.",
        "Take the natural logarithm of initial height over final height. Integrate the flow stress from zero to that strain and divide by the strain range.",
    ),
    "blanking_punching": (
        "The press shears the outer edge and every hole during the same stroke.",
        "Add the circumferences of all cut edges, multiply by the sheet thickness, and apply the shear strength. Convert the resulting force to kilonewtons.",
    ),
    # MEX33
    "merchant_circle_cutting_forces": (
        "Use the ratio of uncut to cut chip thickness and the tool rake angle.",
        "In the chip triangle, the tangent of the shear angle is the thickness ratio times cosine of rake divided by one minus the ratio times sine of rake.",
    ),
    "orthogonal_cutting_chip_formation": (
        "Find the shear angle from the chip ratio before computing strain.",
        "Use the chip triangle with the given rake angle. Add the cotangent of the shear angle to the tangent of the shear angle minus rake.",
    ),
    "taylor_tool_life_economics": (
        "Use the two measured pairs to eliminate the constant in Taylor's law.",
        "Divide the two speed–life equations and take logarithms to find the exponent. For a new speed, use that exponent and either measured pair to solve for life.",
    ),
    "lathe_setting_operations": (
        "Convert the cutting speed to spindle revolutions per minute before using the feed.",
        "Use the bar circumference to find the spindle speed. Multiply by the feed per revolution to get the travel rate. Divide total travel, including the allowance on each pass, by that rate.",
    ),
    "drilling_setting_operations": (
        "Account for the plate thickness, drill point, and overtravel.",
        "Use the half-point angle and drill radius to find the axial length of the point. Add it and the overtravel to the plate thickness, then divide by feed per revolution times spindle speed.",
    ),
    "milling_setting_operations": (
        "Convert feed per tooth into the workpiece feed rate.",
        "Multiply feed per tooth by tooth count and spindle speed. For removal rate, multiply by cut width and depth. For time, use the cutter circle to find approach travel, add it to workpiece length, and divide by feed rate.",
    ),
    "workpiece_location_321": (
        "Count only the independent motions removed by the face or set of faces named in the question.",
        "Account for each distinct locating contact, beginning with the primary face. Keep track of translations and rotations already constrained before moving to the next face.",
    ),
    "ecm_principle_parameters_mrr": (
        "Use Faraday's law to turn electric charge into a dissolved volume.",
        "Convert charge per minute to moles of electrons, divide by valency, and use molar mass and density to find volume. For tool feed, divide volume per minute by the tool face area.",
    ),
    "thread_cutting_mechanism": (
        "The carriage must advance by the thread pitch for each spindle revolution.",
        "Divide the required pitch by the lead-screw pitch. When choosing gears, look for the smallest available driver and driven tooth counts that give that ratio exactly.",
    ),
}

ITEM_HINTS = {
    "g_core_mex14_0015": (
        "Under transverse loading, the fibre and matrix layers behave like springs in series.",
        "Weight each inverse modulus by its constituent's volume fraction, add the two terms, and invert the sum.",
    ),
    "g_core_mex14_0016": (
        "True strain adds small extensions relative to their current length.",
        "Use the natural logarithm of the stretched gauge length divided by the original gauge length.",
    ),
    "g_core_mex18_0005": (
        "The temperature drop to the interface depends on the resistances between it and the inside air.",
        "Find the flux from the full series resistance. Multiply it by the inside convection resistance plus the brick resistance, then subtract that drop from the inside air temperature.",
    ),
    "g_core_mex18_0010": (
        "The relevant length is the sphere's volume divided by its exposed area.",
        "Work out that length from the sphere geometry in metres. Multiply it by the convection coefficient and divide by the thermal conductivity.",
    ),
    "g_core_mex20_0004": (
        "The mass and spring stiffness set the undamped oscillation rate.",
        "Find angular frequency from the square root of stiffness divided by mass, then convert radians per second to cycles per second.",
    ),
    "g_core_mex24_0009": (
        "With a bottom gate, the effective head falls as metal rises in the mould.",
        "At liquid height h, divide the gate flow rate by the mould plan area to find the rise speed. Integrate the reciprocal speed from empty to the final height, using the sprue height minus h for the head.",
    ),
    "g_core_mex24_0012": (
        "Arc power vanishes at both ends of the linear source characteristic.",
        "Express current in terms of arc voltage using the source line. Maximize the resulting quadratic power curve, then use the arc characteristic to turn that voltage into a length.",
    ),
    "g_core_mex24_0015": (
        "The heat delivered to the nugget must match its melting energy.",
        "Compute the nugget volume and multiply by the energy needed per unit volume. Set this equal to the useful fraction of resistive heat, solve for current, and convert it to kiloamperes.",
    ),
    "g_core_mex24_0019": (
        "True strain uses the ratio of heights.",
        "To obtain the magnitude during compression, take the natural logarithm of the starting height divided by the final height.",
    ),
    "g_core_mex24_0024": (
        "The specified clearance is radial, and the die sets the blank diameter.",
        "Multiply the sheet thickness by the stated clearance fraction. Subtract the clearance on both sides of the punch from the die diameter.",
    ),
    "g_core_mex33_0002": (
        "Friction coefficient is the ratio of force along the rake face to its normal reaction.",
        "Resolve the measured cutting and thrust forces along and normal to the rake face. Divide the tangential component by the normal component.",
    ),
    "g_core_mex33_0003": (
        "Determine the plane angle from the chip geometry before resolving the forces.",
        "Calculate the shear angle from the uncut-to-cut thickness ratio and rake. Project the cutting and thrust forces onto the shear plane, accounting for their opposite signs along that plane.",
    ),
}
