# Student copy for the new review rules

Draft updates for student-facing strings affected by four rule changes: a proven topic stays proven until its review is due; a review that does not hold sends it back to Practising; a review asks a question the student has not passed yet; struggling is counted across a whole course's topics.

Plux lines use first person ("I") and follow `docs/prd_v2/03b-plux.md`. UI labels and tooltips stay neutral with no "I". Every suggested string avoids the guilt list in `prototype/api/strength.py` (`GUILT_WORDS`), including "missed", "failed", "overdue", "behind", "forgot", and "you haven't", and matches `docs/prd_v2/03d-rewards-and-comebacks.md`.

## Updates in `prototype/api`

`prototype/api/views.py` has no hardcoded student-facing prose for these states. It serves `strength.COPY["faded_note"]` at line 277 and trigger or block strings from `prototype/api/reasons.py` at lines 122, 123, 200, and 201. Those `reasons.py` strings are included below because `views.py` sends them straight to the screen.

| Location | Current text | Suggested text | Why |
| --- | --- | --- | --- |
| `prototype/api/strength.py:30` (`COPY["faded_note"]`) | `This fades a little after some time away from the topic. A short review brings it back.` | `Strength fades with time away, though a proven topic stays proven until its review is due. When it's due, a fresh question checks it still holds.` | Saying "brings it back" blurs the fading strength bar with Proven status, and omits that a review uses a fresh question. |
| `prototype/api/strength.py:35` (`COPY["proven"]`) | `Proven. This topic now meets the bar.` | `Proven. It stays proven until a review is due.` | Leaves out that proof holds until a scheduled review comes due. |
| `prototype/api/strength.py:37` (`COPY["toward_more"]`) | `{n} of {need} checks toward Proven. It also needs {p} different questions right, and your latest one right.` | Keep this line when `before["proven"]` is false. When `before["proven"]` is true and `after["proven"]` is false, use the returned-from-review line in "Moment 2" below. | After a review sends a proven topic back to Practising, the student already has `{need}` checks and `{p}` distinct passes. Showing this line makes it look like they never proved it. |
| `prototype/api/nudges.py:104` (`on_answers`, `T2` trigger) | `{topic_name(topic)} is taking a few tries. There's a shorter step for it in your week now.` | With course name: `A few topics in {course_name} are taking extra tries. I added a shorter step to your week.`<br><br>Fallback if only topic is passed: `A few topics in this course, including {topic_name(topic)}, are taking extra tries. I added a shorter step to your week.` | Struggling now counts across a whole course's topics. Naming only one topic makes the trigger look single-topic. Also puts Plux in first person. |
| `prototype/api/reasons.py:24` (via `views.py:201`, `T2_MICRO_STRUGGLE`) | `A few answers on this topic didn't land, so the plan adds a step back to make it easier.` | `A few answers across this course didn't land, so the plan adds a step back to make it easier.` | Attributes struggle to "this topic" even though the engine now counts struggle across the course. |
| `prototype/api/reasons.py:53` (via `views.py:122-123`, `BLOCK_WHY["REVIEW"]`) | `("a review, so it sticks", "A short review, so it stays with you.")` | `("review due, fresh question", "Review due. One fresh question checks it still holds and keeps it proven.")` | Vague on why the block appeared, that it uses a fresh question, and that passing keeps the topic proven. |

## Updates in `prototype/web`

