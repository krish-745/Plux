---
id: organiser-answers
type: source
updated: 2026-12-02
---

> As binding as `docs/PS.md`, and newer. Sender names removed. Items marked Pending are still open with Adobe.

# Adobe Learning Buddy: organiser answers and end-term guidelines (combined)

This file combines three sources, in full:

1. The chat messages pasted on 2 Dec 2026 (organiser answers)
2. `Adobe_Doubt_Session_QA.docx` (doubt session questions and answers)
3. `Adobe Endterm Submission Guidelines.pdf` (end-term submission guidelines)

---

## Part 1. Chat messages (2 Dec 2026)

**[8:00 pm, 02/12/2026] Organiser:** You can use an open-source speech model packaged in your Docker image

**[8:01 pm, 02/12/2026] Organiser:** You are not expected to wait a year or demonstrate actual placement/GATE success during the hackathon. The expectation is to test whether the buddy’s capabilities work correctly—not to prove long-term educational effectiveness.
As stated under “Demonstrating adaptation,” you can use student personas and simulated assessment scores and activity signals to demonstrate the journey. Report what you expected and what happened—the aim is to test the buddy’s features, not prove that a student will clear GATE or get a job.

**[8:01 pm, 02/12/2026] Organiser:**

**1.** How will judges test the prototype: live run or video, with every team on the same model or its declared default? Will they use hidden profiles (through our API, Adminer or their own format, with samples), edit course data, advance the semester, or test a student from outside our programmes? Are there deterministic agent evaluations or a fixed submission format, and will anchored score bands exist for UX/Design, explanations and Product Thinking?

**Ans** - The working prototype will be the primary basis for evaluation. Judges may create or modify student profiles within your declared programme and curriculum scope. Judges may change supported data—such as assessment scores, available study time, course availability or goals—and check whether the system updates its advice. Evaluations will be based on the 7 dimensions as added in the problem statement.

**2.** What weightage does the final presentation carry, and is it scored on the Section 7 framework or separately? Are the product-management artefacts (survey, personas, prioritised requirements. with acceptance criteria, mastery criteria, success metrics, evaluation process, trade-offs) scored explicitly, and does the requirements list mean product features or student learning outcomes? What minimum survey sample is acceptable, and how will authenticity be checked? Is novelty of method valued over a proven approach?

**Ans** - There is no additional presentation score, we have scoring based on the 7 dimensions. Product-management artefacts are explicitly assessed under Product Thinking (15%), with relevant evidence also informing UX/Design. “Requirements” means prioritised product capabilities with acceptance criteria. There is no prescribed minimum survey sample. Novelty has no separate weight. A well-executed, proven approach can score strongly.

**3.** How should the technical solution and product rationale be submitted: in the README or as a separate report, and in what format, template, length and mandatory sections? Should Figma or UX designs be submitted separately?

**Ans** - Their is no mandatory report template. Use the README as the entry point, add any documents, pdfs etc if you have. Figma is optional supporting material; accessible exports/screenshots are fine. The working product remains primary.

---

## Part 2. Adobe doubt session: questions and answers (from `Adobe_Doubt_Session_QA.docx`)

**Q.** What does “programme” mean in “one or two programmes in depth”? Is it a degree level, a branch, a full parent degree, or goal-based pathways? Are branches within one degree and entirely different programmes both acceptable? Are 20-40 courses, 100-300 modules, 20-30 skills and 100+ exercises hard minimums?

**Answer:** A programme is a degree level combined with a branch, for example B.Tech Chemical Engineering. It can be a full parent degree, a branch, or a combination of both. Teams should cover at least two to three programmes, and more is welcome; sticking to one or two is not mandatory. Seed data for other programmes can also be included, so the buddy can guide goals that sit outside a single programme. The “2 to 3 programmes” requirement applies to the data and the prototype, not to who is surveyed.

**Q.** How specific should career goals be (broad groups like SDE and AI/ML, or roles like DevOps, ML Engineer)? May we define sub-goals and our own personas, and remove or replace Appendix A examples? Must all Appendix A personas be served, must the branch match the example, and is there a limit on the number of goals?

