# Outside work viva

Set `FUNDA_OUTSIDE_WORK=1` at server startup to enable this contract. Configure a server-side `FUNDA_OUTSIDE_WORK_REVIEW_TOKEN` for the reviewer or trusted viva service. The server accepts the reviewer's decision after the M8 viva. The reviewer client sends the token as `Authorization: Bearer <token>`.

## Record and forget

`POST /api/admin/students/{sid}/outside-work`

```json
{
  "kind": "outside_viva",
  "result": "confirmed",
  "skill_ids": ["skill_id"],
  "artefact_ref": "17624f04-393e-4cab-a527-ef19f79dfd56"
}
```

Use an opaque UUID for the artefact. The other result is `not_yet`. The server validates the student and every skill ID, deduplicates and sorts skill IDs, and returns the decision with its server-assigned `recorded_at` timestamp. A retry of the same decision returns the original receipt. An unknown student returns 404, invalid input returns 422, invalid credentials return 401, and missing reviewer configuration returns 503.

`DELETE /api/admin/students/{sid}/outside-work/{artefact_ref}` forgets all decisions for that student's artefact and returns 204, including on retry. Any other retained confirmation of the same skill still earns the one step. Lab reset clears all viva records.

## Read and interpret evidence

- `GET /api/engine2/{sid}/evidence` includes a separate `outside_work` array when enabled. It contains the typed viva receipts.
- `GET /api/engine2/{sid}/levels` applies one step to a skill with any retained confirmation. Not started becomes Beginner and Beginner becomes Intermediate. Intermediate and Advanced keep their checked level. A promoted row carries `checked_level` alongside its displayed `level` and `label`.
- `not_yet` leaves any prior confirmation in effect. Use the forget operation to remove a confirmation. The cap applies once per student and skill across artefacts, for as long as any confirmation is retained.
- Proof, ability, checked-level statuses, the goal gap, practice offers, and readiness continue to use in-app evidence. Advanced requires the existing in-app proof and hard-pass checks.
