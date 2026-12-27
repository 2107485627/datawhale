def find_activity(db, activity_id):
    return db.execute("SELECT * FROM activities WHERE id = ?", (activity_id,)).fetchone()


def list_open(db, now):
    return db.execute("""
        SELECT * FROM activities WHERE apply_deadline > ? AND end_at > ?
        ORDER BY apply_deadline, id
    """, (now, now)).fetchall()


def list_roles(db, activity_id):
    return db.execute("""
        SELECT id, type, capacity, remaining FROM role_slots
        WHERE activity_id = ? ORDER BY id
    """, (activity_id,)).fetchall()


def find_workbench(db, user_id, activity_id, now):
    return db.execute("""
        SELECT a.id AS activityId, a.title, r.type AS roleType
        FROM signups s JOIN activities a ON a.id = s.activity_id
        JOIN roles r ON r.activity_id = s.activity_id AND r.id = s.role_id
        WHERE s.user_id = ? AND a.id = ? AND s.status = 'approved' AND a.end_at > ?
    """, (user_id, activity_id, now)).fetchone()