**Answer:** Goals can be broad or specific. The level of granularity should come from the team’s own user survey and product thinking, based on what real students ask and need. Teams should list the personas and goal types their data covers, and evaluation will be carried out within those boundaries. Surveys are independent of the 2-3 shortlisted programmes and can be as wide as needed to uncover real student problems.

**Q.** For goals largely outside the curriculum (UPSC, GATE, GRE, startups), how deeply must external syllabi be integrated? When the knowledge base does not cover a goal, should the buddy give a partial roadmap, suggest alternatives, or state that resources are insufficient?

**Answer:** Broad competency mapping to electives is enough; goals outside the curriculum do not need topic-by-topic integration of external syllabi. When the knowledge base does not fully cover a goal, the buddy should still return a partial roadmap from whatever data it has.

UPSC is the reference example. For a chemical engineering student who wants to clear UPSC, the buddy should help choose mandatory courses and electives that support the preparation, for instance by using strengths visible after first year to point to relevant electives, or by suggesting research in a topic that fits an optional subject. It must not turn into a generic UPSC preparation app, because a general-purpose chatbot already does that and it would stop being a buddy.

Missing data (for example, a student wants higher studies in mathematics and the team has no data for it) is exactly why many AI products fail. Collecting data, including manual tagging, is part of the work and part of the entrepreneurship teams are expected to show. Teams can approach a department head or a research student for data. This is deliberately not made easy.

**Q.** Is the target user only the student, or also faculty and advisors? Is the chatbot the only interface? Is a responsive web app enough or is a mobile app expected? Should the product be standalone or assume integration with university systems?

**Answer:**

- Target user: Primarily the student. Faculty and advisors can use it as learners with their own ambitions, but the product is personalised for the student.

- Interface: The chatbot is the interface. A mobile app is not required; a responsive web app is enough.

- Standalone or integrated: The product can be standalone, with no university system integration. There must, however, be a way to enter each semester’s courses, credits and scores for every subject; manual entry is acceptable for this challenge.

**Q.** Should the buddy focus more on teaching and assessing skills or on career planning and roadmaps, and should it favour internal resources over external ones? Do multi-goal balancing (any bonus?), peer mentorship or study groups, student-uploaded notes and books, and in-app quizzes fall in scope?

**Answer:**

- Teaching versus planning: This is not a learning app and holds no content of its own. It recommends content, and can advise a student to take one course alongside another. Learning features are a nice-to-have only once the core is done. Content is a separate industry (for example Pearson, LinkedIn Learning), and the core should not be diluted, especially with limited time left.

- Internal versus external resources: If the institute offers few electives in an area, external resources can be recommended and given more weight. They must exist in the system’s own catalogue with full metadata; the buddy must not recommend random items found through web search.

- Tests and quizzes: Test questions should ideally come from course content in the knowledge base, even when a student crosses domains, such as a chemical engineering student who wants software and data structures tests.

- Clubs and life paths: The buddy may recommend clubs and wider life paths, including start-up goals, as long as the data is in the knowledge base and is not institute-identifying (for example, anonymised clubs).

**Q.** The PS requires institute-specific data traceable to its source, but course names, credit limits, academic rules, clubs, URLs and survey details can reveal our institute. Should these be redacted, replaced with generic labels, or mapped to sources in a private file for judges? How will accuracy and completeness be scored if judges cannot verify against a named institute?

**Answer:** Institute-specific data can be replaced with generic names so that the institute cannot be identified. Under the Inter IIT rules, companies cannot know which IIT a submission came from, which keeps evaluation fair and anonymous. Fully hiding identity is hard, though: unusual offerings, faculty names and club names reveal more than common course names do.

Options considered: replacing course names with placeholders such as “Course 1” while keeping descriptions; covering only departments common to every IIT; hiding course codes; and keeping in mind that teams may hold peers’ data from other IITs, so a unique course does not clearly identify a team.

