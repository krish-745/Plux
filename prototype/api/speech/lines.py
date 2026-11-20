"""Fixed spoken lines (Part 5 v3 §5.9): `tpl:<key>`, written for the ear by hand (plain words, no digits or symbols).
The screen text for the same moment lives in prototype/web/lib/copy.ts, which exports SPOKEN_KEYS; a test checks that
every key there exists here."""

LINES: dict[str, str] = {
    # onboarding guide, one per step
    "guide.consent": "Hi. A few questions, about three minutes, and you'll have a first plan.",
    "guide.who": "What should I call you?",
    "guide.background": "Where are you in your degree? Tick anything you haven't passed yet.",
    "guide.goals": "What are you aiming for? Pick one, or tell me in your own words.",
    "guide.sharpen": "One more question so I aim the plan right.",
    "guide.claims": "Anything you already know? You can skip this.",
    "guide.check": "A short check, at most eight questions. Saying you don't know is always fine.",
    "guide.time": "How much time do you have each week? Say it however you like.",
    "guide.voice": "How should I talk to you?",
    # the voice agent
    "voice.cancelled": "Okay, nothing changed.",
    "voice.expired": "I didn't hear a confirm, so nothing changed.",
    "voice.repeat_once": "I heard you while I was still talking. Here it is again.",
    "voice.tap_only": "This one is yours to decide on the card.",
    "voice.not_on_screen": "I can only act on something that's on your screen right now.",
    "voice.decline_reason": "Okay. Why not? Not enough time, not your goal right now, you'd rather choose, or something else?",
    "voice.declined": "Noted. I won't suggest that again.",
    "voice.nothing_open": "There's nothing waiting for you right now.",
    "voice.stopped": "Okay.",
    "voice.say_confirm": "Say confirm, or tap Confirm. Say cancel to stop.",
    "voice.say_yes": "Say yes, or tap Confirm. Say cancel to stop.",
    "nudge.dismissed": "Okay, later.",
    "nudge.stopped": "Okay, I'll keep quiet for the rest of this session.",
}
