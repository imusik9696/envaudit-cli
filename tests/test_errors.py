import io
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

from envaudit.audit import parse_env_text
from envaudit.cli import main


class MalformedInputTest(unittest.TestCase):
    def test_invalid_line_raises_value_error(self):
        with self.assertRaises(ValueError):
            parse_env_text('DNS_TTL\n')

    def test_cli_reports_input_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = root / '.env'
            schema = root / '.env.example'
            env.write_text('DNS_TTL\n', encoding='utf-8')
            schema.write_text('DNS_TTL=\n', encoding='utf-8')
            err = io.StringIO()
            with redirect_stderr(err):
                code = main([str(env), str(schema)])
            self.assertEqual(code, 2)
            self.assertIn('envaudit:', err.getvalue())
