import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gen


class PreviewTest(unittest.TestCase):
    def test_dry_run_is_offline_and_does_not_create_output(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, clear=True):
            output = Path(temp) / "unused"
            stdout = io.StringIO()
            with patch.object(gen, "_post_json") as request, contextlib.redirect_stdout(stdout):
                code = gen.main(["--dry-run", "--out-dir", str(output), "--prompt", "one", "--prompt", "two"])
            self.assertEqual(code, 0)
            self.assertEqual(stdout.getvalue(), f"01 one\n02 two\nout_dir={output}\n")
            request.assert_not_called()
            self.assertFalse(output.exists())

    def test_gallery_displays_prompt_literally(self):
        with tempfile.TemporaryDirectory() as temp:
            gen._write_index(temp, [{"file": "example.png", "prompt": "Display <title> & text"}])
            gallery = (Path(temp) / "index.html").read_text(encoding="utf-8")
            self.assertIn("<pre>Display &lt;title&gt; &amp; text</pre>", gallery)


if __name__ == "__main__":
    unittest.main()
