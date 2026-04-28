import psycopg2

try:
    conn = psycopg2.connect(
        host="localhost",
        port=5432,
        database="postgres",
        user="postgres",
        password=""
    )

    print("Connected to PostgreSQL successfully!")

    cur = conn.cursor()
    cur.execute("SELECT version();")

    version = cur.fetchone()
    print("PostgreSQL Version:", version[0])

    cur.close()
    conn.close()

except Exception as e:
    print("Connection failed:")
    print(e)