"""db operations for items"""

import db

def get_all_classes():
    """return classifications"""
    sql = "SELECT title, value FROM classes ORDER BY id"
    result = db.query(sql)
    classes = {}
    for row in result:
        classes.setdefault(row["title"], []).append(row["value"])
    return classes

def add_item(item, user_id, classes):
    """saves a recommendation"""
    sql = "INSERT INTO items (title, artist, rating, user_id) VALUES (?, ?, ?, ?)"
    db.execute(sql, [item["title"], item["artist"], item["rating"], user_id])
    item_id = db.last_insert_id()

    sql = "INSERT INTO comments (item_id, user_id, content) VALUES (?, ?, ?)"
    db.execute(sql, [item_id, user_id, item["comment"]])

    sql = "INSERT INTO item_classes (item_id, title, value) VALUES (?, ?, ?)"
    for class_title, value in classes:
        db.execute(sql, [item_id, class_title, value])

def add_reply(item_id, user_id, content):
    """Save a reply to a recommendation."""
    sql = "INSERT INTO replies (item_id, user_id, content) VALUES (?, ?, ?)"
    db.execute(sql, [item_id, user_id, content])

def get_replies(item_id):
    """Return replies for a recommendation with their authors."""
    sql = """SELECT replies.content, users.username, users.id AS user_id
             FROM replies
             JOIN users ON replies.user_id = users.id
             WHERE replies.item_id = ?
             ORDER BY replies.id"""
    return db.query(sql, [item_id])

def get_classes(item_id):
    """return the class of an item"""
    sql = "SELECT title, value FROM item_classes WHERE item_id = ?"
    return db.query(sql, [item_id])

def get_items():
    """return all items"""
    sql = "SELECT id, title FROM items ORDER BY id DESC"
    return db.query(sql)

def get_item(item_id):
    """return a recommendation with its user"""
    sql = """SELECT items.id, items.title, items.artist, items.rating,
        comments.content AS comment, users.username, users.id user_id
        FROM items
        LEFT JOIN users ON items.user_id = users.id
        LEFT JOIN comments ON comments.item_id = items.id
        WHERE items.id = ?"""
    results = db.query(sql, [item_id])
    return results[0] if results else None

def update_item(item_id, title, artist, rating, comment):
    """update a reccomendation"""
    sql = """UPDATE items SET title = ?, artist = ?, rating = ?
            WHERE id = ?"""
    db.execute(sql, [title, artist, rating, item_id])

    sql = """UPDATE comments SET content = ?
            WHERE item_id = ? AND user_id = (SELECT user_id FROM items WHERE id = ?)"""
    db.execute(sql, [comment, item_id, item_id])

def update_classes(item_id, classes):
    """Replace a recommendation's classifications."""
    db.execute("DELETE FROM item_classes WHERE item_id = ?", [item_id])
    sql = "INSERT INTO item_classes (item_id, title, value) VALUES (?, ?, ?)"
    for class_title, value in classes:
        db.execute(sql, [item_id, class_title, value])

def remove_item(item_id):
    """delete a recommendation"""
    sql = "DELETE FROM replies WHERE item_id = ?"
    db.execute(sql, [item_id])

    sql = "DELETE FROM item_classes WHERE item_id = ?"
    db.execute(sql, [item_id])

    sql = "DELETE FROM comments WHERE item_id = ?"
    db.execute(sql, [item_id])

    sql = "DELETE FROM items WHERE id = ?"
    db.execute(sql, [item_id])

def find_items(query):
    """find recommendation"""
    sql = """SELECT items.id, items.title, users.username
             FROM items
             LEFT JOIN users ON items.user_id = users.id
             LEFT JOIN comments ON comments.item_id = items.id
             WHERE items.title LIKE ? OR comments.content LIKE ?
             ORDER BY items.id DESC"""
    like = "%" + query + "%"
    return db.query(sql, [like, like])
