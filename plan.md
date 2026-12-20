# Implementation plan — Telegram repair request bot

Prepared: 2026-11-14. Source of truth: requirements.md, DEMO-SRS-04 v1.0.
Repository: https://github.com/nexoradev1221/telegram_business_bot

## Current state and delivery window

Planning was completed on 2026-11-14. Implementation began on 2026-11-16; actual progress and evidence are recorded below.
Planned implementation: **14 days, 2026-11-15 through 2026-11-28**, daily at
**10:00 Asia/Vladivostok (UTC+10)**. The implementation window begins November 15; no implementation was performed during planning.
This is a delivery target, not a guarantee of unattended execution or completion.

The original 14-day schedule completed on Nov 28 and its automation was deleted. The requested
Dec 1–Feb 28 continuation is now scheduled in the app as an active daily heartbeat at 10:00
Asia/Vladivostok. Automation ID: `implement-telegram-business-bot-3-month-plan`.

## Three-month continuation plan (requested Nov 30, 2026)

Target window: **2026-12-01 through 2027-02-28**, daily at 10:00 Asia/Vladivostok (90 sessions).
This is a continuation plan, not a promise that all external approvals or evidence will be available.
The previous 14-day automation ended and was deleted. The app automation for this continuation was
created after a retry and returned ACTIVE. See scheduled-task.md.

| Dates (local) | Milestone | Exit evidence |
| --- | --- | --- |
| Dec 1–7 | FR-06 dispatcher commands: allowlisted request listing and valid status transitions | Handler tests for each command, unauthorized users, malformed references and persisted history |
| Dec 8–14 | FR-07 owner-only customer status lookup | AT-03 for genuine, guessed, missing and cross-owner references with the same unavailable response |
| Dec 15–21 | AT-02 and AT-03 integrated acceptance paths | Restart, dispatcher allowlist and customer identity checks with SQLite |
| Dec 22–28 | FR-08 Telegram error recovery | Deterministic tests for invalid updates, missing contacts, blocked chats, timeouts and rate limits |
| Dec 29–Jan 4 | AT-04 simulator hardening | Repeatable synthetic request, outbox notification, closure and lookup with no token/network |
| Jan 5–11 | Clean installation and configuration documentation | Fresh Python 3.12 environment, documented commands, safe sample config and reproducible packaged demo |
| Jan 12–18 | Genuine demo screenshot evidence | Capture running simulator output in the approved desktop environment; record exact setup and source commit |
| Jan 19–25 | End-to-end AT-01 and idempotency review | Repeated/concurrent confirmation, cancellation, exactly one durable row and stable reference |
| Jan 26–Feb 1 | Privacy and operational failure review | Safe logging, database path/default checks, retry terminal states and documented limits |
| Feb 2–8 | Cross-platform acceptance pass | Full test/lint/build/demo on Windows and CI Linux; repair observed regressions |
| Feb 9–15 | FR/AT traceability and docs | Requirements matrix, English setup/limitations and Russian customer command examples |
| Feb 16–22 | Release candidate | Passing PRs, clean install, AT-01–04 evidence, screenshot, no secrets or runtime files |
| Feb 23–28 | Final review and handover | Verify every exit gate; ask before any not-yet-authorized release/tag or production action; report remaining scope |

Start with the earliest unfinished dependency regardless of calendar row. Each daily session should
deliver one reviewable slice where possible, update this plan with actual SHAs/test results/PR status,
and stop dependent work when a required approval or external credential is missing. Do not manufacture
commits or claim acceptance based on unrun checks. The app automation is active and runs at
00:00 UTC, which is 10:00 Asia/Vladivostok.

## Requirements analysis and scope decisions

The product turns Telegram repair inquiries into durable, traceable requests, then lets an
authorized dispatcher update them. The customer experience is Russian; developer documentation is English.
There are three actors: customer, dispatcher (explicit Telegram user-ID allowlist), and local simulator operator.

