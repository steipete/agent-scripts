---
name: codex-first
description: "Claude Code / OpenClaw-on-Claude work routing: delegate hands-on work to Codex under the native-Claude model gate. Keep specification, judgment, and verification in Claude; prefer isolated Codex-backed autoreview."
---

# Codex First

## Launch flags — read first, copy verbatim

Default every Codex worker, **fresh or resumed**, to **GPT-6.3 Astra, high
reasoning, on the direct-API provider** (Peter, 2026-12-12: "use astra 6.3 for any new
coding"), with the Fast tier flags (`service_tier="fast"`, sent as API `priority`; Peter,
2026-10-30). Pass all of them unless the user requests an override.

```bash
# fresh
codex exec --yolo -C "$WT" \
  -m gpt-6.3-astra -c 'model_provider="openai_api_direct"' -c 'model_reasoning_effort="high"' \
  --enable fast_mode -c 'service_tier="fast"' \
  -o "$OUT" - < "$ORDER"
# resume: pass the same flags again; resume inherits none of them, not even the provider
codex exec resume "$SID" --dangerously-bypass-approvals-and-sandbox \
  -m gpt-6.3-astra -c 'model_provider="openai_api_direct"' -c 'model_reasoning_effort="high"' \
  --enable fast_mode -c 'service_tier="fast"' -o "$OUT" -
```

- Verified 2026-12-12 with codex-cli 0.177.3: 6.3 Astra answers on both the direct-API provider
  and the saved ChatGPT route. That CLI warns that 6.3 Astra uses fallback model metadata and
  that `fast`/`ultrafast` are not advertised for it, then omits the tier, so it runs at the
  standard tier. Both warnings are expected; keep the Fast flags so the tier applies once the
  catalog advertises it. `codex exec resume` uses the provider in force at resume time, not the
  session's recorded one: pass the provider flag on every resume.
- **Route fallback:** the direct provider unusable (access error, `provider auth command …
  exited`, 401/`Missing bearer`) → run the same order on **GPT-6.3 Astra, high, Fast** over the
  saved route (drop the provider flag) and say so in the report. Never repair credentials ad hoc.
  `scripts/codex-resume` does this switch automatically.
- Minimum model: 6.2 Sol (Peter, 2026-12-12). Never launch or fall back to 6.1 Sol or older
  unless the user asks (for example for Ultrafast, below). 6.2 Sol is API-only here (the ChatGPT
  route answers 400 `model_not_found`), so it always needs `-c 'model_provider="openai_api_direct"'`.
- Old Codex CLIs silently omit tiers they do not know (codex-cli 0.147 on Team warned
  `not advertised` and sent no tier); keep the CLI current. Verified on Team with 0.166.0,
  2026-10-30.
- Ultrafast only on request, and only on 6.1 Sol (not advertised for 6.2): use `-m gpt-6.1-sol`
  on a route whose catalog lists the tier (launch details), swap in
  `-c 'service_tier="ultrafast"'`, and add `-c 'model_auto_compact_token_limit=260000'`. It is served up to ~282k prompt tokens, flaky at
  288–294k, and silently `fast` at ≥300k (measured 2026-10-13); the 260k cap keeps it there.
  Rollouts record only the requested tier; prove the served tier with a direct probe
  (`response.service_tier`). Details: [launch details](references/launch-details.md).
- Context: workers get the base 500k window. Only when the order needs a whole-repo context,
  launch with `-p sol61-1m` (or `-p astra-1m`) **instead of** the `-m`/`model_provider` flags:
  CLI overrides beat the profile, and those profiles pin 6.1 Sol/Astra on the direct provider
  because the 1M catalogue has no genuine 6.2 entry yet. Both sit below the 6.2 Sol minimum, so
  use them only when the user asks for 1M context. See `$codex-huge-context`.
- Copy all model/provider/reasoning/tier flags into wrappers; override only on user request.
  Verify launch arguments (`fast` default; requested `ultrafast` is valid on 6.1 Sol).

### Security audits and cyber-classifier stops → Daybreak (Peter, 2026-10-15/18; reworked 2026-11-23)

Daybreak is a per-request access program (`access_programs.cyber`), not a model. The
`gpt-daybreak-{blue,red}-latest` aliases are retired (404 `model_not_found`). Entitlement belongs
to the API project; selecting a program grants nothing.

