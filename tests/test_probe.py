import unittest
from unittest.mock import patch, MagicMock

from philips_tv_probe import classify, cast, ping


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
        connect.side_effect = ConnectionRefusedError
        self.assertFalse(cast("192.0.2.10"))


if __name__ == "__main__":
    unittest.main()