Decision: Teams anonymise course codes and similar identifiers but retain the real metadata (as in a master data record), so that the real datasets can be checked at the end, once the top teams are known.

How accuracy is checked: The check will not be whether the data matches the real institute. It will be whether the buddy’s responses are grounded in the data sources the team provided, such as its database and rules.

**Pending:** Adobe to confirm in writing whether course descriptions may also be hidden. Descriptions are needed to validate recommended courses and credits, so this is still open.

**Q.** What counts as “publicly available institute information”? Does content behind institute login (LMS or Moodle, academic portal, timetables, circulars) count, can anonymised ERP data be used, and what consent must be documented? Are documented assumptions acceptable for unpublished rules, and whose academic rules are authoritative?

**Answer:** Public data means data reachable without logging in, and anything public can be used. Non-public or internal data, such as content behind a login, needs the data owner’s permission and consent before use, because no data should be used without its owner’s knowledge. On rules, accuracy is judged against the data sources and rules the team itself provided.

**Q.** Does “within the institute’s academic rules” apply only to credit-bearing items, or must the whole plan stay inside the curriculum, including skills learned from outside resources? Does “recommend only courses in the knowledge base” also apply to resources, faculty, internships and clubs?

**Answer:** The rules apply to credit-bearing items, but the grounding rule is wider. Whatever the buddy recommends (courses, resources, faculty, internships, clubs) must come from the seed data on the platform and not from an internet search. External resources are allowed only if they exist in the team’s own catalogue with full metadata.

**Q.** What exactly does “no outbound calls except to the configured model provider” allow? Please clarify the egress allowlist (chat only, or also embeddings, health checks, DNS, CDN fonts and scripts), hosted databases, multi-device sync, clickable or embedded links to NPTEL, YouTube and OCW, and speech-to-text and text-to-speech calls to the same provider.

**Answer:** There is no runtime internet access and no web search tool may be used. The only outside call allowed is to the LLM hosted with a cloud provider. External databases are not allowed; data must ship with the submission, in the databases the team provides.

On links to open resources: resource metadata must live in the team’s own data source. Showing a YouTube link is fine, and it is acceptable if it opens when the user clicks it. The service itself must not call YouTube.

**Q.** May we scrape or collect public external data (including LeetCode, Codeforces, Kaggle) during development and bundle it as static seed data? Can the knowledge base go beyond institute information and the OER named in the PS? Can the buddy recommend specific problems, copyrighted books or proprietary platforms by reference, and how should later course updates be handled under the network restriction?

**Answer:** Collecting public external data during development and bundling it as seed data is fine, and publicly available information can be scraped and used. Copyrighted content, such as specific problem sets, should not be used. Collected resources must be loaded into the system’s own catalogue with full metadata, and the buddy must not recommend random items found through web search. Course data can be added or edited through the admin panel.

**Q.** Which models and providers will the panel use, and who supplies API credits? Can teams choose any LiteLLM-supported model or self-host? What capability floor should we design for, what is the smallest model in stress tests, is token cost scored in absolute or relative terms, and should the system still run if the LLM is down?

**Pending:** Adobe will share the list of permitted LLM models and providers.

**Q.** Does the LiteLLM setup support native tool calling and web search? Are there configuration or network constraints for proxy mode, how do LLM_MODEL, LLM_API_KEY and LLM_API_BASE map into the proxy model_list, which variables carry embeddings if they use a different provider, are local CPU embedding models allowed, and does the embedding model rotate?

**Answer:** LiteLLM only routes the call to the model and returns the response; native tool calling does not depend on it. Web search tools must still not be used.

**Q.** May derived artefacts (embeddings, vector indexes, knowledge graph, skill tags, prerequisites or question banks generated offline) be precomputed and shipped with the seed data, or must they be rebuilt at startup or on admin edits? Does “do not hard-code model names” forbid an .env.example with defaults? Is a relational database mandatory, or may we use a graph or vector store?

**Answer:** Whether artefacts such as the skill stack or prerequisite graph are precomputed and shipped with the seed data, or rebuilt, is left to the team. Adobe will confirm if there is a firm requirement. Data must be part of the submission, in the databases the team provides.