| Requirement | Planned behavior | Verification |
| --- | --- | --- |
| FR-01 | Russian /start, /help, appliance categories, guided conversation | Handler and simulator transcript checks |
| FR-02 | Category, summary, district, preferred window, contact preference/details, explicit consent | Field, consent, and normalization tests |
| FR-03 | Validate each step; edit/review/cancel; explicit final submission | Invalid input, cancel, review, and duplicate-submit tests |
| FR-04 | Transactional SQLite persistence and unique public reference | AT-01; restart, uniqueness, and concurrency tests |
| FR-05 | Dispatcher notification through a transport adapter; no credentials in output | Fake transport, token redaction, and failure tests |
| FR-06 | Allowlisted dispatcher commands for new/contacted/scheduled/closed | AT-02; unauthorized command and transition tests |
| FR-07 | Reference lookup restricted to the authenticated Telegram owner | AT-03; enumeration and cross-user tests |
| FR-08 | Recoverable validation and transport errors; bounded retries where appropriate | Missing-contact, blocked-chat, rate-limit, timeout tests |
| FR-09 | Local simulator exercises the same application services without token/network | AT-04; automated end-to-end demo |

Use dispatcher commands rather than a separate panel to keep the baseline small.
Production deployment, paid services, payments, CRM/spreadsheet integrations, web admin UI,
and ongoing maintenance are outside scope.

### Assumptions to make explicit in the implementation

- The background mentions names and addresses, but FR-02 requires district rather than a street address.
  Collect only the listed fields; dispatcher follow-up can arrange exact address details.
- Offer Telegram conversation or phone as contact preferences. Phone requires a validated value;
  Telegram contact requires an available customer chat identity. Do not require a public username.
- Consent precedes storing a final request. Keep incomplete drafts ephemeral for this demo;
  explain that restarting loses a draft. Cancellation stores no request.
- Preferred window is a stated preference, not a confirmed booking or availability promise.
  Define the service timezone and accepted future date/window format in configuration and README.
- Use a small configurable Russian category/district list plus a documented fallback where needed.
- Only an allowlisted dispatcher may list requests or change status; chat configuration alone
  does not authorize every member of a dispatcher group.
- Use an explicit transition policy: new -> contacted -> scheduled -> closed, with direct closure
  from new/contacted for cancelled or unserviceable requests; reject unsupported backwards transitions.
  Repeating the current status is idempotent.
- No live token is required for acceptance. Live smoke testing is optional when credentials are supplied;
  never invent or commit credentials or real customer records.

## Proposed technical design

Use a supported Python version, aiogram, SQLite, pytest, and a lightweight linter.
Day 1 verifies current official Python/aiogram/Telegram documentation and records tested versions;
pin dependencies reproducibly rather than guessing versions today.

Suggested layout (to be created during implementation):

```text
src/telegram_business_bot/
  config.py              # validated environment configuration; separate live/simulator modes
  domain.py              # request fields, validation, statuses and transition rules
  services.py            # submit, owner lookup, dispatcher updates
  storage/               # SQLite schema, migrations, repositories and outbox
  telegram/              # aiogram routers, Russian text and conversation state
  transports/            # live Telegram and deterministic fake notifications
  simulator.py           # runnable local demo over shared services
tests/                   # unit, persistence, handler and acceptance tests
examples/                # synthetic sample data and reproducible demo scenarios
docs/screenshots/        # genuine captures of the finished running simulator
```

Persist requests with internal ID, unique public reference, customer Telegram user/chat IDs,
category, problem summary, district, visit preference, contact preference/details, consent
timestamp/version, status, and created/updated timestamps. Store timestamps consistently in UTC.
Keep status history with dispatcher actor and timestamp. Use parameterized SQL and schema migrations.

Use a durable submission idempotency key tied to the authenticated user and reviewed draft.
The database must enforce unique submission keys/references; repeated or concurrent final callbacks
return the original request rather than inserting again. Telegram update de-duplication alone is insufficient.

