---
summary: Timeline of guardrail helper changes mirrored from Sweetistics and related repos.
---

# Changelog

## Unreleased

- Fix OpenAI image generation by defaulting to GPT Image 2.6 Flare and dropping the unsupported response format parameter. Thanks @joelp22-maker (#75).

## 2026-12-22 — 0.13.1

**Highlights:** Blank filters no longer widen a command’s scope, and the browser watcher can press Allow even when another window covers Chrome.

- Reject blank filters, paths and delivery overrides before helper commands can fall back to broader targets. Handle subcommand help before fleet collection, release operations or npm cache access.
- Press Chrome’s Allow button through Accessibility and report success only after the dialog closes.

## 2026-12-21 — 0.13.0

**Highlights:** Map TypeScript and Swift projects in one file, resume Codex sessions by ID, and preview image prompts offline. Security fixes protect fleet tokens and prevent image writes through symlinks.

### New skills and commands

- Added the `project-structure` skill: a TypeScript symbol-map generator that compresses a repository into one context-loadable file with dense/skeleton/exports tiers, plugin-boundary listings, and measured token budgets.
- project-structure: map TypeScript 7 projects with a compatible compiler API and retain Swift members following closure-valued attributes.
- Map Swift types and members without installing a compiler or a parser dependency.
- Resume a Codex session by ID or log file with `codex-resume`. The helper checks for a live worker before restarting it.
- nano-banana-pro: switch to the generally available Flash image model because preview requests return 404 with the default v1 API in google-genai 3.x. Choose Flash, Pro or a custom model with `--model flash|pro|MODEL_ID` or `NANO_BANANA_MODEL`. Require google-genai 3.6.1+, document agent-neutral script paths and use the same default in `scripts/nanobanana`.
- openai-image-gen: preview prompts offline without a key or output directory and display literal prompt text in the gallery.
- Use `telecrawl` to search Telegram archives and `codexbar` to check usage, credits and reset times.

### Security fixes

- Reject foreign-owned token parents and mutating ACL grants, fail closed when ACL inspection fails, and preserve unrelated read-only/deny ACLs on the shared config directory. Add native macOS regression coverage. Thanks @SebTardif! (#70)
- Reject writable token configuration parents and remove their group/other write permissions during repair. Thanks @SebTardif! (#60)
- Prevent Nano Banana image outputs from following symlinks or overwriting existing files, including through raced parent paths; retain explicit output directories. Thanks @DillyRabbit! (#46)
- Prevented macOS release credential diagnostics from replaying provider stderr or secret-bearing JSON/parser errors; added synthetic regression coverage.
- Corrected GitHub secret provisioning to omit `--body` for stdin and added a skill validation guard against the literal-dash trap.
- Scan leading Swift attributes without exponential backtracking; cover malformed input with a bounded regression test. Thanks @SebTardif! (#54)
- Removed the machine-specific 1Password skill from the public skill set; local discovery now uses its private owner.
- Generalized interactive 1Password routing to select the active approval workstation within the matching personal or work-managed environment while preserving service-account isolation and safe offline fallback.

### Browser, transcript and developer tools

- Preserve Chrome profile data on copy failure, stop unsuccessful launches, release serialized console handles, and support SVG classes in the picker. Thanks @SebTardif! (#58, #62, #63, #64)
- Fail browser content/search navigation errors without extracting stale pages; retain loaded documents after network-idle timeouts. Thanks @SebTardif! (#49)
- browser-tools: print null and undefined rows without interrupting output. Refresh Puppeteer Core and Turndown and run the helper tests on Bun 1.5.
- Corrected browser relay timeout recovery to persist canonical controls, distinguish per-step and total startup deadlines, require HTTP base URLs for explicit overrides, explain the 0.13.10 discovery fallback, and verify saved relay-only policy across daemon respawns.
- Reject empty timestamped subtitle output and clean temporary subtitles before failing. Thanks @SebTardif! (#57, #61)
- video-transcript-downloader: report failed helper launches and remove the temporary subtitle directory on failure.
- Preserve malformed out-of-range caption entities instead of aborting transcript decoding. Thanks @SebTardif! (#52)
- native-app-performance: exclude addresses beyond the last byte of `__TEXT` and quote CSV symbols containing commas.
- skill-cleaner: apply `--chars-per-token` consistently to full and truncated UTF-8 descriptions and root aliases.
- Fix the Markdown converter commands to install PDF and Office extras, and document charset overrides for text files. Thanks @pereponkin! (#43)
- Restore the Swift concurrency guide's documentation-index metadata. Thanks @diazMelgarejo! (#65)
- Clarify when to use the frontend-design skill. Thanks @visormatt! (#66)
- openclaw-relay: omit message history from session summaries when `--limit` is zero or negative.
- Report missing relay gateway token files without crashing local doctor. Thanks @SebTardif! (#51)
- Fixed skill sync nesting links inside locally owned directories; added bounded allowlisted self-link repair and read-only audit detection.
- Removed the obsolete scoped-commit helper and returned commit recipes to standard Git now that agent work uses isolated worktrees.

### Release tools

- release-mac-app: verify-appcast checks Sparkle signatures against SUPublicEDKey without a private key, read-only commands no longer require MAC_RELEASE_PACKAGE_CMD, and a missing Sparkle signing key now fails with a clear message instead of exiting silently.
- Added headless Sparkle signing through scoped 1Password references, with public-key validation, mode-0600 temporary files, and cleanup on success or failure.
- Upload macOS release archives before publishing, preserve release/tag/commit state on failures, retry transient enclosure downloads, and retain changelog section spacing in release notes.
- Preserve release recovery state and remove temporary signing keys and notes after failures on Bash 5, matching macOS Bash behavior.
- Verify restricted npm package versions with the temporary authenticated npmrc before and after publishing. Thanks @SebTardif! (#50)
- release-mac-app: calculate prerelease build numbers on macOS Bash 3.2 and avoid fetching the same asset list twice.
- Fixed false missing-asset errors when verifying macOS releases with long asset lists.
- Fixed false macOS signing-canary failures on long signature reports while preserving Apple trust and Developer ID authority checks.
- Pin macOS release credential runners to system Bash so the shared tmux server's PATH cannot select an incompatible shell.
- Fixed Bash 3.2 escaping of captured macOS release direct-reference values in the private environment handoff.

### Codex workers and reviews

- Use high reasoning and Fast for fresh and resumed Codex workers on the direct API. On the saved provider, use the fallback model at capacity and keep the primary model after a provider failure. Only the fallback model supports Ultrafast, available on request.
- Pass the direct API provider explicitly on each primary Codex resume because the CLI forgets it. Document the CLI sign-in and million-token catalogue limits and retry once with the saved provider when the direct route fails.
- When a Codex worker on Ultrafast hits a token rate or capacity limit, resume on the alternate model with high reasoning and Fast.
- Default Codex sessions to a 500k context window with 400k compaction. Add two standard profiles and two million-token profiles with 922k/700k direct API limits. The `codex-huge-context` preflight checks each profile and provider pairing.
- Check the 922k input budget for both supported Codex models, warn when catalogue or profile updates are pending, and keep unsafe context settings fatal.
- Require `supports_websockets = true` for the direct API in `codex-huge-context`. The default HTTP transport for custom providers re-uploaded the prompt on each step, taking 26–59 seconds versus 0.8–3.7 seconds at 150k tokens in October tests.
- Added a secret-safe Codex direct-API preflight so million-token launches fail before an unauthenticated Responses request when a machine is missing its Keychain delivery copy.
- Check the Codex provider and million-token context settings together. Stop before launch if the default provider is paired with the 922K input window and 700K compaction threshold.
- Reserved the maximum Codex output budget in `codex-huge-context` and moved fleet compaction to a verified 922K input window with a 700K safety threshold.
- Keep the Codex preflight test catalogue aligned with supported models and verify that every required catalogue entry is enforced.
- Make Codex Keychain helper guidance independent of private reviewer HOME paths and add a secret-safe `--private-home` delivery diagnostic without changing reviewer isolation or provider selection.
- Run the Codex direct-route preflight regression suite in CI with a clean environment and temporary HOME, covering private-home auth delivery and secret-safe failures without live credentials.
- Slim `codex-first` to a focused entrypoint with on-demand launch, recovery, and coordination references; preserve routing and launch rules and add the work-order proof policy.
- Put Codex worker launch flags first in `codex-first`: copy-verbatim fresh/resume lines with Fast service tier, a no-subset rule, and a running-worker check.
- Align shared Codex routing rules with the canonical `codex-first` skill and its launch recipe instead of stale saved-defaults guidance; preserve the model gate and isolated review workflow.
- Made `codex-first` recognize when the fleet proxy already routes model requests, preventing recursive Codex delegation.
- Keep the Pro model for browser and API reviews in `oracle` and update multi-model panel examples to include Codex.

### Fleet maintenance

- fleet-maintenance: restore single-file inventory collection over standard input, including admin membership checks.
- Record failed fleet admin membership checks as unknown instead of non-admin. Thanks @SebTardif! (#53)
- Added a fleet audit and repair action that disables Claude commit, pull-request, and session-link attribution while preserving unrelated settings and detecting higher-precedence overrides.
- Made Apple-classified outdated/unusable Xcode runtimes and unavailable simulator devices required fleet drift, with a booted-device-safe audit and repair action.
- Guard Xcode installs with bounded Git/Python smoke checks and selected-bundle rollback; require a Git host preflight before Codex workers and document the stable-Xcode workaround.
- Added narrow Homebrew 6 trust handling for exact third-party formulae already declared in a fleet profile.
- Route personal Gateway checks through the verified native installation and update owner; preserve legacy service custody until supported takeover is complete.
- Added vm-lab bootstrap diagnostics for empty Apple-VZ clone disks and pre-output Bash heredoc stalls, with immutable-source safeguards and invocation-local shell fallback.
- Route intentional Team restarts through one coordinator session on Stable, preserving explicit deployment approval and holding restarts while the coordinator is unidentified or unavailable.
- Require Peter's explicit approval for each Team server deployment and keep automatic deployment disabled, preserving scoped incident repair without an automatic follow-up upgrade.
- Correct the OpenClaw deployment account to `services@openclaw.org`.
- Added ClawMac provider-outage triage that escalates console, NIC-link, and switch-port inspection without repeated power cycles or data-affecting recovery.
- Restored MiniClaw's canonical Homebrew Tailscale node and removed its duplicate GUI identity from fleet guidance.
- Removed obsolete Mac identities from remote fleet discovery guidance after pruning them from Tailscale.
- Reconciled the remote-Mac topology with provider purchases, including FoundationClaw's MacStadium identity and MiniClaw's canonical Tailscale identity.
- Established the SF Mini's classic OpenSSH fleet path, documented symmetric tailnet TCP 22 policy and proof rules, and recorded the MiniClaw duplicate-daemon regression and public-SSH fallback.
- Added the separately owned SF Mac Mini and distinguished its local/Tailscale names from FoundationClaw while its trusted SSH path remains pending.
- Verified FoundationClaw's provider identity, installed Tailscale and Jump Desktop Connect v10, and documented its data-preserving credential-reset escalation before GUI activation.

### Maintainer workflows

- Taught the `clawsweeper-status` snapshot to report queue handoff health, the ready/admissible split, backoff and parked reasons, and shed-since-reset, so exact-review items parked on retry exhaustion are no longer invisible behind a `healthy` verdict.
- Fixed `clawsweeper-status` public queue parsing, preserved optional health fields without shifted columns, and added a separate publication-tail summary.
- Fixed `clawsweeper-status` aborting before activity sections on large workflow snapshots while preserving row caps and upstream errors.
- Correct Octopool calling guidance for native JSON bundles, pagination, caller-owned headers, exact-run CI verification, and sandbox coverage.
- Global `fix ci` rule: rerun only the failed tests/checks locally and push fixes once; `gh run rerun --failed` only for diagnosed infra/flaky failures, never to chase green.
- Global proof rule: PR CI is the default broad proof; use Crabbox/Testbox only when a box is granted right away, else run locally; drop the Testbox → AWS → Hetzner escalation.
- Scoped release-time-only changelog generation to `openclaw/openclaw`; restored changelog updates at landing and post-release `Unreleased` sections for every other repository.
- Simplified requested agent transcripts and require scope trimming before previews or publication; helpers that rerender sessions cannot reuse approval of edited Markdown.

### Earlier changes to Codex defaults, in order

- Removed the retired private launch-skill dependency from shared instructions and Claude routing; Codex workers now inherit saved model, reasoning, and service-tier defaults.
- Applied high reasoning and Fast service to fresh, resumed and watchdog Codex launches and to Codex-backed reviews before the review defaults changed.
- Documented how to opt into Ultrafast per launch while keeping high reasoning and Fast priority as the saved Codex defaults.
- Added a high-reasoning Ultrafast default for workers and autoreviews earlier in the cycle, with Fast available on request. Extended the `codex-huge-context` catalogue and preflight checks to cover that configuration.
- Run `codex-first` autoreviews at medium reasoning on Ultrafast.
- `codex-first` autoreviews use the helper defaults again: subscription first, automatic direct-API fallback on auth failure.

### Dependency updates, in order

- Update Puppeteer Core to 25.12.0 and youtube-transcript-plus to 2.0.3; run skill metadata validation and browser profile regression tests in CI.
- Update Puppeteer Core to 25.13.0 with its matching browser protocol dependencies; keep the Node.js runtime floor unchanged.
- Update Puppeteer Core to 25.14.0, retaining the existing Node.js runtime floor.
- Update Commander to 15.1.0, Puppeteer Core to 25.17.0, and youtube-transcript-plus to 2.0.4 without changing runtime floors.
- Update Puppeteer Core to 25.18.1 and youtube-transcript-plus to 2.0.5, retaining the existing runtime floors.
- Update Puppeteer Core to 25.19.0 and resolve patched Zod validation dependencies, retaining the existing runtime floors.
- Update the CI Bun runtime to 1.4.5.

## 2026-07-17 — 0.12.0

### Highlights
- Turned `maintainer-orchestrator` into a long-running control plane for autonomous queue triage, proof-driven changes, dependency maintenance, and release proposals across Peter's repositories.
- Added fleet maintenance, safe repository synchronization, package ownership audits, and Xcode fleet management for Peter's Macs.
- Replaced the old Codex review path with isolated structured autoreview and added Claude Code-only `codex-first` delegation for implementation-heavy work.
- Added `scripts/sync-skills` so Codex and Claude share one canonical skill and instruction mirror across agent-scripts, manager, and repo-owned skills.
- Hardened 1Password, npm, and macOS release workflows around scoped service access, stable tool identities, noninteractive signing, and verified publication boundaries.

### Maintainer Orchestration
- Expanded `maintainer-orchestrator` with one tracked Codex thread per repository, 30-lane scheduling, durable status, forgotten-work preservation, exact-head landing, dependency sweeps, VISION capture, and release-readiness proposals.
- Added a dedicated OpenClaw mode with root-owned discovery, qualified execution lanes, contributor routing, live permission checks, serialized landing, and OpenClaw-specific proof and changelog rules.
- Added autonomous GitHub queue triage with URL-first item briefs, maintainer-comment routing, author context, live proof requirements, safe spam closure, and explicit Peter decision briefs.
- Added the non-majority repository ledger, owner-maintained crawl-family overrides, and clearer root ownership for orchestration policy and worker titles.
- Made dependency updates, internal operating repositories, bounded cleanup, safe dirty fast-forwards, and candidate-scoped release blockers autonomous.
- Improved ClawSweeper status reporting for worker capacity, exact-review occupancy, workflow waiters, bounded API reads, and accurate failure and closure counts.
- Tightened shared agent policy around exact-head proof, contributor credit, screenshot safety, post-merge recaps, background-task visibility, public mutation, and release authority.

### Review and Agent Workflows
- Replaced `codex-review` with structured `autoreview`, adding isolated Codex, Claude, and Pi review, safe bundle validation, regression provenance, security checks, parallel tests, and bounded multi-pass review.
- Added Claude Code-only `codex-first` routing for implementation, fixing, exploration, rebasing, and landing mechanics, including safe use of the ChatGPT app-bundled Codex CLI. Thanks @notorious-d-e-v.
- Added current model, effort, fast-mode, liveness, deterministic resume, and self-delegation guardrails to the Codex workflow.
- Made GitHub deep review and project triage prefer current source, real behavior reproduction, exact PR heads, and factual contributor trust signals.
- Routed screenshot and login-dependent browser work through existing Chrome state, with safe attach recovery and no silent isolated-browser fallback.
- Added explicit compatibility contracts, clean bounded-refactor guidance, generated-code skepticism, and scoped opportunistic cleanup rules.

### Fleet, Release, and Remote Operations
- Added `fleet-maintenance` for host health, package updates, repository synchronization, ownership collisions, disk cleanup, and service-impact reporting.
- Added `xcode-sync` for signed Xcode inventory, stable and prerelease slot management, build-identity checks, platform compatibility, and verified installation.
- Added dependency-light fleet repo audit and update helpers with batched snapshots, clean fast paths, dirty-work preservation, collision checks, and safe fast-forwards.
- Added `release-mac-app` and shared macOS release helpers for changelog notes, Sparkle appcasts, signing, notarization, GitHub assets, and post-release verification.
- Hardened macOS releases for passwordless isolated keychains, preloaded secrets, modern distribution validation, Bash 3.2, lightweight tags, bracketed changelog versions, and archive version parsing.
- Refreshed remote-Mac topology and network-boundary guidance, signed local app testing, locked-Mac Git fallback, and Cloudflare-only ClickClack deployment.
- Kept GitHub reads on the Octopool shim and added cache-health recovery before live GitHub fallback.

### Credentials and Safety
- Unified 1Password work on one tracked tmux session with scoped service-account access first, consent-gated desktop fallback, exact-field reads, known-item routing, and TCC-safe `~/bin/op` updates.
- Unified npm authentication around reusable service sessions, safe field selection, token caching, login fallback, package reservation, publication verification, and a generic authenticated command wrapper.
- Added internal-information, confidentiality, device-aware image upload, API-key storage, and approved-destination guardrails without blocking authorized private research.
- Standardized the canonical test Gmail account, OpenClaw deployment account, personal versus corporate Mac routing, and pre-approved Gmail service login behavior.

### Skills and Tools
- Added `scripts/sync-skills` to build Codex whole-root links, Claude's flat skill mirror, shared instruction pointers, deterministic collision handling, and stale-link pruning.
- Added skills for fleet maintenance, Xcode sync, Codex delegation, Twilio SMS, Wrangler, Things, Reminders, SSH diagnosis, agent transcripts, and shared macOS releases.
- Added `skill-cleaner` inventory, duplicate, usage, and prompt-budget audits plus isolated `--root-only` scans. Thanks @its-How.
- Added browser-tools network capture with filtering and follow mode. Thanks @mvanhorn.
- Hardened browser-tools startup, profile copying, symlink handling, and console flags. Thanks @ShiroKSH.
- Fixed xurl's OpenClaw npm installer metadata. Thanks @not-stbenjam.
- Made skill validation explicitly UTF-8-safe under C locales. Thanks @chaochaoweb3.
- Added skills.sh grouping metadata for shared skills. Thanks @vyctorbrzezowski.
- Exposed shared behavior validation, session viewing, crabbox, and crawl-family skills through the canonical mirror while removing duplicated bundled copies.

## 2026-05-14 — Video Transcript Dependency Update
- Updated `video-transcript-downloader` to `youtube-transcript-plus` 2.0.0.

## 2026-05-14 — Codex Review Finding Detection
- Updated `codex-review` to capture review output, report elapsed time, fail on reported P0-P3 findings, and treat empty review output as non-clean.

## 2026-05-14 — Codex Review Full Access
- Added `codex-review --full-access` for nested review runs that need localhost bind/listen tests without sandbox noise.

## 2026-05-14 — GitHub Search Shim Guidance
- Added AGENTS guidance to prefer shimmed `gh` / `gitcrawl gh` for broad reads and avoid raw Search API POST mistakes.

## 2026-05-14 — Codex Review Base Caveat
- Documented that `codex review --base` must not include an inline prompt; use a separate follow-up pass for custom instructions.
- Clarified that committed or PR branch review must use branch/base mode, not `--uncommitted` / local mode.

## 2026-05-14 — Codex Review Loop Guidance
- Clarified that `codex-review` should iterate until no accepted findings remain and document intentional rejections with useful inline comments when warranted.

## 2026-05-14 — README Skills Overview
- Rewrote the README around agent instructions, skills, helper scripts, and sync expectations; removed stale copied-origin notes.

## 2026-05-14 — Codex Review Skill
- Added a `codex-review` skill and helper for closeout reviews, with stdout-only default output and subagent filtering guidance for noisy review output.

## 2026-05-13 — Checkout Discipline
- Added CLI checkout/worktree guardrails: stay in repo cwd by default, never create worktrees unless asked, and treat sibling checkouts under `~/Projects` as user-managed.

## 2026-05-13 — Skill Metadata Guardrails
- Added generic skill-description guidance and quieter browser recovery notes to reduce noisy auth prompts and token-heavy skill metadata.

## 2026-05-11 — clawmac GUI Access Note
- Documented the Peekaboo through Jump Desktop workflow for clawmac GUI prompts and Chrome Safe Storage verification.
- Documented `crabmac` as Peter's typo/alias for `clawmac`.

## 2025-12-22 — Remove Custom rm Shim
- Dropped `bin/rm` and `scripts/trash.ts`; rely on the system `trash` command for recoverable deletes.

## 2025-12-17 — Remove Runner; Keep Guardrails
- Removed the `runner` wrapper and `scripts/runner.ts` now that modern Codex sessions handle long-running/background work directly.
- Kept the safety-critical bits as standalone shims: `bin/rm` (moves deletes to Trash via `scripts/trash.ts`).
- Dropped the `find -delete` interception and the `bin/sleep` shim.

## 2025-12-02 — Release Preflight Helpers
- Added shared release helpers in `release/sparkle_lib.sh`: clean working-tree check, Sparkle key probe, changelog finalization/notes extraction, and appcast monotonicity guard for version/build.
- Documented the helper functions in `docs/RELEASING-MAC.md` so Trimmy/CodexBar-style release scripts can reuse them.

## 2025-11-18 — Console Log Capture
- Added `console` command to `scripts/browser-tools.ts` for capturing and monitoring Chrome DevTools console output with real-time formatting, type filtering (log, error, warn, etc.), continuous follow mode, and configurable timeouts with automatic object serialization.

## 2025-11-22 — Search & Content Extraction
- Added `search` and `content` commands to `scripts/browser-tools.ts` for Google SERP scraping with optional readable markdown extraction and single-URL readability output, leveraging the existing DevTools-connected Chrome instance.
- `eval` now supports `--pretty-print` to inspect complex objects with indentation and colors.

## 2025-11-15 — Chrome Browser Tools
- Added `scripts/browser-tools.ts`, a DevTools-ready Chrome helper copied from the Oracle repo so agents can inspect, screenshot, and terminate sessions without dragging in the full CLI. The workflow is inspired by Mario Zechner’s [“What if you don’t need MCP?”](https://mariozechner.at/posts/2025-11-02-what-if-you-dont-need-mcp/).
- Documented the new helper in the README so downstream repos know how to run `pnpm tsx scripts/browser-tools.ts --help`.

## 2025-11-16 — Browser Tools Pipe Detection
- Updated `scripts/browser-tools.ts` to enumerate and kill Chrome instances started with `--remote-debugging-pipe` (the default for Peekaboo/Tachikoma) in addition to the classic `--remote-debugging-port`. List/kill now show “debugging pipe” when no port exists and still fetch tab metadata when it does.
- README now notes the optional `NODE_PATH=$(npm root -g)` trick so the helper can run from bare copies of the repo without a local `package.json`.

## 2025-11-14 — Compact Runner Summaries
- The runner's completion log now defaults to a compact `exit <code> in <time>` format so long commands don't repeat the entire input line.
- Added the `RUNNER_SUMMARY_STYLE` env var with `compact` (default), `minimal`, and `verbose` options so agents can pick how much detail they want without editing the script.
- Timeout heuristics now understand both `pnpm` and `bun` invocations automatically, so long-running Bun scripts/tests get the same guardrails without repo-specific patches.
- `sleep` invocations longer than 30 seconds are clamped to the 30s ceiling instead of erroring, which keeps wait hacks working while still honoring the AGENTS.MD limit.

## 2025-11-08 — Sleep Guardrail & Git Shim Refresh
- Runner now rejects any `sleep` argument longer than 30 seconds, mirroring the AGENTS rule and preventing long blocking waits.
- Added `bin/sleep` so plain `sleep` calls automatically route through the runner and inherit the enforcement without extra flags.
- Simplified `bin/git` to delegate directly to the runner + system git, eliminating the bespoke policy checker while keeping consent gates identical.

## 2025-11-08 — Guardrail Sync & Docs Hardening
- Synced guardrail helpers with Sweetistics so downstream repos share the same runner, docs-list helper, and supporting scripts.
- Expanded README guidance around runner usage, portability, and multi-repo sync expectations.
- Tightened path ignores and refreshed misc. helper utilities (e.g., `toArray`) to reduce drift across repos.

## 2025-11-08 — Initial Toolkit Import
- Established the repo with the Sweetistics guardrail toolkit (runner, git policy enforcement, docs-list helper, etc.).
- Ported documentation from the main product repo so other projects inherit the identical safety rails and onboarding notes.
