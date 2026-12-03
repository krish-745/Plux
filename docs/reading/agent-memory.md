# Reading list: agent memory and context engineering
_Compiled 2026-11-06. Each entry verified by opening the URL._

## Patterns to follow (synthesis)

1. Keep a small working set in every call: goal, constraints, current plan step, and the last few evidence items. Fetch everything else on demand. (sources: Anthropic context engineering; Chroma context rot)
2. Rewrite the goal and current plan near the end of the prompt each session, so the model attends to them. (sources: Manus context engineering)
3. Budget context per call: assemble sections from ranked sources with a hard token cap per section, and drop low-value items instead of appending everything. (sources: Anthropic context engineering; Breunig "How to fix your context")
4. Split student memory by type: semantic for the profile, episodic for the evidence history, procedural for tutoring rules and prompts. Give each its own schema. (sources: LangChain memory overview; CoALA)
5. Store memory outside the prompt as plain files or rows the student can read and edit, and load only what the current call needs. (sources: Anthropic memory tool; Manus; 12-factor agents factor 3)
6. Make summaries reversible: when you compress evidence or history, keep ids, timestamps and source pointers so the original can be reopened. (sources: Manus context engineering)
7. Never overwrite a fact or plan version silently. Mark old facts as superseded with a time, so the student can see what changed and why. (sources: Zep/Graphiti; Mem0)
8. Run consolidation (merging evidence, updating the profile, writing reflections) between sessions as a batch job, not inside a live tutoring turn. (sources: Sleep-time compute; Generative Agents)
9. When the student corrects a claim, remove or override the earlier wrong claim everywhere it is stored, so one error does not keep flowing into later prompts. (sources: Breunig "How long contexts fail"; Generative Agents)
10. Default to one linear agent with full traces. If a sub-agent is used, pass it the full relevant history, not a one-line summary. (sources: Cognition "Don't build multi-agents"; Anthropic "Building effective agents")
11. Start with direct LLM calls and plain code through LiteLLM before adding a memory framework, and add layers only when a measured need appears. (sources: Anthropic "Building effective agents")
12. Treat retrieved notes and tool output as untrusted input. Filter sensitive data before it enters the prompt, and never let one call combine private memory, untrusted content and outbound actions. (sources: Simon Willison "lethal trifecta"; 12-factor agents factor 3)

## Sources

### Anthropic — Effective context engineering for AI agents (2025)
https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents

**Takeaway:** Context is a limited resource with diminishing returns, so the aim is the smallest set of high-signal tokens. Covers compaction, structured note-taking outside the window, sub-agents that return condensed results, and just-in-time retrieval using lightweight references.

**Use when:** Designing the per-call context assembly and deciding what stays in the prompt versus in storage.


### Anthropic — Building effective agents (2024)
https://www.anthropic.com/engineering/building-effective-agents

**Takeaway:** Lays out the common workflow patterns (prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer) and separates them from fully autonomous agents. Recommends the simplest working solution and calling LLM APIs directly before adding a framework.

**Use when:** Choosing an architecture for a tutoring loop before adding memory machinery.


### Anthropic — Memory tool (2025)
https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool

**Takeaway:** Memory is a directory of files under a memory path that the model creates, reads, edits and deletes through client-side handlers, so the application owns storage and retention. The docs stress path-traversal checks, size caps, expiry of stale files, and removing sensitive data before it is written.

**Use when:** Implementing a file-style memory store and its security checks.


### Anthropic — Context editing (2025)
https://platform.claude.com/docs/en/build-with-claude/context-editing

**Takeaway:** Server-side edits remove old tool results or thinking blocks once the prompt passes a trigger, while the client keeps the full history. Clearing invalidates the prompt cache, so the docs suggest a minimum clear size so each clear is worth it.

**Use when:** Deciding when to prune tool output from long sessions, and weighing that against cache hits.


### Packer et al. — MemGPT: Towards LLMs as Operating Systems (2023)
https://arxiv.org/abs/2310.08560

**Takeaway:** Borrows the operating-system idea of paging: a small fast context holds what is needed now, and a larger external store holds the rest, moved in and out as needed. This lets an LLM work with content far larger than its window across long multi-session chats.

**Use when:** Designing tiers between in-prompt memory and external storage.


### Lin, Snell, Wang, Packer, Wooders, Stoica, Gonzalez — Sleep-time Compute: Beyond Inference Scaling at Test-time (2025)
https://arxiv.org/abs/2504.13171

**Takeaway:** The model reasons about a context before any question arrives, precomputing likely answers, which cuts test-time compute for a given accuracy. Sharing this offline work across related queries lowers cost per query, and the gain is largest when questions are predictable.

**Use when:** Deciding whether to move memory work (summaries, profile updates) out of the live turn.


### Sumers, Yao, Narasimhan, Griffiths — Cognitive Architectures for Language Agents (2023)
https://arxiv.org/abs/2309.02427

