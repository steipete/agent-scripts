import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(sys.platform == "darwin", "audit uses macOS stat and ACL tools")
class TokenParentTests(unittest.TestCase):
    def test_writable_parent_is_rejected_and_repair_preserves_token(self):
        script = Path(__file__).with_name("op-profile-audit.sh")
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory).resolve()
            config = home / ".config"
            token_dir = config / "op"
            token_dir.mkdir(parents=True)
            token_dir.chmod(0o700)
            token = token_dir / "molty-service-account-token"
            token.write_text("synthetic-fixture")
            token.chmod(0o600)
            (home / ".profile").write_text("# fixture\n")
            (home / ".profile").chmod(0o600)
            (home / ".zprofile").write_text('source "$HOME/.profile"\n')
            (home / ".zprofile").chmod(0o600)
            environment = {**os.environ, "HOME": str(home)}
            environment.pop("OP_SERVICE_ACCOUNT_TOKEN", None)

            def run(*args):
                return subprocess.run(
                    ["/bin/bash", str(script), *args],
                    env=environment, capture_output=True, text=True, timeout=15,
                )

            config.chmod(0o777)
            self.assertIn("token_file=unsafe-path", run().stdout)
            repaired = run("--repair")
            # No CLI is installed in the fixture; repair must stop before the
            # compatibility-link step, after securing the token's parent.
            self.assertEqual(repaired.returncode, 2)
            self.assertIn("stable op is missing", repaired.stderr)
            self.assertEqual(config.stat().st_mode & 0o022, 0)
            self.assertEqual(token.read_text(), "synthetic-fixture")
            self.assertIn("token_file=current", run().stdout)

    def _prepared_home(self, directory):
        home = Path(directory).resolve()
        config = home / ".config"
        token_dir = config / "op"
        token_dir.mkdir(parents=True)
        config.chmod(0o755)
        token_dir.chmod(0o700)
        token = token_dir / "molty-service-account-token"
        token.write_text("synthetic-fixture")
        token.chmod(0o600)
        (home / ".profile").write_text("# fixture\n")
        (home / ".profile").chmod(0o600)
        (home / ".zprofile").write_text('source "$HOME/.profile"\n')
        (home / ".zprofile").chmod(0o600)
        return home, config, token_dir, token

    def _audit(self, home, *args):
        script = Path(__file__).with_name("op-profile-audit.sh")
        environment = {**os.environ, "HOME": str(home)}
        environment.pop("OP_SERVICE_ACCOUNT_TOKEN", None)
        return subprocess.run(
            ["/bin/bash", str(script), *args],
            env=environment,
            capture_output=True,
            text=True,
            timeout=15,
        )

    def test_foreign_owner_parent_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            home, config, _token_dir, _token = self._prepared_home(directory)
            self.assertIn("token_file=current", self._audit(home).stdout)
            subprocess.run(
                ["sudo", "-n", "/usr/sbin/chown", "nobody", str(config)],
                check=True,
            )
            try:
                self.assertNotEqual(config.stat().st_uid, os.getuid())
                self.assertEqual(config.stat().st_mode & 0o022, 0)
                audited = self._audit(home)
                self.assertIn("token_file=unsafe-path", audited.stdout)
            finally:
                subprocess.run(
                    ["sudo", "-n", "/usr/sbin/chown", str(os.getuid()), str(config)],
                    check=True,
                )

    def test_write_acl_parent_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            home, config, token_dir, token = self._prepared_home(directory)
            self.assertIn("token_file=current", self._audit(home).stdout)
            self.assertEqual(token_dir.stat().st_mode & 0o777, 0o700)
            subprocess.run(
                ["/bin/chmod", "+a", "group:everyone allow add_file,delete_child", str(token_dir)],
                check=True,
            )
            self.assertIn("token_file=unsafe-path", self._audit(home).stdout)
            repaired = self._audit(home, "--repair")
            self.assertEqual(repaired.returncode, 2)
            self.assertIn("stable op is missing", repaired.stderr)
            self.assertEqual(token.read_text(), "synthetic-fixture")
            self.assertIn("token_file=current", self._audit(home).stdout)

            subprocess.run(
                ["/bin/chmod", "+a", "group:everyone allow add_file,delete_child", str(config)],
                check=True,
            )
            self.assertEqual(config.stat().st_mode & 0o022, 0)
            self.assertIn("token_file=unsafe-path", self._audit(home).stdout)
            repaired = self._audit(home, "--repair")
            self.assertEqual(repaired.returncode, 2)
            self.assertIn("token_file=current", self._audit(home).stdout)
            listed = subprocess.run(
                ["/bin/ls", "-lde", str(config)],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(len(listed.stdout.splitlines()), 1)

            subprocess.run(
                ["/bin/chmod", "+a", "nobody deny search,list", str(config)],
                check=True,
            )
            subprocess.run(
                ["/bin/chmod", "+a", "group:everyone allow add_file,delete_child", str(config)],
                check=True,
            )
            self.assertIn("token_file=unsafe-path", self._audit(home).stdout)
            repaired = self._audit(home, "--repair")
            self.assertEqual(repaired.returncode, 2)
            kept = subprocess.run(
                ["/bin/ls", "-lde", str(config)],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertIn("deny list,search", kept.stdout)
            self.assertNotIn("allow add_file", kept.stdout)
            self.assertIn("token_file=current", self._audit(home).stdout)

if __name__ == "__main__":
    unittest.main()
