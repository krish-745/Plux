# Data Architecture Requirements

## 1. Skill Ontology & Prerequisite Knowledge Graph (`ontology.json`)
We require a dictionary mapping broad "macro-skills" (used for UI rollups) to specific, atomic "micro-skills" (used for backend mathematical tracking). 

**Required JSON Structure:**
```json
{
  "macro_calculus_linalg": ["micro_diff_calculus", "micro_integral_calculus", "micro_vector_spaces", "micro_matrix_algebra"],
  "macro_programming": ["micro_c_syntax", "micro_control_flow", "micro_functions_arrays", "micro_pointers"],
  "macro_prob_ode": ["micro_prob_distributions", "micro_statistics", "micro_odes"],
  "macro_data_structures": ["micro_linear_ds", "micro_trees", "micro_graphs_mst"],
  "macro_algorithms": ["micro_complexity_analysis", "micro_greedy_graphs", "micro_dynamic_programming"]
}
```

## 2. Course Module Definitions (`modules.json`)
Every course module must be defined as a node in our DAG. The node must explicitly declare the macro-skills it belongs to, the micro-skills it teaches, and the prerequisite micro-skills required to unlock it.

**Required JSON Structure:**
```json
{
  "node_id": "MAX03_M1",
  "course_id": "MAX03",
  "course_type": "Core",
  "course_name": "Design and Analysis of Algorithms",
  "credits": 4,
  "module_sequence": 1,
  "module_name": "Model of Computations and Complexity Analysis",
  "teaches_macro": ["macro_algorithms"],
  "teaches_micro": ["micro_computation_models", "micro_complexity_analysis"],
  "requires_micro": ["micro_discrete_math"]
}
```

## 3. Assessment to Skill Mapping
**Core Requirement:** Every single question in quizzes, assignments, and exercises must be mapped to skills from the Ontology. The backend cannot calculate mastery without this explicit link.

**Required JSON Structure:**
```json
{
  "question_id": "q_algo_m1_01",
  "parent_node_id": "MAX03_M1",
  "question_type": "continuous_grading",
  "tested_micro_skills": [
    "micro_complexity_analysis"
  ],
  "difficulty_weight": 0.85
}
```