import sqlite3

# Öppna databasen utan att ändra den.
conn = sqlite3.connect("file:publications.db?mode=ro", uri=True)

# 1. Kontrollera antal publikationer och unika DOI.
total, unique = conn.execute("SELECT COUNT(*), COUNT(DISTINCT doi) FROM publications").fetchone()

# 2. Kontrollera år och publikationstyp.
wrong_year = conn.execute("""
    SELECT COUNT(*) FROM publications
    WHERE publication_year != 2020 OR publication_year IS NULL
""").fetchone()[0]
wrong_type = conn.execute("""
    SELECT COUNT(*) FROM publications
    WHERE raw_type != 'journal-article' OR raw_type IS NULL
""").fetchone()[0]

# 3. Kontrollera relationer och databasens integritet.
violations = conn.execute("PRAGMA foreign_key_check").fetchall()
integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
conn.close()

# Varje kontroll ger True eller False.
checks = {
    "Publikationer finns": total > 0,
    "Unika DOI": total == unique,
    "Publiceringsår 2020": wrong_year == 0,
    "Publikationstyp journal-article": wrong_type == 0,
    "Främmande nycklar": len(violations) == 0,
    "Databasens integritet": integrity == "ok"
}

# Visa resultatet av varje kontroll.
for name, passed in checks.items():
    if passed:
        print(f"OK: {name}")
    else:
        print(f"FEL: {name}")

# Avsluta med felkod om någon kontroll misslyckas.
if not all(checks.values()):
    raise SystemExit(1)
print("Alla sex kontroller är godkända.")
