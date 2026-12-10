import os
import sqlite3
import tempfile
import unittest
import database

class AdditiveMigrationTest(unittest.TestCase):
    def test_old_database_rows_survive_and_new_workflow_tables_exist(self):
        handle=tempfile.NamedTemporaryFile(suffix='.db',delete=False); path=handle.name; handle.close()
        old_path=database.DATABASE_PATH
        try:
            database.DATABASE_PATH=path
            conn=sqlite3.connect(path)
            conn.executescript('''
            CREATE TABLE users(user_id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,email TEXT NOT NULL COLLATE NOCASE UNIQUE,password_hash TEXT NOT NULL,role TEXT NOT NULL DEFAULT 'user',created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE reports(report_id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,item_name TEXT NOT NULL,category TEXT NOT NULL,status TEXT NOT NULL,location TEXT NOT NULL,report_date TEXT NOT NULL,description TEXT NOT NULL,image_path TEXT,report_status TEXT NOT NULL DEFAULT 'pending',created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            INSERT INTO users(name,email,password_hash) VALUES('Legacy Student','legacy@example.edu','hash');
            INSERT INTO reports(user_id,item_name,category,status,location,report_date,description) VALUES(1,'Old wallet','Accessories','LOST','Library','2026-10-01','legacy record');
            '''); conn.commit(); conn.close()
            database.initialize_database()
            conn=database.get_db_connection()
            self.assertEqual(conn.execute('SELECT item_name FROM reports WHERE report_id=1').fetchone()[0],'Old wallet')
            tables={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertTrue({'claims','report_images','report_status_history'} <= tables)
            columns={r['name'] for r in conn.execute('PRAGMA table_info(reports)')}
            self.assertTrue({'resolved_at','reviewed_by','review_note'} <= columns)
            conn.close()
        finally:
            database.DATABASE_PATH=old_path
            try: os.unlink(path)
            except OSError: pass

if __name__=='__main__': unittest.main(verbosity=2)
