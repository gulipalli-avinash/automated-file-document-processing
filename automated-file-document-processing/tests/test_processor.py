import hashlib
from pathlib import Path
from processor import FileProcessor, classify_file, calculate_sha256

def test_classification():
    assert classify_file("report.PDF") == "Documents"
    assert classify_file("photo.png") == "Images"
    assert classify_file("unknown.xyz") == "Others"

def test_sha256(tmp_path):
    p = tmp_path / "sample.txt"
    p.write_text("hello", encoding="utf-8")
    assert calculate_sha256(p) == hashlib.sha256(b"hello").hexdigest()

def test_process_and_detect_duplicate(tmp_path):
    inbox = tmp_path / "inbox"
    organised = tmp_path / "organised"
    inbox.mkdir()
    db = tmp_path / "files.sqlite"
    processor = FileProcessor(inbox, organised, db)
    (inbox / "first.txt").write_text("same content", encoding="utf-8")
    first = processor.process_file(inbox / "first.txt")
    assert first["status"] == "processed"
    (inbox / "copy.txt").write_text("same content", encoding="utf-8")
    second = processor.process_file(inbox / "copy.txt")
    assert second["status"] == "duplicate"
    assert Path(second["path"]).exists()
