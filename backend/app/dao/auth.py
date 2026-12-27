def find_user(db, username):
    return db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def find_session_user(db, token_hash, now):
    return db.execute("""
        SELECT u.id, u.username, u.nickname, u.role FROM sessions s
        JOIN users u ON u.id = s.user_id
        WHERE s.token_hash = ? AND s.expires_at > ?
    """, (token_hash, now)).fetchone()


def delete_old_sessions(db, old_token_hash, now):
    db.execute("DELETE FROM sessions WHERE expires_at <= ? OR token_hash = ?",
               (now, old_token_hash))


def insert_session(db, token_hash, user_id, expires_at):
    db.execute("INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
               (token_hash, user_id, expires_at))


def delete_session(db, token_hash):
    db.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))
