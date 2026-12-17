import logging
import os
import time
from pathlib import Path
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer
from config import Config
from processor import FileProcessor

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
LOGGER = logging.getLogger("watcher")

class InboxHandler(FileSystemEventHandler):
    def __init__(self, processor, settle_seconds=1.0):
        self.processor = processor
        self.settle_seconds = settle_seconds

    def on_created(self, event):
        if event.is_directory:
            return
        path = Path(event.src_path)
        if path.name.startswith(".") or path.suffix == ".tmp":
            return
        # Wait for common copy operations to finish writing the file.
        time.sleep(self.settle_seconds)
        try:
            result = self.processor.process_file(path)
            LOGGER.info("%s: %s", result["status"], path.name)
        except (FileNotFoundError, PermissionError):
            LOGGER.info("File not ready or already moved: %s", path)
        except Exception:
            LOGGER.exception("Could not process %s", path)

def main():
    inbox = Path(os.getenv("INBOX_DIR", Config.INBOX_DIR)).resolve()
    organized = Path(os.getenv("ORGANIZED_DIR", Config.ORGANIZED_DIR)).resolve()
    database = os.getenv("DATABASE_PATH", Config.DATABASE)
    processor = FileProcessor(inbox, organized, database)
    # Process files already waiting before starting live monitoring.
    LOGGER.info("Initial scan: %s", processor.process_pending())
    observer = Observer()
    observer.schedule(InboxHandler(processor), str(inbox), recursive=False)
    observer.start()
    LOGGER.info("Watching inbox: %s (Ctrl+C to stop)", inbox)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()

if __name__ == "__main__":
    main()