**Takeaway:** Proposes organizing a language agent around modular memory components, using cognitive architecture ideas as the vocabulary. The abstract frames memory as separate modules rather than one undifferentiated prompt.

**Use when:** Naming and separating memory modules in a design document.


### Lilian Weng — LLM Powered Autonomous Agents (2023)
https://lilianweng.github.io/posts/2023-06-23-agent/

**Takeaway:** Maps human memory to LLM parts: sensory memory to embeddings, short-term memory to in-context learning limited by the window, and long-term memory to an external vector store queried by approximate nearest-neighbor search. It is a short, widely cited primer.

**Use when:** Onboarding teammates to the basic memory vocabulary.


### Manus — Context Engineering for AI Agents: Lessons from Building Manus (2025)
https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus

**Takeaway:** Production lessons: keep the prompt prefix stable and the context append-only so the KV-cache stays valid, mask tools rather than removing them mid-task, use the file system as persistent memory with reversible compression, and have the agent rewrite a todo file so the goal stays in view.

**Use when:** Designing how the context is ordered and kept stable from call to call.


### Drew Breunig — How Long Contexts Fail (2025)
https://www.dbreunig.com/2025/06/22/how-contexts-fail-and-how-to-fix-them.html

**Takeaway:** Names four failure modes of long contexts: poisoning (a wrong fact keeps being reused), distraction (history crowds out new reasoning), confusion (irrelevant tools or text pull answers down), and clash (contradictory content derails the answer).

**Use when:** Diagnosing why a long tutoring session starts giving worse answers.


### Drew Breunig — How to Fix Your Context (2025)
https://www.dbreunig.com/2025/06/26/how-to-fix-your-context.html

**Takeaway:** Lists mitigations that pair with the failure modes: retrieval so only relevant information is added, tool loadout limited to what the task needs, context quarantine that isolates work in separate threads, pruning and summarization, and offloading notes to a scratchpad outside the prompt.

**Use when:** Choosing which fix to apply once a failure mode is spotted.


### Dex Horthy / HumanLayer — 12-Factor Agents, Factor 3: Own your context window (n.d.)
https://github.com/humanlayer/12-factor-agents/blob/main/content/factor-03-own-your-context-window.md

**Takeaway:** The context window is what determines output quality, so it should be designed rather than left to a default message schema. A custom event format can pack more information per token, and owning the format lets you filter sensitive data and hide resolved errors.

**Use when:** Deciding whether to use standard chat messages or a custom format for memory injection.


### Mem0 team — Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory (2025)
https://arxiv.org/abs/2504.19413

**Takeaway:** Extracts salient facts from conversations, consolidates them with existing memories, and retrieves them later, with a graph variant for relationships. The authors report large token-cost and latency savings against full-context prompting on the LOCOMO benchmark; these are self-reported.

**Use when:** Designing an extract-consolidate-retrieve pipeline for user memory.


### Rasmussen et al. — Zep: A Temporal Knowledge Graph Architecture for Agent Memory (2025)
https://arxiv.org/abs/2501.13956

**Takeaway:** Zep's Graphiti engine builds a temporally aware knowledge graph that merges conversation data with structured business data and tracks how relationships change over time. The abstract does not spell out how facts are invalidated, so that detail needs the full paper.

**Use when:** Deciding whether facts need time-aware history rather than a flat list.


### Park et al. — Generative Agents: Interactive Simulacra of Human Behavior (2023)
https://arxiv.org/abs/2304.03442

**Takeaway:** Stores a full natural-language memory stream of experiences, retrieves from it to plan, and periodically synthesizes higher-level reflections from accumulated memories. The abstract does not give the retrieval scoring, so that detail needs the full paper.

**Use when:** Designing periodic reflection over an evidence log.


### Simon Willison — The lethal trifecta for AI agents (2025)
https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/

**Takeaway:** An agent is most at risk when it has access to private data, reads untrusted content, and can communicate externally, because hidden instructions in the content can make it leak data. Guardrails alone are not reliable, so the advice is to avoid having all three capabilities together.

**Use when:** Reviewing any feature that puts retrieved content into a prompt alongside private student data.


### Chroma — Context Rot: How Increasing Input Tokens Impacts LLM Performance (2025)
https://www.trychroma.com/research/context-rot

**Takeaway:** Across 18 models, reliability drops as input grows, even on simple tasks. The drop is steeper when the question and the relevant passage are less similar, and distracting content makes it worse.

**Use when:** Setting a token ceiling for per-call context.


### Walden Yan / Cognition — Don't Build Multi-Agents (2025)
https://cognition.com/blog/dont-build-multi-agents

**Takeaway:** Multi-agent setups fail when sub-agents act on different assumptions and do not see the full trace. Sharing full agent traces and keeping a single linear agent is the more reliable default, with compression for very long tasks.

