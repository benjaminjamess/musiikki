"""user accounts"""

from werkzeug.security import check_password_hash, generate_password_hash

import db


def get_user(user_id):
    """return a user profile"""
    sql = """SELECT id, username
            FROM users
            WHERE id = ?"""
    results = db.query(sql, [user_id])
    return results[0] if results else None

def get_items(user_id):
    """return items created by user"""
    sql = "SELECT id, title FROM items WHERE user_id = ? ORDER BY id DESC"
    return db.query(sql, [user_id])

def create_user(username, password1):
    """create a user account"""
    password_hash = generate_password_hash(password1)
    sql="INSERT INTO users (username, password_hash) VALUES (?, ?)"
    db.execute(sql, [username, password_hash])

def check_login(username, password):
    """check that user is logged in"""
    sql = "SELECT id, password_hash FROM users WHERE username = ?"
    result = db.query(sql,[username])
    if not result:
        return None

    user_id = result[0]["id"]
    password_hash = result[0]["password_hash"]
    if check_password_hash(password_hash, password):
        return user_id
    return None
