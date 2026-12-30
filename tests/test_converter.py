import base64
import csv
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from team2swift_converter import converter, gerar_html, ler_csv, svg_qr

# Deliberately fictional test data, never an exported account.
FAKE_SECRET = base64.b32encode(b"fictional-test-key-01").decode().rstrip("=")


def example_uri(**overrides):
    params = {
        "issuer": "Example",
        "secret": FAKE_SECRET,
        "digits": "6",
        "backupCodes": "not-a-real-recovery-code",
        "link": "test@example.invalid",
    }
    params.update(overrides)
    return "otpauth://totp/Example:Demo%20Jo%C3%A3o?" + urlencode(params)


class ConverterTests(unittest.TestCase):
    def test_normalizes_and_removes_app_specific_parameters(self):
        label, uri, warning = converter(example_uri())
        self.assertEqual(label, "Example:Demo João")
        self.assertEqual(
            parse_qs(urlsplit(uri).query),
            {"issuer": ["Example"], "secret": [FAKE_SECRET], "digits": ["6"]},
        )
        self.assertFalse(warning)

    def test_preserves_nonstandard_otp_settings_and_warns(self):
        _, uri, warning = converter(
            example_uri(algorithm="SHA256", digits="8", period="60")
        )
        params = parse_qs(urlsplit(uri).query)
        self.assertEqual(params["algorithm"], ["SHA256"])
        self.assertEqual(params["digits"], ["8"])
        self.assertEqual(params["period"], ["60"])
        self.assertTrue(warning)

    def test_rejects_non_totp_uri(self):
        with self.assertRaises(ValueError):
            converter(example_uri().replace("totp/", "hotp/"))

    def test_rejects_invalid_base32(self):
        with self.assertRaises(ValueError):
            converter(example_uri(secret="invalid!"))

    def test_rejects_repeated_secret(self):
        with self.assertRaises(ValueError):
            converter(example_uri() + "&secret=" + FAKE_SECRET)

    def test_generates_svg_with_quiet_zone(self):
        _, uri, _ = converter(example_uri())
        svg = svg_qr(uri)
        self.assertIn("<svg ", svg)
        self.assertIn('fill="#fff"', svg)
        self.assertIn('fill="#000"', svg)
        self.assertNotIn(FAKE_SECRET, svg)

    def test_csv_and_html_support_multiple_accounts_and_bad_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fictional.csv"
            with path.open("w", encoding="utf-8-sig", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(["url"])
                writer.writerow([example_uri()])
                writer.writerow(["invalid"])
                writer.writerow([example_uri().replace("Demo%20Jo%C3%A3o", "Other")])
            accounts, errors = ler_csv(path)
        self.assertEqual(len(accounts), 2)
        self.assertEqual(errors, [3])
        page = gerar_html(accounts, errors)
        self.assertIn("1 de 2", page)
        self.assertIn("Example:Demo João", page)
        self.assertIn("Example:Other", page)
        self.assertIn("linhas 3", page)
        self.assertEqual(page.count("<svg "), 2)
        self.assertNotIn(FAKE_SECRET, page)

    def test_missing_url_header(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fictional.csv"
            path.write_text("invalid_header\nvalue\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                ler_csv(path)

    def test_escapes_account_label_in_html(self):
        page = gerar_html([("<script>alert(1)</script>", "<svg/>", False)], [])
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)
        self.assertNotIn("<script>alert(1)</script>", page)


if __name__ == "__main__":
    unittest.main()
