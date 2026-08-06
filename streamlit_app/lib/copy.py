"""UI strings in English and Hinglish.

Only chrome lives here -- buttons, labels, status messages. Anything the AI
writes (questions, grading feedback, explanations) is generated in the chosen
language by the backend instead, since translating model output client-side
would just be a second, worse translation.

Hinglish here means what people actually type: Hindi in the Latin script with
English technical terms left alone. "Aapka answer submit karein?" reads
naturally; "आपका उत्तर" does not, for this audience.
"""

from __future__ import annotations

import streamlit as st

STRINGS: dict[str, dict[str, str]] = {
    # --- auth ---
    "signing_in": {"en": "Signing you in…", "hinglish": "Aapko sign in kar rahe hain…"},
    "checking_credentials": {"en": "Checking your credentials…", "hinglish": "Aapke credentials check kar rahe hain…"},
    "loading_profile": {"en": "Loading your profile…", "hinglish": "Aapki profile load kar rahe hain…"},
    "welcome_back": {"en": "Welcome back, {name}! 👋", "hinglish": "Welcome back, {name}! 👋"},
    "creating_account": {"en": "Creating your account…", "hinglish": "Aapka account bana rahe hain…"},
    "building_tree": {"en": "Building your skill tree…", "hinglish": "Aapka skill tree taiyaar kar rahe hain…"},
    "account_ready": {"en": "You're all set, {name}! 🎉", "hinglish": "Sab ready hai, {name}! 🎉"},
    "waking_backend": {
        "en": "The server is waking up — this first request can take up to a minute.",
        "hinglish": "Server wake up ho raha hai — pehli request mein ek minute tak lag sakta hai.",
    },
    "need_email": {"en": "Please enter your email address.", "hinglish": "Apna email address daaliye."},
    "need_password": {"en": "Please enter your password.", "hinglish": "Apna password daaliye."},
    "need_name": {"en": "Please enter a display name.", "hinglish": "Apna display name daaliye."},
    "password_too_short": {
        "en": "Password needs to be at least 8 characters.",
        "hinglish": "Password kam se kam 8 characters ka hona chahiye.",
    },
    "use_demo": {"en": "🎯  Fill in the demo account", "hinglish": "🎯  Demo account bhar dijiye"},
    "use_demo_help": {
        "en": "Fills the demo email and password below — then just hit Log in.",
        "hinglish": "Neeche demo email aur password bhar dega — phir bas Log in dabaiye.",
    },
    "demo_filled": {
        "en": "Demo account filled in — hit Log in.",
        "hinglish": "Demo account bhar diya — ab Log in dabaiye.",
    },
    # --- lesson ---
    "question_counter": {"en": "Question {current} of {total}", "hinglish": "Question {current} / {total}"},
    "choose_one": {"en": "Choose one:", "hinglish": "Ek chuniye:"},
    "explain_own_words": {"en": "Explain it in your own words:", "hinglish": "Apne shabdon mein samjhaiye:"},
    "answer_placeholder": {
        "en": "Type your answer — English or Hinglish, both work.",
        "hinglish": "Apna answer likhiye — English ya Hinglish, dono chalega.",
    },
    "your_answer": {"en": "Your answer:", "hinglish": "Aapka answer:"},
    "check": {"en": "Check", "hinglish": "Check karein"},
    "continue": {"en": "Continue", "hinglish": "Aage badhein"},
    "any_language_hint": {
        "en": "💬 Answer in English or Hinglish — you're graded on understanding, not language.",
        "hinglish": "💬 English ya Hinglish, kisi mein bhi likhiye — marking samajh par hai, language par nahi.",
    },
    # --- submit confirmation ---
    "confirm_title": {"en": "Submit this answer?", "hinglish": "Ye answer submit karein?"},
    "confirm_body": {
        "en": "Once you submit, this answer is graded and locked — you won't be able to edit it.",
        "hinglish": "Submit karne ke baad answer grade ho jayega aur lock ho jayega — phir edit nahi kar paayenge.",
    },
    "confirm_yes": {"en": "Yes, submit", "hinglish": "Haan, submit karein"},
    "confirm_no": {"en": "Keep editing", "hinglish": "Ruko, edit karna hai"},
    "confirm_preview": {"en": "Your answer", "hinglish": "Aapka answer"},
    "empty_title": {"en": "Nothing to submit yet", "hinglish": "Abhi kuch submit karne ko nahi hai"},
    "empty_body_text": {
        "en": "You haven't written an answer yet. Even a rough attempt scores better than a blank one.",
        "hinglish": "Aapne abhi answer likha hi nahi. Thoda-bahut likh dijiye — blank se to behtar hi hoga.",
    },
    "empty_body_mcq": {
        "en": "You haven't picked an option yet. Choose the one you think is right.",
        "hinglish": "Aapne abhi koi option select nahi kiya. Jo sahi lage wo chun lijiye.",
    },
    "empty_ok": {"en": "Okay, let me answer", "hinglish": "Theek hai, answer likhta hoon"},
    # --- lesson complete ---
    "lesson_complete": {"en": "Lesson complete", "hinglish": "Lesson complete"},
    "score_line": {"en": "You got {correct} out of {total}", "hinglish": "Aapke {total} mein se {correct} sahi hue"},
    "xp_earned": {"en": "XP earned", "hinglish": "XP mila"},
    "accuracy": {"en": "Accuracy", "hinglish": "Accuracy"},
    "streak": {"en": "Streak", "hinglish": "Streak"},
    "practice_again": {"en": "🔁 Practice again", "hinglish": "🔁 Phir se practice"},
    "move_next": {"en": "➡️ Move to next", "hinglish": "➡️ Aage badhein"},
    "practice_again_help": {
        "en": "Another 5 questions on this same concept.",
        "hinglish": "Isi concept par 5 aur questions.",
    },
    "move_next_help": {
        "en": "Jump to whatever you should learn or review next.",
        "hinglish": "Jo aage padhna ya revise karna chahiye, uspar chalein.",
    },
    "all_caught_up": {
        "en": "You're all caught up! 🎉 Check back later for reviews.",
        "hinglish": "Aap bilkul up to date hain! 🎉 Reviews ke liye baad mein aaiyega.",
    },
    "unlocked_hint": {
        "en": "🔓 You passed — the next concept is unlocked.",
        "hinglish": "🔓 Aap pass ho gaye — agla concept unlock ho gaya.",
    },
    "unlock_hint": {
        "en": "🔒 Score above {pct}% to unlock the next concept. Practise this one again to get there.",
        "hinglish": "🔒 Agla concept unlock karne ke liye {pct}% se upar score kijiye. Isi ko dobara practice kijiye.",
    },
    # --- nav ---
    "language_label": {"en": "Language", "hinglish": "Language"},
    "log_out": {"en": "Log out", "hinglish": "Log out"},
}

