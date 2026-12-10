import os
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = os.environ.get('BACK2YOU_DATABASE', str(BASE_DIR / 'back2you.db'))


def get_db_connection():
    connection = sqlite3.connect(DATABASE_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA foreign_keys = ON')
    connection.execute('PRAGMA busy_timeout = 10000')
    return connection


def initialize_database():
    """Create new tables and safely add columns to older Back2You databases."""
    connection = get_db_connection()
    try:
        connection.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL COLLATE NOCASE UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user','admin')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS reports (
            report_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
            item_name TEXT NOT NULL,
            category TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('LOST','FOUND')),
            location TEXT NOT NULL,
            report_date TEXT NOT NULL,
            description TEXT NOT NULL,
            image_path TEXT,
            report_status TEXT NOT NULL DEFAULT 'pending' CHECK(report_status IN ('pending','approved','rejected','resolved')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS claims (
            claim_id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL REFERENCES reports(report_id) ON DELETE CASCADE,
            user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
            message TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected','withdrawn')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(report_id,user_id)
        );
        CREATE TABLE IF NOT EXISTS report_images (
            image_id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL REFERENCES reports(report_id) ON DELETE CASCADE,
            image_path TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS report_status_history (
            history_id INTEGER PRIMARY KEY AUTOINCREMENT,
            report_id INTEGER NOT NULL REFERENCES reports(report_id) ON DELETE CASCADE,
            changed_by INTEGER REFERENCES users(user_id) ON DELETE SET NULL,
            old_status TEXT,
            new_status TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS notifications (
            notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            link TEXT NOT NULL,
            is_read INTEGER NOT NULL DEFAULT 0 CHECK(is_read IN (0,1)),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS claim_messages (
            message_id INTEGER PRIMARY KEY AUTOINCREMENT,
            claim_id INTEGER NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
            sender_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_reports_public ON reports(report_status,status,report_date);
        CREATE INDEX IF NOT EXISTS idx_reports_user ON reports(user_id,created_at);
        CREATE INDEX IF NOT EXISTS idx_reports_name ON reports(item_name COLLATE NOCASE);
        CREATE INDEX IF NOT EXISTS idx_reports_category ON reports(category COLLATE NOCASE);
        CREATE INDEX IF NOT EXISTS idx_reports_location ON reports(location COLLATE NOCASE);
        CREATE INDEX IF NOT EXISTS idx_claims_report_status ON claims(report_id,status);
        CREATE INDEX IF NOT EXISTS idx_claims_user ON claims(user_id,created_at);
        CREATE INDEX IF NOT EXISTS idx_history_report ON report_status_history(report_id,created_at);
        CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id,is_read,created_at);
        CREATE INDEX IF NOT EXISTS idx_claim_messages_claim ON claim_messages(claim_id,created_at);
        ''')
        # Keep this migration additive so existing report/user rows survive.
        columns = {row['name'] for row in connection.execute('PRAGMA table_info(reports)')}
        if 'resolved_at' not in columns:
            connection.execute('ALTER TABLE reports ADD COLUMN resolved_at TEXT')
        if 'reviewed_by' not in columns:
            connection.execute('ALTER TABLE reports ADD COLUMN reviewed_by INTEGER REFERENCES users(user_id)')
        if 'review_note' not in columns:
            connection.execute("ALTER TABLE reports ADD COLUMN review_note TEXT NOT NULL DEFAULT ''")
        connection.commit()
    finally:
        connection.close()


if __name__ == '__main__':
    initialize_database()
    print('Back2You database initialized:', DATABASE_PATH)
