# Reading list: learning science and AI tutoring
_Compiled 2026-11-06. Each entry verified by opening the URL._

## Patterns to follow (synthesis)

1. Diagnose before you teach. Start each goal with a short adaptive check that estimates what the learner already knows, and use the result to pick the first practice items. (sources: Wainer et al. CAT primer; Bloom 1984; Settles & Meeder 2016)
2. Make the learner retrieve, not reread. Practice should be answer-first recall, and rereading or highlighting should not count as evidence of mastery. (sources: Roediger & Karpicke 2006; Matuschak "How to write good prompts"; Matuschak "Why books don't work")
3. Schedule review from a forgetting model, not a fixed calendar. Estimate each skill's half-life from practice history and move reviews to when recall is about to slip. (sources: Settles & Meeder 2016; Duolingo HLR blog 2016; Ilídio et al. 2026)
4. Give hints and questions, not finished answers, by default. Make the tutor ask what the learner thinks, check reasoning, and point at the next step. (sources: Khanmigo prompt-engineering post; Anthropic Claude for Education; OpenAI study mode; Mollick and Mollick 2023)
5. Build guardrails into the tutor, because an unguarded AI helps the learner look better during practice without helping them learn. (sources: Bastani et al. PNAS 2025; Kestin & Miller Sci Rep 2025)
6. Judge the tutor by what students can do later without it. Use a delayed test and a no-AI test, and treat in-session scores as a weak signal. (sources: Bastani et al. PNAS 2025; Google Learn Your Way 2025; Kestin & Miller Sci Rep 2025)
7. Keep the interface load low and the content tied to the learner's goal. Remove decoration and extra steps, and pick examples from the learner's own goals. (sources: Sweller cognitive load theory, Wikipedia summary; Google Learn Your Way 2025; Matuschak "How might we learn?" 2024)
8. Set difficulty on purpose: hard enough to force retrieval, not so hard that it causes a failure spiral. (sources: Bjork desirable difficulties, UCLA faculty page; Sweller cognitive load theory, Wikipedia summary)
9. Mark mastery from evidence on tested items, not from time spent or lessons completed. (sources: Bloom 1984 mastery learning, Wikipedia summary; Wainer et al. CAT primer; Kestin & Miller Sci Rep 2025)
10. Write prompts as small, precise tasks, and write many of them. Each prompt should test one fact or one step, so the review set can be scheduled and graded separately. (sources: Matuschak "How to write good prompts"; Matuschak & Nielsen "How can we develop transformative tools for thought?" 2019)

## Sources

### Andy Matuschak — Why books don't work (2019)
https://andymatuschak.org/books/

**Takeaway:** Matuschak argues that books, like lectures, rest on an unstated model in which readers absorb knowledge just by reading the sentences. That leaves the hard work of self-monitoring to the reader, which only a skilled minority manage well. He proposes new media designed around how people actually learn, such as built-in spaced repetition.

**Use when:** Explaining why to build practice into the flow instead of relying on explanations alone.


### Andy Matuschak — How to write good prompts: using spaced repetition to create understanding (2020)
https://andymatuschak.org/prompts/

**Takeaway:** Prompts are the task design of a spaced repetition system, so weak prompts lead to weak learning. Good prompts are focused, precise, consistent, tractable, and effortful. The essay shows breaking a topic into many small prompts instead of a few broad ones.

**Use when:** Writing or reviewing the question bank for a skill.


### Andy Matuschak — How might we learn? (2024)
https://andymatuschak.org/hmwl/

**Takeaway:** Matuschak argues that learning works best when purposeful doing is combined with the explicit guidance cognitive psychology shows learners need. He suggests AI could weave context-grounded scaffolding into real projects, with spaced practice to make knowledge last. He argues such tools should serve the learner's own goals, not steer them toward a fixed curriculum.

**Use when:** Deciding how much to follow the learner's goal versus a preset path.


### Andy Matuschak and Michael Nielsen — How can we develop transformative tools for thought? (2019)
https://numinous.productions/ttft

**Takeaway:** The essay argues that computers have not yet delivered the transformative tools for thought early pioneers imagined. It uses Quantum Country, a prototype "mnemonic medium" that embeds spaced-repetition questions in an essay, as the worked example. It argues that building such tools takes deep subject insight plus fast iterative making.

**Use when:** Making the case for embedding practice into explanatory content.


### Hamsa Bastani, Osbert Bastani, Alp Sungu, Haosen Ge, Özge Kabakcı, Rei Mariman — Generative AI without guardrails can harm learning: Evidence from high school mathematics (2025)
https://econpapers.repec.org/RePEc:nas:journl:v:122:y:2025:p:e2422633122

