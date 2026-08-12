import os
path=r'C:\Users\BALAJI\Downloads\New folder\backend\app.db'
print('exists', os.path.exists(path))
if os.path.exists(path):
    import sqlite3
    conn=sqlite3.connect(path)
    cur=conn.cursor()
    cur.execute('SELECT email FROM users')
    print('users', cur.fetchall())
    conn.close()
