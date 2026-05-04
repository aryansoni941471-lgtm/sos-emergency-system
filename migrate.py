import sqlite3
import os

# Unify path to point to instance/database.db
db_path = os.path.join('instance', 'database.db')
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

def add_column(table, column, type, default):
    try:
        cursor.execute(f'ALTER TABLE {table} ADD COLUMN {column} {type} DEFAULT {default};')
        print(f"Added column {column} to {table}")
    except sqlite3.OperationalError:
        print(f"Column {column} already exists in {table}")

add_column('user', 'gender', 'VARCHAR(20)', '"Not Specified"')
add_column('user', 'blood_group', 'VARCHAR(10)', '"Unknown"')
add_column('user', 'medical_conditions', 'VARCHAR(200)', '"None"')
add_column('user', 'emergency_address', 'VARCHAR(200)', '""')
add_column('user', 'last_lat', 'FLOAT', 'NULL')
add_column('user', 'last_lon', 'FLOAT', 'NULL')
add_column('user', 'profile_pic', 'VARCHAR(255)', '"default-avatar.png"')
add_column('user', 'mobile', 'VARCHAR(15)', '""')
add_column('user', 'dob', 'DATE', 'NULL')
add_column('user', 'tracking_token', 'VARCHAR(100)', 'NULL')
add_column('user', 'is_volunteer', 'BOOLEAN', '0')

conn.commit()
conn.close()
print("Migration completed successfully.")