**Q.** Does the “under 5 GB” limit cover all images in the compose project and is it measured compressed or uncompressed? Are seed data and volumes excluded, and may the database be hosted externally?

**Answer:** The 5 GB limit applies to the Docker image, and the data volume can come in addition to it. External databases are not allowed; data ships with the submission.

**Q.** What hardware will judging use, and does “within a few minutes” include image pull, build, migrations, seeding and first-boot processing?

**Pending:** Adobe will share the hardware specification. The solution must not be tied to one specification, but the minimum requirement will be shared. It was meant to be part of the problem statement document and will be added.

**Q.** What are the targets for chat and plan-generation latency and the token budget per student session, and which wins when quality and latency conflict? Does scalability mean concurrent users or more programmes, and is it tested? Does “consistent results on re-runs” mean identical outputs, identical decisions, or stable behaviour within a tolerance?

**Answer:** No fixed targets were given. This is product thinking: responses should be as fast as possible while delivering the best experience, and teams should work around technical limits with creative workflows.

On consistency: personalisation and adaptivity must be algorithmic, and the method should be consistent and, to a reasonable extent, deterministic. Grading the same thing ten times should not give ten different results.

**Q.** Is an “admin page or documented API” enough for data control, or is a polished UI expected? Is admin meant only for testing and demo, or must edits reach all users through a central server? Can we add a course or change a rule live in the demo, what must re-processing do after an edit, must it finish before the HTTP response, and what counts as “immediately”?

**Answer:** A polished admin UI is not required; a rough UI or an API is enough. The admin panel is part of a real product: it is used to organise and govern data, add or remove courses in the catalogue, edit profiles and add data. It will also be used in evaluation, for example by adding a new course or signal and checking whether the plan picks it up. The data and knowledge base is an evaluation point, covering how data can be added and how consistent it is.

If sessions are running while the admin makes changes, the changes should be reflected. A response already in progress may finish with the old data, but changes should show from the next question onwards. Some changes can be synchronous and others asynchronous or batch, depending on the system design and the type of data.

**Q.** What does the reset command wipe: seed data only, or also profiles, evidence history, plan versions, conversations and admin edits? What is the prompt-injection threat model, and are seeded OER texts and admin-edited course data treated as untrusted?

**Answer:** A reset returns the system to its initial state. Admin changes, user history and conversation history are all cleared. This lets evaluators run independent test cases without one affecting another.

**Q.** Must a plan be a semester-by-semester schedule with prerequisite ordering or just a valid course set, and what is the minimum credible number of semesters for the demo? Should plans use the institute’s real calendar? Are student preferences hard constraints or soft objectives, how is weekly workload modelled, may students add non-academic commitments, and how long should long-term memory run?

**Answer:** It depends on the goal and its duration. A short-term goal, such as preparing for one semester’s end-sem exams, gives a single-semester plan. A longer goal, such as a research or civil services path, gives a multi-semester plan.

**Q.** What evidence counts toward mastery, and is it tracked per skill, course or goal, with our own thresholds or a jury standard? What rubric, grader and evidence standard apply to projects, mock tests and mock interviews (is LLM-as-judge acceptable)? Is a grade typed in by the student weak evidence? Is simulated data fine, and are proficiency levels set by industry standards, faculty or our own rubric?

**Answer:** What counts as mastery, the thresholds, and how evidence is tracked and evaluated are for the team to define as product managers.

On grading: personalisation and adaptivity must be algorithmic, and evaluators will check how the buddy grades and personalises. Simply passing the data to an LLM and asking it to grade is not acceptable. The method should be consistent and, to a reasonable extent, deterministic.

**Q.** How sophisticated must the simulation be to score well on Adaptation (15%): duration, behavioural evolution, and evaluation metrics? Is it tested through team-scripted runs or will judges inject their own signals and goal changes, and is learning-gain validation required? If a student changes goal mid-journey, should the plan be rebuilt fully or weighted by the earlier goal? If stated interests conflict with evidence, should the buddy recommend a path or surface the trade-offs?

