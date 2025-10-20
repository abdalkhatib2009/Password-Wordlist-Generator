# Name-based Password Wordlist Generator (Flask)

**Developer:** CyberWolf
**License:** MIT

---

## Overview

This is a local, defensive **Flask** web tool that generates name-based password wordlists using a wide range of transformations to simulate real-world weak passwords. It is intended for **authorized security testing, teaching, and awareness** — not for misuse. The app supports sampling numeric patterns (1–4 digits), common years (1970–2025), leet substitutions, case variants, truncation, initials, keyboard-adjacent substitutions, and more. A persistent logo can be uploaded and is shown across the app.

---

## Key Features

* Generate name-based password guesses (preview + streamed download).
* Numeric sampling: `name1`, `name12`, `name123`, `name1999`, `name2025`, `name1234`, etc.
* Year support: explicit range **1970–2025** (includes 2-digit short forms).
* Transformations: leet, case variants, truncation, reverse, remove vowels, duplicate, initials, separators, repeated chars, keyboard-adjacent substitutions.
* Combine names with common words, prefixes, suffixes, symbols.
* Guessability / intensity levels: **Low**, **Medium**, **High** (controls breadth & aggressiveness).
* Persistent logo upload (displayed across pages).
* Preview first N results (default 100) and stream full wordlists (memory-safe).
* Activity logging to `name_wordlist.log`.
* Safety checks: authorization confirmation required (`I HAVE PERMISSION`) and `MAX_WORDS` cap.

---

## Folder Structure

```
pass-gen/
├── pass-gen.py                # Main Flask application
├── requirements.txt           # Dependencies
├── README.md                  # This file
├── .gitignore
└── static/
    └── uploads/               # Uploaded logos and files (auto-created)
```

---

## Quick Start (Local)

1. **Clone repository** (or copy files):

```bash
git clone https://github.com/<your-username>/pass-gen.git
cd pass-gen
```

2. **Create & activate virtualenv (recommended)**

Linux / macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

Windows (PowerShell):

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

3. **Install dependencies**

```bash
pip install -r requirements.txt
```

Example `requirements.txt`:

```
Flask==2.3.3
Werkzeug==3.1.2
```

4. **Run the app**

```bash
python pass-gen.py
```

Open your browser at: `http://127.0.0.1:5100`

> Note: No need to run with `sudo` unless you intentionally bind to a privileged port. Running as non-root is safer.

---

## Usage

1. Paste names in the textarea (one per line), or upload a `.txt` file with names (one per line).
2. (Optional) Upload a logo — use **Upload Logo Now** or include it with the generation form. The last uploaded logo will be shown persistently on the interface.
3. Choose:

   * Count (number of guesses to generate / download).
   * Guessability (Low / Medium / High).
   * Transformations to apply (tick the checkboxes).
4. Type `I HAVE PERMISSION` into the authorization box (required).
5. Click **Preview (first 100)** to inspect sample output.
6. Click **Generate & Download** to stream the full wordlist (respecting `MAX_WORDS` cap).

---

## Configuration & Safety

* `MAX_WORDS` is set in `pass-gen.py` (default in the project is conservative; you can reduce it to 10k for classroom demos).
* Every generation and logo upload is logged to `name_wordlist.log`.
* Use this tool **only** for systems you own or where you have explicit written permission to test. Misuse is illegal and unethical.

---

## Recommended Classroom / Lab Settings

* Reduce `MAX_WORDS` to `10000` when used in training environments.
* Run on an isolated VM with no public exposure (app binds to `127.0.0.1` by default).
* Keep `debug=False`. Do not expose debug mode publicly.
* Consider adding an admin password or network-level ACL to restrict who can access the app in a lab.

---

## Troubleshooting

* **Internal Server Error (500):** Check terminal output and `name_wordlist.log` for Python tracebacks. Common issues: missing folder `static/uploads` (the app creates this automatically), invalid uploaded filenames (the app uses secure filenames).
* **Logo not appearing:** The last uploaded image filename is stored in `static/uploads/current_logo.txt`. Ensure uploaded image exists in `static/uploads/`.
* **Large downloads:** Use the streamed download (app uses generators) — avoid increasing `MAX_WORDS` unless you understand the risk.

---

## Security & Legal Notice

This tool is explicitly for defensive, educational, and authorized penetration testing purposes. Generating or using wordlists to access systems without permission is illegal and unethical. By using this tool you acknowledge that you will only use it on systems you own or have written authorization to test.

---

## License

MIT License — see `LICENSE` file if included.

---

## Credits

* Developer: **CyberWolf**
* Initial implementation and UI: provided as part of an instructional project.

---

