from flask import Flask, abort, render_template, redirect, url_for, request
import pymysql
import os
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
app.config['SECRET_KEY'] = "abcd"

# MySQL Connection Setup
def get_db_connection():
    return pymysql.connect(
        host=os.getenv('DB_HOST'),
        user=os.getenv('DB_USER'),
        password=os.getenv('DB_PASSWORD'),
        database=os.getenv('DB_NAME'),
        cursorclass=pymysql.cursors.DictCursor
    )

# Create table if not exists (Run this once)
def create_table():
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS replies (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(250) NOT NULL,
                    feedback VARCHAR(500) NOT NULL
                );
            """)
        connection.commit()
    finally:
        connection.close()

# Call the create_table() function to ensure the table exists
create_table()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/submit', methods=['POST'])
def submit():
    name = request.form.get('name')
    feedback = request.form.get('feedback')

    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            sql = "INSERT INTO replies (name, feedback) VALUES (%s, %s)"
            cursor.execute(sql, (name, feedback))
        connection.commit()
    finally:
        connection.close()
    return redirect(url_for('home'))

if __name__ == "_main_":
    app.run(port=8000)