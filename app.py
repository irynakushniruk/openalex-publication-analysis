import sqlite3
import pandas as pd
import streamlit as st

# 1. Inställningar
st.set_page_config(page_title="Publikationer från KI och KU", layout="wide")
KI_ID = "https://openalex.org/I28166907"
KU_ID = "https://openalex.org/I1335113835"
st.title("Publikationer från KI och KU – 2020")
st.caption("OpenAlex | raw_type: journal-article | Unika DOI")

# 2. Läs data från SQLite (endast läsning)
conn = sqlite3.connect("file:publications.db?mode=ro", uri=True)
publications = pd.read_sql_query("""
    SELECT p.doi, p.title, p.publication_date, p.type,
           p.host_organization_name, p.publisher_id, f.publisher_name
    FROM publications AS p
    LEFT JOIN publishers AS f ON p.publisher_id = f.publisher_id
    ORDER BY p.publication_date, p.doi
""", conn)

# Hämta unika kopplingar mellan DOI och KI/KU
links = pd.read_sql_query("""
    SELECT DISTINCT a.doi, af.institution_id
    FROM authorships AS a
    JOIN affiliations AS af ON a.authorship_id = af.authorship_id
    WHERE af.institution_id IN (?, ?)
""", conn, params=[KI_ID, KU_ID])

# Mängder gör det enkelt att hitta gemensamma publikationer
ki = set(links.loc[links["institution_id"] == KI_ID, "doi"])
ku = set(links.loc[links["institution_id"] == KU_ID, "doi"])
only_ki = ki - ku
only_ku = ku - ki
both = ki & ku
missing = set(publications["doi"]) - (ki | ku)

# 3. Skapa fyra flikar
overview, search_tab, model, quality = st.tabs([
    "Översikt", "Publikationer", "Datamodell", "Datakvalitet"
])

# 4. Översikt
with overview:
    st.write("Urval: KI och/eller KU, publiceringsår 2020, DOI och journal-article.")
    st.graphviz_chart("""
        digraph {
            rankdir=LR
            node [shape=box]
            OpenAlex -> Python -> SQLite -> Streamlit
            SQLite -> Tester
        }
    """)
    st.metric("Totalt antal unika publikationer", len(publications))
    c1, c2, c3 = st.columns(3)
    c1.metric("KI (inklusive gemensamma)", len(ki))
    c2.metric("KU (inklusive gemensamma)", len(ku))
    c3.metric("Både KI och KU", len(both))

    # Grupperna i diagrammet överlappar inte
    counts = pd.DataFrame({
        "Grupp": ["Endast KI", "Endast KU", "Både KI och KU"],
        "Antal": [len(only_ki), len(only_ku), len(both)]
    })
    st.bar_chart(counts.set_index("Grupp"))
    if missing:
        st.warning(f"{len(missing)} publikationer saknar identifierad KI/KU-koppling.")

# 5. Sök och visa publikationer
with search_tab:
    group = st.selectbox("Institution", ["Alla", "Endast KI", "Endast KU", "Både KI och KU"])
    search = st.text_input("Sök efter titel eller DOI")
    filtered = publications.copy()

    # Filtrera efter institution
    if group == "Endast KI":
        filtered = filtered[filtered["doi"].isin(only_ki)]
    elif group == "Endast KU":
        filtered = filtered[filtered["doi"].isin(only_ku)]
    elif group == "Både KI och KU":
        filtered = filtered[filtered["doi"].isin(both)]

    # Sök i titel och DOI utan att skilja på stora och små bokstäver
    if search:
        title_match = filtered["title"].str.contains(search, case=False, na=False, regex=False)
        doi_match = filtered["doi"].str.contains(search, case=False, na=False, regex=False)
        filtered = filtered[title_match | doi_match]

    st.write(f"Antal publikationer: {len(filtered)}")
    table = filtered[["doi", "title", "publication_date", "publisher_name"]]
    st.dataframe(table.rename(columns={
        "doi": "DOI", "title": "Titel", "publication_date": "Publiceringsdatum",
        "publisher_name": "Förlag"
    }), hide_index=True)

    if not filtered.empty:
        selected_doi = st.selectbox("Välj DOI för mer information", filtered["doi"])
        article = filtered[filtered["doi"] == selected_doi].iloc[0]
        st.subheader(article["title"] if pd.notna(article["title"]) else "Titel saknas")
        st.write("DOI:", selected_doi)
        st.write("Publiceringsdatum:", article["publication_date"])
        st.write("Förlag:", article["publisher_name"] if pd.notna(article["publisher_name"]) else "Uppgift saknas")
        st.write("Värdorganisation:", article["host_organization_name"])

        # LEFT JOIN behåller även författare utan institution
        authors = pd.read_sql_query("""
            SELECT a.author_order AS Ordning, au.author_name AS Författare,
                   i.institution_name AS Institution
            FROM authorships AS a
            JOIN authors AS au ON a.author_id = au.author_id
            LEFT JOIN affiliations AS af ON a.authorship_id = af.authorship_id
            LEFT JOIN institutions AS i ON af.institution_id = i.institution_id
            WHERE a.doi = ?
            ORDER BY a.author_order
        """, conn, params=[selected_doi])
        st.dataframe(authors, hide_index=True)
    else:
        st.info("Inga publikationer matchar sökningen.")

