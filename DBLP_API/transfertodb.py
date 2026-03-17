import json
import psycopg2

# Database connection settings
DB_NAME = "findreviewer"
DB_USER = "finduser"  # Replace with your user
DB_PASSWORD = "newpassword"  # Replace with your actual password
DB_HOST = "localhost"
DB_PORT = "5432"

# Load JSON data
with open(r"DBLP_API\chi_main_papers_filtered.json", "r") as f:
    data = json.load(f)

# Connect to PostgreSQL
conn = psycopg2.connect(
    dbname=DB_NAME,
    user=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT
)
cursor = conn.cursor()

# Insert data into the database
for year, details in data["papers_by_year"].items():
    for paper in details["papers"]:
        title = paper["info"]["title"]
        year = paper["info"]["year"]
        doi = paper["info"].get("doi")
        url = paper["info"].get("url")

        # Insert paper
        cursor.execute(
            "INSERT INTO papers (title, year, doi, url) VALUES (%s, %s, %s, %s) RETURNING paper_id",
            (title, year, doi, url)
        )
        paper_id = cursor.fetchone()[0]

        # Handle missing authors
        authors = paper["info"].get("authors", {}).get("author", [])
        if isinstance(authors, dict):  # Single author case
            authors = [authors]

        for author in authors:
            author_name = author["text"] if isinstance(author, dict) else author

            # Check if author exists
            cursor.execute("SELECT author_id FROM authors WHERE name = %s", (author_name,))
            author_record = cursor.fetchone()

            if author_record:
                author_id = author_record[0]
            else:
                cursor.execute("INSERT INTO authors (name) VALUES (%s) RETURNING author_id", (author_name,))
                author_id = cursor.fetchone()[0]

            # Link paper and author
            cursor.execute(
                "INSERT INTO paper_author (paper_id, author_id) VALUES (%s, %s)",
                (paper_id, author_id)
            )

# Commit and close connection
conn.commit()
cursor.close()
conn.close()

print("Data inserted successfully!")