**Pending:** How sophisticated the simulation should be, its duration and the evaluation metrics were deferred. The evaluation section of the problem statement covers this, and Adobe will share the criteria offline and in advance where possible.

Judges may inject their own signals during evaluation (for example, adding a new course or signal through the admin panel and checking whether the plan picks it up), and evaluation will test planning for beginner, intermediate and strong students within the personas and goals the team lists.


---

## Part 3. End-term submission guidelines (from `Adobe Endterm Submission Guidelines.pdf`)

### Inter IIT Tech Meet 15.0: End-Term Submission Guidelines

#### Adobe - Personalised Learning Buddy for Students

The End Evaluation for the Adobe Personalised Learning Buddy problem statement assesses the final product: the knowledge base, personalisation and adaptation, mastery evaluation, user experience, product thinking and engineering quality of your AI-powered learning buddy. All teams must submit their materials by 6 Dec.

### 1. Core deliverables

The End-Term submission must include a working prototype and a comprehensive report, along with the data, design and demo materials needed to evaluate them.

#### 1.1 Working Prototype

A docker-compose project that demonstrates the complete journey (Assess → Personalise → Learn → Practise → Adapt → Demonstrate Mastery) for at least two or three dissimilar student goals. The prototype must meet these requirements:

- **Single-command start:** `docker compose up` starts the complete system on linux/arm64 (evaluation hardware: 8 CPU cores, 32 GB RAM) within a few minutes, with no GPU and a total image size under 5 GB. Seed data and volumes together should stay around 2 GB (soft limit).
- **LiteLLM:** all LLM and embedding calls must go through the LiteLLM library, so the solution can run against any supported model provider without code changes. If your stack is not Python, run the LiteLLM proxy as a service in your docker-compose project and call it through its OpenAI-compatible API. Evaluation uses GPT 5.x models (minimum context window of 200K); tune and test on this family.
- **Embeddings:** use OpenAI text-embedding-3 (small or large) at 768 dimensions through LiteLLM; this is supported in the evaluation environment. Any other embedding model must be bundled in your Docker image (and counts toward the image size limit); no model is hosted separately. Embeddings can be built in advance.
- **No secrets:** the model, API key and endpoint are read from the environment variables `LLM_MODEL`, `LLM_API_KEY`, `LLM_API_BASE` (optional) and `EMBEDDING_MODEL` (only if embeddings are used), listed in a `.env.example` file. No model names, API keys or endpoints may be hard-coded in the code or image.
- **Seed data and reset:** seed data as plain files (CSV / JSON) in a known folder, loaded at startup, plus a reset command that restores the original state. Embeddings may be precomputed and shipped with the seed data, along with the scripts that generated them; nothing needs to be rebuilt from scratch at startup.
- **Data control:** an admin page or documented API to view and edit student profiles, scores and course data, plus a bundled database viewer (e.g. Adminer). Any edit must trigger re-processing so the buddy reflects it immediately.
- **New content:** a new course added through the admin page must be processed on its own (only that course is re-processed): tag it against your skill taxonomy and update the affected embeddings, graph links and plans. If it fits no existing skill or goal, the system must say so and either extend the taxonomy or mark it as unmapped; it must not fail silently.
- **No other network calls:** in the evaluation environment, no outbound calls except to the configured model provider (through LiteLLM).
- **Database:** must run locally as a container inside your docker-compose project. A hosted or online database is not allowed, because a call to it counts as an outbound call.
- **External data:** collect data from external sites during development, where the site's terms allow it, and ship it as static seed data with the source and an "as of" date.
- **Demonstrating adaptation:** simulate persona journeys. The Adapt feature should take simulated assessment scores and activity signals as input and show how the plan changes in response, for example the same persona's plan after a strong versus a weak mid-semester quiz.
- **README:** run steps, a short guide to where each kind of data lives, and the LLM model (and embedding model, if used) the solution was tuned and tested on. The same models must be the default values in `.env.example`.
- **Demo video:** a 3-5 minute video of the prototype.

