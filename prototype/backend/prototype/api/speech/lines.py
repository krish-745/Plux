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
    # onboarding by voice (2026-11-30): what the guide says back. Fixed text, so they are spoken by reference
    "onb.talk": "Okay, I'll talk you through it. Hold the mic, or turn on hands-free, and say what you see on screen.",
    "onb.picked": "Got it. Say next when you're ready.",
    "onb.agreed": "Thanks. Say next to start.",
    "onb.filled": "Got it. Say next if that's right.",
    "onb.which": "Which one? I've highlighted them.",
    "onb.no_match": "Sorry, I didn't get that. Say an option's name, or next.",
    "onb.no_match_again": "You can also tap it. The things you can say are under the mic.",
    "onb.help": "Say what you see on screen, like an option's name. Or say next, back, or skip.",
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
    "voice.not_heard": "Sorry, I didn't catch that.",
    "voice.say_confirm": "Say confirm, or tap Confirm. Say cancel to stop.",
    "voice.say_yes": "Say yes, or tap Confirm. Say cancel to stop.",
    # the reflex lane (PRD v2 R-101): plays as the student stops talking, true whatever the answer is. Wording is the
    # product lead's to change (VOX-07); keys mirror web/lib/speech/reflex.ts
    "reflex.one_moment": "Okay, one moment.",
    "reflex.thinking": "Hmm, let me think about that.",
    "reflex.got_it": "Got it. Give me a second.",
    "reflex.let_me_see": "Right, let me see.",
    "move.opening": "Opening it now.",
    "move.staying": "Okay, staying here.",
    "nudge.dismissed": "Okay, later.",
    "nudge.stopped": "Okay, I'll keep quiet for the rest of this session.",
}
