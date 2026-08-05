import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), 'instance', 'apstin.db')
# flask-sqlalchemy often puts it in instance folder, let's try root and instance
paths = ['apstin.db', 'instance/apstin.db']

for p in paths:
    if os.path.exists(p):
        print(f"Found DB at {p}")
        conn = sqlite3.connect(p)
        cursor = conn.cursor()
        try:
            cursor.execute("ALTER TABLE history ADD COLUMN is_favorite BOOLEAN DEFAULT 0;")
            conn.commit()
            print("Successfully migrated is_favorite.")
        except sqlite3.OperationalError as e:
            pass
        
        try:
            cursor.execute("ALTER TABLE history ADD COLUMN graph_data TEXT;")
            conn.commit()
            print("Successfully migrated graph_data.")
        except sqlite3.OperationalError as e:
            pass
        except sqlite3.OperationalError as e:
            print("Migration skipped or failed:", e)
        conn.close()
