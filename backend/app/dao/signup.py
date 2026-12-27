import sqlite3


def find_role(db, activity_id, role_id):
    return db.execute("SELECT id, type FROM roles WHERE activity_id = ? AND id = ?",
                      (activity_id, role_id)).fetchone()


def insert_signup(db, user_id, activity_id, form, now):
    # 只有有效报名唯一索引冲突时返回 None，其他数据库错误继续抛出。
    try:
        result = db.execute("""
            INSERT INTO signups (user_id, activity_id, role_id, name, wechat, identity, school, applied_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (user_id, activity_id, form.roleId, form.name, form.wechat,
              form.identity, form.school, now))
        return result.lastrowid
    except sqlite3.IntegrityError as error:
        if error.sqlite_errorname == "SQLITE_CONSTRAINT_UNIQUE":
            return None
        raise


def list_by_user(db, user_id):
    return db.execute("""
        SELECT s.id, s.activity_id, s.status, s.applied_at, a.title,
               a.apply_deadline, a.end_at, r.type
        FROM signups s JOIN activities a ON a.id = s.activity_id
        JOIN roles r ON r.activity_id = a.id AND r.id = s.role_id
        WHERE s.user_id = ? ORDER BY s.id DESC
    """, (user_id,)).fetchall()


def find_owner(db, signup_id):
    return db.execute("SELECT user_id FROM signups WHERE id = ?", (signup_id,)).fetchone()


def withdraw_pending(db, signup_id, now):
    result = db.execute("""
        UPDATE signups SET status = 'withdrawn', withdrawn_at = ?
        WHERE id = ? AND status = 'pending'
    """, (now, signup_id))
    return result.rowcount
