def find_event(db, event_id):
    return db.execute("""
        SELECT e.activity_id, a.version FROM sync_events e
        JOIN activities a ON a.id = e.activity_id
        WHERE e.event_id = ?
    """, (event_id,)).fetchone()


def insert_event(db, event_id, activity_id, now):
    db.execute("INSERT INTO sync_events (event_id, activity_id, received_at) VALUES (?, ?, ?)",
               (event_id, activity_id, now))


def save_activity(db, activity, version):
    db.execute("""
        INSERT INTO activities (id, title, version, apply_deadline, start_at, end_at)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET title = excluded.title, version = excluded.version,
            apply_deadline = excluded.apply_deadline,
            start_at = excluded.start_at, end_at = excluded.end_at
    """, (activity.id, activity.title, version, activity.applyDeadline.timestamp(),
          activity.startAt.timestamp(), activity.endAt.timestamp()))


def find_role(db, activity_id, role_id):
    return db.execute("SELECT * FROM role_slots WHERE activity_id = ? AND id = ?",
                      (activity_id, role_id)).fetchone()


def find_role_by_type(db, activity_id, role_type):
    return db.execute("SELECT id FROM roles WHERE activity_id = ? AND type = ?",
                      (activity_id, role_type)).fetchone()


def update_capacity(db, activity_id, role):
    db.execute("UPDATE roles SET capacity = ? WHERE activity_id = ? AND id = ?",
               (role.capacity, activity_id, role.id))


def insert_role(db, activity_id, role):
    db.execute("INSERT INTO roles (activity_id, id, type, capacity) VALUES (?, ?, ?, ?)",
               (activity_id, role.id, role.type, role.capacity))
