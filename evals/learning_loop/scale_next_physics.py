"""Seeded, code-checked candidates for the next physics prerequisite wave."""

from __future__ import annotations

import random
from hashlib import sha256

GRAPH_SKILLS = {
    "generalised_coordinates_phase_space": "common",
    "isometric_scale_views": "common",
    "belt_friction": "common",
    "gyroscopic_motion": "common",
    "wedge_screw_friction": "common",
    "interrupts": "cs",
    "virtualization_basics": "cs",
}
FORMS = ("derive", "interpret", "diagnose", "transfer")
SOURCE_ANCHORS = {
    "generalised_coordinates_phase_space": "seed_data/kg/common/kg_skills.json#generalised_coordinates_phase_space (PHX01 syllabus)",
    "isometric_scale_views": "seed_data/kg/common/kg_skills.json#isometric_scale_views (CEX01 syllabus)",
    "belt_friction": "seed_data/kg/common/kg_skills.json#belt_friction (MEX04 syllabus)",
    "gyroscopic_motion": "seed_data/kg/common/kg_skills.json#gyroscopic_motion (PHX01 syllabus)",
    "wedge_screw_friction": "seed_data/kg/common/kg_skills.json#wedge_screw_friction (MEX04 syllabus)",
    "interrupts": "seed_data/kg/cs/kg_skills.json#interrupts (CSX07 course anchor)",
    "virtualization_basics": "seed_data/kg/cs/kg_skills.json#virtualization_basics (CSX27 course anchor)",
}

