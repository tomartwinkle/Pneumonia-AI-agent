import mysql.connector
import os
from dotenv import load_dotenv
load_dotenv()
db = mysql.connector.connect(
    host=os.getenv("DB_HOST"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    database=os.getenv("DB_NAME")
)

cursor = db.cursor()

def insert_patient(data):
    query = """
    INSERT INTO patients
    (patient_id, name, age, date, prediction, confidence, severity, report, image_path)
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """
    cursor.execute(query, data)
    db.commit()