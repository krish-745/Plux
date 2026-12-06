/* The design system's cards: one collectible (SkillCard), the things to do (TaskCard), the reward wrapper (Pack) and the Arena's
   rooms (Place). Each has art of its own; none borrows another's. */
export { SkillCard, SkillCoin, ProofMark, PROOFS, PROOF_WORD, skillArt, skillChalk, type Proof, type CardSize, type Detail } from './SkillCard'
export { TaskCard, KIND_WORD, kindArt, type Task, type TaskKind, type TaskSize } from './TaskCard'
export { Pack, PackPouch, PackLayers, openSkillPack, openSkillCard, reveal as packReveal, TIER_WORD, TIER_HOLDS, type Tier } from './Pack'
export { FAMILIES, SET, type Family, type SetCard } from './set'
export { sampleDetail, skill } from './sample'
export { cardOf, proofOf, detailOf } from './fromJourney'
export { courseFamily, familyArt, topicFamily, type Course, type FamilyKey } from './family'
