import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gen


class GenerationTest(unittest.TestCase):
    def test_gpt_image_requests_and_gallery_are_compatible(self):
        for options, model in [
            ([], "gpt-image-2.6-flare"),
            (["--model", "gpt-image-2.6-sunburst"], "gpt-image-2.6-sunburst"),
            (["--model", "my-deployment"], "my-deployment"),
        ]:
            with self.subTest(model=model), tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, clear=True):
                with patch.object(gen, "_post_json", return_value={"data": [{"b64_json": "iVBORw0KGgo="}]}) as request:
                    code = gen.main(["--api-key", "fixture", "--prompt", "one", "--out-dir", temp, "--sleep", "0", *options])
                self.assertEqual(code, 0)
                request.assert_called_once()
                self.assertEqual(request.call_args.kwargs["url"], "https://api.openai.com/v1/images/generations")
                self.assertEqual(request.call_args.kwargs["payload"], {
                    "model": model, "prompt": "one", "n": 1, "size": "1024x1024", "quality": "high",
                })
                self.assertEqual((Path(temp) / "01-one.png").read_bytes(), b"\x89PNG\r\n\x1a\n")
                metadata = json.loads((Path(temp) / "prompts.json").read_text())
                self.assertEqual(metadata[0]["model"], model)
                self.assertIn("01-one.png", (Path(temp) / "index.html").read_text())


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
