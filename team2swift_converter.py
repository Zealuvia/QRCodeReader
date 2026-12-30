#!/usr/bin/env python3
"""Converts Team2Swift CSV exports into individual TOTP QR codes, entirely offline."""
import argparse
import base64
import csv
import html
import re
import sys
import tempfile
import webbrowser
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlencode, urlsplit

try:
    from reportlab.graphics.barcode.qrencoder import QRCode, QRErrorCorrectLevel
except ImportError:
    print("Install the dependency first: python3 -m pip install reportlab", file=sys.stderr)
    sys.exit(1)


def convert_uri(uri):
    """Preserves OTP parameters and removes Team2Swift-specific fields."""
    parsed = urlsplit(uri.strip())
    if parsed.scheme != "otpauth" or parsed.netloc.lower() != "totp":
        raise ValueError("unsupported account type (expected TOTP)")
    label = unquote(parsed.path.lstrip("/"))
    if not label or parsed.fragment:
        raise ValueError("invalid account label")
    qs = parse_qs(parsed.query, keep_blank_values=True)
    params = {}
    for key in ("secret", "issuer", "algorithm", "digits", "period"):
        if key in qs:
            if len(qs[key]) != 1:
                raise ValueError("duplicate OTP parameter")
            params[key] = qs[key][0]
    secret = params.get("secret", "").strip().upper().rstrip("=")
    if not re.fullmatch(r"[A-Z2-7]+", secret):
        raise ValueError("invalid Base32 secret")
    try:
        base64.b32decode(secret + "=" * (-len(secret) % 8))
    except Exception:
        raise ValueError("invalid Base32 secret") from None
    params["secret"] = secret
    algorithm = params.get("algorithm", "SHA1").upper()
    digits = params.get("digits", "6")
    period = params.get("period", "30")
    if algorithm not in {"SHA1", "SHA256", "SHA512"}:
        raise ValueError("invalid or unsupported OTP algorithm")
    if digits not in {"6", "8"} or not period.isdigit() or int(period) <= 0:
        raise ValueError("invalid digit count or period")
    if "algorithm" in params:
        params["algorithm"] = algorithm
    normalized = "otpauth://totp/" + quote(label, safe=":") + "?" + urlencode(params, quote_via=quote)
    warning = (algorithm, digits, period) != ("SHA1", "6", "30")
    return label, normalized, warning


def svg_qr(uri):
    qr = QRCode(None, QRErrorCorrectLevel.M)
    qr.addData(uri)
    qr.make()
    size = qr.getModuleCount() + 8
    # Four-module white quiet zone on every side.
    path = "".join(
        f"M{x+4} {y+4}h1v1h-1z"
        for y, row in enumerate(qr.modules)
        for x, dark in enumerate(row)
        if dark
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
        f'shape-rendering="crispEdges" role="img" aria-label="Authenticator QR code">'
        f'<rect width="{size}" height="{size}" fill="#fff"/><path d="{path}" fill="#000"/></svg>'
    )


def read_csv(path):
    accounts, errors = [], []
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or "url" not in reader.fieldnames:
            raise ValueError("The CSV must have a column named url.")
        for row in reader:
            if not any(row.values()):
                continue
            try:
                label, uri, warning = convert_uri(row.get("url") or "")
                accounts.append((label, svg_qr(uri), warning))
            except Exception:
                # Never include the secret key or URI in the error message.
                errors.append(reader.line_num)
    return accounts, errors


