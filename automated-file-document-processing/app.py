from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from pathlib import Path
from config import Config
from database import init_db, get_db
from processor import FileProcessor

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    Path(app.config["INBOX_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["ORGANIZED_DIR"]).mkdir(parents=True, exist_ok=True)
    init_db(app)

    def processor():
        return FileProcessor(app.config["INBOX_DIR"], app.config["ORGANIZED_DIR"],
                             app.config["DATABASE"])

    @app.get("/")
    def dashboard():
        db = get_db()
        files = db.execute("SELECT * FROM files ORDER BY processed_at DESC LIMIT 100").fetchall()
        total = db.execute("SELECT COUNT(*) FROM files WHERE is_duplicate=0").fetchone()[0]
        duplicates = db.execute("SELECT COUNT(*) FROM files WHERE is_duplicate=1").fetchone()[0]
        categories = db.execute("SELECT category, COUNT(*) AS count FROM files WHERE is_duplicate=0 GROUP BY category ORDER BY count DESC").fetchall()
        return render_template("dashboard.html", files=files, total=total,
                               duplicates=duplicates, categories=categories)

    @app.post("/scan")
    def scan():
        result = processor().process_pending()
        flash(f"Scan complete: {result['processed']} processed, {result['duplicates']} duplicates, {result['errors']} errors.", "success")
        return redirect(url_for("dashboard"))

    @app.get("/files")
    def search_files():
        q = request.args.get("q", "").strip()
        db = get_db()
        if q:
            rows = db.execute("""SELECT * FROM files
                WHERE original_name LIKE ? OR stored_path LIKE ? OR category LIKE ? OR sha256 LIKE ?
                ORDER BY processed_at DESC LIMIT 250""",
                tuple([f"%{q}%"] * 4)).fetchall()
        else:
            rows = db.execute("SELECT * FROM files ORDER BY processed_at DESC LIMIT 250").fetchall()
        return render_template("files.html", files=rows, q=q)

    @app.get("/api/files")
    def api_files():
        rows = get_db().execute("SELECT id, original_name, category, extension, size_bytes, sha256, is_duplicate, stored_path, processed_at FROM files ORDER BY processed_at DESC LIMIT 500").fetchall()
        return jsonify([dict(row) for row in rows])

    @app.post("/api/scan")
    def api_scan():
        return jsonify(processor().process_pending())

    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