**Takeaway:** In a field experiment with nearly 1,000 high school math students, unrestricted GPT-4 raised practice performance but left students worse off than peers who never had access once it was removed. A tutor with safeguards that protected learning largely removed that harm. The authors read this as students using the unguarded model as a crutch.

**Use when:** Arguing for guardrails, or defending hint-only practice to a skeptical stakeholder.


### Greg Kestin, Kelly Miller, Anna Klales, Timothy Milbourne, Gregorio Ponti — AI tutoring outperforms in-class active learning: an RCT introducing a novel research-based design in an authentic educational setting (2025)
https://pmc.ncbi.nlm.nih.gov/articles/PMC12179260/

**Takeaway:** In a randomized crossover trial with 194 Harvard physics students, a custom AI tutor produced stronger post-test scores than an in-class active learning lesson. Students also finished faster (median 49 minutes against the 60 minutes assumed for class) and reported more engagement and motivation. The design was short, the test was immediate, and the authors say the tutor should not replace in-person teaching.

**Use when:** Showing that a well-designed AI tutor can beat a strong baseline, not just a no-tutor control.


### Khan Academy (Daniel de Angulo) — Khan Academy's 7-step approach to prompt engineering for Khanmigo (2023, updated 2025)
https://blog.khanacademy.org/khan-academys-7-step-approach-to-prompt-engineering-for-khanmigo

**Takeaway:** Khanmigo is designed to model the qualities of an effective human tutor, grounded in learning science. The post describes adapting to each learner using course and interest data, and keeping a tone that is encouraging but brings students back when they drift. The team tests prompts against varied learner personas and refines them from user feedback.

**Use when:** Designing a tutor persona and a prompt-testing process.


### Google Research (Gal Elidan, Yael Haramaty) — Learn Your Way: Reimagining textbooks with generative AI (2025)
https://research.google/blog/learn-your-way-reimagining-textbooks-with-generative-ai/

**Takeaway:** Learn Your Way rewrites a textbook for a learner's reading level and interests, then generates several formats, including text with embedded questions and quizzes. In a randomized study of 60 students aged 15 to 18, it scored 9% higher on an immediate test and 11% higher on a test 3 to 5 days later than a standard PDF reader. The result is a small, delayed-retention signal worth reading closely.

**Use when:** Looking for a worked example of personalization that is tested on retention, not just engagement.


### Anthropic — Introducing Claude for Education (2025)
https://www.anthropic.com/news/introducing-claude-for-education

**Takeaway:** Learning mode steers students toward their own reasoning rather than supplying answers. It asks guiding questions, uses Socratic questioning, and points to the core principles behind a problem. The page presents this as a product behavior, with no published outcome study linked.

**Use when:** Comparing how commercial tutors implement hint-first behavior.


### OpenAI study mode, as covered by Maginative (2025)
https://www.maginative.com/article/openai-launches-study-mode-for-chatgpt/

Note: the OpenAI announcement page itself returned HTTP 403, so this entry cites the Maginative news article, which opened and matches the title.

**Takeaway:** Study mode asks guiding questions, breaks material into smaller steps, and includes quizzes to check understanding instead of giving complete solutions. Users can toggle it on or off during a conversation. The launch is a product feature with no outcome study in the article.

**Use when:** Benchmarking how a general-purpose assistant handles hint-first study.


### Burr Settles and Brendan Meeder — A Trainable Spaced Repetition Model for Language Learning (2016)
https://aclanthology.org/P16-1174/

**Takeaway:** The paper introduces half-life regression, a trainable spaced repetition model that combines a memory-decay model with machine learning. It is fit to Duolingo practice data. It is the base model that later Duolingo work builds on.

**Use when:** Choosing a forgetting model for review scheduling.


### Duolingo — How we learn how you learn (2016)
https://blog.duolingo.com/how-we-learn-how-you-learn

**Takeaway:** The post explains that the model predicts each word's half-life in memory from the learner's practice history. Correct answers lengthen the predicted half-life, and mistakes shorten it. In the paper's tests, half-life regression had the lowest prediction error of the methods compared, including the Leitner system Duolingo used first.

**Use when:** Explaining to a non-specialist why review timing should depend on the learner's own history.


### Ilídio et al. — Revisiting Half-Life Regression for Explainable and Personalized Spaced Repetition in Duolingo (2026)
https://proceedings.mlr.press/v339/ilidio26a.html

**Takeaway:** The authors extend half-life regression with learner, item, and context features, plus a mixed-effects variant whose estimates feed a random forest. It beats the original model on several predictive metrics. SHAP analysis suggests the gains come from item difficulty and learner ability terms, which keeps the model explainable.

**Use when:** Deciding whether a review model needs learner-level or item-level terms, and how to explain it to a learner.


