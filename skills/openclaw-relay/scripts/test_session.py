import argparse
import subprocess
import unittest
from unittest.mock import patch

import openclaw_relay as relay


class SummaryTest(unittest.TestCase):
    def test_limit_counts_raw_entries_without_exposing_older_text(self):
        payload = {"messages": [
            {"User": {"id": "1", "content": [{"Text": "question"}]}},
            {"Agent": {"content": [{"Text": "answer"}]}},
            None,
        ]}
        for limit in (-1, 0, 1):
            summary = relay.trimmed_session(payload, limit)
            self.assertEqual(summary["messageCount"], 3)
            self.assertEqual(summary["messages"], [])
            self.assertEqual(summary["lastAssistantText"], "")
        last = relay.trimmed_session(payload, 2)
        self.assertEqual(last["messages"], [{"role": "assistant", "text": "answer"}])
        self.assertEqual(last["lastAssistantText"], "answer")

    def test_status_uses_strict_json_and_the_same_session_for_both_reads(self):
        args = argparse.Namespace(cwd="/project", agent="example", session="test", limit=0)
        response = subprocess.CompletedProcess([], 0, "{}", "")
        with patch.object(relay, "run_acpx", return_value=response) as run, patch.object(relay, "print_json"):
            relay.cmd_status(args)
        prefix = ["--cwd", args.cwd, "--format", "json", "--json-strict", args.agent]
        self.assertEqual([call.args[1] for call in run.call_args_list], [
            prefix + ["status", "--session", args.session],
            prefix + ["sessions", "show", args.session],
        ])
        self.assertTrue(all(call.kwargs.get("check", True) for call in run.call_args_list))


if __name__ == "__main__":
    unittest.main()