# Each row is an original two-variant prompt family: (stem builder, key, three
# misconception-specific distractors and explanations, worked derivation).
_BANK = {
    "generalised_coordinates_phase_space": [
        (
            "A bead is constrained to a circle of radius {n} m. With angle q measured from the rightward horizontal, which coordinate fully describes its configuration?",
            "one angle q",
            ["two independent Cartesian coordinates", "the speed q-dot", "position and velocity together"],
            [
                "The constraint removes one positional degree of freedom.",
                "The radius is fixed, so x and y are not independent.",
                "Velocity describes motion, not configuration.",
            ],
            "The fixed-radius constraint leaves one degree of freedom; q locates the bead.",
        ),
        (
            "For a pendulum with angle q, signed angular velocity v, and constant inertia I, momentum is Iv. Which pair suffices to reconstruct its phase-space state?",
            "(q, v)",
            ["(q, m)", "(v, acceleration)", "(x, y) without the constraint"],
            [
                "Mass is a parameter, not a state coordinate.",
                "Acceleration is derived from state and forces.",
                "Unconstrained Cartesian positions overcount the pendulum state.",
            ],
            "A second-order equation needs configuration and its velocity to specify the instantaneous state.",
        ),
        (
            "A cart position is x and its spring extension is s, with s=x/2 due to a linkage. How many independent generalised coordinates are needed?",
            "one",
            ["two", "three", "zero"],
            [
                "The linkage makes s dependent on x.",
                "Only two positions are described and one constraint relates them.",
                "A constrained moving system still has a coordinate.",
            ],
            "Two named positions minus one independent holonomic constraint gives one degree of freedom.",
        ),
        (
            "For q as a pendulum angle, which quantity is the generalised velocity?",
            "dq/dt",
            ["d²q/dt²", "the tension", "the arc length q"],
            [
                "This is acceleration, a second derivative.",
                "Tension is a force, not a rate of coordinate change.",
                "q is configuration itself.",
            ],
            "By definition the generalised velocity paired with q is q-dot.",
        ),
        (
            "A wheel rolls without slipping and its center coordinate x obeys x=Rθ. If θ alone is chosen, is center height also independent?",
            "No; the ground constraint fixes height and x follows θ.",
            [
                "Yes; x and θ are always independent.",
                "No; rolling removes every degree of freedom.",
                "Yes; velocity is the missing coordinate.",
            ],
            [
                "The no-slip relation couples x and θ, while contact fixes height.",
                "The stated constraint explicitly relates translation and rotation.",
                "A velocity cannot restore a dependent configuration coordinate.",
            ],
            "The wheel's planar configuration has one independent coordinate under x=Rθ and fixed contact height.",
        ),
        (
            "A particle moves on a line with coordinate q. Its state at an instant is q=2 m and q-dot=-3 m/s. Which change moves to a different phase-space point without changing configuration?",
            "Change q-dot while keeping q=2 m.",
            ["Change only the mass.", "Rename q as x.", "Change the origin label but retain the same physical state."],
            [
                "Mass parameter is not a phase coordinate.",
                "A coordinate rename does not alter the state.",
                "Changing labels alone leaves the physical phase point unchanged.",
            ],
            "For a particle of fixed mass, changing signed velocity changes conjugate momentum while q remains fixed.",
        ),
        (
            "A mechanism has three coordinates and two independent geometric constraints. What is its configuration dimension?",
            "one",
            ["five", "two", "six"],
            [
                "Constraints reduce, rather than add, dimensions.",
                "Subtract both independent constraints.",
                "Six would count three coordinates and three velocities.",
            ],
            "Three configuration variables minus two independent constraints leaves one coordinate.",
        ),
        (
            "For a bead moving in one coordinate q with canonical momentum p, which statement distinguishes configuration space from canonical phase space?",
            "Configuration space records q; phase space records (q, p).",
            [
                "Configuration space records force; phase space records mass.",
                "Both contain only q.",
                "Phase space records acceleration instead of velocity.",
            ],
            [
                "Neither force nor mass is the defining coordinate set.",
                "Phase space adds velocity information.",
                "Canonical momentum pairs with configuration.",
            ],
            "Canonical phase space includes coordinates and their conjugate momenta.",
        ),
    ],
    "isometric_scale_views": [
        (
            "An isometric drawing uses equal axis scales. A 60 mm edge parallel to an isometric axis should be drawn as what length under true-length scale?",
            "60 mm",
            ["30 mm", "60√2 mm", "the edge's projected length on a front view"],
            [
                "Halving is not part of equal-scale isometric construction.",
                "No √2 enlargement applies along an isometric axis.",
                "A different orthographic view is irrelevant.",
            ],
            "An edge parallel to an isometric axis is represented at the chosen equal scale, so its length stays 60 mm.",
        ),
        (
            "A cube has a top face and a vertical front edge visible from above and in front. Which set is the standard set of three principal orthographic projections?",
            "top, front, and side",
            ["three perspective views", "top view only", "front and isometric only"],
            [
                "Perspective views do not give standard orthographic dimensions.",
                "One projection hides depth and height.",
                "Isometric is pictorial, not a substitute for the missing side projection.",
            ],
            "The three principal orthographic views expose width, height, and depth without perspective distortion.",
        ),
        (
            "A 40 mm cube edge lies parallel to an isometric axis. If the drawing scale is 1:2, what is its drawn length?",
            "20 mm",
            ["40 mm", "20√2 mm", "80 mm"],
            [
                "This ignores the stated half scale.",
                "The axis-parallel edge is not multiplied by √2.",
                "Scale 1:2 halves the length.",
            ],
            "40×1/2=20 mm.",
        ),
        (
            "A circular horizontal hole appears as an ellipse in an isometric view. Which construction principle explains this?",
            "The circle's plane is inclined to the picture plane, so its projection is foreshortened.",
            [
                "The hole becomes physically oval.",
                "Isometric views preserve circles in every plane.",
                "The ellipse shows a perspective vanishing point.",
            ],
            [
                "Projection changes appearance, not the object's geometry.",
                "Only circles parallel to the picture plane remain circular.",
                "Isometric projection uses parallel projectors, not perspective convergence.",
            ],
            "A horizontal circle is not parallel to the isometric picture plane; parallel projection foreshortens it to an ellipse.",
        ),
        (
            "A rectangular block measures 80×50×30 mm. Which dimension is vertical in the usual isometric view when its 80 mm base edge follows the receding axis?",
            "30 mm",
            ["80 mm", "50 mm", "the diagonal √(80²+50²)"],
            [
                "The 80 mm dimension is the receding base edge.",
                "The 50 mm dimension is the other base direction.",
                "A face diagonal is not the vertical edge.",
            ],
            "The 30 mm dimension is the block height and is drawn vertically.",
        ),
        (
            "A view shows a rectangular face as a rectangle with its edges parallel to the page. Which view is most likely?",
            "an orthographic view normal to that face",
            [
                "an isometric view of that face",
                "a perspective view from an oblique angle",
                "a section through a circular hole",
            ],
            [
                "Isometric projection generally foreshortens that face.",
                "An oblique perspective typically distorts the shape; the straight-on view preserves it.",
                "A section is not implied by the rectangular face alone.",
            ],
            "A face seen normal to the projection plane appears in true shape in orthographic projection.",
        ),
        (
            "A 100 mm edge aligned with an isometric axis is shown 25 mm long. What drawing scale was used?",
            "1:4",
            ["4:1", "1:2", "1:1"],
            [
                "This reverses reduction and enlargement.",
                "That scale would draw 50 mm.",
                "That scale would draw 100 mm.",
            ],
            "25/100=1/4, hence scale 1:4.",
        ),
        (
            "Two equal 40 mm edges lie along the two receding isometric axes. How should their drawn lengths compare?",
            "They should be equal.",
            [
                "One must be √2 times longer.",
                "The edge toward the left must be shorter.",
                "They converge to different vanishing points.",
            ],
            [
                "Equal axis scales give equal represented lengths.",
                "The two receding axes are symmetric in isometric projection.",
                "Isometric projection uses parallel lines, not vanishing points.",
            ],
            "Isometric axes share one scale, so equal real lengths receive equal drawn lengths.",
        ),
    ],
    "belt_friction": [
        (
            "A flat belt wraps through θ radians around a stationary pulley. With impending slip and μ=0.2, which relation gives tight-side T1 to slack-side T2?",
            "T1/T2=e^(0.2θ)",
            ["T1−T2=0.2θ", "T2/T1=e^(0.2θ)", "T1/T2=0.2/θ"],
            [
                "The capstan law is a ratio, not a tension difference.",
                "Tight side has the larger tension.",
                "The dependence is exponential and grows with wrap angle.",
            ],
            "Integrating dT/T=μdθ from slack to tight gives ln(T1/T2)=μθ.",
        ),
        (
            "A belt has T1/T2=3 and μ=ln(3)/π. What wrap angle is at impending slip?",
            "π radians",
            ["ln(3)π radians", "3π radians", "π/ln(3) radians"],
            [
                "The exponent equation is ln(T1/T2)=μθ.",
                "This multiplies by the tension ratio unnecessarily.",
                "Rearrangement divides ln(3) by μ.",
            ],
            "θ=ln(3)/μ=π radians.",
        ),
        (
            "For the same belt and pulley, increasing wrap angle while keeping μ fixed changes the limiting tension ratio how?",
            "It increases exponentially with θ.",
            [
                "It increases linearly with θ.",
                "It decreases because contact spreads out.",
                "It stays fixed because μ is unchanged.",
            ],
            [
                "The integrated law is exponential, not linear.",
                "A larger wrap angle increases available friction.",
                "The formula contains μθ, so θ matters.",
            ],
            "T1/T2=e^(μθ), which increases as θ grows for positive μ.",
        ),
        (
            "A belt drive has T1=900 N, T2=300 N and wrap π radians. What coefficient μ is just sufficient at impending slip?",
            "ln(3)/π",
            ["600/π", "π/ln(3)", "ln(900)/300"],
            [
                "The ratio uses T1/T2, not their difference.",
                "Solving ln(3)=μπ requires division by π.",
                "Both tensions enter as a ratio.",
            ],
            "ln(T1/T2)=μπ; since T1/T2=3, μ=ln(3)/π.",
        ),
        (
            "A designer doubles the wrap angle with the same belt and μ. What happens to the maximum T1/T2?",
            "It is squared.",
            ["It doubles.", "It is unchanged.", "It is halved."],
            [
                "Doubling the exponent doubles ln(ratio), squaring the ratio.",
                "The law is exponential, not proportional.",
                "A larger contact angle cannot reduce the capstan limit.",
            ],
            "e^(μ·2θ)=[e^(μθ)]².",
        ),
        (
            "At impending slip, a belt has T1/T2=e^(μθ). If a calculation instead gives T1<T2, what is the likely setup error?",
            "The tight and slack sides or integration limits were reversed.",
            [
                "The belt friction coefficient must be negative.",
                "The wrap angle should be measured in degrees in the exponential.",
                "The pulley radius was omitted from the ratio.",
            ],
            [
                "Physical μ is nonnegative; reversing sides changes the ratio sign in the log.",
                "Radians are required, but that alone does not explain side reversal.",
                "The ideal capstan ratio is independent of pulley radius.",
            ],
            "For positive μ and θ, the tight-side tension exceeds slack-side tension; reversing limits inverts the ratio.",
        ),
        (
            "A belt with μ=0.1 wraps 2π radians. What is its limiting tension ratio?",
            "e^(0.2π)",
            ["e^(0.1π)", "0.2π", "e^(20π)"],
            ["The wrap is 2π, not π.", "The integrated result is exponential.", "The exponent is μθ=0.2π, not 20π."],
            "μθ=0.1×2π=0.2π, hence T1/T2=e^(0.2π).",
        ),
        (
            "With T1/T2=2 and μ=0.25, which expression gives the minimum wrap angle for impending slip?",
            "ln(2)/0.25",
            ["0.25 ln(2)", "2/0.25", "ln(0.25)/2"],
            [
                "Rearrange ln(ratio)=μθ by dividing by μ.",
                "This multiplies rather than divides.",
                "The ratio, not μ, is inside the logarithm.",
            ],
            "θ=ln(2)/μ=ln(2)/0.25.",
        ),
    ],
    "gyroscopic_motion": [
        (
            "A rotor has angular momentum magnitude H=Iω. Its axis turns at Ω perpendicular to H. What is the magnitude of the required torque?",
            "HΩ",
            ["H/Ω", "IΩ", "ω/Ω"],
            [
                "Torque changes angular momentum per time, giving H times precession rate.",
                "IΩ omits the rotor spin speed.",
                "This is not dimensionally torque.",
            ],
            "For perpendicular rotation, dH/dt=Ω×H, so |τ|=HΩ=IωΩ.",
        ),
        (
            "A spinning wheel has angular momentum pointing east and angular precession vector pointing north. Which direction is Ω×H if north is +y and east is +x?",
            "downward (−z)",
            ["upward (+z)", "east (+x)", "north (+y)"],
            [
                "y×x=−z by the right-hand rule.",
                "A cross product is perpendicular to both vectors.",
                "A cross product is perpendicular to both vectors.",
            ],
            "The gyroscopic torque is Ω×H; +y×+x=−z.",
        ),
        (
            "A rotor has I=0.4 kg·m², spin 50 rad/s, and perpendicular precession 2 rad/s. Find torque magnitude.",
            "40 N·m",
            ["10 N·m", "20 N·m", "100 N·m"],
            [
                "IωΩ=0.4×50×2, not half that value.",
                "This omits one factor of two.",
                "This doubles the correct product.",
            ],
            "H=Iω=20 kg·m²/s; τ=HΩ=40 N·m.",
        ),
        (
            "If spin speed doubles while I and precession rate stay fixed, gyroscopic torque does what?",
            "It doubles.",
            ["It halves.", "It is unchanged.", "It quadruples."],
            [
                "H=Iω is proportional to spin speed.",
                "The torque depends on H.",
                "Only one factor of spin speed appears.",
            ],
            "τ=IωΩ, so doubling ω doubles τ.",
        ),
        (
            "A turbine rotor maintains angular momentum of fixed magnitude while its support changes the direction. Which physical quantity supplies the change in angular momentum direction?",
            "A torque perpendicular to H",
            ["A torque parallel to H only", "A force through the center with no moment", "A change in rotor mass"],
            [
                "A parallel torque changes magnitude rather than turning direction.",
                "A zero-moment force cannot change angular momentum.",
                "Mass change is not the required vector rate of change.",
            ],
            "dH/dt=τ; turning H at fixed magnitude requires perpendicular torque.",
        ),
        (
            "A rotor has H=12 N·m·s and precession rate 0.5 rad/s perpendicular to its spin axis. What is the gyroscopic couple?",
            "6 N·m",
            ["24 N·m", "12 N·m", "0.5 N·m"],
            ["Divide reverses the rate relation.", "This omits Ω.", "This omits H."],
            "τ=HΩ=12×0.5=6 N·m.",
        ),
        (
            "A vehicle turns left while a forward-spinning wheel's angular momentum points forward. Which step determines the torque applied to the rotor to produce precession?",
            "Take Ω for the turn and compute Ω×H.",
            ["Use H×Ω without changing sign.", "Point torque along H.", "Infer torque from speed magnitude alone."],
            [
                "Cross-product order matters and Ω×H is the torque convention.",
                "The gyroscopic torque is perpendicular to H.",
                "Direction requires the vector directions.",
            ],
            "Angular momentum change is dH/dt=Ω×H, so the precession vector and spin vector set the torque direction.",
        ),
        (
            "A rotor with H=8 kg·m²/s precesses at 3 rad/s, with angle 30° between Ω and H. Find torque magnitude.",
            "12 N·m",
            ["24 N·m", "8 N·m", "3 N·m"],
            ["Use HΩ sin(angle), and sin 30°=1/2.", "This omits the sine factor.", "This omits H and angular rate."],
            "|Ω×H|=ΩH sin30°=3×8×1/2=12 N·m.",
        ),
    ],
    "wedge_screw_friction": [
        (
            "A square-thread screw has lead angle α and friction angle φ=atan(μ). For raising a load, which torque factor per mean radius and load is correct?",
            "tan(φ+α)",
            ["tan(φ−α)", "tan α only", "tan φ tan α"],
            [
                "Subtraction applies to lowering under the standard convention.",
                "This ignores thread friction.",
                "The force triangle combines the angles by addition.",
            ],
            "The raising torque is W r tan(φ+α), combining lead and friction angles.",
        ),
        (
            "A square-thread screw is self-locking when its friction angle exceeds its lead angle. If φ=12° and α=8°, what follows?",
            "It is self-locking.",
            ["It overhauls because α>φ.", "It is frictionless.", "Self-locking cannot be inferred from these angles."],
            [
                "Overhauling occurs when lead angle exceeds friction angle.",
                "Both angles encode friction and helix geometry.",
                "Their comparison is the self-locking criterion.",
            ],
            "Since φ>α, the load cannot drive the screw backward in the ideal model.",
        ),
        (
            "A wedge is driven under a load; the contact friction angle is φ. What force-direction construction captures impending upward motion?",
            "Tilt each normal reaction by φ opposite impending relative slip.",
            [
                "Keep reactions normal despite impending slip.",
                "Tilt friction in the direction of motion.",
                "Remove friction because motion is impending.",
            ],
            [
                "At limiting friction the resultant is inclined by φ.",
                "Friction opposes impending relative motion.",
                "Impending motion is exactly when limiting friction matters.",
            ],
            "The resultant reaction lies at the friction angle from the normal, opposing impending slip.",
        ),
        (
            "A square screw has α=5° and μ=tan 10°. Is it self-locking?",
            "Yes, because φ=10° exceeds α=5°.",
            ["No, since μ<1 always means overhauling.", "No, because α is nonzero.", "Yes, because α exceeds φ."],
            [
                "Compare friction angle with lead angle, not μ with 1.",
                "A nonzero lead can still be self-locking.",
                "This reverses the criterion.",
            ],
            "φ=atan(μ)=10°; φ>α, so it is self-locking.",
        ),
        (
            "For screw lowering under load, the torque factor has which angular combination when φ>α?",
            "tan(φ−α)",
            ["tan(φ+α)", "tan(α−φ)", "tan φ + tan α"],
            [
                "Addition describes raising.",
                "This is negative when lowering torque is required under self-locking.",
                "Angles combine in the tangent, not as separate tangent terms.",
            ],
            "The lowering force triangle subtracts the lead angle from the friction angle.",
        ),
        (
            "A wedge lifts a 600 N load. A horizontal push is needed while the resultant contact reaction is 30° from vertical. Ignoring other contacts, what horizontal component balances that reaction?",
            "600 tan 30° N",
            ["600 cot 30° N", "600/cos 30° N", "600 sin 30° N"],
            [
                "Horizontal-to-vertical component ratio is tan 30°.",
                "Cotangent inverts the component ratio.",
                "This confuses reaction magnitude with its horizontal component.",
            ],
            "The vertical component balances 600 N; horizontal component is 600 tan30°.",
        ),
        (
            "An ideal square-thread screw has mean radius 0.05 m, load 1000 N, and φ+α=20°. What raising torque is required?",
            "50 tan 20° N·m",
            ["1000 tan 20° N·m", "20×0.05 N·m", "50 cot 20° N·m"],
            [
                "Multiply load by radius before the tangent factor.",
                "This omits the radius.",
                "Cotangent is the reciprocal factor.",
            ],
            "T=Wr tan(φ+α)=1000×0.05×tan20°=50 tan20 N·m.",
        ),
        (
            "A wedge's frictionless geometric advantage is assessed, but the wedge is rough and being driven inward. Which change generally raises the required push for the same load?",
            "Include friction forces opposing the impending relative motion.",
            [
                "Ignore the normal reactions.",
                "Reverse friction to assist insertion.",
                "Replace the wedge angle with the load mass.",
            ],
            [
                "Equilibrium requires both normal and friction components.",
                "Friction opposes the imposed impending motion.",
                "Mass is not an angle or force-balance replacement.",
            ],
            "Adding opposing friction increases the input force needed to maintain impending upward motion.",
        ),
    ],
    "interrupts": [
        (
            "A device raises an interrupt while a CPU is executing a user instruction. What must be preserved so execution can resume correctly?",
            "The interrupted context, including the return address and needed state.",
            ["Only the device's name", "The entire contents of every disk", "The next process's source code"],
            [
                "Without saved CPU state, execution cannot resume at the right point.",
                "Device identity alone is insufficient.",
                "Source code is not the live execution context.",
            ],
            "An interrupt handler saves the interrupted context and restores it before return.",
        ),
        (
            "A timer interrupt fires while a process runs. Which sequence best describes handling?",
            "Save context, run handler, acknowledge or service event, restore or schedule, return.",
            [
                "Restart the machine before saving state.",
                "Run the handler as an ordinary later user instruction only.",
                "Discard the interrupted program counter.",
            ],
            [
                "Resetting destroys progress and is not normal interrupt handling.",
                "The CPU transfers control to a handler on the interrupt.",
                "Return needs the saved program counter.",
            ],
            "The CPU vectors to a handler after preserving return state; service and restore/schedule follow.",
        ),
        (
            "A keyboard interrupt arrives while a program waits in a busy loop. Why can interrupt-driven input avoid constant polling?",
            "The CPU can do other work until the device signals an event.",
            [
                "Interrupts make the keyboard faster physically.",
                "The CPU never needs to execute a handler.",
                "The event is detected by repeatedly reading the device in a tight loop.",
            ],
            [
                "Interrupts change CPU utilization, not device speed.",
                "A handler processes the signaled event.",
                "That describes polling.",
            ],
            "The device signals attention asynchronously, allowing useful work until service is needed.",
        ),
        (
            "A handler changes registers but returns without restoring them. What is the key risk?",
            "The interrupted computation may continue with corrupted state.",
            [
                "The device loses its physical address.",
                "The interrupt becomes a process.",
                "The return address is automatically recalculated from source code.",
            ],
            [
                "Registers can hold live program values.",
                "An interrupt is an event/control transfer, not a process.",
                "The saved return address must be restored, not inferred from source.",
            ],
            "Register preservation keeps the interrupted program's machine state consistent.",
        ),
        (
            "A high-priority interrupt arrives while a low-priority handler runs. What determines whether it can preempt immediately?",
            "The processor and interrupt-controller priority/masking policy.",
            [
                "The name of the low-priority process",
                "Whether the device is virtual",
                "The amount of source code in the handler",
            ],
            [
                "Scheduling identity does not define hardware interrupt masking.",
                "Virtualization alone does not determine interrupt nesting.",
                "Handler length affects delay, not eligibility.",
            ],
            "Priority and mask state determine whether nesting is enabled.",
        ),
        (
            "A device asserts an interrupt line, but the CPU has interrupts masked. What is the immediate result?",
            "The request is deferred until it is unmasked, subject to the interrupt design.",
            [
                "The handler must run immediately regardless of mask.",
                "The CPU erases the request by definition.",
                "The process becomes the interrupt controller.",
            ],
            [
                "Masking exists to defer eligible interrupts.",
                "Some controllers latch requests; masking does not imply obligatory immediate handling.",
                "These are distinct system roles.",
            ],
            "A mask blocks delivery or handling for now; pending behavior depends on controller semantics.",
        ),
        (
            "Why should a short interrupt handler often defer lengthy work to a later task?",
            "To reduce time that normal execution and other interrupts are delayed.",
            [
                "Handlers cannot access device state.",
                "Long handlers improve worst-case latency.",
                "Deferred work removes the need to acknowledge the device.",
            ],
            [
                "Handlers commonly inspect/acknowledge device state.",
                "Long handlers increase blocking latency.",
                "Device service still must be completed.",
            ],
            "Keeping the top half short reduces interrupt latency; deferred work handles longer processing.",
        ),
        (
            "A CPU saves a program counter pointing to the next instruction before invoking a handler. What does interrupt return use it for?",
            "Resume the interrupted instruction stream at the saved continuation.",
            ["Select a new disk partition", "Compute the interrupt priority", "Rebuild the process's memory image"],
            [
                "The saved PC is a control-flow continuation.",
                "Partition selection is unrelated.",
                "Memory image restoration is not the return address purpose.",
            ],
            "Returning from interrupt restores the saved continuation so execution proceeds correctly.",
        ),
    ],
    "virtualization_basics": [
        (
            "A type-1 hypervisor runs directly on hardware and hosts guest operating systems. What resource sharing does it mediate?",
            "CPU, memory, and device access among guests.",
            [
                "Only each guest's source files",
                "Only network names, never CPU state",
                "The physical laws inside applications",
            ],
            [
                "A hypervisor virtualizes platform resources.",
                "It mediates more than files.",
                "It controls computing resources, not application semantics.",
            ],
            "The hypervisor presents virtual machines while scheduling and isolating their resource access.",
        ),
        (
            "Two VMs have separate guest operating systems on one server. What provides isolation of their memory?",
            "Hypervisor-managed address translation and protection.",
            [
                "Different filenames alone",
                "Each guest choosing the same physical addresses",
                "The CPU clock being shared",
            ],
            [
                "Names do not establish memory protection.",
                "Unmediated identical physical addresses would collide.",
                "A shared clock does not isolate memory.",
            ],
            "Second-level translation maps guest memory to distinct protected host memory.",
        ),
        (
            "A team needs multiple isolated OS environments on one physical server. Which choice directly fits that requirement?",
            "Run separate virtual machines under a hypervisor.",
            ["Run multiple text editors in one process", "Create directories in one OS", "Use a faster network card"],
            [
                "Editors are applications, not OS instances.",
                "Directories do not isolate kernels.",
                "Network speed does not provide OS isolation.",
            ],
            "A VM packages an isolated virtual hardware environment that can run its own guest OS.",
        ),
        (
            "A guest OS issues an operation requiring privileged hardware access. What should happen in a virtualized system?",
            "The hypervisor or hardware virtualization layer mediates the operation.",
            [
                "The guest silently controls all host hardware.",
                "The request is treated as a user document.",
                "The host must shut down.",
            ],
            [
                "Unmediated guest control breaks isolation.",
                "A privileged instruction is not ordinary document data.",
                "Mediation allows controlled operation without stopping the host.",
            ],
            "Privileged operations trap or are otherwise mediated to preserve host control and guest isolation.",
        ),
        (
            "A server runs four VMs, but total requested CPU exceeds physical capacity. What must the virtualization layer do?",
            "Schedule shared CPU time among the VMs.",
            [
                "Create additional physical cores in software",
                "Give each VM all cores simultaneously",
                "Disable guest memory protection",
            ],
            [
                "Virtualization cannot manufacture physical execution capacity.",
                "Oversubscribed work must be time-shared.",
                "Memory protection is unrelated to CPU oversubscription.",
            ],
            "The hypervisor schedules virtual CPUs onto available physical CPUs.",
        ),
        (
            "A snapshot is taken of a VM's disk, then the guest continues writing. What is the snapshot useful for?",
            "Capturing a point-in-time state for rollback or cloning, subject to snapshot scope.",
            [
                "Increasing physical RAM",
                "Guaranteeing application consistency without coordination",
                "Removing the need for backups",
            ],
            [
                "A snapshot does not add memory.",
                "Crash-consistent snapshots may need coordination for app consistency.",
                "Snapshots are not a complete backup strategy.",
            ],
            "A snapshot records a recoverable point in VM state; consistency depends on what is captured and coordination.",
        ),
        (
            "An application is isolated in a container that shares the host kernel. How does that differ from a VM?",
            "A VM runs a guest kernel; a container typically shares the host kernel.",
            [
                "A container always emulates separate physical hardware.",
                "A VM cannot isolate applications.",
                "They are identical in kernel architecture.",
            ],
            [
                "Containers usually isolate processes, not emulate a whole machine.",
                "VMs provide guest OS isolation.",
                "The kernel arrangement differs.",
            ],
            "A VM virtualizes hardware for a guest OS, while containers isolate processes using the host kernel.",
        ),
        (
            "A host loses power while several VMs are running. Which statement about virtualization is correct?",
            "The hypervisor cannot preserve execution without the physical host or another recovery system.",
            [
                "VMs continue executing automatically in cloud memory.",
                "Virtualization guarantees zero downtime.",
                "Each guest has independent physical processors.",
            ],
            [
                "Execution needs compute hardware.",
                "Availability needs separate redundancy/recovery design.",
                "Virtual CPUs are scheduled on actual processors.",
            ],
            "Virtualization provides abstraction and isolation; it does not itself eliminate host failure.",
        ),
    ],
}


