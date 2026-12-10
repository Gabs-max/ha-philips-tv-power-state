import argparse
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch, MagicMock

from philips_tv_probe import classify, cast, cast_port_arg, main, ping


class ObservationTests(unittest.TestCase):
    def test_truth_table(self):
        for ping_ok, cast_ok, expected in [
            (True, True, "on"), (True, False, "standby"),
            (False, True, "indeterminate"), (False, False, "indeterminate"),
            (None, True, "indeterminate"), (None, False, "indeterminate"),
            (True, None, "indeterminate"),
        ]:
            with self.subTest(ping_ok=ping_ok, cast_ok=cast_ok):
                self.assertEqual(classify(ping_ok, cast_ok), expected)

    @patch("philips_tv_probe.subprocess.run")
    def test_ping_results(self, run):
        for code, expected in [(0, True), (1, False), (2, None)]:
            run.return_value.returncode = code
            self.assertIs(ping("192.0.2.10"), expected)
        run.side_effect = FileNotFoundError
        self.assertIsNone(ping("192.0.2.10"))

    @patch("philips_tv_probe.socket.create_connection")
    def test_cast_results(self, connect):
        connect.return_value = MagicMock()
        self.assertTrue(cast("192.0.2.10"))
        connect.assert_called_with(("192.0.2.10", 8009), timeout=1)
        self.assertTrue(cast("192.0.2.10", 8010))
        connect.assert_called_with(("192.0.2.10", 8010), timeout=1)
        connect.side_effect = ConnectionRefusedError
        self.assertFalse(cast("192.0.2.10"))

    def test_port_validation(self):
        for raw, expected in [("1", 1), ("8009", 8009), ("65535", 65535)]:
            self.assertEqual(cast_port_arg(raw), expected)
        for raw in ("0", "-1", "65536", "abc", "8.5"):
            with self.subTest(raw=raw), self.assertRaises(argparse.ArgumentTypeError):
                cast_port_arg(raw)

    @patch("philips_tv_probe.ping", return_value=True)
    @patch("philips_tv_probe.cast", return_value=True)
    def test_cli_passes_selected_port(self, cast_probe, ping_probe):
        for tail, expected in [([], 8009), (["--cast-port", "8010"], 8010)]:
            output = io.StringIO()
            with patch("sys.argv", ["probe", "192.0.2.10", *tail]), redirect_stdout(output):
                main()
            cast_probe.assert_called_with("192.0.2.10", expected)
            ping_probe.assert_called_with("192.0.2.10")
            self.assertEqual(json.loads(output.getvalue())["observation"], "on")


if __name__ == "__main__":
    unittest.main()
