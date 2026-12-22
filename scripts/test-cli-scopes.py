"""Run CLI regressions in a synthetic home, without live targets or credentials."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"


def check(browser: Path, home: Path) -> None:
    env = {"PATH": f"{home}{os.pathsep}{os.environ['PATH']}", "HOME": str(home), "TMPDIR": str(home)}
    for name in ("ps", "yt-dlp", "gh", "codex", "xcrun"):
        fake = home / name
        fake.write_text('#!/bin/sh\ntouch "$HOME/ran-helper"\nexit 1\n')
        fake.chmod(0o755)

    def run(*args):
        result = subprocess.run(args, cwd=home, env=env, capture_output=True, text=True,
                                stdin=subprocess.DEVNULL, timeout=10)
        assert not (home / "ran-helper").exists(), args
        return result

    fleet = SKILLS / "fleet-maintenance/scripts"
    cleaner = SKILLS / "skill-cleaner/scripts/skill-cleaner.ts"
    result = run("node", cleaner, "--no-live", "--deep-logs=false")
    assert result.returncode and "--deep-logs" in result.stderr
    resume = SKILLS / "codex-first/scripts/codex-resume"
    result = run("bash", resume, "--message", "---\nContinue.", "--help")
    assert result.returncode == 0 and "Usage:" in result.stdout
    video = SKILLS / "video-transcript-downloader/scripts/vtd.js"
    transcript = SKILLS / "agent-transcript/scripts/agent-transcript"
    for action in ("collect", "diff", "plan", "brewfile", "validate"):
        result = run("node", fleet / "fleet-profile.mjs", action, "--help")
        assert result.returncode == 0 and "usage:" in result.stdout, action

    # Keep release dispatch inert even if a future regression drops the help check.
    mac = home / "mac-release"
    shutil.copy(SKILLS / "release-mac-app/scripts/mac-release", mac)
    (home / "lib").mkdir()
    (home / "lib/mac_release.sh").write_text("mac_release_load() { exit 91; }\n")
    for action in ("status", "notes", "changelog-html", "make-appcast", "verify-appcast",
                   "check-assets", "sparkle-key-status", "codesign-run", "package-run", "release"):
        result = run(mac, action, "--help")
        assert result.returncode == 0 and "Usage:" in result.stdout, action

    for command, flags in [
        ([browser, "inspect"], ["--ports", "--pids"]),
        ([browser, "kill"], ["--ports", "--pids"]),
        ([browser, "console", "--port", "1"], ["--types"]),
        ([browser, "network", "--port", "1"], ["--types"]),
        (["node", SKILLS / "project-structure/map.ts", "."], ["--include", "--boundary", "--out"]),
        (["node", cleaner, "--no-live", "--no-logs"], ["--root"]),
        (["node", video, "subs", "--url", "https://example.invalid/"], ["--output-dir", "--lang"]),
        (["node", transcript, "find"], ["--query", "--cwd", "--root"]),
        (["bash", SKILLS / "npm/scripts/npm-service.sh"], ["--account", "--vault", "--item"]),
        (["bash", SKILLS / "clawsweeper-status/scripts/clawsweeper-status.sh"], ["--repo", "--limit"]),
    ]:
        for flag in flags:
            for values in ([], [""], [" \t "]):
                result = run(*command, flag, *values)
                assert result.returncode and flag in result.stderr, (command, flag, values, result.stderr)

    (home / "Projects").mkdir()
    for name in ("repo-sync-audit.sh", "repo-sync-update.sh"):
        for value in ("", "  "):
            result = run("bash", fleet / name, value)
            assert result.returncode and "root" in result.stderr, (name, result.stderr)
    assert not (home / "project-structure-map.txt").exists()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        check(Path(sys.argv[1]).resolve(), Path(temp))
