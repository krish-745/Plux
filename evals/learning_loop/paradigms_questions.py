"""Finite, original MCQ bank for the two independent language axes."""

SKILL = "programming_paradigms_overview"
SOURCE = "Original toy workflows; no real-language classification assumed."

# Each case is deliberately finite and fully specified so its answer can be checked
# directly from the execution contract and the ownership of data and behavior.
_CASES = [
    ("Translation", "A tool translates the whole source into a separate executable before any run. During a run, that executable executes directly without translating source statements.", "How is the source processed?", ["Pre-execution translation", "Runtime interpretation", "Both are required by the contract", "Neither; the source is never processed"], "A", "classify_pre_execution_translation"),
    ("Interpreter", "A runner reads each source statement as the program runs. No translated executable is prepared beforehand.", "How is the source processed?", ["Runtime interpretation", "Pre-execution translation", "Both are required by the contract", "Neither; the source is never processed"], "A", "classify_runtime_interpretation"),
    ("Two-stage", "A build step translates source into intermediate instructions before launch. At runtime, a virtual machine interprets those instructions.", "Which observation follows?", ["There is pre-execution translation and runtime interpretation, at different stages", "Only runtime interpretation occurs", "Only pre-execution translation occurs", "The contract says source is interpreted before it is translated"], "A", "distinguish_stages"),
    ("Generated helper", "Before launch, a translator converts the program source to a different executable form. A runtime helper then loads that form and executes its instructions without reading the original source.", "Which description is supported?", ["Pre-execution translation is specified; runtime interpretation of the original source is not", "Runtime interpretation of source only", "Both source translation and source interpretation at runtime", "Neither translation nor execution"], "A", "classify_contract_evidence"),
    ("Object design", "Each Account object stores its own balance and exposes deposit(amount), which updates that stored balance. Callers invoke the method on an account.", "Which organization is described?", ["Data and related behavior are encapsulated in objects", "Procedures operate on separate records, with no object-owned behavior", "The execution method must be runtime interpretation", "The execution method must be pre-execution translation"], "A", "classify_object_encapsulation"),
    ("Separate records", "A program stores balances in a table. A standalone add_deposit(table, account_id, amount) procedure receives the table and changes its row; the row has no attached behavior.", "Which organization is described?", ["Procedures operate on data stored separately from those procedures", "Data and behavior are encapsulated in each account object", "The execution method must be runtime interpretation", "The execution method must be pre-execution translation"], "A", "classify_procedures_over_data"),
    ("Object workflow", "A Shipment instance owns its destination and has a route() operation that reads that destination. Other code asks the instance to route itself.", "Which organization is described?", ["An object combines its data with related behavior", "A separate procedure receives a data table and performs all behavior", "The source must be translated before execution", "The source must be interpreted while executing"], "A", "classify_object_workflow"),
    ("Procedure workflow", "A collection holds sensor readings. A standalone summarize(readings) procedure receives that collection; the collection contains values only and defines no methods.", "Which organization is described?", ["A procedure acts on separate data", "Each reading object encapsulates its own summarize behavior", "The program is necessarily pre-translated", "The program is necessarily interpreted at runtime"], "A", "classify_procedure_workflow"),
    ("Paired builds", "Implementation P translates source into an executable before launch and then runs it directly. Implementation Q reads source statements as it runs. For both, design X has objects that own state and methods; design Y has separate records passed to standalone procedures.", "Which two-axis observation is correct?", ["P specifies pre-execution translation and Q runtime interpretation; X is object-encapsulated and Y is procedural over separate data", "P is object-oriented and Q is procedural because of their execution implementations", "P and Q must have different design styles because their execution methods differ", "X is compiled and Y is interpreted because their data organization differs"], "A", "separate_execution_and_style_axes"),
    ("Same source", "The same source has two permitted implementations: one translates it before launch, while another interprets it as it runs. Either implementation can use design O (objects owning state and methods) or design P (separate records passed to procedures).", "What conclusion follows?", ["Execution implementation and programming style are independent choices in this contract", "One source can have only one execution implementation", "An interpreted implementation cannot use objects", "A translated implementation cannot use procedures"], "A", "multiple_implementations_independent_style"),
    ("Four combinations", "For a training exercise, build choices are translate-before-run or interpret-source-during-run. Design choices are objects owning data and methods or standalone procedures receiving separate data. All four pairings are explicitly allowed.", "How many pairings are allowed, and what do they show?", ["Four; the execution choice does not determine the style choice", "Two; translation requires objects and interpretation requires procedures", "Two; translation requires procedures and interpretation requires objects", "One; execution and style are a single axis"], "A", "enumerate_cartesian_pairings"),
    ("Observe each axis", "Runner R translates source before launch; runner S interprets source during execution. In either run, the program may use either of these designs: objects owning both fields and operations, or a standalone procedure receiving a separate data record.", "Which statement uses only evidence given?", ["R and S differ on execution; either can use either object or procedural organization", "R is procedural and S is object-oriented", "R is object-oriented because it translates; S is procedural because it interprets", "The contract disallows combining interpretation with encapsulated objects"], "A", "map_evidence_to_two_axes"),
]


def generate(seed=0):
    """Return the complete finite bank; seeds do not invent duplicate variants."""
    # This bank contains 12 authored cases, not a parameterized infinite family.
    # Accept seed for the candidate-generator interface, while keeping identities
    # stable and avoiding presenting repeated cases as new seed variants.
    del seed
    rows = []
    for index, (label, contract, prompt, options, answer, form) in enumerate(_CASES, 1):
        shift = (index - 1) % 4
        ordered_options = list(options[shift:]) + list(options[:shift])
        rows.append({
            "id": f"g_programming_paradigms_overview_{index:02d}",
            "question_text": f"{label}: {contract}\n\n{prompt}",
            "format": "mcq",
            "mcq": True,
            "options": ordered_options,
            "answer": "ABCD"[ordered_options.index(options[0])],
            "solution": options[0],
            "reasoning_form": form,
            "tests": [{"skill": SKILL, "w": 1.0}],
            "source": SOURCE,
            "needs_figure": False,
        })
    return rows
