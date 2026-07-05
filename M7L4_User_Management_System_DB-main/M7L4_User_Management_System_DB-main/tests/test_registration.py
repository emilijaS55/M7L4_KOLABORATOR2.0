import sqlite3

import pytest

import registration.registration as app


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    db_path = tmp_path / "users.db"
    monkeypatch.setattr(app, "DB_NAME", str(db_path))
    return db_path


def fetch_user(db_path, username):
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT username, email, password FROM users WHERE username = ?", (username,))
        return cursor.fetchone()


def test_create_db_creates_users_table(isolated_db):
    app.create_db()

    with sqlite3.connect(isolated_db) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'users'")
        assert cursor.fetchone() == ("users",)


def test_add_user_saves_new_user(isolated_db):
    app.create_db()

    result = app.add_user("testuser", "testuser@example.com", "password123")

    assert result is True
    assert fetch_user(isolated_db, "testuser") == (
        "testuser",
        "testuser@example.com",
        "password123",
    )


def test_add_user_rejects_duplicate_username(isolated_db):
    app.create_db()

    first_result = app.add_user("duplicate", "first@example.com", "first-pass")
    second_result = app.add_user("duplicate", "second@example.com", "second-pass")

    assert first_result is True
    assert second_result is False
    assert fetch_user(isolated_db, "duplicate") == (
        "duplicate",
        "first@example.com",
        "first-pass",
    )


def test_authenticate_user_accepts_valid_credentials(isolated_db):
    app.create_db()
    app.add_user("alice", "alice@example.com", "secret")

    assert app.authenticate_user("alice", "secret") is True


@pytest.mark.parametrize(
    ("username", "password"),
    [
        ("alice", "wrong-password"),
        ("unknown", "secret"),
    ],
)
def test_authenticate_user_rejects_invalid_credentials(isolated_db, username, password):
    app.create_db()
    app.add_user("alice", "alice@example.com", "secret")

    assert app.authenticate_user(username, password) is False


def test_display_users_prints_public_user_data_only(isolated_db, capsys):
    app.create_db()
    app.add_user("alice", "alice@example.com", "alice-pass")
    app.add_user("bob", "bob@example.com", "bob-pass")

    app.display_users()

    output = capsys.readouterr().out
    assert "alice" in output
    assert "alice@example.com" in output
    assert "bob" in output
    assert "bob@example.com" in output
    assert "alice-pass" not in output
    assert "bob-pass" not in output


def test_user_choice_returns_selected_option(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda prompt: "2")

    assert app.user_choice() == "2"


def test_main_registers_new_user(isolated_db, monkeypatch):
    answers = iter(["2", "newuser", "newuser@example.com", "new-password"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))

    app.main()

    assert fetch_user(isolated_db, "newuser") == (
        "newuser",
        "newuser@example.com",
        "new-password",
    )


def test_main_authenticates_existing_user(isolated_db, monkeypatch, capsys):
    app.create_db()
    app.add_user("saveduser", "saveduser@example.com", "saved-password")
    answers = iter(["1", "saveduser", "saved-password"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))

    app.main()

    output = capsys.readouterr().out
    assert "saveduser" in output
    assert "saveduser@example.com" in output


def test_main_handles_invalid_menu_choice(isolated_db, monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda prompt: "3")

    app.main()

    assert isolated_db.exists()
    assert capsys.readouterr().out
