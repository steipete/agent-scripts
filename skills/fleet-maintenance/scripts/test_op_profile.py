import os
import ctypes
import errno
import importlib.util
from unittest.mock import Mock
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class AclClassificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).with_name("op-path-acl.py")
        spec = importlib.util.spec_from_file_location("op_path_acl", path)
        cls.acl = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.acl)

    def test_exact_mutation_permissions(self):
        for bit in self.acl.WRITE_PERMISSIONS:
            self.assertTrue(self.acl.mutating_grant(1, bit))
            self.assertFalse(self.acl.mutating_grant(2, bit))
        self.assertFalse(self.acl.mutating_grant(1, 1 << 1))

    def test_acl_inspection_errors_fail_closed(self):
        library = Mock()
        def missing_acl(descriptor, acl_type):
            ctypes.set_errno(errno.EACCES)
            return None
        library.acl_get_fd_np.side_effect = missing_acl
        for action in ("check-empty", "check-writes", "strip-writes"):
            with self.subTest(action=action), self.assertRaises(OSError):
                self.acl.inspect_fd(library, 123, action)
        library.acl_set_fd_np.assert_not_called()

    def test_absent_native_acl_is_safe(self):
        library = Mock()
        def missing_acl(descriptor, acl_type):
            ctypes.set_errno(errno.ENOENT)
            return None
        library.acl_get_fd_np.side_effect = missing_acl
        self.assertTrue(self.acl.inspect_fd(library, 123, "check-empty"))
        library.acl_set_fd_np.assert_not_called()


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
        if subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode:
            self.skipTest("requires noninteractive chown; mandatory in macOS CI")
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

    def test_directory_creation_acl_is_reported_and_removed(self):
        with tempfile.TemporaryDirectory() as directory:
            home, config, _token_dir, token = self._prepared_home(directory)
            subprocess.run(["/bin/chmod", "+a", "group:everyone allow add_subdirectory", str(config)], check=True)
            self.assertIn("token_file=unsafe-path", self._audit(home).stdout)
            repaired = self._audit(home, "--repair")
            self.assertEqual(repaired.returncode, 2)
            self.assertIn("stable op is missing", repaired.stderr)
            self.assertIn("token_file=current", self._audit(home).stdout)
            self.assertEqual(token.read_text(), "synthetic-fixture")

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

    def test_repair_preserves_separate_read_grant(self):
        with tempfile.TemporaryDirectory() as directory:
            home, config, _token_dir, _token = self._prepared_home(directory)
            subprocess.run(["/bin/chmod", "+a#", "0", "group:everyone allow list,search", str(config)], check=True)
            subprocess.run(["/bin/chmod", "+a#", "1", "group:everyone allow search,add_file", str(config)], check=True)
            self.assertIn("token_file=unsafe-path", self._audit(home).stdout)
            self._audit(home, "--repair")
            listed = subprocess.check_output(["/bin/ls", "-lde", str(config)], text=True)
            self.assertIn("allow list,search", listed)
            self.assertNotIn("add_file", listed)
            self.assertIn("token_file=current", self._audit(home).stdout)

    def test_repair_removes_inherited_mutation_grant(self):
        with tempfile.TemporaryDirectory() as directory:
            home, config, _token_dir, _token = self._prepared_home(directory)
            subprocess.run(["/bin/chmod", "+ai", "group:everyone allow add_file", str(config)], check=True)
            listed = subprocess.check_output(["/bin/ls", "-lde", str(config)], text=True)
            self.assertIn("inherited", listed)
            self.assertIn("token_file=unsafe-path", self._audit(home).stdout)
            self._audit(home, "--repair")
            self.assertIn("token_file=current", self._audit(home).stdout)

    def test_search_only_parent_preserves_listing_denial(self):
        with tempfile.TemporaryDirectory() as directory:
            home, config, _token_dir, _token = self._prepared_home(directory)
            subprocess.run(["/bin/chmod", "+a", "group:everyone deny list", str(config)], check=True)
            try:
                self.assertIn("token_file=current", self._audit(home).stdout)
                subprocess.run(["/bin/chmod", "+a", "group:everyone allow add_file", str(config)], check=True)
                self.assertIn("token_file=unsafe-path", self._audit(home).stdout)
                repaired = self._audit(home, "--repair")
                self.assertEqual(repaired.returncode, 2)
                self.assertIn("stable op is missing", repaired.stderr)
                self.assertIn("token_file=current", self._audit(home).stdout)
                listed = subprocess.check_output(["/bin/ls", "-lde", str(config)], text=True)
                self.assertIn("deny list", listed)
                self.assertNotIn("allow add_file", listed)
            finally:
                subprocess.run(["/bin/chmod", "-N", str(config)], check=True)


if __name__ == "__main__":
    unittest.main()