def generate_html(accounts, errors):
    cards = []
    for i, (label, svg, warning) in enumerate(accounts, 1):
        warning = '<p class="warning">Non-default OTP settings: verify the codes before removing the old account.</p>' if warning else ""
        hidden = "" if i == 1 else " hidden"
        cards.append(f'<section class="account"{hidden}><h2>{html.escape(label)}</h2>{svg}{warning}</section>')
    error = ""
    if errors:
        rows = ", ".join(str(n) for n in errors)
        error = f'<p class="warning">Could not convert rows {rows}. Keep those accounts in the original app.</p>'
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Authenticator migration</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#101018;color:#f4f2ff;font-family:system-ui,sans-serif;line-height:1.55}
main{max-width:650px;margin:40px auto;padding:24px}h1{font-size:clamp(24px,5vw,36px);line-height:1.15;margin:0 0 16px}
h2{font-size:19px;overflow-wrap:anywhere;margin:0 0 18px}.intro{color:#c6bed7}
.account{padding:24px;border:1px solid #3c3650;border-radius:20px;text-align:center;background:#1a1826}
svg{display:block;width:min(100%,360px);height:auto;margin:auto;background:white;border-radius:8px}
nav{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:18px 0}
button{color:#fff;background:#5940a3;border:0;border-radius:10px;padding:12px 18px;font:inherit;cursor:pointer}
button:disabled{opacity:.35;cursor:default}.warning{color:#ffce85}.footer{font-size:13px;color:#c6bed7}
[hidden]{display:none!important}
</style></head><body><main>
<h1>Migrate to Google Authenticator</h1>
<p class="intro">In Google Authenticator, tap + and Scan a QR code. Import one account at a time and verify that the code matches the original app.</p>
""" + error + "".join(cards) + f"""
<nav><button id="prev" disabled>Previous</button><span id="counter">1 of {len(accounts)}</span><button id="next">Next</button></nav>
<p class="footer">This local file contains authentication secrets encoded in QR codes. Do not share it. Delete it when finished. No internet connection is made by the converter.</p>
</main><script>
const accounts = Array.from(document.querySelectorAll('.account'));
const prev = document.getElementById('prev'), next = document.getElementById('next'), counter = document.getElementById('counter');
let current = 0;
function show() {{
  accounts.forEach((card, i) => card.hidden = i !== current);
  counter.textContent = (current + 1) + ' of ' + accounts.length;
  prev.disabled = current === 0;
  next.disabled = current === accounts.length - 1;
}}
prev.onclick = () => {{ if(current > 0) {{ current--; show(); }} }};
next.onclick = () => {{ if(current + 1 < accounts.length) {{ current++; show(); }} }};
show();
</script></body></html>"""


def choose_csv():
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        try:
            result = filedialog.askopenfilename(
                title="Select the CSV exported from Team2Swift",
                filetypes=[("CSV file", "*.csv"), ("All files", "*.*")]
            )
        finally:
            root.destroy()
        return Path(result) if result else None
    except Exception:
        print('Specify the CSV path: python3 team2swift_converter_en.py "/path/to/accounts.csv"', file=sys.stderr)
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?", help="CSV exported from Team2Swift")
    parser.add_argument("--no-open", action="store_true", help="Do not open the browser automatically")
    args = parser.parse_args()
    source = args.csv or choose_csv()
    if source is None:
        return 1
    try:
        accounts, errors = read_csv(source)
    except (OSError, UnicodeError, csv.Error, ValueError):
        print("Could not read the CSV. Check the file and ensure it has a url column.", file=sys.stderr)
        return 1
    if errors:
        print("Rows not converted:", ", ".join(map(str, errors)), file=sys.stderr)
    if not accounts:
        print("No valid TOTP accounts found.", file=sys.stderr)
        return 1
    directory = Path(tempfile.mkdtemp(prefix="team2swift_qr_"))
    output = directory / "accounts_qr.html"
    try:
        # The temporary directory is private by default; restrict the file permissions on POSIX too.
        import os
        fd = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            file.write(generate_html(accounts, errors))
    except OSError:
        print("Could not create the local HTML file.", file=sys.stderr)
        return 1
    print(f"{len(accounts)} account(s) converted.")
    print(f"Local file: {output}")
    print("Delete the HTML file and temporary directory when you finish the migration.")
    if not args.no_open:
        try:
            if not webbrowser.open(output.as_uri()):
                print("Open the HTML file shown above manually.")
        except Exception:
            print("Open the HTML file shown above manually.")
    return 0


# Compatibility aliases for callers using the original version.
converter = convert_uri
ler_csv = read_csv
gerar_html = generate_html
escolher_csv = choose_csv


if __name__ == "__main__":
    sys.exit(main())