### Henry L. Roediger and Jeffrey D. Karpicke — Test-Enhanced Learning: Taking Memory Tests Improves Long-Term Retention (2006)
https://www.psychologicalscience.org/journals/psychological-science/j.1467-9280.2006.01693.x/

**Takeaway:** Students who took free-recall tests remembered more after a delay than students who restudied the same material for the same time. Restudying looked better on an immediate test, but the pattern reversed by two days and one week. The authors frame testing as a way to improve learning, not just to measure it.

**Use when:** Justifying retrieval practice to stakeholders who expect review and rereading to be enough.


### Ethan Mollick and Lilach Mollick — Assigning AI: Seven Approaches for Students, with Prompts (2023)
https://arxiv.org/abs/2306.10052

**Takeaway:** The paper sets out seven ways to use AI with students: AI as tutor, coach, mentor, teammate, tool, simulator, and student. For each it gives the theory, example prompts, benefits, and risks. It is written for teachers designing classroom use.

**Use when:** Designing an assistant's roles, such as tutor versus coach versus simulator.


### Howard Wainer et al. — Computerized Adaptive Testing: A Primer, 2nd edition (2000)
https://www.routledge.com/Computerized-Adaptive-Testing-A-Primer/Wainer-Dorans-Flaugher-Green-Mislevy/p/book/9781410605931

**Takeaway:** This is the standard introduction to computerized adaptive testing, covering the technology, item selection, and scoring from item response theory. It is written so newcomers can follow it and includes an item-pool chapter. It is a book, so it is priced for libraries, and the reading is not free.

**Use when:** Building the adaptive diagnostic, including how items are chosen and how ability is estimated.


### Benjamin S. Bloom — The 2 Sigma Problem (1984)
https://en.wikipedia.org/wiki/Bloom%27s_2_sigma_problem

Note: this entry cites Bloom's 1984 paper in Educational Researcher. The Wikipedia article opened and matches the topic. The primary PDF was not readable as text, so the claims here come from the article and should be checked against the paper.

**Takeaway:** Bloom reports that students tutored one-to-one with mastery learning scored about two standard deviations above a conventional class. He treats that gap as a benchmark for group methods to approach. Later studies find mastery-learning effects smaller than Bloom's, so the 2-sigma figure is an upper-bound benchmark, not a settled value.

**Use when:** Setting a target effect size, or explaining why the tutor is valuable at scale.


### Elizabeth Ligon Bjork (UCLA) — Desirable difficulties, faculty research page (ongoing)
https://www.psych.ucla.edu/faculty/page/ebjork

Note: the research page is a faculty profile, not a paper. The Bjork lab's 2020 PDF was not readable as text, so this entry relies on the profile.

**Takeaway:** Bjork's research asks how to use desirable difficulties, such as testing and especially multiple-choice testing, to improve learning. The profile says the work examines whether testing strengthens both the tested material and related information. The difficulty must be the useful kind, since many difficulties only slow learning.

**Use when:** Choosing which difficulties to add to practice and which to remove.


### Sweller, cognitive load theory — Cognitive load, Wikipedia summary (1988 and 1998 papers)
https://en.wikipedia.org/wiki/Cognitive_load

Note: this is an encyclopedia entry that cites Sweller's 1988 paper and the 1998 review by Sweller, van Merriënboer, and Paas. The primary papers were not readable here, so check them before citing.

**Takeaway:** Cognitive load theory holds that working memory is limited, so instructional design should cut extraneous load and build schemas. The theory separates intrinsic, germane, and extraneous load. Designers should spend the learner's effort on schema building, not on confusing layout.

**Use when:** Reviewing a lesson or tutor screen for clutter and unnecessary steps.


## Tensions and open questions

- Bastani et al. found harm from unguarded AI, while Kestin & Miller found gains from a custom tutor. The difference seems to be design (guardrails and active tasks) and measurement (immediate versus delayed tests), so Plux's claims should be tested on both.
- Immediate post-tests dominate. Kestin & Miller do not report a delayed test, and Learn Your Way's retention gain is only 3 to 5 days. How long do gains last for our learners?
- Vendor modes (Anthropic learning mode, OpenAI study mode, Khanmigo) describe hint-first behavior but link to no published outcome study in our reading. We cannot yet say how much they help.
- Bloom's 2-sigma figure is an upper-bound benchmark that later studies do not fully reproduce. What effect size should we promise, if any?
- Several core sources were not verifiable in this pass and should be added once accessible: Corbett & Anderson's knowledge tracing paper (1995, Springer), Brown, Roediger & McDaniel's "Make It Stick" (2014), and the primary Bloom and Sweller papers.
