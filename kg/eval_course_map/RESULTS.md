# Results (tune half only so far)

## Stage 1: the shortlist, no model (D0, tune half, recall of the topic's real skills in the top K)

| Query | Search | Skill vectors | @5 | @10 | @20 | @30 | @50 | shared-skill @20 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| course + topic | embedding | name | .358 | .538 | .687 | .772 | .846 | .612 |
| topic | embedding | name | .394 | .548 | .675 | .738 | .801 | .628 |
| topic | embedding | ctx | .366 | .520 | .649 | .712 | .785 | .678 |
| course + topic | embedding + keyword (RRF) | name | .321 | .485 | .672 | .752 | .831 | .595 |
| topic | keyword only | name | .290 | .371 | .508 | .593 | .699 | .471 |
| course + topic | top-down (lambda .3) | name | .169 | .260 | .384 | .472 | .561 | .694 |
| topic + the course's other topics | embedding | name | .233 | .374 | .543 | .634 | .753 | .405 |

- Sibling topics in the query hurt a lot. Keyword search alone is weak on short names, and fusing it with embeddings
  does not beat embeddings alone.
- Top-down boosts shared skills (.69 to .74 against .61 to .68) but hurts overall recall; a union with flat search is
  the thing to test next.
- Recall at 20 is only about .69 and at 50 about .85: a bare topic name does not name all of its skills.
