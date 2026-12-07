
import json
import sqlite3
import pandas as pd
from pathlib import Path

# 1. Läs in kompletterade data

with open("enriched_publications.json", encoding="utf-8") as file:
    all_works = json.load(file)

# 2. Skapa en unik författarnyckel

def get_author_id(author, doi, position):
    if author.get("id"):
        return author["id"]
    if author.get("orcid"):
        return author["orcid"]
    return f"local:{doi}:{position}"

# 3. Skapa listor för databasens tabeller

publications = []
authors = []
institutions = []
authorships = []
affiliations = []

# 4. Extrahera metadata från varje publikation

for work in all_works:
    doi = work["doi"]
    location = work.get("primary_location") or {}
    source = location.get("source") or {}
    host_id = source.get("host_organization")
    # Identifiera förlag
    if host_id and host_id.split("/")[-1].startswith("P"):
        publisher_id = host_id
    else:
        publisher_id = None
    # Spara publikationsmetadata
    publications.append({
        "doi": doi,
        "title": work.get("title"),
        "publication_date": work.get("publication_date"),
        "publication_year": work.get("publication_year"),
        "type": work.get("type"),
        "raw_type": location.get("raw_type"),
        "source_name": source.get("display_name"),
        "source_type": source.get("type"),
        "host_organization_id": host_id,
        "host_organization_name": source.get("host_organization_name"),
        "publisher_id": publisher_id
    })
    # Gå igenom publikationens författare
    for position, authorship in enumerate(work["authorships"]):
        author = authorship["author"]
        author_id = get_author_id(author, doi, position)
        authorship_id = f"{doi}:{position}"
        # Spara författarinformation
        authors.append({
            "author_id": author_id,
            "openalex_id": author.get("id"),
            "author_name": author.get("display_name"),
            "orcid": author.get("orcid")
        })
        # Koppla författaren till publikationen
        authorships.append({
            "authorship_id": authorship_id,
            "doi": doi,
            "author_id": author_id,
            "author_order": position + 1,
            "author_position": authorship.get("author_position"),
            "is_corresponding": authorship.get("is_corresponding")
        })
        # Gå igenom författarens institutioner
        for institution in authorship["institutions"]:
            # Spara institutionsinformation
            institutions.append({
                "institution_id": institution["id"],
                "institution_name": institution.get("display_name"),
                "ror": institution.get("ror"),
                "country_code": institution.get("country_code"),
                "institution_type": institution.get("type")
            })
            # Koppla författarskapet till institutionen
            affiliations.append({
                "authorship_id": authorship_id,
                "institution_id": institution["id"]
            })

# 5. Skapa DataFrames och ta bort dubbletter

publications_df = pd.DataFrame(publications)

authors_df = pd.DataFrame(authors)

unique_authors_df = authors_df.drop_duplicates(
    subset="author_id"
).reset_index(drop=True)

unique_institutions_df = pd.DataFrame(institutions).drop_duplicates(
    subset="institution_id"
).reset_index(drop=True)

authorships_df = pd.DataFrame(authorships)

affiliations_df = pd.DataFrame(affiliations).drop_duplicates(
    subset=["authorship_id", "institution_id"]
).reset_index(drop=True)

# 6. Skapa en separat tabell för förlag

publishers_df = publications_df.loc[
    publications_df["publisher_id"].notna(),
    ["publisher_id", "host_organization_name"]
].rename(columns={
    "host_organization_name": "publisher_name"
})

unique_publishers_df = publishers_df.drop_duplicates(
    subset="publisher_id"
).reset_index(drop=True)

# 7. Samla tabeller i rätt ordning

tables = {
    "publishers": unique_publishers_df,
    "authors": unique_authors_df,
    "institutions": unique_institutions_df,
    "publications": publications_df,
    "authorships": authorships_df,
    "affiliations": affiliations_df
}

# 8. Skapa en temporär SQLite-databas

db_path = Path("publications.db")
temp_path = Path("publications_tmp.db")

# Ta bort en eventuell gammal temporär databas
if temp_path.exists():
    temp_path.unlink()

conn = sqlite3.connect(temp_path)

try:
    # Skapa tabeller enligt SQL-schemat
    with open("schema.sql", encoding="utf-8") as file:
        conn.executescript(file.read())
    # Spara alla tabeller i databasen
    for name, frame in tables.items():
        frame.to_sql(
            name,
            conn,
            if_exists="append",
            index=False
        )
        print(f"{name}: {len(frame)} rader")
    # Kontrollera främmande nycklar
    violations = conn.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()
    if violations:
        raise ValueError("Fel i främmande nycklar.")
    # Kontrollera databasens integritet
    integrity = conn.execute(
        "PRAGMA integrity_check"
    ).fetchone()[0]
    if integrity != "ok":
        raise ValueError("Databasens integritetskontroll misslyckades.")
    conn.commit()

finally:
    conn.close()

# 9. Ersätt databasen efter godkända kontroller

temp_path.replace(db_path)

print("Databasen har skapats.")
