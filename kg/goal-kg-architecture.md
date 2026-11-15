# Goal knowledge graphs: architecture

Draft, 2026-11-14 (tech-1). Updated 2026-11-15 to match what is built and loaded. It follows the v3 plan: SDE and AI live in the CSE graph, one shared pool of skills, an `origin` column on every node except skills and goals, and Founder and Design as separate graphs.

What changed on 2026-11-15:
- The CSE course files were reshaped into L1 course, L2 topic and L3 skill (D018). Skill ids were kept, except for 4 folds.
- External skills now come from `External Scrapped Data/Skill Map.xlsx`, not from model drafts. Each sheet row is an L1, an L2 and its list of L3s.
- Founder and Design are built and loaded, from the "Product-Founder" and "Designer" sheets.
- There are no external questions. Exercism problems became `practice` resources.
- Additions: `same_as` edges for duplicate skills, "pick n" groups on goals, the levels view and a `graph` column so several graphs share one database.

## 1. The graphs and where they live

```mermaid
flowchart LR
    subgraph EXT["External Scrapped Data (gitignored)"]
        SM[Skill Map.xlsx<br/>L1, L2, L3 per goal]
        M[manifest.jsonl<br/>74,299 files]
        I[items.d<br/>245 courses and books]
        L[links<br/>1,870 links and videos]
        SE[StackExchange posts<br/>59,558]
    end

    subgraph CS["kg/cs: the tech graph"]
        CSE["cse/, aids/, common/<br/>internal courses<br/>(L1 course, L2 topic, L3 skill: D018)"]
        X["ext/<br/>Skill Map skills (SDE, AI sheets),<br/>external courses and files"]
        G1((goal_software_engineer))
        G2((goal_ai_engineer))
    end

    subgraph ME["kg/me"]
        MEC["me/, common/<br/>internal courses"]
    end

    subgraph FD["Standalone graphs"]
        F["kg/founder<br/>Product-Founder sheet<br/>goal_founder + skills + files"]
        D["kg/design<br/>Designer sheet<br/>goal_designer + skills + files"]
    end

    SM --> X
    SM --> F
    SM --> D
    M --> X
    I --> X
    L --> X
    SE --> X
    M --> F
    M --> D

    PG[("Postgres, one schema<br/>kg_nodes.graph: cs, founder, design")]
    PG2[("ME: its own database")]
    CS --> PG
    F --> PG
    D --> PG
    ME --> PG2

    MEC -. "an ME student's plan reads<br/>SDE and AI skills from kg/cs" .-> G1
```

- `kg/cs` holds SDE and AI. External material goes in `kg/cs/ext/`.
- The CSE course files changed shape under D018, but their skill ids did not.
- Founder and Design are standalone and link to nothing outside themselves. Six L3s sit in both sheets ("The Mom Test" and others). They have matching ids (`fnd_the_mom_test`, `des_the_mom_test`) but stay two nodes.
- Design also reads 18F Guides, the GOV.UK Service Manual and Open Practice Library. These are shared with cs and founder (`DESIGN_ALSO` in `pipeline/ext_prep.py`).
- cs, founder and design load into one Postgres schema, side by side.
  - `kg_nodes.graph` (migration 007) records which graph loaded each node.
  - A graph's `--reset` and seed export touch only its own nodes.
  - Ids never collide: external skill ids start with `x_`, `fnd_` or `des_`.
- ME needs its own database: its common courses share ids with cs.
- Each graph has one seed file, `kg/<graph>/seed/kg.seed.gz`.

## 2. Node kinds and edge types

