
import requests
import json

# 1. Konfiguration

BASE_URL = "https://api.openalex.org"

KI_ID = "I28166907"
KU_ID = "I1335113835"

params = {
    "filter": (
        f"institutions.id:{KI_ID}|{KU_ID},"
        "publication_year:2020,"
        "has_doi:true,"
        "primary_location.raw_type:journal-article"
    ),
    "per_page": 200,
    "page": 1
}

# 2. Hämta publikationer från OpenAlex

all_works = []

with requests.Session() as session:
    while True:
        response = session.get(
            f"{BASE_URL}/works",
            params=params,
            timeout=30
        )
        response.raise_for_status()
        data = response.json()
        if data["meta"]["count"] > 10000:
            raise ValueError("För många resultat för sidbaserad paginering.")
        works = data["results"]
        if not works:
            break
        all_works.extend(works)
        print(
            f"Sida {params['page']}: "
            f"{len(all_works)} publikationer"
        )
        # Kontrollera om alla publikationer har hämtats
        if len(all_works) >= data["meta"]["count"]:
            break
        params["page"] += 1

# 3. Spara ursprungliga data

with open("raw_publications.json", "w", encoding="utf-8") as file:
    json.dump(all_works, file, ensure_ascii=False)

print(f"Totalt antal publikationer: {len(all_works)}")

# 4. Identifiera avkortade författarlistor

truncated_works = [
    work for work in all_works
    if work.get("is_authors_truncated")
]

print(f"Avkortade författarlistor: {len(truncated_works)}")

# 5. Hämta fullständigare författarlistor

with requests.Session() as session:
    total = len(truncated_works)
    for i, work in enumerate(truncated_works, start=1):
        work_id = work["id"].split("/")[-1]
        response = session.get(
            f"{BASE_URL}/works/{work_id}",
            timeout=30
        )
        response.raise_for_status()
        full_work = response.json()
        old_count = len(work["authorships"])
        new_count = len(full_work["authorships"])
        # Behåll den ursprungliga listan om den nya är kortare
        if new_count < old_count:
            print(
                f"{i}/{total}: Varning {work_id}: "
                f"{old_count} -> {new_count}"
            )
            continue
        work["authorships"] = full_work["authorships"]
        print(
            f"{i}/{total}: {work_id}: "
            f"{old_count} -> {new_count}"
        )

# 6. Spara kompletterade data

with open("enriched_publications.json", "w", encoding="utf-8") as file:
    json.dump(all_works, file, ensure_ascii=False)

print("Datahämtningen är klar.")
