-- The figure rule (T105, R-039). A question that depends on a figure serves only with its person-checked image.
-- load_pg.stamp fills both columns from kg/gates/figure_images.json; a written description never sets them.
ALTER TABLE kg_questions ADD COLUMN IF NOT EXISTS figure_image text;
ALTER TABLE kg_questions ADD COLUMN IF NOT EXISTS figure_checked bool NOT NULL DEFAULT false;