- Security audit lanes (threat models, injection/secret-exposure audits, permission inventories,
  security review of hardening diffs) launch on **Red** from the start (Peter 2026-10-18: "use
  daylight red model for security audits"). Implementation workers stay on the default model (6.3 Astra) at Standard.
- Worker stops with `This content was flagged for possible cybersecurity risk` → resume the same
  session on **Blue** with the same model; still flagged → resume on **Red** (Peter: "use
  daybreak red if you hit a blocker with regular models"). Don't rephrase to dodge the classifier
  or hop between regular models.

```bash
CYBER=(-c 'model_provider="openai_api_direct"' -c 'model_providers.openai_api_direct.capabilities.cyber_access_programs=true')
# Blue: same model, reduced refusals
codex exec resume "$SID" --dangerously-bypass-approvals-and-sandbox -m gpt-6.3-astra "${CYBER[@]}" \
  --cyber-access-program daybreak_blue -c 'model_reasoning_effort="high"' -o "$OUT" -
# Red: purpose-trained cyber model (audits, or Blue still flagged)
codex exec --yolo -C "$WT" -m gpt-6-cyber "${CYBER[@]}" \
  --cyber-access-program daybreak_red -c 'model_reasoning_effort="high"' -o "$OUT" - < "$ORDER"
```

- Needs codex-cli ≥0.171.0. On the custom direct provider, Codex **silently drops**
  `--cyber-access-program` unless the provider declares `capabilities.cyber_access_programs = true`
  (the `-c` above, or the same key in `~/.codex/config.toml`), and the turn runs at Standard.
  Prove a new host once: `-m gpt-6-cyber --cyber-access-program standard` must fail with
  400 `invalid_access_program`; success means the program never reached the API.
- `-c daybreak=true` and `/daybreak` refuse custom-auth providers; use `--cyber-access-program`.
- `daybreak_blue` goes on mainline models (6.2/6.1/6 Sol, Astra, Terra, Luna); `daybreak_red` only on
  cyber models (`gpt-6-cyber`, `gpt-5.6-cyber`). A mismatch returns 400 `invalid_access_program`
  naming the right program. Omitted, `gpt-6.2-sol` runs at Standard.
- Launch Red without the Fast flags. A 403 `access_program_not_enabled` means the key's project
  lacks the program (default projects never have it): use a key from an enabled project.
- Verify access with benign pings and status codes only; an exploit-writing probe trips the
  classifier.

### Capacity fallback (Peter, 2026-10-12)

Org TPM caps apply per model (6.1 Sol: 40M tokens/min, 2026-10-12). Worker or resume fails with
`Rate limit reached for <model> ... tokens per min (TPM)`, `Selected model is at capacity`, or
`overloaded` → resume that same session on **GPT-6.2 Sol, high, Fast, on the direct-API provider**
immediately; no waiting loop. Never fall back below 6.2 Sol (Peter, 2026-12-12: "6.2 sol at least").
(Before 2026-12-12 the default was Sol and this fallback was Astra; Peter, 2026-10-12: "use astra
if sol has rate limits". With 6.3 Astra as the default, Sol is the other family.)

```bash
codex exec resume "$SID" --dangerously-bypass-approvals-and-sandbox \
  -m gpt-6.2-sol -c 'model_provider="openai_api_direct"' -c 'model_reasoning_effort="high"' \
  --enable fast_mode -c 'service_tier="fast"' -o "$OUT" -
```

- 6.2 Sol is API-only (the ChatGPT route answers 400 `model_not_found`), so the fallback always
  carries the provider flag. If the direct provider itself is unusable, only 6.3 Astra over the
  saved route remains: back off and retry on it rather than dropping to an older model.
- Resuming across Sol and Astra keeps the thread (verified 2026-10-12: Sol-created session resumed on Astra and replied).
  Fresh orders at capacity: same flags with `codex exec --yolo -C "$WT"`; a fresh launch that dies
  on capacity already has a session id in stderr (`session id: …`) — resume that, don't relaunch.
- Back off only when 6.3 Astra and 6.2 Sol are both limited; then alternate with growing sleeps.
- Wrapper retry triggers must match all three strings (`rate limit|at capacity|overloaded`);
  matching only "rate limit" made capacity failures exit instead of falling back.
- Autoreview at capacity: `--model gpt-6.3-astra --thinking high` (6.3 Astra serves on both routes; the CLI omits Fast for it). If autoreview
  refuses because its provider/route doesn't match operator config, don't change config — review
  with a fresh-context subagent (diff + brief) and say so in the PR.
- New workers still start on 6.3 Astra (direct API); fall back per worker, only on the capacity error.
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

Use the autoreview helper with `--engine codex` and its own model and route defaults (`$autoreview` owns them) unless the user requests an override. Its `--codex-config 'model_provider="…"'` selector must match the root `model_provider` in `~/.codex/config.toml`; it refuses any other provider. Preserve the helper's reviewer isolation.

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

The default worker is GPT-6.3 Astra on the direct-API provider. Claude handles specification, judgment, orchestration, and final verification; Codex handles the delegated implementation.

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
- Resume does not inherit the provider: pass it on every launch. Change models only through the documented route and capacity fallbacks, and report each switch.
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
