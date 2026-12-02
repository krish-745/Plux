---
id: note_priority_software_trie
title: Counting words and nodes in a trie
graph: cs
course_code: x_l1_dsa
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: x_advanced_trie, w: 1.0}
sources:
  - title: NIST Dictionary of Algorithms and Data Structures, trie
    url: https://xlinux.nist.gov/dads/HTML/trie.html
    licence: US government public domain
---

A trie stores a set of strings as shared paths. The root represents the empty prefix. Each edge adds one character, so the path for a word also represents every shorter prefix of that word. A terminal flag identifies a node where a stored word ends. A flagged node may have children. This lets the same stored structure contain a shorter word and longer words beginning with it.

## Work with prefixes

To insert a word, follow its characters from the root and reuse any matching edges. Add an edge and node when the next character has no edge yet. Mark the final node terminal. Inserting a word which already exists leaves the set unchanged. To look up a complete word, require both an existing path and the terminal flag at its end. To ask whether a prefix occurs, the path itself is sufficient.

To count distinct words matching a prefix, follow the prefix and count terminal flags in its entire subtree, including the prefix node when flagged. Counting leaves would miss words ending at interior nodes. If the path is absent, the answer is zero. A trie can store subtree counts for fast repeated queries, provided insertion and deletion keep those counts consistent.

For an ordinary uncompressed trie, each distinct nonempty prefix corresponds to one character node. The root is one additional node if the question asks for it. For a set of short strings, listing their distinct prefixes is an independent way to count nodes without drawing the trie. Compressed tries have a different convention because a single edge can represent several characters.

## Worked example

Store the words car, cart, cat and dog. Their distinct nonempty prefixes are c, ca, car, cart, cat, d, do and dog. There are eight character nodes. At the end of ca, the subtree includes the terminal flags for car, cart and cat, giving three words. The node car is both terminal and the parent of the node cart.

Now delete cart. Clear its terminal flag and prune that last character node because it has no children and no remaining word uses it. The node car remains terminal. If you instead delete car from the original trie, clear the flag at car and keep the node because cart still needs that path. This difference is why deletion needs both a terminal check and a child check as it walks back toward the root.

## Check yourself

Start over with the original four words and insert cap. How many character nodes are added, and how many complete words now start with ca? The c and ca nodes already exist, so only cap is new. Four words now start with ca. The same operation has changed the count by one at each relevant prefix, which gives a simple way to test cached subtree counts.
