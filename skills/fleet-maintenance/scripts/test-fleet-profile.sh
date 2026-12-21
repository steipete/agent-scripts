#!/bin/bash

set -euo pipefail

script_dir=$(cd "$(dirname "$0")" && pwd -P)
profile="$script_dir/fleet-profile.mjs"
scratch=$(mktemp -d "${TMPDIR:-/tmp}/fleet-profile-test.XXXXXX")
cleanup() {
  local cleanup_exit_code=$?
  trap - EXIT
  case "$scratch" in
    "${TMPDIR:-/tmp}"/fleet-profile-test.*) rm -rf "$scratch" ;;
    *) printf 'refusing unexpected temporary path: %s\n' "$scratch" >&2 ;;
  esac
  exit "$cleanup_exit_code"
}
trap cleanup EXIT

cat >"$scratch/valid.json" <<'JSON'
{
  "profiles": {
    "full": {
      "requirements": {
        "claude_attribution": "none",
        "agent_clis": "authenticated",
        "github_cache": "octopool",
        "window_title_icons": true,
        "xcode_simulator_hygiene": "no-outdated"
      }
    },
    "worker": {
      "requirements": {
        "claude_attribution": "none",
        "agent_clis": "authenticated",
        "github_cache": "octopool",
        "window_title_icons": true,
        "xcode_simulator_hygiene": "no-outdated"
      }
    }
  },
  "hosts": {"fixture": {"profile": "worker"}}
}
JSON

node "$profile" validate --fleet "$scratch/valid.json" >"$scratch/output.json"
grep -q '"valid": true' "$scratch/output.json"

# The SSH preflight streams just the collector to a host without a checkout.
(cd "$scratch" && node --input-type=module - validate --fleet valid.json <"$profile") >"$scratch/streamed.json"
cmp "$scratch/output.json" "$scratch/streamed.json"
ln -s "$script_dir" "$scratch/scripts"
node --preserve-symlinks-main "$scratch/scripts/fleet-profile.mjs" validate --fleet "$scratch/valid.json" >"$scratch/linked.json"
cmp "$scratch/output.json" "$scratch/linked.json"

cat >"$scratch/snapshot.json" <<'JSON'
{"homebrew":{"outdated_formulae":["a","a"],"outdated_casks":["b"]},"mas":{"outdated":[{"name":"C","id":3}]}}
JSON
node "$profile" plan --fleet "$scratch/valid.json" --host fixture --snapshot "$scratch/snapshot.json" --json >"$scratch/plan.json"
node "$profile" diff --source "$scratch/snapshot.json" --target "$scratch/snapshot.json" --json >"$scratch/diff.json"
node -e '
  const assert = require("node:assert/strict");
  const updates = ["brew: a", "cask: b", "mas: C (3)"];
  assert.deepEqual(require(process.argv[1]).outdated, updates);
  assert.deepEqual(require(process.argv[2]).target_outdated, updates);
' "$scratch/plan.json" "$scratch/diff.json"

node -e '
  const fs = require("node:fs");
  const source = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
  delete source.profiles.full.requirements.github_cache;
  delete source.profiles.full.requirements.claude_attribution;
  delete source.profiles.worker.requirements.agent_clis;
  source.profiles.worker.requirements.window_title_icons = "true";
  source.profiles.worker.requirements.xcode_simulator_hygiene = false;
  source.profiles.worker.requirements.github_cache = "direct";
  fs.writeFileSync(process.argv[2], JSON.stringify(source));
' "$scratch/valid.json" "$scratch/invalid.json"

if node "$profile" validate --fleet "$scratch/invalid.json" >"$scratch/output.json"; then
  printf 'expected invalid GitHub cache requirements to fail validation\n' >&2
  exit 1
fi
grep -q 'full: github_cache must be octopool' "$scratch/output.json"
grep -q 'worker: github_cache must be octopool' "$scratch/output.json"
grep -q 'full: claude_attribution must be none' "$scratch/output.json"
grep -q 'worker: agent_clis must be authenticated' "$scratch/output.json"
grep -q 'worker: window_title_icons must be true' "$scratch/output.json"
grep -q 'worker: xcode_simulator_hygiene must be no-outdated' "$scratch/output.json"

printf 'fleet-profile tests: ok\n'