Insert the request and notification outbox record in one transaction. A notification failure must
not roll back the customer request. Process pending notifications with bounded retries/backoff,
honor retry-after, retain failed deliveries for diagnosis, and keep the reference available to the customer.
Treat outbound delivery as at-least-once: timeouts may leave delivery uncertain, so notification
text includes the stable reference for recognizing duplicates. Do not promise exactly-once Telegram delivery.
Handle blocked chats without crashing or retrying forever. Escape user text in formatted messages;
redact tokens and personal fields from logs and exception output.

## Git and commit workflow

- `main` is the stable integration branch. Use short-lived `chore/`, `feat/`, `fix/`, `test/`,
  and `docs/` branches named for a small deliverable; no long-lived develop branch is needed.
- Bootstrap main with requirements and repository hygiene. Put this plan on `docs/implementation-plan`,
  review its diff, and integrate through a pull request. Each later milestone follows the same approach.
- Start each run by checking status and fetching origin. Never overwrite unrelated work, force-push,
  reset destructively, or commit another person's files. Resume existing automation branches/PRs before
  starting a duplicate. If changes cannot be safely attributed, report the conflict and leave them intact.
- Make several meaningful commits per day when work supports them: for example domain validation,
  its boundary tests, persistence wiring, and an independently identified fix. Aim for 2–5 coherent
  commits on substantive days; correctness and reviewability take priority over a numerical target.
  No empty commits, artificial fragmentation, backdating, or cosmetic churn to inflate activity.
- Use messages such as `feat: validate repair request fields`, `test: reject cross-user lookup`,
  and `fix: retain requests after notification failure`.
- Inspect each staged diff and run the checks relevant to that slice before committing. Push each
  meaningful completed slice to its branch, including safe partial daily progress; keep incomplete
  work in a draft PR. Never publish secrets, local databases, personal data, or logs.
- Open/update a PR with behavior and actual verification. Merge when the milestone acceptance checks
  and available CI pass and the diff has been reviewed; preserve the small commits with a merge commit.
  If branch rules require human review, leave the PR ready and continue independent authorized work.
- At final acceptance, tag `v0.1.0` on the tested main commit and push the tag. Do not deploy production.

## Daily milestones

Each row is a small deliverable with implementation and meaningful tests, not a requirement to wait
until its date to fix a dependency. Work on the earliest unfinished dependency first, respecting the
14-day window. Update the actual progress log after every run; never mark an unchecked row complete.

