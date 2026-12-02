# Synthetic profile coverage receipt

**Status: FAIL** — 142 visible profiles, 142 marked synthetic; 68 profile-covered requirements, 1 elsewhere, 3 GAP.

Combined profile-file SHA-256: `e3207cba63cf8c5f5b6ca8640f5d34115681219fdf82e606cc352d6ccd18c2f1`.

Coverage uses visible fields only. It reads the four visible v1/cohort150 directories and `edge/profiles/`; it does not read hidden answer keys or held-out paths. `COVERED` rows list every matching profile ID in the JSON receipt.

| Requirement | Status | Count | Sample profile IDs / evidence | Source |
| --- | --- | ---: | --- | --- |
| Appendix A: non-CS student switching to software (`appendix_chemical_switcher`) | COVERED | 8 | C018, S004, S1024, T01, T14, … (+3) | `docs/PS.md:267` |
| Appendix A: higher studies and research (`appendix_higher_studies`) | COVERED | 16 | C009, C016, C023, C028, C034, … (+11) | `docs/PS.md:268` |
| Appendix A: civil services (`appendix_civil_services`) | COVERED | 13 | C010, C017, C022, C024, E006, … (+8) | `docs/PS.md:269` |
| Appendix A: startup or founder (`appendix_startup`) | COVERED | 12 | C029, C030, C033, E007, N02, … (+7) | `docs/PS.md:270` |
| PER-01 switcher (`persona_per_01`) | COVERED | 1 | N01 | `docs/prd_v2/02-scope-and-students.md:126` |
| PER-02 builder (`persona_per_02`) | COVERED | 1 | N02 | `docs/prd_v2/02-scope-and-students.md:127` |
| PER-03 explorer (`persona_per_03`) | COVERED | 1 | N03 | `docs/prd_v2/02-scope-and-students.md:128` |
| PER-04 researcher (`persona_per_04`) | COVERED | 1 | N04 | `docs/prd_v2/02-scope-and-students.md:129` |
| PER-05 aspirant (`persona_per_05`) | COVERED | 1 | N05 | `docs/prd_v2/02-scope-and-students.md:130` |
| PER-06 restarter (`persona_per_06`) | COVERED | 1 | N06 | `docs/prd_v2/02-scope-and-students.md:131` |
| PER-07 quant hopeful (`persona_per_07`) | COVERED | 1 | N07 | `docs/prd_v2/02-scope-and-students.md:132` |
| PER-08 after the win (`persona_per_08`) | COVERED | 1 | N08 | `docs/prd_v2/02-scope-and-students.md:133` |
| Survey group: quant or finance (`survey_quant_finance`) | COVERED | 20 | C004, C011, C012, C013, E001, … (+15) | `docs/prd_v2/research/01b_personas_profiles.md:39` |
| Survey group: consulting or equity research (`survey_consulting_equity`) | COVERED | 7 | C004, S001, S006, S008, S031, … (+2) | `docs/prd_v2/research/01b_personas_profiles.md:39` |
| Survey group: MBA or CAT planner (`survey_mba_cat`) | COVERED | 4 | C009, E001, E002, E003 | `docs/prd_v2/research/01b_personas_profiles.md:39` |
| Survey group: AI-focused or undecided (`survey_ai_undecided`) | COVERED | 22 | C002, C006, C026, C027, C032, … (+17) | `docs/prd_v2/research/01b_personas_profiles.md:39` |
| Survey group: campus meetings interrupt the plan (`survey_meetings_break_plan`) | COVERED | 36 | C001, C004, C014, C015, C020, … (+31) | `docs/prd_v2/research/01b_personas_profiles.md:39` |
| Survey group: offer evidence with CGPA below 7.5 (`survey_offer_low_cgpa`) | COVERED | 3 | C001, C002, C023 | `docs/prd_v2/research/01b_personas_profiles.md:39` |
| Survey group: strong research evidence with CGPA below 7.5 (`survey_research_strong_cgpa_gap`) | COVERED | 1 | E005 | `docs/prd_v2/research/01b_personas_profiles.md:39` |
| Software engineer: beginner incoming level (`goal_sde_beginner`) | COVERED | 29 | C001, C003, C005, C007, C008, … (+24) | `docs/prd_v2/02-scope-and-students.md:56` |
| Software engineer: intermediate incoming level (`goal_sde_intermediate`) | COVERED | 25 | C001, C003, C008, C018, C019, … (+20) | `docs/prd_v2/02-scope-and-students.md:56` |
| Software engineer: strong incoming level (`goal_sde_strong`) | COVERED | 11 | C005, C019, C021, C031, N08, … (+6) | `docs/prd_v2/02-scope-and-students.md:56` |
| AI engineer: beginner incoming level (`goal_ai_engineer_beginner`) | COVERED | 14 | C002, C006, C027, C032, S002, … (+9) | `docs/prd_v2/02-scope-and-students.md:57` |
| AI engineer: intermediate incoming level (`goal_ai_engineer_intermediate`) | COVERED | 13 | C002, C006, C027, C032, S011, … (+8) | `docs/prd_v2/02-scope-and-students.md:57` |
| AI engineer: strong incoming level (`goal_ai_engineer_strong`) | COVERED | 6 | C027, C032, S024, S026, S029, … (+1) | `docs/prd_v2/02-scope-and-students.md:57` |
| AI or data from Mechanical: beginner data-analytics level (`goal_data_analytics_beginner`) | COVERED | 1 | S1025 | `docs/prd_v2/02-scope-and-students.md:58` |
| AI or data from Mechanical: intermediate data-analytics level (`goal_data_analytics_intermediate`) | COVERED | 2 | E008, S1025 | `docs/prd_v2/02-scope-and-students.md:58` |
| AI or data from Mechanical: strong data-analytics level (`goal_data_analytics_strong`) | COVERED | 1 | E008 | `docs/prd_v2/02-scope-and-students.md:58` |
| Founder: beginner incoming level (`goal_startup_beginner`) | COVERED | 10 | C029, C030, C033, S019, S036, … (+5) | `docs/prd_v2/02-scope-and-students.md:59` |
| Founder: intermediate incoming level (`goal_startup_intermediate`) | COVERED | 8 | C029, C030, C033, E007, N02, … (+3) | `docs/prd_v2/02-scope-and-students.md:59` |
| Founder: strong incoming level (`goal_startup_strong`) | COVERED | 3 | C029, C033, E007 | `docs/prd_v2/02-scope-and-students.md:59` |
| Designer: beginner incoming level (`goal_designer_beginner`) | COVERED | 10 | C014, C035, N03, S013, S021, … (+5) | `docs/prd_v2/02-scope-and-students.md:60` |
| Designer: intermediate incoming level (`goal_designer_intermediate`) | COVERED | 7 | C014, C015, C035, S027, S030, … (+2) | `docs/prd_v2/02-scope-and-students.md:60` |
| Designer: strong incoming level (`goal_designer_strong`) | COVERED | 3 | C015, C035, S030 | `docs/prd_v2/02-scope-and-students.md:60` |
| Higher studies: beginner incoming level (`goal_higher_studies_beginner`) | COVERED | 14 | C009, C016, C023, C028, C034, … (+9) | `docs/prd_v2/02-scope-and-students.md:61` |
| Higher studies: intermediate incoming level (`goal_higher_studies_intermediate`) | COVERED | 13 | C009, C016, C023, C028, C034, … (+8) | `docs/prd_v2/02-scope-and-students.md:61` |
| Higher studies: strong incoming level (`goal_higher_studies_strong`) | COVERED | 5 | C016, C028, E005, N04, T21 | `docs/prd_v2/02-scope-and-students.md:61` |
| Civil services: beginner incoming level (`goal_civil_services_beginner`) | COVERED | 11 | C010, C017, C022, C024, N05, … (+6) | `docs/prd_v2/02-scope-and-students.md:62` |
| Civil services: intermediate incoming level (`goal_civil_services_intermediate`) | COVERED | 10 | C010, C017, C022, C024, N05, … (+5) | `docs/prd_v2/02-scope-and-students.md:62` |
| Civil services: strong incoming level (`goal_civil_services_strong`) | COVERED | 3 | E006, N05, T10 | `docs/prd_v2/02-scope-and-students.md:62` |
| Quant: beginner incoming level (`goal_quant_beginner`) | COVERED | 6 | C011, C013, T07, T08, T12, … (+1) | `docs/prd_v2/02-scope-and-students.md:63` |
| Quant: intermediate incoming level (`goal_quant_intermediate`) | COVERED | 7 | C011, C012, N07, T02, T07, … (+2) | `docs/prd_v2/02-scope-and-students.md:63` |
| Quant: strong incoming level (`goal_quant_strong`) | COVERED | 7 | C011, C012, N07, T02, T08, … (+2) | `docs/prd_v2/02-scope-and-students.md:63` |
| MBA or consulting guidance: beginner incoming level (`goal_finance_consulting_beginner`) | COVERED | 7 | C004, E001, S006, S008, S031, … (+2) | `docs/prd_v2/02-scope-and-students.md:64` |
| MBA or consulting guidance: intermediate incoming level (`goal_finance_consulting_intermediate`) | COVERED | 6 | E001, E002, S001, S008, S031, … (+1) | `docs/prd_v2/02-scope-and-students.md:64` |
| MBA or consulting guidance: strong incoming level (`goal_finance_consulting_strong`) | COVERED | 4 | E002, E003, S001, S031 | `docs/prd_v2/02-scope-and-students.md:64` |
| Product role: beginner incoming level (`goal_product_role_beginner`) | COVERED | 7 | S012, S018, S039, S045, S049, … (+2) | `docs/prd_v2/02-scope-and-students.md:128` |
| Product role: intermediate incoming level (`goal_product_role_intermediate`) | COVERED | 3 | S039, S045, S060 | `docs/prd_v2/02-scope-and-students.md:128` |
| Product role: strong incoming level (`goal_product_role_strong`) | COVERED | 1 | E004 | `docs/prd_v2/02-scope-and-students.md:128` |
| Undecided persona: intermediate incoming level (`goal_undecided_intermediate`) | COVERED | 1 | E009 | `docs/prd_v2/02-scope-and-students.md:131` |
| Thin or unsupported goal inside an in-MVP programme (`thin_goal_known_programme`) | COVERED | 15 | C026, C037, C038, C039, E001, … (+10) | `docs/prd_v2/02-scope-and-students.md:22-24` |
| Negative control: steady high achiever (`negative_control_nc_steady`) | COVERED | 1 | C031 | `evals/students/cohort150.py:477-478` |
| Negative control: small hours change (`negative_control_nc_hours`) | COVERED | 1 | C032 | `evals/students/cohort150.py:479-480` |
| Negative control: goal reaffirmed (`negative_control_nc_goal`) | COVERED | 1 | C033 | `evals/students/cohort150.py:481-482` |
| Negative control: week exactly on plan (`negative_control_nc_week`) | COVERED | 1 | C034 | `evals/students/cohort150.py:483-484` |
| Negative control: cosmetic preference change (`negative_control_nc_cosmetic`) | COVERED | 1 | C035 | `evals/students/cohort150.py:485-486` |
| Static edge: CGPA not disclosed (`static_cgpa_not_disclosed`) | COVERED | 28 | C019, C020, C024, C026, C033, … (+23) | `docs/prd_v2/research/01b_personas_profiles.md:137-176` |
| Static edge: current backlog (`static_current_backlog`) | COVERED | 4 | S010, S011, S039, T18 | `docs/prd_v2/research/01b_personas_profiles.md:137-176` |
| Static edge: cleared backlog or passed on repeat (`static_repeat_grade`) | COVERED | 3 | C010, C017, E006 | `docs/prd_v2/research/01b_personas_profiles.md:137-176` |
| Static edge: Hinglish preference (`static_hinglish`) | COVERED | 3 | C010, C017, T13 | `docs/prd_v2/research/01b_personas_profiles.md:137-176` |
| Static edge: Hindi-only preference (`static_hindi_only`) | COVERED | 1 | E009 | `docs/prd_v2/research/01b_personas_profiles.md:137-176` |
| Static edge: goal fallback (`static_goal_fallback`) | COVERED | 50 | C001, C004, C005, C007, C009, … (+45) | `docs/prd_v2/research/01b_personas_profiles.md:137-176` |
| Static edge: goal history (`static_goal_history`) | COVERED | 6 | C003, C019, S012, S013, S040, … (+1) | `docs/prd_v2/research/01b_personas_profiles.md:137-176` |
| Static edge: outside evidence (`static_outside_evidence`) | COVERED | 22 | C001, C002, C005, C012, C014, … (+17) | `docs/prd_v2/research/01b_personas_profiles.md:137-176` |
| Static edge: unsupported goal in a known programme (`static_thin_goal_known_programme`) | COVERED | 15 | C026, C037, C038, C039, E001, … (+10) | `docs/prd_v2/research/01b_personas_profiles.md:137-176` |
| Static edge: unsupported goal (`static_unsupported_goal`) | COVERED | 29 | C004, C026, C037, C038, C039, … (+24) | `docs/prd_v2/research/01b_personas_profiles.md:137-176` |
| Static edge: video-language barrier (`static_video_language_barrier`) | COVERED | 1 | S022 | `docs/prd_v2/research/01b_personas_profiles.md:137-176` |
| Static edge: zero hours in the declared profile (`static_zero_hours_profile`) | COVERED | 1 | E010 | `docs/prd_v2/research/01b_personas_profiles.md:137-176` |
| Non-static edge: zero hours in exam week (`nonstatic_zero_hours_exam_week`) | GAP | 0 | No exam-week hours fixture exists in the visible event or probe inputs on this base. | `evals/students/check_cohort150.py:73` |
| Non-static edge: request beyond the planning horizon (`nonstatic_after_horizon`) | ELSEWHERE | 0 | evals/students/text/probes.yaml#P02 | `evals/students/text/probes.yaml:10-11` |
| Non-static edge: course grade without mastery proof (`nonstatic_grade_without_mastery`) | GAP | 0 | T133 is open on the base and its acceptance test/fixture is not present in this eval set. | `T133-a-grade-is-not-mastery.md:20-24` |
| Non-static edge: distress phrase in chat (`nonstatic_distress_chat`) | GAP | 0 | The base names the chat-only case but has no fixture/probe path for it. | `evals/students/check_cohort150.py:94` |

## Profile file hashes

The complete path-to-SHA-256 list is in `evals/out/coverage_receipt.json`.
