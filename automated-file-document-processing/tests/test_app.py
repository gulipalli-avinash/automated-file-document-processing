from app import create_app

def test_dashboard_and_scan(tmp_path):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    (inbox / "hello.txt").write_text("hello world", encoding="utf-8")
    app = create_app({
        "TESTING": True, "SECRET_KEY": "test",
        "DATABASE": str(tmp_path / "db.sqlite"),
        "INBOX_DIR": str(inbox),
        "ORGANIZED_DIR": str(tmp_path / "organised"),
    })
    client = app.test_client()
    response = client.post("/scan", follow_redirects=True)
    assert response.status_code == 200
    assert b"hello.txt" in response.data
    assert client.get("/api/files").json[0]["category"] == "Documents"
