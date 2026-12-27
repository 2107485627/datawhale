CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    nickname TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('learner', 'admin'))
);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    expires_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
    apply_deadline REAL NOT NULL,
    start_at REAL NOT NULL,
    end_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS roles (
    activity_id INTEGER NOT NULL REFERENCES activities(id),
    id INTEGER NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('professional', 'operations')),
    capacity INTEGER NOT NULL CHECK (capacity >= 0),
    PRIMARY KEY (activity_id, id),
    UNIQUE (activity_id, type)
);

CREATE TABLE IF NOT EXISTS signups (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    activity_id INTEGER NOT NULL,
    role_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    wechat TEXT NOT NULL,
    identity TEXT NOT NULL CHECK (identity IN ('student', 'employed')),
    school TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'approved', 'rejected', 'withdrawn')),
    applied_at REAL NOT NULL,
    reviewer_id INTEGER REFERENCES users(id),
    reviewed_at REAL,
    withdrawn_at REAL,
    FOREIGN KEY (activity_id, role_id) REFERENCES roles(activity_id, id)
);

-- 撤回和拒绝的记录保留在历史中，不影响再次报名。
CREATE UNIQUE INDEX IF NOT EXISTS one_active_signup
ON signups(user_id, activity_id) WHERE status IN ('pending', 'approved');

CREATE INDEX IF NOT EXISTS signup_counts ON signups(activity_id, role_id, status);

CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    is_read INTEGER NOT NULL DEFAULT 0 CHECK (is_read IN (0, 1)),
    created_at REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS user_notifications ON notifications(user_id, id);

CREATE TABLE IF NOT EXISTS sync_events (
    event_id TEXT PRIMARY KEY,
    activity_id INTEGER NOT NULL REFERENCES activities(id),
    received_at REAL NOT NULL
);

-- 所有接口共用同一个名额计算方式，只有已通过的报名占用名额。
CREATE VIEW IF NOT EXISTS role_slots AS
SELECT r.*, r.capacity - (
    SELECT count(*) FROM signups s
    WHERE s.activity_id = r.activity_id AND s.role_id = r.id AND s.status = 'approved'
) AS remaining
FROM roles r;
