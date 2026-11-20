"""E6: 20 side questions. `terms` are phrases a note must contain (case-insensitive) for the question to count as answerable; the eval
checks that in code against kg_notes (not with the retriever), so "wrongly declined" doesn't depend on the code under test.
The first four are I-503 A35's (S028's pseudocode, S026's locality of reference, hash table, binary search tree)."""

QUESTIONS = [
    {"q": "What is a hash table?", "student": "S026", "terms": ["hash table"], "a35": True},
    {"q": "What is a binary search tree?", "student": "S026", "terms": ["binary search tree"], "a35": True},
    {"q": "What is pseudocode?", "student": "S028", "terms": ["pseudocode"], "a35": True},
    {"q": "What does locality of reference mean?", "student": "S026", "terms": ["locality"], "a35": True},
    {"q": "What is recursion?", "student": "S026", "terms": ["recursion"]},
    {"q": "How does a stack work?", "student": "S026", "terms": ["stack"]},
    {"q": "What is a queue?", "student": "S026", "terms": ["queue"]},
    {"q": "Can you explain dynamic programming?", "student": "S026", "terms": ["dynamic programming"]},
    {"q": "What is a cache hit?", "student": "S026", "terms": ["cache hit"]},
    {"q": "What is pipelining?", "student": "S026", "terms": ["pipelining"]},
    {"q": "What is a hash function?", "student": "S026", "terms": ["hash function"]},
    {"q": "Explain merge sort", "student": "S026", "terms": ["merge sort"]},
    {"q": "What is a logic gate?", "student": "S026", "terms": ["logic gate"]},
    {"q": "What is a decision tree?", "student": "S026", "terms": ["decision tree"]},
    {"q": "What is time complexity?", "student": "S026", "terms": ["time complexity"]},
    {"q": "What is a semaphore?", "student": "S026", "terms": ["semaphore"]},
    {"q": "What is polymorphism?", "student": "S026", "terms": ["polymorphism"]},
    {"q": "Who won the 1998 world cup?", "student": "S026", "terms": ["1998 world cup"]},
    {"q": "What is virtual memory?", "student": "S026", "terms": ["virtual memory"]},
    {"q": "What is a SQL join?", "student": "S026", "terms": ["sql join"]},
]