**Use when:** Deciding whether to split tutoring into several agents.


## Added 2026-11-16 (frontier check; each URL opened)

### Khan Academy — How Khan Academy Is Building a Better AI Tutor (May 2026)
https://blog.khanacademy.org/?p=21314

**Takeaway:** Company A/B tests on Khanmigo. A summary of recent performance raised next-item correctness by 3.4% (608k threads), and surfacing unmastered prerequisites raised it by 2.7% (1.36M threads). The raw conversation log alone gave no measurable gain. Giving away the answer was a guardrail on every test.

**Use when:** Deciding what learner state goes into a tutor prompt. Use a digest built by code, not raw history.

### Wu et al. — LongMemEval (ICLR 2025)
https://arxiv.org/abs/2410.10813

**Takeaway:** Tests five memory abilities (extraction, multi-session, temporal, knowledge update, abstention). GPT-4o falls from 0.870 with only the needed evidence to 0.606 with the full history. Fact-augmented retrieval keys add 9.4% recall and 5.4% accuracy.

**Use when:** Designing episodic retrieval and the memory eval's probe types.

### Hu et al. — MemoryAgentBench (ICLR 2026)
https://arxiv.org/abs/2507.05257

**Takeaway:** BM25 RAG is about level with a long-context baseline and ahead of Mem0, Zep and MemGPT overall. Selective forgetting (fact updates) is weak for every system. Results were read through a summary, so check the table before quoting.

**Use when:** Arguing for plain full-text retrieval before a memory framework.

### Zhang et al. — Agentic Context Engineering (ACE) (2025)
https://arxiv.org/abs/2510.04618

**Takeaway:** When an LLM rewrites the whole context, it can collapse: 18,282 to 122 tokens, and accuracy from 66.7 to 57.1. ACE grows a playbook of itemised bullets through deltas that non-LLM code merges, and removes duplicates by embedding similarity.

**Use when:** Designing summaries, profile updates or a per-student playbook. Never re-summarise a summary.

### JetBrains Research and TUM — The Complexity Trap (2025)
https://arxiv.org/abs/2508.21433

**Takeaway:** For SWE-bench agents, masking old tool observations solved about as many tasks as LLM summarisation and cost 41-57% less in most setups. The setting is tool output, not chat turns.

**Use when:** Pruning old retrieved chunks and tool results from long sessions.

### Kasneci and Kasneci — EduFrameTrap (2026); Arvin — "Check My Work?" (2025)
https://arxiv.org/abs/2605.14604 and https://arxiv.org/abs/2506.10297

**Takeaway:** Tutors back down from a correct answer about 14% of the time when a student pushes back. A student's suggested answer moves accuracy by up to 15 points in either direction, and more in smaller models.

**Use when:** Building the grading call and the tutor's red-team set. Keep student claims out of correctness checks.

### Letta — Memory blocks (docs, 2025)
https://docs.letta.com/guides/agents/memory-blocks

**Takeaway:** Labelled, size-capped blocks that are always in context, with a `read_only` flag.

**Use when:** Designing the pinned profile block and the rule for student-locked memories.

### Zep — Graphiti (README)
https://github.com/getzep/graphiti

**Takeaway:** Superseded facts are marked invalid with times rather than deleted. Backends are Neo4j, FalkorDB or Neptune, so copy the columns, not the dependency.

**Use when:** Adding supersession columns to memory and evidence rows.

### LiteLLM — Prompt caching, token usage, JSON mode (docs)
https://docs.litellm.ai/docs/completion/prompt_caching

**Takeaway:** Cache hits happen at the provider and only above each provider's minimum prefix length (1,024 tokens for OpenAI and Azure, 2,048 or more for Gemini). LiteLLM reports them as `prompt_tokens_details.cached_tokens` and the cost in `_hidden_params["response_cost"]`.

**Use when:** Ordering prompt parts and logging tokens and cost per call.

## Tensions and open questions

- **Completeness versus budget:** Personalization improves when more of the student's history is included, but context-rot results say longer inputs degrade answers. The right per-call cap for us is not settled by these sources and needs tests on tutoring sessions.
- **Simple files or rows versus temporal graphs:** Zep-style graphs handle changed facts well but add infrastructure. The docker-only constraint favors a simple store, and it is unclear when a flat, versioned store stops being enough.
- **Cost of consolidation:** Sleep-time and Mem0-style consolidation add LLM calls through LiteLLM. Benchmark gains do not show whether they pay off for sparse, short student sessions.
- **Student edits versus agent writes:** The sources cover how agents store memory, but not how to reconcile a student's manual edit with a later automatic update. This needs a versioning and conflict rule designed by the team.
- **Provider-specific features:** Anthropic's memory tool and context editing are Claude-specific. A LiteLLM setup spans providers, so the team has to decide whether to reimplement these behaviors in its own code.
