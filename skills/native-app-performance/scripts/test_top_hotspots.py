import csv
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import top_hotspots


class HotspotTests(unittest.TestCase):
    def test_text_range_and_csv(self):
        with tempfile.TemporaryDirectory() as work:
            samples = Path(work, "samples.xml")
            samples.write_text(
                '<trace><row><kperf-bt id="1"><text-addresses>15 16 31 32</text-addresses>'
                '</kperf-bt></row><row><kperf-bt ref="1"/></row></trace>'
            )
            argv = ["top_hotspots", "--binary", __file__, "--samples", str(samples),
                    "--load-address", "0x10"]
            output = io.StringIO()

            def tool(cmd, text):
                if cmd[0] == "otool":
                    return "segname __TEXT\nvmsize 0x10\n"
                self.assertEqual(cmd[:2], ["xcrun", "atos"])
                return "".join(f"f({addr}, arg)\n" for addr in cmd[6:])

            with patch("sys.argv", argv), redirect_stdout(output), \
                    patch("subprocess.check_output", side_effect=tool):
                self.assertEqual(top_hotspots.main(), 0)
            self.assertEqual(list(csv.reader(output.getvalue().splitlines())), [
                ["address", "count", "symbol"],
                ["0x10", "2", "f(0x10, arg)"],
                ["0x1f", "2", "f(0x1f, arg)"],
            ])


if __name__ == "__main__":
    unittest.main()