def _case(skill: str, slot: int, seed: int) -> dict:
    form_index, variant = divmod(slot, 2)
    stem_template, key, wrong, why, solution = _BANK[skill][slot]
    n = 1 + (int.from_bytes(sha256(f"scale-next-physics:{seed}:{skill}:{slot}".encode()).digest()[:2], "big") % 9)
    stem = stem_template.format(n=n)
    choices = [(key, ""), *zip(wrong, why)]
    rng = random.Random(int.from_bytes(sha256(f"options:{seed}:{skill}:{slot}".encode()).digest(), "big"))
    rng.shuffle(choices)
    options = [text for text, _ in choices]
    key_i = next(i for i, (text, _) in enumerate(choices) if text == key)
    return {
        "id": f"g_scale_next_physics_{skill}_{FORMS[form_index]}_{variant + 1:02d}",
        "format": "mcq",
        "question_text": stem,
        "options": options,
        "answer": "ABCD"[key_i],
        "solution": solution,
        "reasoning_form": FORMS[form_index],
        "distractor_explanations": [reason for _, reason in choices],
        "tests": [{"skill": skill, "w": 1.0}],
        "provenance": {"kind": "original", "reference": f"PRD v2 QB-01/QB-02; {SOURCE_ANCHORS[skill]}", "quote": False},
        "needs_figure": False,
    }


def generate(seed: int = 0) -> dict[str, list[dict]]:
    """Return 56 deterministic MCQs grouped by graph."""
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise TypeError("seed must be an integer")
    groups = {"common": [], "cs": []}
    for skill, graph in GRAPH_SKILLS.items():
        rows = [_case(skill, slot, seed) for slot in range(8)]
        groups[graph].extend(rows)
    return groups