#### 1.2 Data & Knowledge Base

The data collected (institute and open sources, with sources cited), the schema, how its accuracy and completeness were checked, the student profiles, and a summary of the student survey. This must cover:

- **Course catalogue:** course code, title, department, credits, semester offered, syllabus and learning objectives, prerequisites, skills, course type (core, elective, open / free elective) and mode (offline / online).
- **Academic rules:** credit limits per semester, CGPA or eligibility criteria for minors, prerequisite rules, and rules on earning credit through online courses (e.g. NPTEL / SWAYAM) where the institute allows it.
- **Learning resources:** lecture notes, course pages, and openly licensed external content such as NPTEL / SWAYAM, MIT OpenCourseWare and other Open Educational Resources.
- **Coverage:** one or two programmes (a programme is a degree plus a branch, e.g. B.Tech Mechanical) in depth (for example 20-40 courses, 100-300 modules or lessons, 20-30 skills, and 100+ exercises and assessment questions) rather than the whole institute superficially. The numbers are indicative, not minimums. Include open electives and minors from other departments that students of those branches can take.
- **Schema:** defined by your team. It should capture what the buddy needs to reason about prerequisites, eligibility and skill coverage.
- **Data quality:** data must be accurate, complete for the chosen programmes, consistent across sources, current for the semester, and traceable to its source. Check and document its quality.
- **Student profiles:** 50-100 or more profiles that cover the Appendix A personas of the problem statement plus any your survey surfaces. Vary year, branch, CGPA, completed courses, goals, available time and learning preferences, and include edge cases (backlogs, changing goals, interest that conflicts with evidence, students close to eligibility cut-offs). Cover a wider range of goals than the ones you demonstrate in depth. A student outside your chosen programmes may be given goal guidance only, with a clear statement of what the buddy cannot verify.

#### 1.2 Data & Knowledge Base (continued)

- **Data ethics:** use only publicly available institute information, openly licensed content, and data that students or the institute have consented to share. Survey responses must be anonymised, and no real student records (grades, personal details) may be used without permission.

#### 1.3 Product Experience

Teams must submit a design deliverable showing student onboarding, the diagnostic assessment experience, the personalised learning-plan interface, the learning and practice experience, progress and mastery visualisation, and the feedback experience. The design must also explain why the system recommends or changes content.

The experience should make personalisation useful and understandable rather than simply presenting AI-generated recommendations.

#### 1.4 Final Report

Teams must submit a concise document explaining the technical solution and product rationale. The report must explicitly cover all of the following aspects.

- The architecture description must cover the overall architecture, core models and data flow.
- Explain how the student profile is represented and updated from evidence, including the source of each item and how it is weighted by reliability. Describe how plans are generated and validated against all constraints.
- How each request in a conversation is handled.
- Document the memory design, including the profile, evidence history, plan versions and past decisions, together with context management.
- Explain which parts are handled by the LLM and which are computed deterministically, and how much context is passed to each call. The rule is that the LLM proposes and deterministic code validates; there is no fixed ratio. Deterministic: hard constraints (credits, prerequisites, offerings, eligibility, scheduling validity), mastery scoring and thresholds, and state and memory updates. LLM: conversation, explanations, question generation and understanding free text. Justify your split.

#### 1.4 Final Report (continued)

Describe the target users, the problem being solved and the survey findings, including personas and a prioritised requirements list with acceptance criteria. Explain the learning objectives, learning journey, personalisation strategy, how conflicting signals such as interest versus grades are weighed, and the mastery criteria. State the success metrics and evaluation process used to test whether the buddy works, and the key trade-offs between learning effectiveness, time, academic load and content complexity.

### 2. Required artifacts & file formats

All deliverables must be packaged into a password protected single ZIP archive named `<team_code>_endterm_submission.zip`. To prevent ambiguity, your ZIP file must contain exactly the following directory structure and file names:

