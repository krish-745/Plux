-- T120: exclude the ambiguous Think Bayes resource from existing CS graphs.
DELETE FROM kg_nodes WHERE id = 'r_346f842e2437' AND graph = 'cs' AND kind = 'resource';
