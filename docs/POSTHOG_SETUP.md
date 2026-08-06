# PostHog Setup

## How analytics is wired in this app

Unlike a browser-based SPA (which would use `posthog-js` client-side), Streamlit runs entirely server-side, so every event is captured via the **PostHog Python SDK** (`streamlit_app/lib/analytics.py`), using the logged-in user's UUID as the PostHog `distinct_id`. Nothing else in the app calls `posthog.capture` directly — every event goes through `lib.analytics.track(user_id, event, props)`, which is a deliberate single choke point so the whole event taxonomy can be audited by reading one file.

Set `POSTHOG_API_KEY` (and optionally `POSTHOG_HOST`, defaults to PostHog Cloud US) in `streamlit_app/.env` to enable capture. With no key set, `track()` is a silent no-op — local dev without a PostHog project doesn't error.

## Event taxonomy

Naming convention: `noun_verb`, snake_case — chosen so related events (`lesson_started`, `lesson_completed`) sort next to each other alphabetically in the PostHog event browser.

| Event | Fired when | Properties |
|---|---|---|
| `user_signed_up` | Registration succeeds | `signup_method: "email"` |
| `user_logged_in` | Login succeeds | `method: "email"` |
| `skill_tree_viewed` | Skill tree screen renders (once per screen visit) | `concepts_mastered_count`, `concepts_due_count` |
| `what_next_requested` | "Continue" button's `/api/next` call resolves | `returned_concept_id`, `reason` (`due_review` \| `next_new` \| `caught_up`) |
| `lesson_started` | First question of a lesson session loads | `concept_id`, `concept_name`, `difficulty`, `is_review` |
| `question_answered` | Every graded attempt | `concept_id`, `question_type` (`mcq`\|`free_text`), `correct`, `ai_score`, `time_taken_ms` |
| `ai_explanation_viewed` | A RAG explanation is shown (wrong/low-score answer) | `concept_id`, `source_id` (citation document title) |
| `streak_incremented` | Daily streak advances | `new_streak_count`, `previous_streak_count` |
| `lesson_completed` | End-of-lesson summary screen renders | `concept_id`, `xp_earned`, `accuracy_pct` |
| `unit_completed` | Every concept in a unit reaches `mastered` | `unit_id`, `unit_title` |
| `leaderboard_viewed` | Leaderboard screen renders | `rank` (own rank, if present), `total_participants` |

## Person properties

Set on login/signup and refreshed after every graded attempt (`set_person_properties` in `lib/analytics.py`):

- `total_xp`
- `current_streak`
- `longest_streak`

These enable cohorting by streak length / XP tier for retention analysis without custom SQL.

## Dashboards/Insights to configure in the PostHog UI (manual, post-deploy)

These are UI configuration steps in PostHog itself, not code — do these once analytics data starts flowing:

- [ ] **Activation funnel**: `user_signed_up` → `lesson_started` → `question_answered` → `lesson_completed`. Find the biggest drop-off step.
- [ ] **Funnel by difficulty**: `lesson_started` → `lesson_completed`, broken down by the `difficulty` property, to see whether harder questions cause abandonment.
- [ ] **Retention**: D1/D7 retention using `lesson_completed` as both the starting and returning event, cohorted by `current_streak` bucket at time of entry.
- [ ] **Trend**: daily `streak_incremented` count as an engagement proxy.
- [ ] **Breakdown**: `question_answered` correct-rate broken down by `concept_id` and `question_type` — surfaces which concepts/question types are hardest.
- [ ] **RAG engagement**: `ai_explanation_viewed` count over time, and what fraction of wrong answers lead to a viewed explanation.
- [ ] **Learning-efficacy signal**: average `ai_score` trend over time per user cohort — are people's free-text answers improving?
- [ ] Pin the above into one "Product Health" dashboard for a quick screenshot during a demo/interview.