| Day/date (2026) | Branch suggestion | Deliverable and exit checks | State |
| --- | --- | --- | --- |
| 1 / Nov 15 | chore/project-foundation | Verify official dependency docs; package/CLI skeleton, pinned dependencies, config validation, sample env, lint/test CI; fresh setup and no-token startup checks | Complete on Nov 16; PR #3 |
| 2 / Nov 16 | feat/request-domain | Request fields, Russian categories, consent, contact/window validation, transition policy; valid/invalid boundary tests | Complete on Nov 16; PR #4 |
| 3 / Nov 17 | feat/sqlite-storage | Initial migration, transactions, unique references/idempotency keys, request/history persistence; restart, duplicate and concurrent submission tests | Complete Nov 21; PR #5 |
| 4 / Nov 18 | feat/russian-guided-form | /start, /help, guided collection and consent; mocked update tests, invalid input recovery | Complete Nov 25; PR #6 merged Nov 26 |
| 5 / Nov 19 | feat/review-submit-cancel | Review/edit/cancel/confirm and shared submit service; AT-01 including repeated callbacks, cancellation and durable confirmations | Complete Nov 26; PR #7 merged Nov 27 |
| 6 / Nov 20 | feat/dispatcher-notifications | Configured dispatcher transport and transactional outbox; fake sends, crash/restart recovery, bounded retry and token-redaction checks | Complete Nov 27; PR #8 merged Nov 28 |
| 7 / Nov 21 | feat/dispatcher-status | Allowlisted list/status commands and persisted history; AT-02 including restart, invalid transitions and unauthorized actors | Complete; PR #11 |
| 8 / Nov 22 | feat/customer-status | Owner-bound reference lookup and generic unavailable response; AT-03 for guessed references, other owners and forged input | Complete; PR #12 |
| 9 / Nov 23 | fix/telegram-failure-handling | Missing contacts, blocked chats, timeouts, rate limits, malformed updates and safe logging; deterministic failure tests | Partial: PR #8 covers blocked chats/rate limits; PR #17 covers missing phone input; PR #19 adds safe dispatcher error recovery |
| 10 / Nov 24 | feat/offline-simulator | Interactive/scripted simulator and synthetic dataset through shared services; AT-04 submission, dispatcher notification, closure without token/network | Complete Nov 28; PR #9 merged as `533b4b4` |
| 11 / Nov 25 | test/acceptance-suite | Automated AT-01–04, persistence and concurrency regression suite; establish all acceptance checks passing | Partial: AT-01/AT-04 coverage; AT-02/AT-03 pending |
| 12 / Nov 26 | docs/demo-and-screenshots | Concise English README, Russian usage examples, setup/test/sample config, genuine running demo screenshots; reproduce in clean environment | README/sample/build and packaged-wheel demo verified Nov 28; screenshots not captured |
| 13 / Nov 27 | fix/release-readiness | Resolve observed defects, check privacy/config defaults and dependency reproducibility; fresh-install full suite and offline demo | Partial Nov 28: privacy/config checks, full suite and wheel demo passed; clean dependency install not reproduced |
| 14 / Nov 28 | chore/release-v0.1.0 | Verify FR/AT matrix and all deliverables, integrate passing PRs, tag tested release, record evidence and remaining limitations; end original scheduled work | Original window ended without release tag; FR-06/07 and AT-02/03 were completed in the continuation. Screenshot, clean install and live smoke evidence remain incomplete |

## Verification and release gate

- AT-01: complete a form, confirm twice (including concurrent callbacks), verify one database record
  and the same reference; verify cancellation leaves zero final records.
- AT-02: dispatcher changes status, restart storage, and verify customer status/history reflects it;
  a non-dispatcher cannot perform the update.
- AT-03: customer B uses customer A's real reference and receives no record or sensitive fields;
  test missing/guessed references with the same outward unavailable response.
- AT-04: unset the token, deny live transport/network in the test, run the synthetic scenario,
  and show persisted creation, dispatcher notification, and closure/status lookup.
- CI runs relevant lint and automated tests on PRs and main. Capture actual commands/results in
  PRs and progress notes. No live API calls or secrets in CI; optional live smoke tests are labeled separately.
- Final clean installation must reproduce the documented demo and full suite. Deliver source,
  dependency lock/pins, sample config/data, README, genuine screenshots, and acceptance evidence.
  No screenshot placeholders or fabricated test results.

## Daily run protocol and stop conditions

1. Read requirements.md, plan.md, scheduled-task.md, applicable AGENTS.md, Git status, open PRs,
   and the progress log. Check local date in Asia/Vladivostok before editing.
2. Before Nov 15, make no implementation changes. The original window ended Nov 28; the authorized
   continuation runs through Feb 28, 2027. After that date, make no new implementation changes;
   report final state and disable the task if a supported tool allows it.
3. Select today's milestone or the earliest unfinished prerequisite. Complete a bounded, reviewable
   slice, validate it, commit, and push. Do not rush unfinished features to satisfy the calendar.
4. Review CI/PR state, merge only passing reviewed work, and record branch, commit SHAs,
   tests, PR URL, blockers, next step, and whether each commit was successfully pushed.
5. If auth/network/permissions block a push, preserve local commits, report the exact failure, and
   continue only independent safe local work. Never count a failed push as publication.
