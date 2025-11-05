🎬 Fetch YTS Movies Data

A Python script that automatically fetches movie data from the YTS API
 and stores it in a MySQL database.
It uses SQLAlchemy ORM, Requests, and multithreading for fast data collection and updates.

⚙️ Features

✅ Fetch movies, torrents, and cast details
✅ Uses YTS API

✅ Automatic database updates (insert or update missing fields)
✅ ThreadPool for fast parallel processing
✅ Persistent HTTP and SQL sessions

🧰 Tech Stack

🐍 Python 3

🗃️ MySQL

⚡ SQLAlchemy ORM

🌐 Requests

🔄 ThreadPoolExecutor (multithreading)

🚀 Setup Guide
1️⃣ Create and activate virtual environment
python -m venv venv


Activate (Windows):

venv\Scripts\activate


Activate (macOS/Linux):

source venv/bin/activate

2️⃣ Install dependencies
pip install -r requirements.txt


Example requirements.txt:

sqlalchemy
requests
mysqlclient

3️⃣ Create a .env file

In your project root, create a file named .env and add your database credentials:

# MySQL Configuration
MYSQL_HOST=localhost
MYSQL_USER=your_username
MYSQL_PASSWORD=your_password
MYSQL_DB=your_database_name
MYSQL_PORT=3306

4️⃣ Run the script
python main.py


This will:

Fetch movies from the YTS API

Insert or update them in your MySQL database

Use multithreading for high performance

📦 Notes

Make sure your MySQL database and tables are already created.

You can customize connection details in the DATABASE_URL variable.
