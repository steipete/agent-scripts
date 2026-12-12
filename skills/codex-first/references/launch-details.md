# Launch details

Read for Ultrafast/interactive launches, catalog checks, or a missing CLI. The [entrypoint](../SKILL.md) owns the gate and default launch flags.

### Optional Ultrafast

Fast (`service_tier="fast"`, API `priority`) is the default. The direct Responses API
served `fast` for both 6.3 Astra and 6.2 Sol on 2026-12-12. For an interactive launch use

```bash
codex --no-daemon -m gpt-6.3-astra -c 'model_provider="openai_api_direct"' \
  -c 'model_reasoning_effort="high"' --enable fast_mode -c 'service_tier="fast"'
```

Only on request, switch the fresh or resumed launch to `-m gpt-6.2-sol` and
`-c 'service_tier="ultrafast"'`. Keep high reasoning and `--enable fast_mode`.
Alternatively, replace the model, provider, reasoning and tier overrides with
`-p ultrafast`. Use the 260k compaction cap with either form, for example

```bash
codex --no-daemon -p ultrafast -c 'model_auto_compact_token_limit=260000'
```

The cap comes from measurements on 6.1 Sol (2026-10-13) and is unverified on 6.2.
Keep tier selection out of the root config. The slash commands persist it there.

The active catalog must list `ultrafast` for `gpt-6.2-sol`. The codex-cli 0.177.3
bundle lists only `priority`, so the [direct API catalogue](../../codex-huge-context/SKILL.md)
carries the extra entry. Use `--no-daemon` after a refresh. Verify the served tier
via `response.service_tier` because rollouts record only the request. On 2026-12-12
[6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) served `ultrafast`
and [6.3 Astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra) rejected
it with HTTP 400. See the [Ultrafast API guide](https://developers.openai.com/api/docs/guides/ultrafast-mode).

## Prompt-file launch example

Prompt via temp file, never inline quoting:

```bash
P=$(mktemp); cat >"$P" <<'EOF'
<goal, repo + key paths, constraints ("don't touch X"), non-goals, proof expected, output shape>
EOF
command codex exec --yolo -C <repo> \
  -m gpt-6.3-astra -c 'model_provider="openai_api_direct"' -c 'model_reasoning_effort="high"' \
  --enable fast_mode -c 'service_tier="fast"' \
  -o /tmp/codex-last.md - <"$P" 2>"$LOG"
```
## CLI installation

- `command codex` bypasses any interactive shell alias. If codex isn't on PATH, it depends on how it was installed:
  - node/standalone install: `fnm exec --using default -- codex`
  - ChatGPT desktop app: the CLI ships bundled at `/Applications/ChatGPT.app/Contents/Resources/codex`. Expose **that** binary with an **exec-wrapper, not a symlink**. Ensure `~/.local/bin` stays on PATH (for zsh, persist the export in `~/.zshrc`), then:
    ```sh
    mkdir -p "$HOME/.local/bin"
    export PATH="$HOME/.local/bin:$PATH"
    if [ -e "$HOME/.local/bin/codex" ] || [ -L "$HOME/.local/bin/codex" ]; then
      printf '%s\n' 'codex launcher already exists; leaving it unchanged' >&2
    else
      printf '#!/bin/sh\nexec "/Applications/ChatGPT.app/Contents/Resources/codex" "$@"\n' > "$HOME/.local/bin/codex" && chmod +x "$HOME/.local/bin/codex"
    fi
    ```
    Or install the self-contained CLI via `curl -fsSL https://chatgpt.com/codex/install.sh | sh`, which needs no wrapper.

## Host and execution details

- Host preflight: run `timeout 8 git --version`; if it hangs on a Mac with Xcode-beta selected, export `DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer` in the session and every work order.

If the saved configuration selects the `openai_api_direct` route, run `$codex-huge-context`'s `scripts/preflight.rb` (via `ruby`) before the first fresh or resumed launch in the batch. Fail closed if it cannot deliver the Keychain credential; never work around it by overriding the provider or using ordinary Codex authentication.

- Repeat `-c 'model_provider="openai_api_direct"'` for fresh and resumed 6.3 Astra launches. Resume uses the provider in force at launch. For direct route errors keep Astra, and for capacity limits switch to 6.2 Sol. Both fallbacks omit the provider flag and use the saved route. Report each switch and never repair credentials ad hoc.
- `--yolo` is the house default; Codex may run commands/tests freely. Keep prompts scoped to the target repo.
- If `--yolo` is unavailable—either the CLI rejects the flag or the selected model/backend rejects unrestricted execution—replace it with `--approve-for-me` and retry once. Never pass both. Preserve every other argument and constraint.
- Prompt via temp file, never inline quoting; read the `-o` result, not the JSONL stream.
- Capture stderr in a per-worker log so a failed launch retains its session ID and error classification.
- Long runs: Bash run_in_background; read `-o` on exit. Don't kill quiet runs <30 min.
