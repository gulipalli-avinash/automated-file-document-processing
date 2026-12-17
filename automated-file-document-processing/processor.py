import hashlib
import logging
import shutil
import sqlite3
from pathlib import Path

LOGGER = logging.getLogger("file_processor")

CATEGORIES = {
    "Images": {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tiff", ".svg"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".ppt", ".pptx"},
    "Spreadsheets": {".xls", ".xlsx", ".csv", ".ods"},
    "Audio": {".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a"},
    "Videos": {".mp4", ".mov", ".avi", ".mkv", ".webm"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Code": {".py", ".js", ".ts", ".java", ".c", ".cpp", ".html", ".css", ".json", ".sql", ".ipynb"},
}

def classify_file(path):
    extension = Path(path).suffix.lower()
    for category, extensions in CATEGORIES.items():
        if extension in extensions:
            return category
    return "Others"

def calculate_sha256(path, chunk_size=1024 * 1024):
    digest = hashlib.sha256()
    with open(path, "rb") as file_obj:
        for chunk in iter(lambda: file_obj.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()

class FileProcessor:
    """Organises inbox files, indexes metadata, and identifies byte-identical duplicates."""

    def __init__(self, inbox_dir, organized_dir, database_path):
        self.inbox = Path(inbox_dir).resolve()
        self.organized = Path(organized_dir).resolve()
        self.database = Path(database_path).resolve()
        self.inbox.mkdir(parents=True, exist_ok=True)
        self.organized.mkdir(parents=True, exist_ok=True)
        self.logger = LOGGER

    def _unique_destination(self, directory, filename):
        candidate = directory / filename
        if not candidate.exists():
            return candidate
        stem, suffix = candidate.stem, candidate.suffix
        counter = 1
        while True:
            candidate = directory / f"{stem}_{counter}{suffix}"
            if not candidate.exists():
                return candidate
            counter += 1

    def process_file(self, source):
        source = Path(source).resolve()
        if not source.is_file() or self.inbox not in source.parents:
            raise ValueError("File must be a regular file inside the configured inbox.")
        if source.is_symlink():
            raise ValueError("Symbolic links are not processed.")
        sha = calculate_sha256(source)
        category = classify_file(source)
        size = source.stat().st_size
        conn = sqlite3.connect(self.database)
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            existing = conn.execute("SELECT id, stored_path FROM files WHERE sha256=? AND is_duplicate=0 LIMIT 1", (sha,)).fetchone()
            if existing:
                duplicate_dir = self.organized / "Duplicates"
                duplicate_dir.mkdir(parents=True, exist_ok=True)
                dest = self._unique_destination(duplicate_dir, source.name)
                shutil.move(str(source), str(dest))
                conn.execute("""INSERT INTO files
                    (original_name, stored_path, category, extension, size_bytes, sha256, is_duplicate, duplicate_of)
                    VALUES (?, ?, ?, ?, ?, ?, 1, ?)""",
                    (source.name, str(dest), "Duplicates", source.suffix.lower(), size, sha, existing[0]))
                conn.commit()
                return {"status": "duplicate", "path": str(dest), "duplicate_of": existing[0]}
            target_dir = self.organized / category
            target_dir.mkdir(parents=True, exist_ok=True)
            dest = self._unique_destination(target_dir, source.name)
            shutil.move(str(source), str(dest))
            conn.execute("""INSERT INTO files
                (original_name, stored_path, category, extension, size_bytes, sha256, is_duplicate)
                VALUES (?, ?, ?, ?, ?, ?, 0)""",
                (source.name, str(dest), category, source.suffix.lower(), size, sha))
            conn.commit()
            return {"status": "processed", "path": str(dest)}
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def process_pending(self):
        counts = {"processed": 0, "duplicates": 0, "errors": 0, "details": []}
        candidates = sorted(p for p in self.inbox.iterdir() if p.is_file() and not p.is_symlink())
        for path in candidates:
            try:
                result = self.process_file(path)
                counts["duplicates" if result["status"] == "duplicate" else "processed"] += 1
                counts["details"].append({"file": path.name, **result})
            except Exception as exc:
                self.logger.exception("Failed to process %s", path)
                counts["errors"] += 1
                counts["details"].append({"file": path.name, "status": "error", "error": str(exc)})
        return counts
