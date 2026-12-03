"""Finite, original MCQ bank for the two independent language axes."""

SKILL = "programming_paradigms_overview"
SOURCE = "Original toy workflows; no real-language classification assumed."

# Twelve authored contracts exhaust this deliberately finite bank. Each entry has
# its own case form and an explanation tied to the evidence in its contract.
_CASES = [
    (
        (
            "A tool translates the whole source into a separate executable before any run. During a "
            "run, that executable executes directly without translating source statements."
        ),
        "How is the source processed?",
        [
            "Pre-execution translation",
            "Runtime interpretation",
            "Both are required by the contract",
            "Neither; the source is never processed",
        ],
        "classify_pre_execution_translation",
        "execution_model",
        (
            "The contract places translation before any run and says the executable runs directly, so"
            " it specifies pre-execution translation."
        ),
    ),
    (
        "A runner reads each source statement as the program runs. No translated executable is prepared beforehand.",
        "How is the source processed?",
        [
            "Runtime interpretation",
            "Pre-execution translation",
            "Both are required by the contract",
            "Neither; the source is never processed",
        ],
        "classify_runtime_interpretation",
        "execution_model",
        (
            "The runner reads source statements during the run, and the contract says no executable "
            "was prepared beforehand; this is runtime interpretation."
        ),
    ),
    (
        (
            "A build step translates source into intermediate instructions before launch. At runtime,"
            " a virtual machine interprets those instructions."
        ),
        "Which observation follows?",
        [
            "There is pre-execution translation and runtime interpretation, at different stages",
            "Only runtime interpretation occurs",
            "Only pre-execution translation occurs",
            "The contract says source is interpreted before it is translated",
        ],
        "distinguish_stages",
        "execution_model",
        (
            "The contract explicitly places translation before launch and interpretation of the "
            "resulting instructions at runtime, so both stages occur."
        ),
    ),
    (
        (
            "Before launch, a translator converts the program source to a different executable form. "
            "A runtime helper then loads that form and executes its instructions without reading the "
            "original source."
        ),
        "Which description is supported?",
        [
            "Pre-execution translation is specified; runtime interpretation of the original source is not",
            "Runtime interpretation of source only",
            "Both source translation and source interpretation at runtime",
            "Neither translation nor execution",
        ],
        "classify_contract_evidence",
        "execution_model",
        (
            "The source is converted before launch, and the runtime helper reads the converted form "
            "rather than the original source."
        ),
    ),
    (
        (
            "Each Account object stores its own balance and exposes deposit(amount), which updates "
            "that stored balance. Callers invoke the method on an account."
        ),
        "Which organization is described?",
        [
            "Data and related behavior are encapsulated in objects",
            "Procedures operate on separate records, with no object-owned behavior",
            "The execution method must be runtime interpretation",
            "The execution method must be pre-execution translation",
        ],
        "classify_object_encapsulation",
        "programming_style",
        (
            "Each Account owns its balance and supplies a method that updates it, so the data and "
            "related behavior are encapsulated in objects."
        ),
    ),
    (
        (
            "A program stores balances in a table. A standalone add_deposit(table, account_id, "
            "amount) procedure receives the table and changes its row; the row has no attached "
            "behavior."
        ),
        "Which organization is described?",
        [
            "Procedures operate on data stored separately from those procedures",
            "Data and behavior are encapsulated in each account object",
            "The execution method must be runtime interpretation",
            "The execution method must be pre-execution translation",
        ],
        "classify_procedures_over_data",
        "programming_style",
        (
            "The table holds values while a standalone procedure receives and changes it; the row has"
            " no behavior attached, so procedures act on separate data."
        ),
    ),
    (
        (
            "A Shipment instance owns its destination and has a route() operation that reads that "
            "destination. Other code asks the instance to route itself."
        ),
        "Which organization is described?",
        [
            "An object combines its data with related behavior",
            "A separate procedure receives a data table and performs all behavior",
            "The source must be translated before execution",
            "The source must be interpreted while executing",
        ],
        "classify_object_workflow",
        "programming_style",
        (
            "The Shipment instance owns the destination and its route operation reads that owned "
            "value, which combines data with related behavior."
        ),
    ),
    (
        (
            "A collection holds sensor readings. A standalone summarize(readings) procedure receives "
            "that collection; the collection contains values only and defines no methods."
        ),
        "Which organization is described?",
        [
            "A procedure acts on separate data",
            "Each reading object encapsulates its own summarize behavior",
            "The program is necessarily pre-translated",
            "The program is necessarily interpreted at runtime",
        ],
        "classify_procedure_workflow",
        "programming_style",
        (
            "The collection contains values only, while a separate summarize procedure receives them;"
            " this is a procedure acting on separate data."
        ),
    ),
    (
        (
            "Implementation P translates source into an executable before launch and then runs it "
            "directly. Implementation Q reads source statements as it runs. For both, design X has "
            "objects that own state and methods; design Y has separate records passed to standalone "
            "procedures."
        ),
        "Which two-axis observation is correct?",
        [
            (
                "P specifies pre-execution translation and Q runtime interpretation; X is object-"
                "encapsulated and Y is procedural over separate data"
            ),
            "P is object-oriented and Q is procedural because of their execution implementations",
            "P and Q must have different design styles because their execution methods differ",
            "X is compiled and Y is interpreted because their data organization differs",
        ],
        "separate_execution_and_style_axes",
        "axis_independence",
        (
            "P and Q are distinguished by when source is processed; X and Y are distinguished by "
            "where data and behavior live. The contract states both designs for both implementations."
        ),
    ),
    (
        (
            "The same source has two permitted implementations: one translates it before launch, "
            "while another interprets it as it runs. Either implementation can use design O (objects "
            "owning state and methods) or design P (separate records passed to procedures)."
        ),
        "What conclusion follows?",
        [
            "Execution implementation and programming style are independent choices in this contract",
            "One source can have only one execution implementation",
            "An interpreted implementation cannot use objects",
            "A translated implementation cannot use procedures",
        ],
        "multiple_implementations_independent_style",
        "axis_independence",
        (
            "The contract permits two execution implementations and allows either design with either "
            "implementation, so the choices are independent."
        ),
    ),
    (
        (
            "For a training exercise, build choices are translate-before-run or interpret-source-"
            "during-run. Design choices are objects owning data and methods or standalone procedures "
            "receiving separate data. All four pairings are explicitly allowed."
        ),
        "How many pairings are allowed, and what do they show?",
        [
            "Four; the execution choice does not determine the style choice",
            "Two; translation requires objects and interpretation requires procedures",
            "Two; translation requires procedures and interpretation requires objects",
            "One; execution and style are a single axis",
        ],
        "enumerate_cartesian_pairings",
        "axis_independence",
        (
            "There are two execution choices and two design choices, and the contract allows all four"
            " pairings; neither choice determines the other."
        ),
    ),
    (
        (
            "Runner R translates source before launch; runner S interprets source during execution. "
            "In either run, the program may use either of these designs: objects owning both fields "
            "and operations, or a standalone procedure receiving a separate data record."
        ),
        "Which statement uses only evidence given?",
        [
            "R and S differ on execution; either can use either object or procedural organization",
            "R is procedural and S is object-oriented",
            "R is object-oriented because it translates; S is procedural because it interprets",
            "The contract disallows combining interpretation with encapsulated objects",
        ],
        "map_evidence_to_two_axes",
        "axis_independence",
        (
            "The runner descriptions specify source processing, while the design descriptions specify"
            " data and behavior organization; either design is allowed for either runner."
        ),
    ),
]


def generate(seed=0):
    """Return all authored cases; seeds do not invent duplicate variants."""
    # Accept seed for the candidate-generator interface while keeping identities
    # stable: this is a finite set, not a parameterized infinite family.
    del seed
    rows = []
    for index, (contract, prompt, options, case_form, dimension, solution) in enumerate(_CASES, 1):
        shift = (index - 1) % 4
        ordered_options = list(options[shift:]) + list(options[:shift])
        rows.append(
            {
                "id": f"g_programming_paradigms_overview_{index:02d}",
                "question_text": f"{contract}\n\n{prompt}",
                "format": "mcq",
                "mcq": True,
                "options": ordered_options,
                "answer": "ABCD"[ordered_options.index(options[0])],
                "solution": solution,
                "reasoning_form": dimension,
                "case_form": case_form,
                "tests": [{"skill": SKILL, "w": 1.0}],
                "source": SOURCE,
                "needs_figure": False,
            }
        )
    return rows
