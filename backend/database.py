import sqlite3
import os

# ── SQLite (local file, zero setup) ─────────────────────────────────────
# Originally this project used MySQL. For local/demo use we swap in SQLite
# so the app runs with no external database server. The functions below
# keep the exact same interface (get_connection, execute_query,
# execute_one, init_db) so every other file in the project is untouched.

DB_PATH = os.environ.get('SQLITE_DB_PATH', os.path.join(os.path.dirname(__file__), 'packvote.db'))


def _dict_factory(cursor, row):
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}


class _CursorWrapper:
    """Mimics pymysql's DictCursor: translates %s -> ? and returns dict rows."""
    def __init__(self, cursor):
        self._cursor = cursor

    def execute(self, query, params=()):
        self._cursor.execute(query.replace('%s', '?'), params)
        return self

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    @property
    def lastrowid(self):
        return self._cursor.lastrowid

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._cursor.close()


class _ConnWrapper:
    def __init__(self, conn):
        self._conn = conn

    def cursor(self):
        return _CursorWrapper(self._conn.cursor())

    def commit(self):
        self._conn.commit()

    def close(self):
        self._conn.close()


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = _dict_factory
    conn.execute("PRAGMA foreign_keys = ON")
    return _ConnWrapper(conn)


def execute_query(query, params=(), fetch=True):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(query, params)
            if fetch:
                result = cur.fetchall()
            else:
                conn.commit()
                result = None
        return result
    finally:
        conn.close()


def execute_one(query, params=()):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(query, params)
            conn.commit()
            result = cur.fetchone()
        return result
    finally:
        conn.close()


def _safe_alter(cur, sql, msg_ok, msg_skip):
    try:
        cur.execute(sql)
        print(f"✅ {msg_ok}")
    except Exception:
        print(f"ℹ️  {msg_skip}")


def init_db():
    conn = get_connection()
    with conn.cursor() as cur:

        # ── Core tables ──────────────────────────────────────────────────
        cur.execute("""
            CREATE TABLE IF NOT EXISTS groups_table (
                group_id    VARCHAR(50)  PRIMARY KEY,
                name        VARCHAR(150) NOT NULL,
                created_by  VARCHAR(50),
                voting_open BOOLEAN DEFAULT FALSE,
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS members (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id  VARCHAR(50)  NOT NULL,
                user_id   VARCHAR(50),
                name      VARCHAR(100) NOT NULL,
                email     VARCHAR(100),
                joined_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS destinations (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id   VARCHAR(50) NOT NULL,
                name       VARCHAR(150) NOT NULL,
                added_by   VARCHAR(100),
                up_votes   INT DEFAULT 0,
                down_votes INT DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── VOTES table — preferences JSON stores everything ─────────────
        cur.execute("""
            CREATE TABLE IF NOT EXISTS votes (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id     VARCHAR(50)  NOT NULL,
                user_id      VARCHAR(50)  DEFAULT NULL,
                user_name    VARCHAR(100) NOT NULL,
                preferences  JSON,
                submitted_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(group_id, user_name)
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS itineraries (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id    VARCHAR(50) NOT NULL,
                destination VARCHAR(150),
                duration    INT,
                itinerary   JSON,
                ai_powered  BOOLEAN DEFAULT FALSE,
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                expense_id   VARCHAR(50)   PRIMARY KEY,
                group_id     VARCHAR(50)   NOT NULL,
                paid_by      VARCHAR(100)  NOT NULL,
                amount       DECIMAL(12,2) NOT NULL,
                description  VARCHAR(200)  NOT NULL,
                category     VARCHAR(30)   DEFAULT 'other',
                split_among  JSON,
                splits       JSON,
                split_type   VARCHAR(20)   DEFAULT 'equal',
                expense_date DATE,
                created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                task_id      VARCHAR(50)  PRIMARY KEY,
                group_id     VARCHAR(50)  NOT NULL,
                title        VARCHAR(200) NOT NULL,
                description  TEXT,
                category     VARCHAR(30)  DEFAULT 'other',
                assigned_to  VARCHAR(100) DEFAULT 'Unassigned',
                priority     VARCHAR(20)  DEFAULT 'medium',
                due_date     DATE,
                completed    BOOLEAN DEFAULT FALSE,
                completed_at DATETIME,
                created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── User tables ──────────────────────────────────────────────────
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id    VARCHAR(50) PRIMARY KEY,
                name       VARCHAR(100),
                email      VARCHAR(100) UNIQUE,
                phone      VARCHAR(20)  UNIQUE,
                dob        DATE,
                password   VARCHAR(255),
                token      VARCHAR(255),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS user_preferences (
                user_id       VARCHAR(50) PRIMARY KEY,
                budget        VARCHAR(20),
                trip_duration INT,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS user_travel_styles (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id VARCHAR(50),
                style   VARCHAR(50),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS user_fav_destinations (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     VARCHAR(50),
                destination VARCHAR(100),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        # ── Custom destinations (from survey) ────────────────────────────
        cur.execute("""
            CREATE TABLE IF NOT EXISTS custom_destinations (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id    VARCHAR(50),
                user_name   VARCHAR(100),
                destination VARCHAR(150),
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ── Safe ALTER statements (add missing columns) ──────────────────
        _safe_alter(cur,
            "ALTER TABLE groups_table ADD COLUMN voting_open BOOLEAN DEFAULT FALSE",
            "voting_open column added", "voting_open already exists")

        _safe_alter(cur,
            "ALTER TABLE votes ADD COLUMN preferences JSON",
            "preferences column added to votes ✅", "preferences already exists")

        _safe_alter(cur,
            "ALTER TABLE votes ADD COLUMN user_id VARCHAR(50) DEFAULT NULL",
            "user_id added to votes", "user_id already exists in votes")

        _safe_alter(cur,
            "ALTER TABLE members ADD COLUMN user_id VARCHAR(50)",
            "user_id added to members", "user_id already exists in members")

        _safe_alter(cur,
            "ALTER TABLE members ADD COLUMN email VARCHAR(100)",
            "email added to members", "email already exists in members")

    conn.commit()
    conn.close()
    print("✅ DB tables ready (SQLite: %s)" % DB_PATH)


def ensure_demo_user():
    """Create a fixed demo user so the app can run with no sign-in step."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT user_id FROM users WHERE user_id = %s", (DEMO_USER_ID,))
            if not cur.fetchone():
                cur.execute("""
                    INSERT INTO users (user_id, name, email, phone, dob, password, token)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (DEMO_USER_ID, 'Demo User', 'demo@packvote.local', '9999999999',
                      '2000-01-01', '', 'demo-token'))
                cur.execute("""
                    INSERT INTO user_preferences (user_id, budget, trip_duration)
                    VALUES (%s, %s, %s)
                """, (DEMO_USER_ID, 'medium', 7))
                print("✅ Demo user ready (no sign-in required)")
        conn.commit()
    finally:
        conn.close()


DEMO_USER_ID = 'demo0001'

if __name__ == '__main__':
    init_db()
    ensure_demo_user()
