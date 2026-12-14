from app.database.connection import get_connection

connection = get_connection()

if connection and connection.is_connected():
    print("Database Connected Successfully!")
    connection.close()
else:
    print("Database Connection Failed!")
