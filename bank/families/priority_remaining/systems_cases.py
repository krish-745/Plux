"""Software engineering practice cases with worked answers."""

from textwrap import dedent


def cases(nudge, step, rows):
    return [
        (prompt, correct, (wrong_a, wrong_b, wrong_c), reason, nudge, step)
        for prompt, correct, wrong_a, wrong_b, wrong_c, reason in
        (line.split(" | ") for line in dedent(rows).strip().splitlines())
    ]


CASES = {
    "x_javascript_and_dom_events": cases(
        "Trace the event path and phase.",
        "Identify the clicked node, the node with the registered listener, and the allowed default action.",
        """
        A button nested in a list item is clicked. In a bubbling listener on the list, which node is event.currentTarget? | The list | The button | The list item | The page document | currentTarget is the node that owns the currently executing listener.
        A listener on a link calls preventDefault() on a cancelable click. No listener stops propagation. What happens? | Ancestors can still receive the click, but its navigation is canceled | The click cannot reach ancestors | Navigation proceeds immediately | The link loses its click listener | Canceling the default action and stopping propagation are independent operations.
        Three nodes P, C and B are nested in that order. A click on B has one capture listener on P, one default listener on B, and one bubbling listener on C. In what order do they run? | P, B, C | B, C, P | P, C, B | C, P, B | The path descends through capture, invokes the target listener, then ascends through bubbling.
        A DOM target has two click listeners registered in order. The first calls stopPropagation(). What can run afterward? | The second listener on that target | The next ancestor listener only | Neither listener nor any browser default | Every ancestor listener | stopPropagation stops traversal to other nodes; stopImmediatePropagation would also stop later listeners on the current node.
        A list replaces every row on each refresh. Where should a single click handler live so it can handle rows added later? | On the persistent list, matching the clicked descendant | On the first row at initial render | On every initial row before replacement | On a detached copy of the list | The persistent ancestor can receive a bubbling click from newly added descendants.
        A cancelable event is dispatched synchronously. Its only listener is passive and invokes preventDefault(). Is the default action canceled by that call? | It remains permitted | It is canceled before dispatch returns | It is canceled on the next microtask | The event becomes non-bubbling | Passive listeners cannot cancel the default action through preventDefault.
        """),
    "x_monitoring_prometheus_grafana": cases(
        "Identify the signal type and time range.",
        "Check whether the quantity is cumulative, instantaneous, or distributed across buckets.",
        """
        A request total starts at zero and goes up for each completed request. Which metric type fits? | Counter | Gauge | Alert rule | Dashboard annotation | A counter records a cumulative count and can reset with a process restart.
        A sensor exports current queue depth, which can rise and fall. Which metric type fits? | Gauge | Counter | Alert notification | Exemplars only | A gauge can represent a current value that moves in either direction.
        Two instances expose monotonically increasing request counters that may reset on restart. How should their per-second rates be combined? | Estimate rate per instance, then sum | Sum cumulative values and average the sum | Add the final samples only | Estimate a rate for only the newly started instance | Computing rate per series gives the query engine a chance to detect each reset.
        To measure application-wide error fraction, server A has 9 errors out of 10 requests and server B has 1 error out of 90. What is the fraction? | 10% | 45.6% | 50% | 90% | Sum the ten errors and divide by the hundred total requests.
        A dashboard graph can group requests by route template or by a unique request ID. Which choice bounds the number of time series by the known routes? | Label with route templates | Label with exact request IDs | Use both request ID and route as labels | Add a timestamp label to every request | Each distinct label set creates a series, so the bounded route dimension controls cardinality.
        One histogram has cumulative counts 4 at 100 ms, 9 at 200 ms and 10 at 500 ms. How many observations were above 100 ms and at most 200 ms? | Five | Nine | Four | One | Subtract the lower cumulative bucket from the upper one: 9 minus 4.
        """),
    "x_node_js_express": cases(
        "Follow the registered middleware chain.",
        "Trace registration order and mark where a handler sends a response or passes control.",
        """
        An Express middleware logs a request and should leave the response to the next handler. What must it call? | next() | res.end() | app.listen() | req.accepts() | Calling next transfers control to later middleware or a route handler.
        A route is defined as /orders/:id and receives /orders/42?sort=asc. Where is the value 42 exposed? | req.params.id | req.query.sort | req.body.id | res.locals.sort | A named segment belongs to route parameters, while the query string is separate.
        A POST route needs a parsed JSON body. Which registration order makes that possible with the standard Express JSON parser? | Register express.json() before the handler | Register express.json() after the handler | Register only a static file handler | Register only a catch-all 404 handler | The parser must run before the route tries to read req.body.
        A middleware calls next(error). Which later Express handler signature handles that error? | (err, req, res, next) | (req, res) | (req, res, next) | (req, err, res) | Express recognizes error-handling middleware by its four-argument signature.
        A catch-all normal middleware sends 404 and does not call next. Where must it be registered so defined routes can still run? | After the defined routes | Before all defined routes | Before the app starts listening and always before routes | Inside the JSON parser | Earlier terminal middleware prevents later matching routes from handling the request.
        A mounted router handles GET / and is mounted at /reports. Assuming there is no earlier terminal handler, which client path reaches it? | /reports | / | /reports/reports | /router | The mount path is consumed before matching the router's own path.
        """),
    "x_normalization_1nf_bcnf": cases(
        "Write the candidate keys and dependencies.",
        "Test whether the determinant alone identifies a row, then track the required dependency after decomposition.",
        """
        A cell contains a comma-separated list of several independently queried phone numbers. Which reshape directly represents each phone as its own value? | Add a person-phone relation with one number per row | Rename the existing list column | Duplicate the list in two columns | Encode the same list as a longer string | A separate relation removes the repeating set from the cell and represents each association as a row.
        Enrollment(Student, Course, Title) has key (Student, Course) and Course determines Title. What kind of dependency does Title have on the key? | Partial | Full | Multivalued by definition | Trivial | A proper subset of the composite key determines the non-key attribute.
        Employee(Emp, Dept, Building) has Emp as sole key and Dept determines Building. Which decomposition removes the dependency from Employee while keeping it representable? | Employee(Emp, Dept) and Department(Dept, Building) | Employee(Emp, Building) and Department(Dept) | Employee(Emp) and Department(Building) | Employee(Emp, Dept, Building) and Department(Dept) | Keeping Dept beside Building gives that fact one home and preserves the employee association via Dept.
        A relation R(A, B, C) has the sole dependency A determines B, with A and C together as key. Does that dependency meet BCNF? | No, A is not a superkey | Yes, A occurs in a key | Yes, B is a single attribute | No, every BCNF relation must have a one-column key | A is not able to determine C, so the nontrivial dependency has a determinant that is not a superkey.
        Split R(A, B, C) into AB and AC. The intersection is A, and A determines B. What can you conclude about their natural join for valid input rows? | The split is lossless | The split is always lossy | AC must have A alone as its key | The split creates a dependency from C to B | A determines all attributes of AB, which meets the binary lossless-join test.
        R(A, B, C) has AB determines C and C determines B. AB and AC are candidate keys. Which dependency violates BCNF? | C determines B | AB determines C | Both dependencies | Neither dependency | AB is a key. C alone determines B but cannot determine A, so it is not a superkey.
        """),
    "x_oop_principles_encapsulation": cases(
        "Look for a path that can bypass the invariant.",
        "Identify every caller with access to mutate the state or a reference to that state.",
        """
        An account balance must stay nonnegative. Which design puts the validation at the point where withdrawals change the balance? | Keep balance private and expose a validated withdraw method | Make balance public and add a comment | Rename balance to remaining | Return a writable alias to balance | A single validated state-changing method can enforce the invariant.
        A class stores a mutable list internally and returns it directly from a getter. What can the caller do? | Mutate the stored list through the returned reference | Change only an unrelated list | Mutate it only by invoking the setter | Read it only in every language | Returning the same mutable object gives the caller another path to update it.
        A class copies an input list in its constructor but returns its stored list by reference. What bypass remains? | Mutation through the getter result | Mutation only through the original input list | No mutation bypass | Mutation only during construction | Copying input prevents aliasing through that input, but says nothing about an alias returned later.
        A booking exposes public setters for start and end, but start must precede end. Which new interface lets the class validate a date change as one operation? | updateRange(start, end) | setStart(start) without validation | A public flag named valid | Separate public fields | One operation sees and validates the complete proposed range before committing it.
        The implementation of a set changes from an array to a hash table. What is most important to preserve for clients using its public contract? | Observable set behavior | The old private field names | The old internal iteration storage layout regardless of contract | The total number of helper methods | Encapsulation permits representation changes behind the promised behavior.
        An order returns a shallow copy of its line-item list, but line-item objects are mutable and shared. What is still exposed? | Mutation of the existing line-item objects | Mutation of list membership in the original list | Both list membership and item identity become immutable | Only the ability to add entries to the original list | A shallow copy duplicates the container, not each object it references.
        """),
    "x_oop_principles_inheritance": cases(
        "Check what callers of the base type may rely on.",
        "Trace the receiver type and identify which method is overridden and what its contract promises.",
        """
        In a language with virtual methods, a variable typed Shape holds a Circle. Circle overrides draw. Which draw runs on that receiver? | Circle.draw | Shape.draw in all cases | Both methods automatically | The first method loaded | Virtual dispatch selects the override for the receiver's dynamic type.
        A component only needs to use a logger and should swap loggers at runtime. Which relationship directly supports this? | Hold a reference to a logger interface | Inherit from one concrete logger | Copy the logger's private state | Make every logger method static in the component | Composition delegates to a replaceable collaborator without making the component a logger subtype.
        A base type promises remove(value) returns false for an absent value. A subtype throws in that case. Which client assumption has changed? | The promised behavior for a valid call | Only the subtype's storage choice | Only the method name | No assumption, because the types compile | Base callers may rely on the false result for input the contract admits.
        A base class defines final validate and virtual format. A subtype needs custom formatting while retaining validation. Which method can it override? | format only | validate only | Both | Neither | The final declaration prevents a validation override while the virtual method permits customization.
        A base method calls a virtual hook on self. In an ordinary call on a subtype instance, the subtype overrides that hook. What runs at the hook call? | The subtype implementation | A static copy of the base hook | Both implementations automatically | No hook | The receiver remains the subtype object during the base method call.
        A method promises to accept every nonnegative quantity. Which subtype method preserves that input contract? | One accepting every nonnegative quantity plus some negative quantities | One accepting only positive quantities | One accepting only zero | One requiring an unrelated initialization absent from the base contract | A compatible override cannot reject valid base inputs by strengthening the precondition.
        """),
    "x_pattern_recognition": cases(
        "Look for a property shared by every observation.",
        "Check a candidate rule against every example and test whether any candidate is distinguishable on the new input.",
        """
        For the sequence 2, 5, 8, 11, the process adds the same amount each time. What follows 11? | 14 | 13 | 15 | 16 | Each adjacent pair differs by three.
        An alarm is on for exactly those examples where the two sensor bits differ. Which pair triggers it? | 1 and 0 | 0 and 0 | 1 and 1 | Neither pair with one set bit | One set bit and one clear bit satisfy the difference rule.
        Rows (2, 4), (3, 9) and (4, 16) are consistent with a square rule. Which observed pair rules out the competing rule output = 2 times input? | (3, 9) | (2, 4) | (0, 0) | None of the rows | Doubling three gives six, which differs from nine.
        A process alternates adding 2 and doubling, starting with adding 2. The prefix is 3, 5, 10, 12, 24. What comes next? | 26 | 48 | 25 | 36 | Doubling produced 24, so the next transition adds two.
        Two proposed classifiers agree on all observed examples. They disagree only when feature X is present and Y is absent. Which new case is informative? | X present and Y absent | X absent and Y present | X absent and Y absent | X and Y both present | Collect a case where the candidate rules predict different labels.
        A dot pattern repeats every four positions with cycle blue, green, green, red. Which color is at position 19 when counting from one? | Green | Blue | Red | The cycle cannot predict position 19 | Position 19 is the third position of its four-item block.
        """),
    "x_process_documentation": cases(
        "Locate the missing information a reader needs to act.",
        "Trace entry conditions, the expected outcome, the failure branch, and who owns each handoff.",
        """
        A restore guide jumps directly into commands. A clean machine cannot identify which backup to use. What addition enables starting correctly? | Backup selection and prerequisites | A second title | A screenshot of the author | A list of unrelated commands | The guide needs to define the required inputs before the first step.
        A runbook says restart the worker but never says when recovery succeeded. Which addition closes the gap? | An observable post-restart success check | A second restart command only | A broader product roadmap | A longer definition of worker | An observable check lets the operator decide whether to continue or escalate.
        Two on-call roles both assume the other files the incident summary. What should the process make explicit? | The role that owns the summary and when it takes ownership | The repository language version | The most frequent alert color | The alphabetical order of team roles | Assigning the action and triggering handoff resolves ambiguous ownership.
        A setup guide was written on a machine with cached credentials. Which verification exposes the implicit prerequisite? | Follow it on a clean environment with no cached credentials | Read it twice on the author machine | Change heading levels | Run only the last command on the author machine | A clean run reveals steps that depended on hidden local state.
        An operation succeeds only when two services are healthy, but the instructions continue after a failed health check. What should the runbook add? | A stop or rollback branch with the failed condition | An instruction to skip verification | A larger diagram of unrelated services | A fixed delay regardless of service state | Explicit failure handling prevents proceeding with unmet conditions.
        The same service threshold is copied into four runbooks and changes frequently. What update reduces future wording drift? | Link the runbooks to one maintained threshold definition | Copy it into a fifth guide | Keep private notes for threshold changes | Rename every runbook | A canonical definition has one update point for the shared threshold.
        """),
    "x_race_conditions": cases(
        "Split each update into its read and write steps.",
        "Choose an interleaving that respects each thread's local order, then recalculate shared state.",
        """
        A shared counter starts at 0. Two workers both read 0 before either writes, then each stores its read value plus one. What is the final count? | One | Zero | Two | Three | Both writes store 1, so one increment is lost.
        Both workers must update the same counter with a lock. Which region must the lock cover to prevent a lost update? | The read, computation and write together | Only the read | Only the write | Logging after the write | Releasing the lock between the read and write allows two workers to read the same initial state.
        Two workers both see an empty slot, then each claims it after checking. Which change addresses the check-then-act race? | Use an atomic check-and-claim | Check the slot twice without synchronization | Add a delay after checking | Log the slot before reading it | The claim must be conditional on the same state observed in the indivisible operation.
        Worker A acquires L1 then requests L2. Worker B acquires L2 then requests L1. Both hold their first lock. What failure occurs without timeouts? | Deadlock | Lost counter update | Ordinary cache miss | Both complete immediately | Each worker waits for a resource held by the other.
        A count begins at 8. A and B both read 8. A writes 10 and then B writes 7. What count is left? | Seven | Nine | Ten | Eight | The last store overwrites A's earlier result.
        Two threads append to separate private lists and publish only after both have joined. What makes mutation of the private lists race-free? | Each mutable list has a single writer during construction | Threads automatically lock Python-style lists in all runtimes | Lists are immutable during append | Publication occurs before all writes | Each thread uses a distinct mutable object until construction completes.
        """),
    "x_react_next_js_hooks": cases(
        "Trace render-time state and the effect lifecycle.",
        "Identify whether the operation computes a view, handles an event, or synchronizes with something external.",
        """
        A subscription effect returns a cleanup function. What should the cleanup do for the subscription it created? | Unsubscribe it | Subscribe again | Reset all application state | Trigger a new mount | The effect owns a resource lifetime and releases that resource during cleanup.
        A component conditionally calls a state hook inside an if body. The condition changes across renders. What change preserves the hook call order? | Call the hook unconditionally at the top level | Move the hook below an early conditional return | Add another conditional hook | Call the hook in an event handler | Hooks are associated with stable call order across renders.
        A click handler schedules setCount(c => c + 1) twice with count initially 4 and no other updates. What is the resulting count? | Six | Four | Five | Eight | React applies both updater functions in order to the queued state.
        The props already include a price and a quantity. The view only displays their product and has no external synchronization. Where can the product be computed? | During render from the current props | Only in an effect that calls a setter | In a separate subscription | At module initialization | The value is fully derived from current props and need not be stored separately.
        An effect subscribes to roomId and declares roomId as a dependency. What should happen when roomId changes after commit? | Clean up the old subscription and set up the new one | Leave the old and add the new subscription | Clean up only the new subscription | Change the roomId prop in place | The dependency change restarts the effect after cleaning up the previous setup.
        A handle stored in a ref changes and no state or props change. What does mutating ref.current do by itself? | Stores the new value without requesting a render | Forces an immediate render | Replaces the component instance | Freezes the old handle | Refs keep values across renders, but assignment to current does not trigger rendering.
        """),
    "x_requirement_gathering": cases(
        "Identify the unresolved behavior.",
        "Find the stakeholder decision or observable example that would distinguish acceptable outcomes.",
        """
        A stakeholder asks for a fast export. Which question best turns that into a testable requirement? | What maximum time is acceptable for a typical data size? | What color should the export icon be? | Which database should we buy now? | When should the code be deleted? | A measurable time bound and working-load definition let the team test the requested quality.
        Support and compliance disagree about how long to retain closed requests. What should the analyst record before selecting a policy? | Each need, the conflict and who can resolve it | Whichever rule was stated first | A guess at a midpoint | The UI label only | Recording the conflicting goals and their decision owner creates a path to an explicit resolution.
        A requirement says an editor may invite a viewer. Which scenario helps clarify the permission boundary? | Whether a viewer can invite another viewer | Which color the editor sees | How the logo scales | Whether system logs are compressed | The adjacent lower-privilege action exposes the intended role boundary.
        An approval workflow is described for successful cases only. Which follow-up finds missing behavior? | Ask what happens when an approval expires or is rejected | Ask whether the save icon has a border | Ask for a screenshot of the success message only | Ask about employee directory sorting | Failure and timeout paths can require different state transitions.
        A proposed deadline rule has three interpretations in meetings. How can the team expose the ambiguity concretely? | Ask stakeholders to decide expected outcomes for boundary-date cases | Collect more adjectives for urgency | Remove all dates from the spec | Select whichever interpretation is easiest to code | Worked cases distinguish competing rules before they become implementation assumptions.
        A pilot has a compliance requirement and an optional export theme request. Which documented field makes a scope trade-off explicit? | Priority and basis for acceptance | Alphabetic position | Estimated line count alone | Font family | Priority tied to the reason and acceptance condition supports deciding what the pilot must include.
        """),
    "x_solid_srp": cases(
        "Identify the axes along which policies change.",
        "Group changes by responsibility and ask which parts should vary independently.",
        """
        A class renders invoices for customers and files tax returns. Tax rules and invoice layouts are maintained independently. Which split models those reasons to change? | Invoice rendering and tax filing components | One component per public method regardless of purpose | One immutable global class | One component per developer | The unrelated policies can evolve independently when assigned to separate responsibilities.
        Two methods both implement steps of the same tax calculation policy. Does the single-responsibility principle imply they must be separate classes? | No, they can serve one responsibility | Yes, every method requires a class | Yes, if either method is private | Only if they take equal numbers of parameters | Responsibility is measured by what drives change, not by number of methods.
        A signup service applies eligibility rules and formats emails. The rules and formatting are owned by different groups. What is a useful boundary? | An eligibility policy and an email formatter | Two half-sized copies of both rules and formatting | A formatter that silently decides eligibility | A common mutable configuration object with all business logic | The boundary supports each group changing its own policy without editing unrelated code.
        A policy change forces edits to business validation in five unrelated view templates. What refactor gives that validation one owner? | Extract a shared validation policy used by those views | Copy the updated validation to five more templates | Remove all validation | Store only error colors centrally | A shared policy makes the business rule change in one place and keeps views focused on presentation.
        A report module fetches data through a repository interface and formats the fetched data. A database schema change is handled entirely by the repository adapter. What does that demonstrate? | The adapter shields formatting from storage changes | Formatting must duplicate the database schema | The repository owns visual layout | The module is unable to format results | The boundary allows the adapter to absorb a storage-specific change.
        A class has two collaborators but only coordinates ordering for a single workflow whose rules change together. Which evidence would justify splitting it under SRP? | A second independent policy repeatedly changes it for separate reasons | It has two constructor arguments | One method exceeds ten lines | The file is sorted alphabetically | Multiple collaborators or methods alone do not establish distinct responsibilities.
        """),
    "x_testing_integration": cases(
        "State what real boundary must be exercised.",
        "Check which collaborators remain real and which outcome demonstrates that their contract holds.",
        """
        Which test exercises actual serialization between a service and its database? | Run the service against a disposable database and read back the stored row | Mock the database and assert the call count only | Test a pure string helper | Count tables from a source file | A real database path checks serialization and storage behavior together.
        A unit test stubs an HTTP client, hiding a response schema mismatch. Which addition addresses that gap? | Exercise the real client against a controlled server with the agreed schema | Add more unit assertions on the stub's call count | Disable parsing in the client | Sleep longer before reading the stub | The real protocol and parser must meet at the interface where the mismatch occurs.
        Two tests write the same shared primary key and run concurrently. How can they avoid making outcomes depend on execution order? | Give each test isolated data or a disposable database | Force both to update the same row twice | Randomize expected results | Ignore conflicts from both writes | Isolating test state prevents one test's writes from affecting another's assertions.
        A DB migration adds a mandatory column. Which integration check most directly covers an existing installation? | Apply the migration to a populated old schema and verify the app can read and write | Run only against an empty schema built from scratch | Read the migration filename | Test only client-side input formatting | The upgrade path must work with legacy rows as well as new writes.
        Client and server integrate over JSON. The contract requires a missing field to trigger a recoverable error. Which assertion is strongest? | The real client interprets the response as the specified recoverable error | The test server process starts | A stub method returns true | The request string contains the route | The observed recovery classification verifies both response handling and the specified contract.
        A workflow writes an order and an audit record in the same transaction. To verify rollback end to end, what should the test do? | Force the audit write to fail and verify both records are absent | Mock success for every write and count calls | Read the first record before making any request | Disable the transaction and verify two records | A controlled failure followed by readback tests atomicity across the real database boundary.
        """),
    "x_testing_tdd": cases(
        "Identify what the next step must prove.",
        "Trace the requested behavior through a failing example, a minimal change, and a safe cleanup.",
        """
        An existing function rejects a valid boundary value. What is the first TDD step for fixing it? | Add a test for that value and observe it fail for the expected reason | Refactor every caller first | Delete all existing tests | Make the function always succeed without a test | The failing example captures the desired behavior and demonstrates the defect.
        The new test now passes after a minimal change. Which next step cleans internal structure while preserving behavior? | Refactor while keeping tests green | Change expected outcomes without a requirement | Remove assertions | Disable the old test suite | Refactoring changes structure while retaining the observed behavior.
        A new test intended to fail for wrong rounding fails because a fixture file cannot be opened. What should happen before modifying rounding? | Fix setup and confirm the test fails on rounding | Change rounding and ignore the failure cause | Mark the test permanently skipped | Replace the expected value with an exception | A meaningful red establishes that the test observes the defect you intend to fix.
        A feature has two edge cases. The first passes with an implementation that fails the second. What advances TDD after the first case is green? | Write a focused failing test for the second edge case | Hard-code the second expected result in the test | Remove the first test | Replace both with an empty smoke test | A new failing behavior test extends the specification and drives the next change.
        After a refactor, previously green tests fail. Behavior was supposed to stay the same. What should you investigate? | Which observable behavior the refactor accidentally changed | Which expected outputs to rewrite automatically | Which tests to delete first | How to report success before rerunning | Existing tests flag a possible regression that needs diagnosis before the refactor is accepted.
        A student changes a private helper and breaks tests that assert every internal call order, though public results remain correct. What test change makes later refactors safer? | Assert required public behavior and only contractual interactions | Assert every private local variable | Compare implementation source bytes | Disable all assertions | Behavior-focused checks allow internal changes while preserving externally visible requirements.
        """),
    "x_trade_offs": cases(
        "Identify the hard constraints and the cost that varies.",
        "Calculate feasible options first, then compare them on the explicitly chosen objective.",
        """
        Option A costs 4 and takes 9 minutes. Option B costs 7 and takes 5 minutes. The hard limit is 6 minutes. Which option qualifies? | B only | A only | Both | Neither | Only B meets the maximum elapsed time.
        Option A has throughput 20 and cost 8. Option B has throughput 20 and cost 5, with all other stated attributes equal. Which is preferable when minimizing cost? | B | A | Both are equally costly | Neither is feasible | B gives equal throughput for lower cost.
        A deployment must achieve latency at most 100 ms and cost at most 30. A is (95 ms, 31), B is (101 ms, 25), C is (100 ms, 30). Which is feasible? | C only | A only | B only | A and B | Equality at the limits is allowed. Only C meets both limits.
        A service caches every request result. Each cache hit saves 12 ms and every request pays 3 ms lookup. Over 100 requests with 20 hits, what is the net time change? | 60 ms slower | 60 ms faster | 240 ms faster | 300 ms faster | Lookup costs 300 ms and hits save 240 ms, so execution takes 60 ms longer.
        Two candidates meet the hard limits. A meets 10 requests per second at cost 3, B meets 16 at cost 5. The decision policy first maximizes throughput, then minimizes cost for ties. Which should it choose? | B | A | Both tie | Neither can be selected | The primary criterion determines the choice because throughput differs.
        A new option increases capacity and increases monthly cost. What information is most useful to decide if the trade is worthwhile? | Forecast demand and a budget or value per additional capacity | The color of the billing dashboard | The developer who named the option | The total number of documents about the feature | Demand and a cost or value constraint quantify whether extra capacity is useful and affordable.
        """),
}
