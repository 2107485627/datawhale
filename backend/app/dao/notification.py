def insert_notification(db, user_id, title, content, now):
    db.execute("""
        INSERT INTO notifications (user_id, title, content, created_at)
        VALUES (?, ?, ?, ?)
    """, (user_id, title, content, now))


def list_by_user(db, user_id):
    return db.execute("""
        SELECT id, title, content, is_read, created_at FROM notifications
        WHERE user_id = ? ORDER BY id DESC
    """, (user_id,)).fetchall()


def mark_all_read(db, user_id):
    db.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ? AND is_read = 0",
               (user_id,))
