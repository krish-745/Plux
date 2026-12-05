"""T245: write the UPSC goal graph's skill tree (kg/upsc/ext/courses/*.json) and its goal (kg/upsc/goals.json).

The tree follows the public structure of the civil services exam (GS papers I-IV, CSAT, essay, optional and interview),
in our own words. One outside course per area, the same shape as kg/design/ext/courses. Skill ids start with `ups_`,
so they never collide with `des_`, `fnd_` or `x_`. Re-run after editing TREE: uv run --project kb python kg/upsc/make_tree.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

# area id -> (area name, goal weight, catalogue sub-area, [(topic id, topic name, [(skill id, skill name, requires)])])
TREE = {
    "history_culture": ("History, art and culture", 1.0, "G1", [
        ("ancient_medieval", "Ancient and medieval India", [
            ("ancient_india", "Ancient India: Indus Valley to the Guptas", []),
            ("medieval_india", "Medieval India: Sultanate, Mughals and regional kingdoms", ["ancient_india"]),
        ]),
        ("modern_india", "Modern India and the freedom struggle", [
            ("colonial_rule", "Colonial rule and its economic impact", []),
            ("freedom_struggle", "The national movement and its phases", ["colonial_rule"]),
            ("post_independence", "Consolidation after independence", ["freedom_struggle"]),
        ]),
        ("art_culture", "Art and culture", [
            ("architecture_sculpture", "Architecture and sculpture", []),
            ("performing_arts_literature", "Performing arts, literature and religions", []),
        ]),
        ("world_history", "World history", [
            ("world_history_revolutions", "Industrial revolution, world wars and decolonisation", []),
            ("migration_diaspora", "Migration and the South Asian diaspora", []),
        ]),
    ]),
    "geography": ("Geography", 1.0, "G2", [
        ("physical", "Physical geography", [
            ("geomorphology", "Landforms and drainage systems", []),
            ("climatology", "Atmosphere, climate and the monsoon", []),
            ("oceanography", "Oceans, currents and the carbon cycle", ["climatology"]),
        ]),
        ("india_world", "Indian and world geography", [
            ("indian_physiography", "India's physiography, rivers and soils", ["geomorphology"]),
            ("resources_distribution", "Distribution of natural resources and industries", []),
            ("mapping_locations", "Map-based places and features", []),
        ]),
    ]),
    "polity": ("Polity, Constitution and governance", 1.0, "G3", [
        ("constitution", "The Constitution", [
            ("constitution_making", "Making of the Constitution and its sources", []),
            ("fundamental_rights_dpsp", "Fundamental rights, directive principles and duties", ["constitution_making"]),
            ("basic_structure", "Amendment and the basic structure doctrine", ["fundamental_rights_dpsp"]),
        ]),
        ("institutions", "Institutions", [
            ("parliament_legislation", "Parliament and how a bill becomes law", ["constitution_making"]),
            ("executive_judiciary", "Executive, judiciary and judicial review", ["constitution_making"]),
            ("federalism", "Centre-state relations and local government", ["constitution_making"]),
            ("constitutional_bodies", "Constitutional and statutory bodies", []),
        ]),
        ("governance", "Governance", [
            ("rti_accountability", "Transparency, RTI and citizen charters", []),
            ("civil_services_role", "The role of the civil services", []),
            ("comparative_politics", "Comparing political systems", []),
        ]),
    ]),
    "economy": ("Indian economy", 1.0, "G4", [
        ("macro", "Macroeconomic basics", [
            ("national_income", "GDP, growth and national income", []),
            ("inflation_money", "Money, banking and inflation", ["national_income"]),
            ("is_lm_policy", "Monetary and fiscal policy", ["inflation_money"]),
        ]),
        ("public_finance", "Public finance", [
            ("budget_deficits", "The budget, deficits and debt", ["national_income"]),
            ("taxation", "Direct and indirect taxes", []),
            ("fiscal_federalism", "Finance Commission and grants to states", ["budget_deficits"]),
            ("public_goods_externalities", "Public goods and externalities", []),
        ]),
        ("development", "Growth and development", [
            ("development_measurement", "Measuring poverty and development", []),
            ("agriculture_food", "Agriculture, food security and the PDS", []),
            ("infrastructure_investment", "Infrastructure and investment", []),
            ("external_sector", "Trade, balance of payments and the rupee", ["national_income"]),
        ]),
    ]),
    "environment": ("Environment, ecology and disasters", 1.0, "G5", [
        ("ecology", "Ecology and biodiversity", [
            ("ecosystems", "Ecosystems and food chains", []),
            ("biodiversity_conservation", "Biodiversity and conservation", ["ecosystems"]),
        ]),
        ("climate", "Climate change", [
            ("climate_science", "Greenhouse effect and climate science", []),
            ("climate_agreements", "Paris Agreement and climate negotiations", ["climate_science"]),
            ("carbon_pricing", "Carbon pricing and emissions trading", ["climate_science"]),
        ]),
        ("resources_disasters", "Resources and disasters", [
            ("land_water_food", "Land, water and food systems", []),
            ("disaster_management", "Disaster management and the NDMA", []),
        ]),
    ]),
    "science_tech": ("Science and technology", 0.7, "G6", [
        ("applied", "Applied science", [
            ("space_technology", "Space technology and missions", []),
            ("biotech_health", "Biotechnology and public health", []),
            ("it_cyber", "Information technology and cyber security", []),
            ("energy_technology", "Energy technology", []),
        ]),
    ]),
    "society": ("Society and social justice", 0.7, "G7", [
        ("society", "Indian society", [
            ("demography", "Population and demographic change", []),
            ("caste_secularism", "Caste, religion and secularism", []),
            ("urbanisation", "Urbanisation and its problems", []),
        ]),
        ("welfare", "Social justice", [
            ("welfare_schemes", "Welfare schemes: MGNREGA, PDS and others", []),
            ("poverty_targeting", "Targeting the poor and local development", ["welfare_schemes"]),
            ("vulnerable_sections", "Protection of vulnerable sections", []),
        ]),
    ]),
    "ir_security": ("International relations and internal security", 0.7, "G8", [
        ("ir", "International relations", [
            ("ir_theory", "Ways of thinking about international politics", []),
            ("india_foreign_policy", "India's foreign policy and neighbours", ["ir_theory"]),
            ("groupings_institutions", "Groupings and institutions: BRICS, Quad, NAM, UN", []),
        ]),
        ("security", "Internal security", [
            ("security_challenges", "Internal security challenges", []),
            ("money_laundering_cyber", "Money laundering and cyber crime", []),
        ]),
    ]),
    "ethics": ("Ethics, integrity and aptitude", 0.7, "G9", [
        ("theory", "Ethical theory", [
            ("normative_ethics", "Normative ethics: consequences, duties, virtues", []),
            ("moral_thinkers", "Moral thinkers and their ideas", ["normative_ethics"]),
        ]),
        ("public_ethics", "Ethics in public life", [
            ("integrity_probity", "Integrity, probity and transparency", []),
            ("whistleblowing", "Whistleblowing and conflicts of interest", ["integrity_probity"]),
            ("emotional_intelligence", "Empathy and emotional intelligence", []),
            ("ethics_case_studies", "Working through an ethics case study", ["normative_ethics", "integrity_probity"]),
        ]),
    ]),
    "csat": ("CSAT (prelims paper II)", 1.0, "G10", [
        ("comprehension", "Comprehension and reasoning", [
            ("reading_inference", "Reading comprehension and inference", []),
            ("argument_assumptions", "Assumptions and logical consequence", ["reading_inference"]),
            ("logical_puzzles", "Ordering, arrangement and logical puzzles", []),
        ]),
        ("numeracy", "Basic numeracy", [
            ("percentages_ratios", "Percentages and ratios", []),
            ("rates_work_time", "Rates, work and time", ["percentages_ratios"]),
            ("counting", "Counting, permutations and combinations", []),
            ("data_interpretation", "Tables, charts and data sufficiency", ["percentages_ratios"]),
        ]),
    ]),
    "mains_writing": ("Essay and answer writing", 0.7, "G11", [
        ("writing", "Writing", [
            ("answer_structure", "Structuring a mains answer", []),
            ("essay_writing", "Essay planning and argument", ["answer_structure"]),
            ("precis_grammar", "Precis, grammar and the language papers", []),
        ]),
    ]),
    "optional_interview": ("Optional subject and interview", 0.4, "G12", [
        ("optional", "Optional subject", [
            ("optional_choice", "Choosing an optional subject", []),
        ]),
        ("interview", "Personality test", [
            ("interview_communication", "Speaking clearly under questioning", []),
            ("interview_judgement", "Judgement and honesty in the interview", []),
        ]),
    ]),
    "strategy": ("Current affairs and preparation strategy", 0.7, "G13", [
        ("sources", "Current affairs", [
            ("official_sources", "Reading official sources: PIB, PRS, Economic Survey", []),
            ("exam_pattern_strategy", "Exam pattern, syllabus and a study plan", []),
            ("mcq_technique", "MCQ technique and negative marking", ["exam_pattern_strategy"]),
        ]),
    ]),
}


def sid(s):
    return f"ups_{s}"


def course(area, name, topics):
    out = []
    for tid, tname, skills in topics:
        kids = []
        for s, sname, req in skills:
            node = {"id": sid(s), "name": sname}
            if req:
                node["requires"] = [sid(r) for r in req]
            kids.append(node)
        out.append({"id": f"ups_l2_{tid}", "name": tname, "children": kids})
    return {"course_id": f"ups_l1_{area}", "course_name": name, "course_type": "External", "semester": 99,
            "credits": 0, "origin": "external", "areas": [], "topics": out}


def main():
    cdir = HERE / "ext" / "courses"
    cdir.mkdir(parents=True, exist_ok=True)
    goal = []
    for area, (name, w, _sub, topics) in TREE.items():
        (cdir / f"ups_l1_{area}.json").write_text(json.dumps(course(area, name, topics), indent=1) + "\n")
        for _t, _n, skills in topics:
            goal += [{"skill": sid(s), "w": w} for s, _sn, _r in skills]
    (HERE / "goals.json").write_text(json.dumps([{"id": "goal_upsc", "name": "UPSC civil services", "skills": goal, "review": {"status": "proposed"}}],
                                                indent=1) + "\n")
    (HERE / "ext" / "areas.json").write_text(json.dumps(
        {sub: {"area": f"ups_l1_{area}", "skills": [sid(s) for _t, _n, sk in topics for s, _sn, _r in sk]}
         for area, (_name, _w, sub, topics) in TREE.items()}, indent=1) + "\n")
    print(f"{len(TREE)} courses, {len(goal)} skills")


if __name__ == "__main__":
    main()
