SIGNUP_FILTERS = """
    WHERE (:activity IS NULL OR s.activity_id = :activity)
      AND (:status IS NULL OR s.status = :status)
"""


def count_by_activity(db, activity_id):
    return db.execute("""
        SELECT a.*, count(s.id) AS total,
               count(CASE WHEN s.status = 'pending' THEN 1 END) AS pending,
               count(CASE WHEN s.status = 'approved' THEN 1 END) AS approved,
               count(CASE WHEN s.status = 'rejected' THEN 1 END) AS rejected,
               count(CASE WHEN s.status = 'withdrawn' THEN 1 END) AS withdrawn
        FROM activities a LEFT JOIN signups s ON s.activity_id = a.id
        WHERE (? IS NULL OR a.id = ?) GROUP BY a.id ORDER BY a.id
    """, (activity_id, activity_id)).fetchall()


def count_by_day(db, activity_id, start, end):
    # 截去小数秒，避免午夜前的时间被 SQLite 四舍五入到第二天。
    return db.execute("""
        SELECT activity_id,
               date(CAST(applied_at AS INTEGER), 'unixepoch', '+8 hours') AS day,
               count(*) AS count
        FROM signups
        WHERE applied_at >= ? AND applied_at < ?
          AND (? IS NULL OR activity_id = ?)
        GROUP BY activity_id, day
    """, (start, end, activity_id, activity_id)).fetchall()


def list_signups(db, activity_id, status, page, page_size):
    params = {"activity": activity_id, "status": status, "limit": page_size, "offset": (page - 1) * page_size}
    total = db.execute("SELECT count(*) FROM signups s " + SIGNUP_FILTERS, params).fetchone()[0]
    rows = db.execute("""
        SELECT s.id, s.name, s.wechat, s.identity, s.school, s.status, s.applied_at,
               u.username, a.id AS activityId, a.title, a.end_at, r.type AS roleType, r.remaining
        FROM signups s JOIN users u ON u.id = s.user_id
        JOIN activities a ON a.id = s.activity_id
        JOIN role_slots r ON r.activity_id = a.id AND r.id = s.role_id
    """ + SIGNUP_FILTERS + " ORDER BY s.id DESC LIMIT :limit OFFSET :offset", params).fetchall()
    return rows, total


def export_signups(db, activity_id, status):
    # 与审核列表使用同一组筛选条件，导出时不分页。
    params = {"activity": activity_id, "status": status}
    return db.execute("""
        SELECT s.name, s.wechat, s.identity, s.school, a.title, r.type, s.status, s.applied_at
        FROM signups s JOIN activities a ON a.id = s.activity_id
        JOIN roles r ON r.activity_id = a.id AND r.id = s.role_id
    """ + SIGNUP_FILTERS + " ORDER BY s.id DESC", params).fetchall()


def find_for_review(db, signup_id):
    return db.execute("""
        SELECT s.user_id, s.status, a.title, a.end_at, r.type, r.remaining FROM signups s
        JOIN activities a ON a.id = s.activity_id
        JOIN role_slots r ON r.activity_id = a.id AND r.id = s.role_id
        WHERE s.id = ?
    """, (signup_id,)).fetchone()


def review_pending(db, signup_id, reviewer_id, status, now):
    result = db.execute("""
        UPDATE signups SET status = ?, reviewer_id = ?, reviewed_at = ?
        WHERE id = ? AND status = 'pending'
    """, (status, reviewer_id, now, signup_id))
    return result.rowcount
