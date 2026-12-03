-- T223 figure.v1 metadata uses the T212 carrier. Image assets are owned by T203.
ALTER TABLE kg_external_passages
    DROP CONSTRAINT IF EXISTS kg_external_passages_provenance_check,
    DROP CONSTRAINT IF EXISTS kg_external_passages_passage_check,
    DROP CONSTRAINT IF EXISTS kg_external_passages_check,
    DROP CONSTRAINT IF EXISTS kg_external_passages_contract,
    ADD CONSTRAINT kg_external_passages_contract CHECK ((
        (provenance = 'external' AND passage->>'kind' = 'ext_chunk'
            AND passage->>'status' IN ('ship', 'ship_nc', 'internal'))
        OR
        (provenance = 'internal' AND passage->>'kind' = 'figure'
            AND passage->>'status' = 'internal' AND passage->>'provenance' = 'internal'
            AND passage->>'id' = id AND passage->>'graph' = graph
            AND passage->>'source_id' = source_id AND passage->>'source_sha256' = source_sha256
            AND passage->'skill_ids' = to_jsonb(skill_ids)
            AND jsonb_typeof(passage->'reviewed') = 'boolean')
    ) IS TRUE);