6. If a run was missed, resume from durable progress rather than reimplementing completed work;
   record schedule risk. Do not extend beyond the end date without the user's instruction.

## Progress log

| Date | Work and verification | Blockers / next step |
| --- | --- | --- |
| 2026-11-14 | Read all requirements; created public GitHub repository; prepared analysis, 14-day plan and schedule prompt. No application code implemented. | Local app schedule cannot be created with this session's tools. Activate it manually with scheduled-task.md; implementation starts Nov 15. |
| 2026-11-14 | Subsequently created the daily app task using newly available app tools; verified ACTIVE status and saved recurrence through Nov 28, attached to this conversation. | Earlier scheduling blocker resolved. Implementation starts Nov 15 at 10:00 Asia/Vladivostok; unattended GitHub permissions remain subject to runtime policy. |

| 2026-11-16 | Foundation catch-up: Python 3.12.10 package, aiogram 3.32.0 and fully pinned dependencies, validated config/sample env, Russian CLI configuration check, Linux/Windows CI. Commits `81d9133`, `6c875e8` pushed to `chore/project-foundation`; PR https://github.com/nexoradev1221/telegram_business_bot/pull/3. Local lint passes, 20 tests pass, no-token smoke check passes; wheel/sdist build passes. Documented setup reproduced in a second clean environment with 20 passing tests. Fixed real cp950 Russian-output failure with subprocess regression. | No Nov 15 implementation was found in Git history; resumed earliest prerequisite. CI and PR integration are checked before merge. Next: Nov 16 request-domain milestone. AT-01–04 remain unimplemented. |