| Required path / file name | Contents |
|---|---|
| `prototype/docker-compose.yml` | the docker-compose project that starts the complete system, with its source code and Dockerfile(s). |
| `prototype/.env.example` | the environment variables from Section 1.1, with the tested models as default values. No secrets. |
| `prototype/README.md` | run steps, where each kind of data lives, the reset command, and the LLM (and embedding) model used. |
| `prototype/seed_data/` | seed data as plain CSV / JSON files. Precomputed skills, embeddings and graph may be included, with the scripts that generated them. |
| `demo/<team_code>_demo.mp4` | the 3-5 minute demo video. |

#### 2. Artifacts & file formats (continued)

| Required path / file name | Contents |
|---|---|
| `data/knowledge_base/` | the collected course catalogue, academic rules and learning resources. |
| `data/schema.pdf` (or .md) | the knowledge base schema. |
| `data/sources.csv` | the sources of all collected data. |
| `data/data_quality_report.pdf` (or .md) | how the accuracy and completeness of the data were checked. |
| `data/student_profiles.csv` (or .json) | the 50-100 or more student profiles. |
| `data/survey_summary.pdf` | a summary of the student survey. |
| `product/<team_code>_ux_design.pdf` | your design of the student-facing experience. |
| `report/<team_code>_endterm_report.pdf` | your final report in PDF format. |

### 3. Submission process & logistics

- **Submission Portal:** All ZIP files must be uploaded via the official End Term Submission Link provided to your contingent.
- **Versioning:** Multiple submissions are allowed before the deadline. Only the latest uploaded version will be retained by the system and evaluated.
- **Auto-Submit:** At the exact deadline (6 Dec 11:59 PM), the portal will automatically lock and submit the last successfully uploaded version. Ensure your final intended version is uploaded well before the cutoff.
- **CRITICAL RULE:** The submission code, data, report, design files and demo video must NOT reveal the actual name of your IIT. You must strictly use your registered team name (IIT code as given: 0000). Any revelation of the IIT name will result in a strict penalty.

### 4. Evaluation criteria

Your submission will be evaluated as a complete product, not just on model accuracy, based on the following rubrics:

| Component | Weight | Assessment Focus |
|---|---|---|
| Data & Knowledge Base | 15% | Is the collected data accurate, complete for the chosen programmes, consistent, current and traceable to its source? Is the schema fit for reasoning about prerequisites, eligibility and skill coverage? |
| Personalisation | 15% | Does the plan reflect the student's skills, gaps, goal and preferences, weighing evidence by its reliability? Is it valid against all constraints and realistic for the semester calendar and weekly time? Does it recommend only courses that exist in the knowledge base, citing course codes? |
| Adaptation | 15% | Does the system appropriately change the plan over multiple semesters based on behaviour, goal changes, interest-evidence mismatch and student overrides (e.g. rejecting a recommended course), and explain the trade-offs? Does it say clearly when a request is not possible and offer the best valid option? Does it move the student toward the goal efficiently, without redundant content? |
| Mastery Evaluation | 15% | Can the system determine whether the target skill was acquired? Is the diagnostic short and adaptive, are generated questions and grading reliable, and is mastery based on tested evidence? |
| User Experience / Design | 15% | Is the experience intuitive, engaging, and understandable? Does the buddy handle multi-turn conversations, remember the student across sessions, answer side questions and return to the plan, and ask clarifying questions when a goal is vague? |
| Product Thinking | 15% | Is there a clear user problem, journey, and success measurement? |
| Engineering | 10% | Quality, latency, token cost, robustness (graceful handling of LLM timeouts and rate limits), consistent results on re-runs, long-term memory and context management, a sound LLM vs deterministic split, safe handling of off-topic requests and prompt injection, and scalability. |

### 5. Formatting & length requirements

- **Report Length:** The maximum report length for the End Term submission is 20 pages of main content. This limit does not include additional pages such as the title page, table of contents, or purely code-based appendices.
- **Demo Video:** The demo video must be between 3 and 5 minutes long.
- `docker compose up` must work with no arguments; ensure all parameters are set as defaults within your code files or read from the environment variables listed in `.env.example`.
