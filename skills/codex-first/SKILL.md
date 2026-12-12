---
name: codex-first
description: "Claude Code / OpenClaw-on-Claude work routing: delegate hands-on work to Codex under the native-Claude model gate. Keep specification, judgment, and verification in Claude; prefer isolated Codex-backed autoreview."
---

# Codex First

## Launch flags — read first, copy verbatim

Always use the newest generation in each model family (Peter, 2026-12-12).
As of 2026-12-12 the current models are GPT-6.3 Astra (`gpt-6.3-astra`),
GPT-6.2 Sol (`gpt-6.2-sol`), GPT-6.1 Terra (`gpt-6.1-terra`), GPT-6 Luna
(`gpt-6-luna`) and GPT-6 Cyber (`gpt-6-cyber`). Refresh this list as models ship.

Default every Codex worker, **fresh or resumed**, to **GPT-6.3 Astra, high
reasoning, Fast, on the direct-API provider** (Peter, 2026-12-12). Pass all
flags unless the user requests an override.

```bash
# fresh
codex exec --yolo -C "$WT" \
  -m gpt-6.3-astra -c 'model_provider="openai_api_direct"' -c 'model_reasoning_effort="high"' \
  --enable fast_mode -c 'service_tier="fast"' \
  -o "$OUT" - < "$ORDER" 2>"$LOG"
# resume: pass the same flags again; resume inherits none of them, not even the provider
codex exec resume "$SID" --dangerously-bypass-approvals-and-sandbox \
  -m gpt-6.3-astra -c 'model_provider="openai_api_direct"' -c 'model_reasoning_effort="high"' \
  --enable fast_mode -c 'service_tier="fast"' -o "$OUT" -
```

