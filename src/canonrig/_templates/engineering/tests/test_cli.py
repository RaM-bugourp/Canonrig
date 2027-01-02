import contextlib
import io
import subprocess
import sys
import unittest

from @@PACKAGE@@.cli import greeting, main


class CLITests(unittest.TestCase):
    def test_greeting_trims_input(self):
        self.assertEqual(greeting("  reader  "), "Hello, reader!")

    def test_rejects_blank_and_control_characters(self):
        for value in (" ", "a\nb", "a\x00b", "a\x7fb"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                greeting(value)

    def test_main_output(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main(["--name", "reader"]), 0)
        self.assertEqual(output.getvalue(), "Hello, reader!\n")

    def test_module_exact_bytes(self):
        result = subprocess.run([sys.executable, "-I", "-m", "@@PACKAGE@@"], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.replace(b"\r\n", b"\n"), b"Hello, world!\n")


if __name__ == "__main__":
    unittest.main()
