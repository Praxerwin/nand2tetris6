import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CommandLineTest(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.source = self.directory / "test program.asm"

    def run_assembler(self, *args: Path | str, module: bool = True) -> subprocess.CompletedProcess[str]:
        entrypoint = ["-m", "hackasm"] if module else ["assembler.py"]
        return subprocess.run(
            [sys.executable, *entrypoint, *args],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            timeout=10,
        )

    def test_cli_writes_exact_bytes_with_default_output_name(self) -> None:
        self.source.write_bytes("\ufeff// комментарий\r\n@21\r\nD=A\r\n".encode("utf-8"))
        result = self.run_assembler(self.source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.source.with_suffix(".hack").read_bytes(),
            b"0000000000010101\n1110110000010000\n",
        )

    def test_script_supports_custom_output(self) -> None:
        self.source.write_text("@7", encoding="utf-8")
        output = self.directory / "custom.hack"
        result = self.run_assembler(self.source, "-o", output, module=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(output.read_bytes(), b"0000000000000111\n")
        self.assertFalse(self.source.with_suffix(".hack").exists())

    def test_invalid_source_reports_file_and_line_and_preserves_output(self) -> None:
        self.source.write_text("@1\nD=Q\n", encoding="utf-8")
        output = self.source.with_suffix(".hack")
        output.write_bytes(b"existing output\n")
        result = self.run_assembler(self.source)
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"{self.source}:2: unknown comp 'Q'", result.stderr)
        self.assertEqual(output.read_bytes(), b"existing output\n")

    def test_missing_source_returns_a_nonzero_status(self) -> None:
        result = self.run_assembler(self.source)
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(self.source), result.stderr)
        self.assertFalse(self.source.with_suffix(".hack").exists())

    def test_output_must_not_overwrite_source(self) -> None:
        self.source.write_text("@42", encoding="utf-8")
        result = self.run_assembler(self.source, "--output", self.source)
        self.assertEqual(result.returncode, 2)
        self.assertIn("input and output must be different files", result.stderr)
        self.assertEqual(self.source.read_text(encoding="utf-8"), "@42")
