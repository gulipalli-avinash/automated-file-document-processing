# FileFlow — Automated File & Document Processing System

A Python project that watches an inbox folder, classifies files by extension, organises them into category folders, detects byte-identical duplicates with SHA-256, and indexes file metadata in SQLite. A Flask dashboard lets you scan, browse, and search the index.

## Features

- Automatic directory monitoring using Watchdog.
- File classification: Images, Documents, Spreadsheets, Audio, Videos, Archives, Code, and Others.
- SHA-256 hashing with chunked reads for duplicate detection.
- Duplicate files are preserved in `Duplicates/`; they are not silently deleted.
- SQLite metadata index with filename, path, category, extension, size, hash, and timestamp.
- Flask dashboard, manual inbox scan, searchable file index, and JSON API.
- Object-oriented processor, logging, safe filename collision handling, and pytest tests.

## Tech stack

Python · OOP · Flask · SQLite · Watchdog · SHA-256 · pytest

## Requirements

- Python 3.10+
- pip

## Installation

```bash
git clone https://github.com/YOUR-USERNAME/automated-file-document-processing.git
cd automated-file-document-processing

# Windows PowerShell
py -m venv .venv
.venv\\Scripts\\Activate.ps1

# macOS / Linux instead:
# python3 -m venv .venv
# source .venv/bin/activate

pip install -r requirements.txt
```

## Run the web dashboard

```bash
python app.py
```

Open http://127.0.0.1:5000. Use **Scan inbox now** to process files waiting in `storage/inbox/`.

## Start automatic folder monitoring

Open a second terminal in the project directory, activate the same virtual environment, then run:

```bash
python watcher.py
```

The watcher performs an initial scan and then monitors `storage/inbox/`. Copy new files into that folder; they will be sorted into `storage/organized/` automatically. Stop the watcher with Ctrl+C.

The dashboard and watcher can run together. Both use the same SQLite database. Avoid running multiple watcher processes against the same inbox.

## Configuration

The default paths are set in `config.py`. Override them with environment variables:

- `SECRET_KEY`
- `DATABASE_PATH`
- `INBOX_DIR`
- `ORGANIZED_DIR`

For PowerShell:

```powershell
$env:SECRET_KEY="a-long-random-secret"
$env:INBOX_DIR="D:\\MyFiles\\Inbox"
$env:ORGANIZED_DIR="D:\\MyFiles\\Organized"
python watcher.py
```

The application creates missing directories and the SQLite database automatically.

## How duplicate detection works

1. The processor reads each file in 1 MB chunks and calculates its SHA-256 hash.
2. It checks SQLite for an existing non-duplicate file with the same hash.
3. New content is moved into its category folder and indexed.
4. Byte-identical content is moved into `Duplicates/` and its database row references the original file record.

Duplicate detection is content-based, not filename-based. Files with the same name but different contents are both retained. Hash collisions are theoretically possible, though extremely unlikely.

## Supported file categories

| Category | Example extensions |
|---|---|
| Images | png, jpg, jpeg, gif, bmp, webp, tiff, svg |
| Documents | pdf, doc, docx, txt, rtf, odt, ppt, pptx |
| Spreadsheets | xls, xlsx, csv, ods |
| Audio | mp3, wav, aac, flac, ogg, m4a |
| Videos | mp4, mov, avi, mkv, webm |
| Archives | zip, rar, 7z, tar, gz |
| Code | py, js, ts, java, c, cpp, html, css, json, sql, ipynb |
| Others | Any unlisted extension |

## REST API

- `GET /api/files` — return the latest indexed file metadata as JSON.
- `POST /api/scan` — scan and process the inbox; returns counts and per-file results.

Example:

```bash
curl http://127.0.0.1:5000/api/files
curl -X POST http://127.0.0.1:5000/api/scan
```

## Run tests

```bash
pytest -q
```

## Project structure

```text
automated-file-document-processing/
├── app.py
├── config.py
├── database.py
├── processor.py
├── watcher.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   └── files.html
├── static/
│   └── style.css
└── tests/
    ├── test_app.py
    └── test_processor.py
```

## Safety and limitations

- The tool moves files from the inbox into the organised folders. Test with copies of files first.
- It does not delete duplicates; it moves them into `Duplicates/`.
- Only the inbox root is monitored; nested folders are not monitored recursively.
- Classification uses file extensions, not document contents or MIME sniffing.
- The watcher waits briefly after a create event; unusually slow copies may need a longer settle delay.
- This is a local portfolio project. Do not expose the dashboard publicly without authentication, CSRF protection, HTTPS, and access controls.
- Keep private files and the SQLite database out of Git. The default `storage/` and `instance/` paths are ignored by `.gitignore`.

## Possible extensions

- OCR and document text extraction for PDF/image content.
- File preview and download permissions.
- Configurable custom categories and rules.
- Scheduled cleanup and audit log export.
- Authentication and multi-user support.

## License

MIT.