# 6. Databasens struktur
with model:
    st.subheader("Sex tabeller i en relationell databas")
    # Visa tabeller, kolumner och nycklar
    st.graphviz_chart(r"""
        digraph Database {
            rankdir=LR
            node [shape=record, fontname="Arial"]
            publishers [label="{{publishers|PK publisher_id\lpublisher_name\l}}"]
            publications [label="{{publications|PK doi\ltitle\lpublication_date\lpublication_year\ltype\lraw_type\lsource_name\lsource_type\lhost_organization_id\lhost_organization_name\lFK publisher_id\l}}"]
            authors [label="{{authors|PK author_id\lopenalex_id\lauthor_name\lorcid\l}}"]
            institutions [label="{{institutions|PK institution_id\linstitution_name\lror\lcountry_code\linstitution_type\l}}"]
            authorships [label="{{authorships|PK authorship_id\lFK doi\lFK author_id\lauthor_order\lauthor_position\lis_corresponding\l}}"]
            affiliations [label="{{affiliations|PK, FK authorship_id\lPK, FK institution_id\l}}"]
            publishers -> publications [label="1:N"]
            publications -> authorships [label="1:N"]
            authors -> authorships [label="1:N"]
            authorships -> affiliations [label="1:N"]
            institutions -> affiliations [label="1:N"]
        }
    """)
    st.caption("PK = Primärnyckel, FK = Främmande nyckel. Affiliations har en sammansatt primärnyckel.")
    st.caption("En publikation kan sakna förlag. En författare kan sakna registrerad institution för en publikation.")
    st.write("Authorships kopplar författare till publikationer. Affiliations kopplar författarskap till institutioner.")
    # Visa tabellernas storlek
    names = ["publications", "authors", "institutions", "publishers", "authorships", "affiliations"]
    rows = []
    for name in names:
        count = conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
        rows.append({"Tabell": name, "Antal rader": count})
    st.dataframe(pd.DataFrame(rows), hide_index=True)

# 7. Datakvalitet och slutsatser
with quality:
    st.metric("Utan identifierat förlags-ID", int(publications["publisher_id"].isna().sum()))
    st.metric("Preprints enligt standardiserad typ", int((publications["type"] == "preprint").sum()))
    st.metric("Utan identifierad KI/KU-koppling", len(missing))
    st.markdown("""
    - Författarlistor kan vara avkortade i API-svaret.
    - Institutioner och förlagsuppgifter kan saknas eller vara felaktiga.
    - `type` och `raw_type` kan skilja sig åt.
    - Unika DOI betyder inte alltid unika studier.
    """)
    st.subheader("Tidigare kontroller")
    st.write("Efter komplettering av författarlistorna ökade antalet författarskap från 105 756 till 154 836.")
    st.write("En ny datahämtning gav 9 317 publikationer i stället för 9 327. Orsaken till skillnaden har inte undersökts närmare.")
    st.caption("Historiska resultat från projektet, inte nya beräkningar.")
    st.subheader("Slutsats")
    st.write("OpenAlex är en lovande öppen datakälla, men täckning och kvalitet behöver jämföras med andra källor innan den kan ersätta licensierade data.")
    st.subheader("Nästa steg")
    st.write("Jämföra OpenAlex med KIB:s licensierade datakälla med samma urval och matcha publikationer med hjälp av DOI.")

# 8. Stäng anslutningen
conn.close()