| Location | Current text | Suggested text | Why |
| --- | --- | --- | --- |
| `prototype/web/components/funda/proof.tsx:17` (`PROOF.practising.hint`) | `You've answered checks; the bar for proof isn't met yet.` | `Working toward proof. A proven topic also returns here if a review doesn't hold.` | Implies a Practising topic was never proven. Under the new rules, a review that does not hold also sends a topic here. |
| `prototype/web/components/funda/proof.tsx:21` (`PROOF.proven.hint`) | `Your answers meet the bar for proof.` | `Your answers met the bar. It stays proven until its next review is due.` | Leaves out that the topic stays proven until a review comes due. |
| `prototype/web/components/funda/proof.tsx:24` (`PROOF.review_due.hint`) | `Proven before; it's time to check it still holds.` | `Still proven. Time for a fresh question: pass to keep it proven, or it returns to Practising.` | "Proven before" makes proof sound already lost. Also omits the fresh-question rule and the move back to Practising. |
| `prototype/web/components/funda/celebrate.tsx:56-57` (`ProvenNow`) | `Your answers met the bar, so the plan stops re-teaching this and moves you on. It comes back once as a quick review so it sticks.` | `Your answers met the bar, so the plan moves you on. It stays proven until a review is due, when a fresh question checks it still holds.` | "Comes back once" implies a single review. Leaves out that it stays proven until due and uses a fresh question. |
| `prototype/web/components/funda/celebrate.tsx:88` (`proofLeft`) | `Every condition is met.` | `Your checks are in. One clear right answer moves this to Proven.` | Shows when `ProofRoad` renders on a topic whose counts and ability are already met (such as `review_due` today, or a topic back in Practising after a slip). Saying every condition is met contradicts a non-Proven badge. |
| `prototype/web/app/s/[sid]/you/page.tsx:71` (`TopicCard`, `proven`) | `Proven by your answers. It comes back once as a quick review.` | `Proven by your answers. It stays proven until a review is due, with a fresh question to check it holds.` | "Comes back once" implies one review only, and omits the fresh-question rule. |
| `prototype/web/app/s/[sid]/you/page.tsx:69-75` (`TopicCard`, `review_due`) | *(Falls into the `else` branch and renders `ProofRoad`: "Road to proven" and "Every condition is met.")* | Show a dedicated `review_due` line instead of `ProofRoad`: `Still proven. Pass one fresh question to keep it there; otherwise it moves back to Practising.` | A `review_due` topic is already proven and waiting on a review, so showing "Road to proven" contradicts its badge. |
| `prototype/web/app/s/[sid]/you/page.tsx:78` (`TopicCard`, `practising` with `last_missed`) | `Your last answer here was a miss, so proof waits for the next one right.` | First-time Practising: `Your last answer here didn't land, so proof waits for a right one.`<br><br>Returned from a review: use the Moment 2 topic-card line below. | Treats every Practising miss the same, giving no clue when a topic returned from Proven after a review. |
| `prototype/web/app/s/[sid]/you/page.tsx:115-116` (`YouPage` header) | `Built from your answers. A topic is proven when you've taken enough checks, got different ones right, and your ability estimate clears the bar.` | `Built from your answers. A topic is proven once you've taken enough checks, got different ones right, and cleared the bar. It stays proven until a review is due; if that review doesn't hold, it moves back to Practising.` | Explains how a topic becomes Proven, while leaving out that proof stays until a review is due and can return to Practising if a review does not hold. |
| `prototype/web/app/s/[sid]/page.tsx:194` (`ReadinessCard`) | `Proven means your answers met the bar. It takes a few checks, so it grows steadily.` | `Proven means your answers met the bar. Topics stay proven until a review is due, and move back to Practising if a review doesn't hold.` | Implies the proven count only grows, so a student would be surprised if a review sends a topic back to Practising. |
| `prototype/web/app/s/[sid]/page.tsx:478` (`Reviews due` card) | `Proven before; worth a quick check that it still holds.` | `Still proven, and due for a fresh question. Pass to keep it proven; otherwise it moves back to Practising.` | "Proven before" implies proof is already gone, and "worth a quick check" omits both the fresh question and the return to Practising. |
| `prototype/web/app/s/[sid]/practise/[topic]/page.tsx:332` (`EmptyDescription`) | `{data.topic_name} is done for this week. The engine may ask again later, to check it stuck.` | `{data.topic_name} is done for this week. When a review is due, you'll get a fresh question to check it still holds.` | "Ask again later" sounds like repeating the same questions, and "The engine" leaks internal wording. |

## Moment 1: a review is due

Mood: `Focused` (calm, no urgency, no count of days). All lines avoid `GUILT_WORDS` and state that the topic is still proven and uses a fresh question.

| Surface | Voice / tone | Suggested text |
| --- | --- | --- |
| Plux nudge or desk line (single topic) | Plux, Warm (default) | `{topic} is due for a review. One fresh question keeps it proven. Ready?` |
| Plux nudge or desk line (single topic) | Plux, Crisp | `{topic} review due. One fresh question to keep it proven.` |
| Plux nudge or desk line (single topic) | Plux, Strict | `{topic} is up for review. One new question, no repeats. Let's check it holds.` |
| Plux nudge or desk line (several topics) | Plux, Warm (default) | `{n} proven topics are due for review. One fresh question each keeps them proven.` |
| Topic card on You (`review_due`) | UI, neutral | `Still proven. Pass one fresh question to keep it there; otherwise it moves back to Practising.` |
| Reviews due card on Today | UI, neutral | `Still proven, and due for a fresh question. Pass to keep it proven; otherwise it moves back to Practising.` |
| Review block intro | UI, neutral | `Review check: a question not passed before. Get it right and {topic} stays proven.` |

## Moment 2: back to Practising after a review didn't hold

Mood: `Steady` (calm, specific, forward; never sad or disappointed per `03b-plux.md` MOOD-05). All lines avoid "missed", "failed", "forgot", and "weak".

| Surface | Voice / tone | Suggested text |
| --- | --- | --- |
| Plux nudge or post-review reaction | Plux, Warm (default) | `That review on {topic} didn't hold, so it's back in Practising. I put a short check in your week to bring it back to Proven.` |
| Plux nudge or post-review reaction | Plux, Crisp | `{topic} moved back to Practising after that review. One short check is back in your week.` |
| Plux nudge or post-review reaction | Plux, Strict | `That review didn't hold. {topic} is back in Practising until your next check clears the bar.` |
| Post-submit status (`strength.py` `moved()`) | UI, neutral | `Back in Practising. That review didn't hold, so this topic needs another clear check to reach Proven again.` |
| Topic card on You (`practising` after review) | UI, neutral | `Back in Practising after a review didn't hold. Your next clear check brings it back toward Proven.` |

## Checked and left unchanged

- `prototype/api/digest.py`: admin-only summaries (`/api/admin/digest/...`), with no student-facing lines. Lines 271-272 and 293 report `proven` and `practised` counts for reviewers only.
- `prototype/web/app/start/page.tsx:1202`: onboarding note on "you said so" vs proven; still accurate.
- `prototype/web/app/s/[sid]/plan/page.tsx:226`: switching goals carries over proven topics; still accurate.
- `prototype/web/app/s/[sid]/mock/page.tsx:101, 106, 132, 179` and `prototype/web/components/funda/path-view.tsx:121, 136`: mock test eligibility and exam proof; still accurate.
- `prototype/web/components/funda/celebrate.tsx:145-150`: milestone labels and unlock rules; still accurate.
- `prototype/web/app/s/[sid]/practise/[topic]/page.tsx:112`: "Thanks. It's on the review list." is the toast for flagging a bad question key for admin review.
- `prototype/web/lib/copy.ts:249, 268`: `review` is the button on a pending plan change; `practise` is the copilot open-topic announcement.