```mermaid
flowchart TB
    GOAL((goal<br/>no origin))
    SKILL([skill = L3<br/>no origin])
    TOPIC[topic = L2<br/>origin: internal or external]
    AREA[area = external L1<br/>origin: external]
    COURSE[course = internal L1, or an<br/>external course or book]
    FILE[resource<br/>origin: external<br/>role: teach, practice, video,<br/>discussion or platform]
    NOTE[note<br/>origin: internal]
    QUESTION[question, stem<br/>origin: internal]

    GOAL -- "needs (w = importance)" --> SKILL
    SKILL -- "requires" --> SKILL
    SKILL -- "same_as" --> SKILL
    SKILL -- part_of --> TOPIC
    TOPIC -- part_of --> COURSE
    TOPIC -- part_of --> AREA
    FILE -- "covers (w)" --> SKILL
    NOTE -- "covers (w)" --> SKILL
    QUESTION -- "tests (w)" --> SKILL
    QUESTION -- derived_from --> QUESTION
    FILE -- part_of --> COURSE
```

| Node | origin | What it is |
| --- | --- | --- |
| goal | none | SDE and AI (in `kg/cs`); Founder and Designer (each in its own graph) |
| skill | none | an L3: something small, learnable in 1–2 hours. Internal and Skill Map skills are the same kind |
| topic | internal or external | an L2: a top-level topic of a CSE course, or a Skill Map L2. Nested CSE groups stay topics under it |
| area | external | a Skill Map L1, such as "HLD / System Design". Stored as a course-shaped file, loaded as an area |
| course | internal or external | an institute course (internal L1), or an external course or book (MIT 6.006) that holds resources |
| resource | external | one lecture note, chapter, problem set, video, post or platform. Carries `role`, `ord`, `licence` and `url` |
| note | internal | the CSE course notes |
| question, stem | internal | past-paper, tutorial, assignment and derived questions. There are no external questions |

| Edge | From → to | Weight |
| --- | --- | --- |
| `needs` | goal → skill | importance: 1.0 core, 0.7 support, 0.4 useful or Deeper, 0.2 optional. A goal link can belong to a "pick n" group (below) |
| `requires` | skill → skill | none (prerequisite) |
| `part_of` | skill → topic → course or area; resource → course | skill → topic weight: share of past-paper marks |
| `covers` | resource or note → skill | how much of it is about this skill (at most 4 skills, summing to at most 1) |
| `tests` | question → skill | how much of the question is on this skill |
| `same_as` | duplicate skill → canonical skill | none. 40 groups in `kg/cs/skill_same.json` |
| `derived_from` | question → question | none (a generated variant and its source) |

Loaded on 2026-11-15:

| Graph | Skills | Resources | needs | covers |
| --- | --- | --- | --- | --- |
| cs | 2,194 | 8,183 | 2,728 | 15,557 |
| founder | 69 | 179 | 69 | 288 |
| design | 71 | 98 | 71 | 156 |

**"Pick n" groups.** Some L2s hold alternatives, not a list where every item is compulsory: a backend needs one framework, not Node, Django and Spring together. A goal stores these as `"groups": {group id: n}`, and each member link carries `"group"`. The list is `GROUPS` in `pipeline/skillmap.py`. The groups live only in `goals.json`, not in Postgres, because `kg_edges` has no column for them yet.

**Levels view (D018).** `kg/cs/<programme>/out/levels.json` shows each internal course as L1 course, L2 topic and L3 micro-topic. CSE has 390 L2s, and 94% of them hold 3 to 8 L3s. The build fails when one L2 needs another L2 in the same course in a loop. Storage stays a tree of any depth.

## 3. Example: one skill with internal and external material

```mermaid
flowchart LR
    G((goal_software_engineer))
    S([Binary search trees])
    R([Recursion])

    subgraph INT["origin = internal"]
        IC[L1 course: Data Structures]
        IT[L2 topic: Trees]
        IN[Course note: BST insert and delete]
        IQ[Past-paper question on BST deletion]
    end

    subgraph EXTN["origin = external"]
        EC[MIT 6.006 Introduction to Algorithms]
        EF1[Lecture 5 notes<br/>role: teach]
        EF2[Problem set 3<br/>role: practice<br/>solution attached]
        EF3[Lecture 5 video<br/>role: video<br/>transcript = summary]
        EF4[StackExchange post<br/>role: discussion]
        EF5[LeetCode<br/>role: platform]
    end

    G -- "needs 1.0" --> S
    S -- requires --> R
    S -- part_of --> IT
    IT -- part_of --> IC
    IN -- "covers 0.8" --> S
    IQ -- "tests 1.0" --> S
    EF1 -- "covers 0.6" --> S
    EF2 -- "covers 0.5" --> S
    EF3 -- "covers 0.6" --> S
    EF4 -- "covers 1.0" --> S
    EF5 -- "covers 0.3" --> S
    EF1 -- part_of --> EC
    EF2 -- part_of --> EC
    EF3 -- part_of --> EC
```

