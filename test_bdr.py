"""python3 -m unittest test_bdr   (no network)"""
import contextlib
import io
import json
import os
import tempfile
import unittest
from unittest import mock

import bdr

DRAFT = "Hi Ana, thanks for the quick answer. Pick any time that suits you here: https://cal.example.com/me Best, Roy"


class SendOnce(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.chdir, os.getcwd())
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        os.chdir(tmp.name)

    def run_send(self, category, draft, runs):
        """`send --send` once per item of `runs`; True makes the interest status call fail in that run."""
        with open("replies.json", "w") as f:
            json.dump([{"id": "r1", "lead": "ana@example.com", "subject": "Hello", "text": "ok", "received": "2026-12-01",
                        "eaccount": "me@example.com", "campaign": "c"}], f)
        with open("triage.json", "w") as f:
            json.dump([{"id": "r1", "category": category, "reason": "from the reply", "draft": draft}], f)
        calls = []
        for fails in runs:
            def instantly(method, path, body=None):
                calls.append(path)
                if fails and path == "/leads/update-interest-status":
                    raise SystemExit("Instantly POST /leads/update-interest-status: 429")
            with mock.patch.object(bdr, "instantly", instantly), contextlib.redirect_stdout(io.StringIO()):
                with contextlib.suppress(SystemExit):
                    bdr.send("replies.json", "triage.json", {1}, True)
        return calls

    def test_failed_status_does_not_send_the_reply_again(self):
        calls = self.run_send("interested", DRAFT, [True, False])
        self.assertEqual(calls.count("/emails/reply"), 1)

    def test_status_without_a_reply_is_tried_again(self):
        calls = self.run_send("out_of_office", "", [True, False, False])
        self.assertEqual(calls, ["/leads/update-interest-status"] * 2)


if __name__ == "__main__":
    unittest.main()
