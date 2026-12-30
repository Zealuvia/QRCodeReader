# Team2Swift → Google Authenticator

**Tired of juggling 3,000 authenticator apps?**

Do you enjoy scanning a perfectly good QR code only to be greeted with the incredibly informative error message *"Something went wrong"*?

Do you dream of migrating your 2FA accounts without manually typing a small novel of secret keys?

Well, look no further. Introducing **Team2Swift Converter™** — the revolutionary technology of taking a CSV file and making QR codes that actually work.

No subscriptions. No ads. No premium tier. No "unlock the ability to breathe" in-app purchase.

Just Python. You're welcome.

> A small, unofficial utility to migrate TOTP accounts from Team2Swift's Authenticator to Google Authenticator using a CSV export.

## What does it do?

- Reads the `url` column in a Team2Swift CSV export.
- Removes app-specific fields such as `backupCodes` and `link`.
- Preserves the TOTP secret and standard authentication parameters.
- Generates one QR code per account in a locally generated browser interface.
- Lets you navigate between accounts and scan them at your own pace.
- Reports CSV rows that could not be converted without printing the secret keys.

**The conversion itself works offline.** The initial installation may require an internet connection to download ReportLab. There is no remote QR generation service or upload step.

## Getting started

### Requirements

- Python 3.12 recommended (tested with Python 3.12).
- GNU Make (optional, for the shortcuts below).
- A CSV export from Team2Swift.
- A computer and a phone with Google Authenticator.

### Option A — The lazy way (macOS / Linux / WSL)

Download or clone this repository, then open a terminal in the project directory.

```bash
make setup
make run
```

Select your exported CSV when the file picker opens.

Already know where your file is? Excellent. Save yourself a click:

```bash
make run CSV="/path/to/your/accounts.csv"
```

The Makefile creates an isolated Python virtual environment, so your global Python installation can remain blissfully unaware of all this.

If Tkinter or a graphical desktop is unavailable, use the explicit CSV path. To generate the HTML without opening the browser automatically:

```bash
make generate CSV="/path/to/your/accounts.csv"
```

Open the file path displayed in your terminal.

### Option B — The slightly less lazy way (without Make)

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python team2swift_converter.py "/path/to/your/accounts.csv"
```

**Windows (PowerShell)**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe team2swift_converter.py "C:\path\to\accounts.csv"
```

You can omit the CSV path to use the file picker if Tkinter is available. Add `--no-open` to skip automatic browser opening.

## How to migrate your accounts

1. Export your accounts as a **CSV file** from the Team2Swift Authenticator.
2. Run the converter and select that file.
3. A local page will open in your browser, displaying one QR code at a time.
4. On your phone, open Google Authenticator, tap **+**, then **Scan a QR code**.
5. Scan the current QR code and click **Seguinte** (Next) in the browser to move to the next account.
6. Compare the verification codes shown by both apps during the same time window, and verify that the new codes work for your accounts.

That's it. No ritual sacrifice required.

The converter's interface and messages are currently in Portuguese (Portugal): **Anterior** means Previous, and **Seguinte** means Next.

## Why does this even exist?

Different authenticator apps do not necessarily use the same format for multi-account QR exports.

A standard single-account TOTP URI starts with `otpauth://totp/`. Team2Swift's CSV contains individual URIs but may also include app-specific metadata. Google Authenticator uses its own format for bulk migrations.

The converter takes the individual entries from the CSV, keeps the standard OTP parameters, and generates a separate QR for each account.

```mermaid
flowchart LR
    A["Team2Swift CSV"] --> B["Normalize TOTP URIs"]
    B --> C["Individual QR codes"]
    C --> D["Google Authenticator"]
```

It does not change your underlying authentication secret, and it does not bypass two-factor authentication. It simply makes the existing setup information easier to import.

The original import error was resolved using this approach; the exact cause of the original error was not isolated.

## Makefile commands

| Command | What it does |
| --- | --- |
| `make help` | Shows the available commands. |
| `make setup` | Creates the virtual environment and installs dependencies. |
| `make run` | Opens the CSV file picker and runs the converter. |
| `make run CSV="accounts.csv"` | Converts a specific CSV file and opens the generated page. |
| `make generate CSV="accounts.csv"` | Generates the local page without opening a browser. |
| `make test` | Runs the automated tests with fictional account data. |
| `make clean` | Removes the local virtual environment and Python caches. |

Run `make setup` once before the other commands. Running the converter afterward does not reinstall dependencies.

## Security (the actually serious part)

**Your exported CSV and generated QR codes contain the secrets used to generate your future 2FA codes. Treat both like passwords.**

- Never upload real CSV exports, QR codes, screenshots, or generated HTML to GitHub or public issue trackers.
- The converter creates its HTML in a local temporary directory and prints the path; close the browser tab and delete the generated file and directory when you are finished.
- Keep your original authenticator and recovery codes until every account has been verified.
- Rotate any secrets that have previously been shared or exposed. For managed work accounts, follow your organization's security procedures.
- The included `.gitignore` helps prevent common accidental commits, but it does not detect every secret or remove files already tracked by Git. Check `git status` before committing.
- The temporary HTML contains the actual secrets encoded in QR images; deleting this repository or running `make clean` will not delete the temporary HTML.
- Use only accounts you own or are authorized to manage.

## Known limitations

- Supports CSV files with a `url` header and TOTP entries; it does not currently handle HOTP, arbitrary backup archives, or the original multi-account QR directly.
- Accounts are imported individually, not via a single Google bulk-migration QR.
- Non-default OTP parameters (algorithm, digits or period) are preserved, but the receiving app may not support them. The interface flags these entries for verification.
- Backup/recovery codes and other app-specific metadata are not migrated.
- The browser interface requires JavaScript for the Previous/Next navigation.

## Testing

```bash
make test
```

The tests cover URI normalization, preservation of OTP settings, invalid entries, Unicode account labels, reading multiple CSV rows, and generating the local HTML. No real account data is included.

## Disclaimer

Unofficial project. Not affiliated with Team2Swift or Google.

Made for anyone who has ever looked at an authenticator export and thought:

*"Surely this should not be this difficult."*