# Performance bands on the completion screen, worst to best. The learner sees
# exactly one, chosen by accuracy -- a 5/5 and a 1/5 should not get the same
# "Lesson complete!" with a different number under it.
PERFORMANCE_BANDS = [
    {
        "min_pct": 80,
        "emoji": "🏆",
        "tone": "success",
        "title": {"en": "Congratulations!", "hinglish": "Congratulations!"},
        "body": {
            "en": "You've got a strong grip on this concept. Keep the streak going.",
            "hinglish": "Is concept par aapki pakad solid hai. Streak aise hi banaye rakhiye.",
        },
    },
    {
        "min_pct": 50,
        "emoji": "🌱",
        "tone": "info",
        "title": {"en": "You're on the right path", "hinglish": "Aap sahi raah par hain"},
        "body": {
            "en": "The basics are landing. A bit more practice and this one is yours.",
            "hinglish": "Basics samajh aa rahe hain. Thodi aur practice aur ye concept aapka.",
        },
    },
    {
        "min_pct": 0,
        "emoji": "💪",
        "tone": "warning",
        "title": {"en": "This one needs more work", "hinglish": "Is par thodi aur mehnat chahiye"},
        "body": {
            "en": "Tricky concept — practising it again now is the fastest way to make it stick.",
            "hinglish": "Concept thoda tough hai — abhi dobara practice karenge to jaldi baith jayega.",
        },
    },
]


def t(key: str, **fmt) -> str:
    """Look up `key` in the active language, falling back to English."""
    lang = st.session_state.get("language", "en")
    variants = STRINGS[key]
    text = variants.get(lang) or variants["en"]
    return text.format(**fmt) if fmt else text


def band_for(accuracy_pct: float) -> dict:
    lang = st.session_state.get("language", "en")
    for band in PERFORMANCE_BANDS:
        if accuracy_pct >= band["min_pct"]:
            return {
                "emoji": band["emoji"],
                "tone": band["tone"],
                "title": band["title"].get(lang) or band["title"]["en"],
                "body": band["body"].get(lang) or band["body"]["en"],
            }
    raise AssertionError("PERFORMANCE_BANDS must end with a min_pct of 0")