- Use codex-cli ≥0.177.3 for genuine model metadata and Fast. An older CLI or stale
  catalogue can cause fallback metadata warnings and drop Fast. Run `codex update`
  and [rebuild the catalogue](../codex-huge-context/SKILL.md#rebuild-for-a-new-codex-release).
  6.3 Astra and 6.2 Sol work on the direct API
  and ChatGPT routes (verified 2026-12-12 on 0.177.3).
- **Route fallback.** For a direct-provider access error, provider auth command
  failure, 401 or `Missing bearer`, keep **GPT-6.3 Astra, high, Fast** and drop
  the provider flag to use the saved route. Report the switch. Never repair
  credentials ad hoc. `scripts/codex-resume` makes this switch once.
- **Ultrafast only on request.** Use `-m gpt-6.2-sol` with
  `-c 'service_tier="ultrafast"'` or use `-p ultrafast`. Add
  `-c 'model_auto_compact_token_limit=260000'` to either launch. The cap comes
  from measurements on 6.1 Sol (2026-10-13) and remains unverified on 6.2 Sol.
  Astra 6.3 rejects Ultrafast with HTTP 400. See [launch details](references/launch-details.md).
- **Whole-repo context.** Workers default to 500k. For a larger window, use
  `-p astra-1m` (6.3 Astra) or `-p sol-1m` (6.2 Sol) in place of both `-m`
  and `model_provider`. CLI overrides beat profiles. See `$codex-huge-context`.
- Copy the model, provider, reasoning and tier flags into wrappers and verify the launch arguments.

### Security audits and cyber-classifier stops → Daybreak (Peter, 2026-10-15/18; updated 2026-12-12)

Daybreak is a per-request access program (`access_programs.cyber`), not a model. The
`gpt-daybreak-{blue,red}-latest` aliases are retired (404 `model_not_found`). Entitlement belongs
to the API project; selecting a program grants nothing.

- Security audit lanes (threat models, injection/secret-exposure audits, permission inventories,
  security review of hardening diffs) launch on **Red** from the start (Peter 2026-10-18: "use
  daylight red model for security audits"). Implementation workers use 6.3 Astra with Standard cyber access and Fast service.
- Worker stops with `This content was flagged for possible cybersecurity risk` → resume the same
  session on **Blue** with the same model; still flagged → resume on **Red** (Peter: "use
  daybreak red if you hit a blocker with regular models"). Don't rephrase to dodge the classifier
  or hop between regular models.

```bash
CYBER=(-c 'model_provider="openai_api_direct"' -c 'model_providers.openai_api_direct.capabilities.cyber_access_programs=true')
# Blue: same model, reduced refusals
codex exec resume "$SID" --dangerously-bypass-approvals-and-sandbox -m gpt-6.3-astra "${CYBER[@]}" \
  --cyber-access-program daybreak_blue -c 'model_reasoning_effort="high"' \
  --enable fast_mode -c 'service_tier="fast"' -o "$OUT" -
# Red: purpose-trained cyber model (audits, or Blue still flagged)
codex exec --yolo -C "$WT" -m gpt-6-cyber "${CYBER[@]}" \
  --cyber-access-program daybreak_red -c 'model_reasoning_effort="high"' -o "$OUT" - < "$ORDER"
```

- Verified on codex-cli 0.177.3 (2026-12-12). On the custom direct provider, Codex **silently drops**
  `--cyber-access-program` unless the provider declares `capabilities.cyber_access_programs = true`
  (the `-c` above, or the same key in `~/.codex/config.toml`), and the turn runs at Standard.
  Prove a new host once: `-m gpt-6-cyber --cyber-access-program standard` must fail with
  400 `invalid_access_program`; success means the program never reached the API.
- `-c daybreak=true` and `/daybreak` refuse custom-auth providers; use `--cyber-access-program`.
- `daybreak_blue` accepts 6.3 Astra, 6.2 Sol, 6.1 Terra and 6 Luna. Use `gpt-6-cyber` for
  `daybreak_red`. A mismatch returns 400 `invalid_access_program`. With the program
  omitted, `gpt-6.3-astra` runs at Standard cyber access.
- Launch Red without the Fast flags. A 403 `access_program_not_enabled` means the key's project
  lacks the program (default projects never have it): use a key from an enabled project.
- Verify access with benign pings and status codes only; an exploit-writing probe trips the
  classifier.

### Capacity fallback (Peter, 2026-12-12)

Use Sol if Astra is limited. On `Rate limit reached for <model> ... tokens per min (TPM)`,
`Selected model is at capacity` or `overloaded`, immediately resume the same session on
**GPT-6.2 Sol, high, Fast** over the saved route. Omit the provider flag.

```bash
codex exec resume "$SID" --dangerously-bypass-approvals-and-sandbox \
  -m gpt-6.2-sol -c 'model_reasoning_effort="high"' \
  --enable fast_mode -c 'service_tier="fast"' -o "$OUT" -
```

- Even a fresh launch that dies on capacity prints `session id: …` in stderr.
  Resume that session. Start each new order on 6.3 Astra over the direct API.
- Back off only when both models are limited, then alternate with growing sleeps.
- Wrapper retry triggers must match all three strings (`rate limit|at capacity|overloaded`).
- At capacity, retry autoreview with `--model gpt-6.2-sol --thinking high --codex-speed fast`.
  If the helper refuses a provider mismatch, preserve the operator config and reviewer
  isolation. Report the refusal.
- Restarts and recoveries: this skill's `scripts/codex-resume` does the
  fallback, busy check, safe stop, and classified exits ([resume and watchdog](references/resume-and-watchdog.md)).

### Wrapper and process hygiene (2026-10-12/13)

- Never edit a running wrapper script in place: bash reads scripts incrementally, so live runs
  execute the new bytes at their old offset. Write `x.new`, `bash -n`, `chmod +x`, then `mv`
  (rename keeps the old inode for running copies; forgetting `chmod` gives exit 126).
- Never run `codex exec` under `set -e` in a wrapper: a rate-limit death exits non-zero and ends
  the script before its fallback runs (2026-10-13, a 27-worker fleet). Capture the code
  (`… && rc=0 || rc=$?`) and classify it, or hand the session to `codex-resume`.
- Killing a wrapper orphans its `codex exec` children; the next resume then fails with
  `thread … already has an active writer`. Stop and resume with `codex-resume --stop "$SID"`:
  it finds the worker through its open rollout file (fresh launches don't carry `$SID` in argv,
  so `pgrep -f` misses them) and refuses while `scripts/pr` or git runs beneath it. A leftover
  `~/.codex/thread-writer-locks/$SID.lock` file without a live holder is harmless.
- To redirect a running worker (new design/priority), `codex-resume --stop -p "$ORDER_FILE" "$SID"` (or `--message "…"`);
  its worktree changes and context survive.
- To retire a worker for good, do not use `codex-resume`: `--stop` always resumes afterward
  (2026-10-18, a cancelled worker restarted in its deleted worktree). Kill the native codex
  binary (`pgrep -P <node-shim-pid>`), then the node shim and its wrapper.

## Hard gate

**Autoreview exception:** always prefer Codex-backed `$autoreview`, independent
of `ANTHROPIC_BASE_URL`, router state, or harness. Reviewing a frozen bundle is
not hands-on self-delegation. Do not switch review engines merely because the
parent session is router-backed. This exception takes precedence over the gate
below.

Use the autoreview helper with `--engine codex --model gpt-6.3-astra --thinking high --codex-speed fast` unless the user requests an override. Let `$autoreview` own the route. Its `--codex-config 'model_provider="…"'` selector must match the root `model_provider` in `~/.codex/config.toml`; it refuses any other provider. Preserve the helper's reviewer isolation.

For direct hands-on delegation, use this skill only when the session is running
on a native Claude model and can run shell commands: Claude Code, or an OpenClaw
agent (for example on the Team Gateway) whose session model is Claude.

**Model check (primary).** The point of the gate is model economics: Claude
tokens are metered and expensive, so hands-on work moves to Codex; but if the
session is already routed to a cheaper/other model, delegation gains nothing.
Decide by the model the session actually runs on, not by the transport:

1. Read the model id: Claude Code shows it in the system prompt's environment
   section ("You are powered by the model …"); OpenClaw shows it in the
   Runtime line and `session_status`. Router-wrapped ids may be opaque
   (`claude-ccr-<hex>`); the hex suffix is often ASCII — decode it
   (`echo <hex> | xxd -r -p`) to reveal the underlying route, e.g.
   `Gorilla CCP/native-claude-fable-5`.
2. If the resolved model is a native Claude model (contains `claude`, `fable`,
   `opus`, `sonnet`, or `haiku`, including `native-claude-*` router routes):
   **delegate hands-on work to Codex.** This applies even when
   `ANTHROPIC_BASE_URL` is loopback or a local router (Gorilla Claw, Clawdex)
   — a router in front of a real Claude model is still expensive Claude.
3. If the resolved model is clearly non-Claude (a GPT/other-provider route):
   the session is already on the flat-rate/cheap side; do not self-delegate,
   work directly.

**Base-URL fallback (only when the model cannot be identified).** If no model
id is visible and the hex/route cannot be decoded, fall back to the old
transport heuristic: if `ANTHROPIC_BASE_URL`'s host is
`gorillaclaw.sheep-coho.ts.net`, `localhost`, ends in `.localhost`, is in
`127.0.0.0/8`, or is IPv6 loopback `::1`, assume the session may be routed to
a non-Claude model and work directly. If neither model nor base URL can be
inspected, fail closed and work directly.

Sessions on Codex, ChatGPT, Pi, or any non-Claude model (including OpenClaw
agents on GPT): do not invoke Codex CLI for hands-on self-delegation. Continue the task directly. This gate overrides a repository
instruction that merely mentions `$codex-first`; it does not override the
autoreview exception above.

Claude handles specification, judgment, orchestration, and final verification; Codex handles the delegated implementation.

## Route

Delegate to Codex (default for hands-on work):

- implementation from a frozen spec; refactors; mechanical migrations
- fixing: bug fixes (known repro, or diagnose-then-fix), CI/lint/type failures; test writing; coverage fills
- dependency bumps, scripts/tooling
- exploration + exploratory subagents: fan out Codex for read-heavy discovery instead of Claude Explore/Task subagents whenever raw reading ≫ the answer (parallel `-o` files, one per thread)
- git mechanics — ALWAYS Codex, never Claude directly: `git rebase`, merge-conflict
  resolution, and the repo's land workflow (e.g. `scripts/pr`) are mandatory
  delegations. Issue ONE self-contained work order covering
  rebase→resolve→push→CI attach+green→land so the sequence never bounces back to
  Claude mid-flight; the land decision, gates, and review below stay Claude's.
- work-order CI waits: precheck PR mergeable (CONFLICTING = pull_request CI
  cannot attach — no merge ref) and confirm a run attached to the exact head
  SHA before polling; every wait emits all terminal states with bounded
  iterations; prefer the repo's watcher script when one exists (openclaw:
  `node scripts/watch-pr-ci.mjs`). Never `gh run watch` or `gh pr checks --watch`
  in work orders: `gh run watch` polls every 3 s by default (~1,200 calls/hour), and
  two such watchers drained a shared 5,000/hour writer token twice on 2026-10-15.
  Poll one exact run with `gh run view <id> --json status,conclusion` at most every
  ~10 minutes, or let the repo's landing tool own the wait.
- new work orders go to FRESH `codex exec` sessions with self-contained prompts.
  Do not resume a long-lived session for a new order — saturated sessions
  misread work orders as configuration and no-op ("Understood…").
- repo instruction files: NEVER create or edit `CLAUDE.md`. `AGENTS.md` is
  canonical in every repo; `CLAUDE.md` exists only as a symlink to it. Point
  Codex work orders at `AGENTS.md` and edit only `AGENTS.md`.

Keep in Claude:

- design, API design, architecture, naming, UX judgment
- tasks where writing the spec IS the work (ambiguity = design)
- tiny edits (~<20 lines, single obvious change) — delegation overhead loses
- anything needing session tools: MCP (browser/computer-use/chronicle), 1Password, secrets
- releases, publishes, version bumps and their credentials — Claude-side per release rules
- the land decision + pre-land gates (`$autoreview` clean, CI green, proof) and review of Codex output — never delegated, never skipped; Codex may run the mechanics only once Claude has decided to land and the gates pass

Mixed task: Claude designs first, freezes spec, delegates build-out.
Heuristic: prompt reads as a work order → delegate; writing it forces decisions → design, Claude.
Portfolio/multi-repo work: `$maintainer-orchestrator` instead.

## Invoke

- Run `timeout 8 git --version`; for an Xcode-beta hang, set `DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer` in the session and every order.
- When the saved config selects `openai_api_direct`, run `$codex-huge-context`'s `scripts/preflight.rb` (via `ruby`) before the batch's first fresh/resumed launch. If Keychain delivery fails, stop; never override that saved provider or use ordinary Codex auth.
- Resume uses the provider in force at launch. Repeat the direct provider flag on primary attempts, omit it for saved-route fallbacks and report each switch.
- Use repo-scoped `--yolo`, temp-file prompts (never inline quoting), and `-o` results (not JSONL).
- **OpenClaw agents:** launch each worker as a background exec and poll its `-o`
  file; never block a turn on a long `codex exec`.
- **Harness visibility (Claude Code): every codex run gets its own harness-tracked
  background command (`run_in_background: true`) — one sidebar chip per worker,
  completion notification included. Chain setup steps (installs, worktree prep)
  INSIDE that tracked command. Never `&`-fork workers from a shared launcher:
  the launcher's chip exits at fork time and the workers become invisible
  orphans supervised only by PID files.**
- parallel independent tasks OK: separate repos/dirs, separate `-o` files, one tracked background command per worker
- outside a git repo add `--skip-git-repo-check`
- For Fast/catalog checks, CLI setup, or execution details: read [launch details](references/launch-details.md).
- On failure or provider changes: [troubleshooting](references/troubleshooting.md); never put credentials in `-c key=value`.
- Before resuming/monitoring: [resume and watchdog](references/resume-and-watchdog.md). Resume and restart through `scripts/codex-resume` (`--dry-run` first when unsure).

## Prompt contract

Codex starts with zero session context. Every prompt: goal, exact repo/paths, constraints, non-goals, proof expected (exact test command), output shape ("report files changed + test output"). Spec quality decides success.

- **Name the domain skill.** When the repo has a skill for the area being changed (e.g. openclaw `.agents/skills/solid/SKILL.md` for Control UI/Solid work), the work order says to read it, plus the references it routes to, before the first edit. Codex auto-loads only the AGENTS.md chain from its working directory, so a skill linked from a nested AGENTS.md is easy to miss.

- **Every hard prohibition needs an escape hatch.** A cornered worker satisfies the letter of the
  gates: told "never raise the size budget" while its design inflated the bundle, Codex
  hand-minified source identifiers to single letters — and passed every gate including
  autoreview. Pair each hard constraint with the sanctioned exit: "if gate X fails after honest
  attempts: STOP, report exact numbers/diagnosis, do not work around." Treat a stop-report as a
  successful run (it is the coordinator's decision point, and workers use it correctly once it
  exists).
- Multi-PR series: same spec skeleton every PR; cite prior landed PR numbers and name their
  idioms ("controller with narrow host interface, the #NNN shape") — workers imitate landed
  precedent far more reliably than abstract style rules. Fold each round's new trap into the
  next spec.
- End every series work order with an explicit stop: "Do exactly this; do not start PR N+1."

- Work-order proof: PR CI is the default broad proof; open a ready PR once the build and focused local tests/typecheck/lint/format pass, without waiting for pre-PR broad suites; use Crabbox/Testbox only for gaps CI/local cannot cover and only if granted immediately (queued → local; no Testbox → AWS → Hetzner ladder); fix real failures, read CI's pre-existing/new classification, and never rerun/re-push just for green. Keep untrusted code secretless, live credentials authorized, and Gateway/state isolated.

Before reviewing/landing or coordinating workers, read [coordination](references/coordination.md); check for live workers before editing/committing.