| 2026-11-16 | Request-domain milestone: consented draft validation, Russian configurable catalogs, normalized summary/phone fields, private Telegram identity constraints, UTC visit preferences and complete status-transition policy. Commits `0c48779` and `2b9bef3` pushed to `feat/request-domain`; PR https://github.com/nexoradev1221/telegram_business_bot/pull/4. Full local suite: 82 passing tests; lint/format/diff checks pass. Reproduced and fixed a year-0001 timezone-underflow crash; tests now reject extreme dates before conversion. Foundation PR #3 merged at `ce62f24` after Linux/Windows CI passed. | Finish domain PR CI/integration before dependent work. Next milestone: Nov 17 SQLite migration, durable references/idempotency, status history and persistence tests. No live token used; full acceptance tests and simulator remain pending. |
| 2026-11-21 | SQLite persistence milestone: schema, transactional request submission, unique public references and idempotency, status history, owner-only lookup, dispatcher allowlist, and notification outbox. PR #5 merged at `8948aed`; branch commit `c42b2b4`. 114 tests passed with lint/format checks; Linux and Windows CI passed. | Next: guided Telegram form. Outbox sending and live integration remain pending. |
| 2026-11-25 | Guided form milestone: Russian /start and /help, category/problem/district/visit/contact collection, summary review, explicit consent, cancel, stable submission key and validated SQLite persistence; wired to live aiogram polling. Commits `426b8dc` (form) and `c20f98f` (handler tests) pushed to `feat/russian-guided-form`. Ruff check/format and full suite pass (117 tests). PR [#6](https://github.com/nexoradev1221/telegram_business_bot/pull/6) merged Nov 26 as `25dd83b` after both Linux and Windows checks passed. Official [aiogram 3.32.0 FSM storage docs](https://docs.aiogram.dev/en/v3.32.0/dispatcher/finite_state_machine/storages.html) confirm in-memory drafts are lost on restart; the flow says so. | Schedule caught up from the earliest dependency after missed daily work. Notification delivery, simulator and acceptance evidence remain unfinished. |
| 2026-11-26 | Review/edit/submit milestone: review offers field editing and returns to the updated review while retaining the draft idempotency key; repeated consent submissions return one stable reference and create one row. Commits `b2a15c8` (feature) and `ed785c5` (tests) pushed to `feat/review-submit-cancel`; local Ruff check/format, diff check and full suite pass (119 tests). PR [#7](https://github.com/nexoradev1221/telegram_business_bot/pull/7) merged Nov 27 as `a48fdd9` after both Linux and Windows checks passed. Official [aiogram 3.32 Command filter docs](https://docs.aiogram.dev/en/v3.32.0/dispatcher/filters/command.html) reviewed. | Next: durable outbox delivery with fake transport/retry tests. No live token or Telegram request used. |
| 2026-11-27 | Dispatcher notification milestone: workers read due SQLite outbox rows, format Russian details in the configured service timezone, send through an aiogram adapter, mark success, honor `retry_after`, retry network/unknown errors with bounded attempts, and terminally record blocked/malformed destinations. Generic error codes avoid storing tokens, user text or exception payloads. Commits `6316082` (implementation) and `4b658a3` (tests) pushed to `feat/dispatcher-notifications`. Ruff check/format, diff check and full suite pass (126 tests); fakes cover send success, restart-durable pending retry, rate limit, terminal blocked-chat errors, five-attempt cutoff and redaction. PR [#8](https://github.com/nexoradev1221/telegram_business_bot/pull/8) merged Nov 28 as `8b2c5e0` after all Ubuntu and Windows checks passed. Official [Telegram Bot API](https://core.telegram.org/bots/api#sendmessage) and [aiogram 3.32 error docs](https://docs.aiogram.dev/en/v3.32.0/dispatcher/errors.html) reviewed. | Next: dispatcher commands, customer status lookup and offline demo. No live credentials or Telegram calls. |
| 2026-11-28 | Final simulator/release-readiness run: PR #8 merged as `8b2c5e0`; PR #9 merged as `533b4b4` after all Ubuntu and Windows checks passed. Added `--demo`, packaged synthetic sample data, shared SQLite/outbox/status workflow, and refreshed README. Simulator creates one request, emits a console dispatcher notification, closes it and verifies owner history in a temporary database; the CLI demo ignores live-mode/token settings. Commits `2f25405` (implementation), `5d42de0` (tests), `d95f5c5` (README), and `906d800` (final plan/schedule record) pushed; simulator code is merged to main. Ruff check/format passed; full suite: 127 passed; `--demo` and `--check-config` passed; wheel and sdist built; packaged-wheel CLI demo passed. The computer-use runtime exited before desktop inventory because its security environment could not be created, so no genuine screenshot was captured. | No release tag: dispatcher list/status commands and customer status command are absent; AT-02/AT-03 and live Telegram smoke are unverified; clean dependency install and screenshots are missing. The 14-day automation was deleted after the final scheduled run. |
| 2026-11-30 | Three-month continuation requested for Dec 1, 2026–Feb 28, 2027; app automation `implement-telegram-business-bot-3-month-plan` was later created and verified ACTIVE after one invalid-argument correction and a successful retry. FR-06 dispatcher `/requests` and `/set_status` commands merged in PR [#11](https://github.com/nexoradev1221/telegram_business_bot/pull/11) at `1e56ec2`. FR-07 customer `/status` checks private chat, reference format and owner identity; unavailable cases share one Russian response, while authorized users see only reference and status. Commits `3542ee5`, `8463e8e`, `b8486d5`, and progress record `90990b3` pushed; PR [#12](https://github.com/nexoradev1221/telegram_business_bot/pull/12) merged at `0a6073a`. Ruff, format, compileall and focused tests (3 passed); Ubuntu and Windows CI both pass. | Daily continuation runs at 10:00 Asia/Vladivostok through Feb 28. Next: integrate AT-03 with dispatcher updates/restart and verify uniform unavailable responses. |
| 2026-11-30 | AT-02/AT-03 acceptance coverage expanded: dispatcher status update, repository reopen, durable customer status/history, unauthorized dispatcher, cross-owner reference and missing reference with matching unavailable response. Commits `4ab1016` (tests) and `084c1d9` (progress log) pushed; PR [#14](https://github.com/nexoradev1221/telegram_business_bot/pull/14) merged at `cbe2370`. Ruff check/format, focused customer status suite (4 passed), diff check, Ubuntu CI and Windows CI pass. | Continue via active daily app schedule through Feb 28; next unfinished work is AT-03/FR-08. |
| 2026-12-05 | Corrected the active heartbeat recurrence from 10:00 UTC to 00:00 UTC so it runs at the requested 10:00 Asia/Vladivostok; app returned ACTIVE. FR-08 missing phone input now keeps the customer in the phone state and gives a specific retry prompt; review copy no longer labels absent phone data as Telegram contact. Commits `b0fbd36` (fix), `104169f` (tests), and `d75a8f2` (progress) pushed to `codex/fix-missing-phone-recovery`; PR [#17](https://github.com/nexoradev1221/telegram_business_bot/pull/17) merged at `ca064f5` after Ubuntu/Windows CI passed. Ruff check/format, compileall and diff check pass; focused tests: 2 passed. | Malformed Telegram update recovery remains. Recurrence date guard is Dec 1–Feb 28; the next scheduled run is 00:00 UTC / 10:00 local. |
| 2026-12-09 | FR-08 update-error recovery: registered an aiogram dispatcher-level handler; logs only update ID and exception type, sends a generic retry only for parsed private messages, and suppresses API errors when that reply fails. Commits `813e718` (handler), `8d48297` (tests), and `e3b871c` (progress log) pushed to `codex/fix-update-error-recovery`; PR [#19](https://github.com/nexoradev1221/telegram_business_bot/pull/19) merged at `5ebf33b` after Ubuntu/Windows CI passed. Ruff check/format, compileall, diff check and focused tests (3 passed) succeed. Official [aiogram 3.32 error handler docs](https://docs.aiogram.dev/en/v3.32.0/dispatcher/errors.html) reviewed. | Continue FR-08 malformed payload behavior and AT-04/clean install. Schedule active at 00:00 UTC (10:00 Asia/Vladivostok) through Feb 28. |
| 2026-12-10 | AT-04 simulator test now unsets all live credentials/config and denies socket connections while exercising request creation, outbox console notification, closure and customer lookup. README no longer incorrectly says `/status` is unavailable. Commits `9f9f82f` (test), `3867217` (docs) and `d1a63b9` (progress log) pushed; PR [#21](https://github.com/nexoradev1221/telegram_business_bot/pull/21) merged at `3dca737` after Ubuntu/Windows CI passed. Ruff check/format, diff check and focused test (1 passed) succeed. | Continue AT-04 and clean-install reproducibility. Schedule active at 00:00 UTC (10:00 Asia/Vladivostok). |
| 2026-12-20 | Completed the clean-install prerequisite in a fresh Python 3.12.10 venv: pinned dependencies and editable install succeeded; full suite 140 passed; Ruff check and format passed; `--check-config` and token-free `--demo` passed. The documented default `python -m build --no-isolation` failed on Windows with WinError 206; updated README to use `.build-sdist`, added it to `.gitignore`, and verified the documented sdist+wheel build succeeds. Commits `0a51f3a`, `d21395a`, `ca84bce`, `7b84ad1`, and `7a13a12` were pushed on `codex/docs-dec20-install-blocker`; the stale November task prompt in `scheduled-task.md` is now labeled historical. PR [#23](https://github.com/nexoradev1221/telegram_business_bot/pull/23) was last verified open and mergeable at head `ca84bce` with Ubuntu/Windows checks pending. After the later commits, GitHub API checks failed with `error connecting to api.github.com`, so current PR state and CI are unverified. The daily heartbeat remains active through 2027-02-28 at 10:00 Asia/Vladivostok. | Retry GitHub API, verify PR #23 checks on latest head `7a13a12`, and merge only after Ubuntu and Windows pass. Then continue release-readiness; genuine screenshots and optional live smoke evidence remain outstanding. |
