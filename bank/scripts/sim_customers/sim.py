"""A deterministic, keyword-based interview practice simulator."""
import re


def respond(customer, question, surfaced):
    """Return an answer and newly surfaced IDs; IDs are local to the customer.

    shortcut: keyword matching cannot understand arbitrary phrasing, upgrade to a
    reviewed language parser if free-form conversational coverage is required.
    """
    text = ' '.join(question.casefold().split())
    patterns = {
        'pitching': r'\b(?:our (?:app|product|service|solution|platform)|we(?: are|\x27re) building)\b',
        'leading': r'\b(?:don\x27t you think|isn\x27t it|surely|obviously|wouldn\x27t you agree)\b',
        'hypothetical': r'\b(?:would you|could you imagine|what if)\b',
    }
    for kind, pattern in patterns.items():
        if re.search(pattern, text):
            return customer['deflections'][kind], []
    if not re.match(r'^(?:what|how|who|when|where|why|tell me|walk me through)\b', text):
        return 'Could you ask about something I have done?', []
    seen = set(surfaced)
    for fact in customer['facts']:
        if fact['id'] in seen or (fact.get('requires') and fact['requires'] not in seen):
            continue
        if any(re.search(r'(?<!\w)' + re.escape(trigger.casefold()) + r'(?!\w)', text) for trigger in fact['triggers']):
            return fact['answer'], [fact['id']]
    return 'I do not have anything to add about that yet.', []


def score(customer, surfaced):
    """Count known fact IDs once; ignore unknown IDs."""
    ids = {fact['id'] for fact in customer['facts']}
    found = len(ids & set(surfaced))
    return {'found': found, 'missed': len(ids) - found, 'share': found / len(ids) if ids else 0.0}
