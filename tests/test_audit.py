import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from envaudit.audit import audit_files, parse_env_text, render_text
from envaudit.cli import main


class ParseEnvTest(unittest.TestCase):
    def test_comments_export_and_quotes(self):
        parsed = parse_env_text('# comment\nexport DNS_ZONE=\'example.test\'\nDNS_TTL=300\n')
        self.assertEqual(parsed.values['DNS_ZONE'], 'example.test')
        self.assertEqual(parsed.values['DNS_TTL'], '300')
        self.assertEqual(parsed.duplicates, [])

    def test_duplicate_key_is_reported(self):
        parsed = parse_env_text('DNS_TTL=300\nDNS_TTL=600\n')
        self.assertEqual(parsed.values['DNS_TTL'], '600')
        self.assertEqual(parsed.duplicates, ['DNS_TTL'])

    def test_invalid_line_raises(self):
        with self.assertRaises(ValueError):
            parse_env_text('DNS_TTL\n')


class AuditFilesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding='utf-8')
        return path

    def test_reports_missing_empty_and_extra(self):
        env = self.write('.env', 'DNS_ZONE=\nDNS_TTL=300\nEXTRA=1\n')
        schema = self.write('.env.example', 'DNS_ZONE=\nDNS_TTL=\nDNS_RECORD=\n')
        result = audit_files(env, schema)
        self.assertEqual(result.checked, 3)
        self.assertEqual(result.missing, ['DNS_RECORD'])
        self.assertEqual(result.empty, ['DNS_ZONE'])
        self.assertEqual(result.extra, ['EXTRA'])
        self.assertTrue(result.has_findings)

    def test_allow_extra_and_clean_result(self):
        env = self.write('.env', 'DNS_ZONE=example.test\nDNS_TTL=300\n')
        schema = self.write('.env.example', 'DNS_ZONE=\nDNS_TTL=\n')
        result = audit_files(env, schema, allow_extra=True)
        self.assertFalse(result.has_findings)
        self.assertIn('status: ok', render_text(result))

    def test_duplicate_in_env_is_reported(self):
        env = self.write('.env', 'DNS_ZONE=a\nDNS_ZONE=b\n')
        schema = self.write('.env.example', 'DNS_ZONE=\n')
        result = audit_files(env, schema)
        self.assertEqual(result.duplicates, ['DNS_ZONE'])


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_exit_one_for_findings(self):
        env = self.root / '.env'
        schema = self.root / '.env.example'
        env.write_text('DNS_TTL=300\n', encoding='utf-8')
        schema.write_text('DNS_ZONE=\n', encoding='utf-8')
        out = io.StringIO()
        with redirect_stdout(out):
            code = main([str(env), str(schema)])
        self.assertEqual(code, 1)
        self.assertIn('missing: DNS_ZONE', out.getvalue())

    def test_json_output_and_missing_file(self):
        env = self.root / '.env'
        schema = self.root / '.env.example'
        env.write_text('DNS_ZONE=x\n', encoding='utf-8')
        schema.write_text('DNS_ZONE=\n', encoding='utf-8')
        out = io.StringIO()
        with redirect_stdout(out):
            code = main([str(env), str(schema), '--json'])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())['missing'], [])
        err = io.StringIO()
        with redirect_stderr(err):
            code = main([str(self.root / 'absent'), str(schema)])
        self.assertEqual(code, 2)
        self.assertIn('envaudit:', err.getvalue())