## 4. Example: a Skill Map L2 that mixes new and CSE skills

```mermaid
flowchart LR
    G((goal_software_engineer))
    A[HLD / System Design<br/>area = L1, external]
    T[Message Queues<br/>topic = L2, external]
    S([Pub/sub<br/>new skill, x_pub_sub])
    K([Kafka<br/>existing CSE skill, ref'd])
    Q([RabbitMQ<br/>new skill])
    F[system-design-primer page<br/>role: teach, external]

    G -- "needs 0.4" --> S
    G -- "needs 0.7, group: pick 1" --> K
    G -- "needs 0.4, group: pick 1" --> Q
    S -- part_of --> T
    K -- part_of --> T
    Q -- part_of --> T
    T -- part_of --> A
    F -- "covers 0.7" --> S
```

- An L3 whose name matches exactly one CSE skill, by name or alias, is not copied. The sheet refs the CSE skill (`{"ref": "kafka"}`), so it is proven once.
- Kafka and RabbitMQ form a "pick 1" group on the SDE goal.
- A new skill can `require` an existing CSE skill, because both are in the same pool.

## 5. How a file gets linked (the pipeline)

```mermaid
flowchart TB
    S0[Skill Map.xlsx] --> S1[skillmap.py --apply:<br/>L1 file, L2 topic, L3 skill;<br/>an L3 named like a CSE skill refs it]
    S1 --> S2[Goal links from the sheet:<br/>cards 1.0 / 0.7 / 0.4, defaults 0.4,<br/>pick-n groups]
    A[Manifest, links and items] --> B[ext_prep.py, no model:<br/>drop junk and duplicates, set role,<br/>pair solutions and transcripts, route to graphs]
    B --> C{Haiku batch: does the file<br/>match a skill in the list?}
    S1 --> C
    C -- yes --> D[covers edge, up to 4 skills]
    C -- no --> E[missing: logged in work/,<br/>no new skill made]
    C -- junk --> X[dropped]
    D --> J[kg/build.py --load --reset --export-seed]
    S2 --> J
    J --> K[Coverage and gap reports]
```

- StackExchange posts take a short path. A model maps each tag to a skill once, and only the top 10 answered posts per skill are kept.
- Rerun `skillmap.py --apply` after `ext_apply.py` or `apply_goals.py`. Both write from `work/` and bring old skill ids back.

## 6. How the planner reads it

```mermaid
sequenceDiagram
    participant P as Planner
    participant DB as Postgres
    P->>DB: skills that goal_software_engineer needs, by importance
    Note over P: a pick-n group (goals.json):<br/>the student chooses n of its options
    P->>DB: prerequisites of those skills (requires, recursive)
    P->>DB: proof the student already has, per skill (any skill in its same_as group counts)
    Note over P: skip the skills already proven
    P->>DB: files, notes and questions covering each skill left (kg_skill_material)
    Note over P: filter on origin and role:<br/>CS student: internal notes first, then external<br/>non-CS student: external, plus CS electives they can take
    P-->>P: plan = ordered skills, each with something to read, practise and test
```

## 7. Open

- **Thin coverage:**
  - Founder: 15 of 69 L3s have no file.
  - Design: 31 of 71 L3s have no file, mostly visual design (Seeing) and Laws of UX. The corpus barely covers them.
- **Missing questions:**
  - Founder and Design have no questions.
  - 938 CSE L3s have none either.
- **Groups not in Postgres:** "pick n" groups need a column or table before the planner can read them from the database.
