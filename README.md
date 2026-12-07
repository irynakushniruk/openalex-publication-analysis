# Arbetsprov – KIB

## Syfte och urval
Hämta publikationer från KI och/eller KU i OpenAlex för 2020, med DOI och raw_type journal-article. Presentera titel, datum, författare, institution och förlag.

## Starta projektet
Kopiera din befintliga `publications.db` till denna mapp. Kör från projektmappen:

```bash
python -m pip install -r requirements.txt
python test_database.py
python -m streamlit run app.py
```

## Filer
- `arbetsprov_kib_opt.ipynb`: ursprunglig utforskning. Kör inte om hela notebooken inför demonstrationen.
- `fetch_data.py`: hämtar JSON och kompletterar avkortade författarlistor.
- `build_database.py`: skapar tabeller från kompletterade JSON-data.
- `schema.sql`: sex tabeller med primärnycklar och främmande nycklar.
- `test_database.py`: sex automatiska SQL-kontroller utan unittest.
- `app.py`: statistik, sökning, datamodell och datakvalitet.
- `extra/`: separat explorativ textanalys.

## Återskapa databasen (inte nödvändigt för demonstration)
Kopiera befintlig `enriched_publications.json` hit och kör `python build_database.py`. För en ny hämtning, kör först `python fetch_data.py`. JSON-filer kan skrivas över. Databasen ersätts efter godkända integritetskontroller. Spara originalet separat.

## Datamodell
`publications`, `authors`, `institutions` och `publishers` innehåller metadata. `authorships` kopplar författare till publikationer. `affiliations` kopplar författarskap till institutioner. Institutionstillhörighet kan variera mellan publikationer.

## Tidigare resultat
Den första databasen innehöll 9 327 publikationer, 69 774 författare, 8 226 institutioner, 253 förlag, 154 836 författarskap och 243 566 institutionskopplingar. En ny hämtning gav 9 317 publikationer. De tidigare databastesterna passerade för båda databaserna. Orsaken till skillnaden har inte undersökts närmare.

## Begränsningar och slutsats
Författarlistor kan vara avkortade. Institutioner och förlag kan saknas. Standardiserad type och raw_type kan skilja sig åt. DOI är inte alltid en unik studie. Sidbaserad paginering har en gräns på 10 000 resultat. SQL-kontroller visar inte att OpenAlex har fullständig täckning.

OpenAlex är en lovande öppen datakälla. Nästa steg är att jämföra DOI och metadata med KIB:s licensierade datakälla med samma urval.

## Extra analys
Öppna `extra/research_landscape.html` direkt i Chrome. Den sparade visualiseringen kommer från den tidigare analysen. För att köra den förenklade analyskoden, stå kvar i projektmappen och kör `python -m pip install -r extra/requirements.txt` och `python extra/analyze_topics.py`. Nya CSV- och HTML-filer skapas i projektmappen. Analysen är explorativ, inte en validerad ämnesklassificering.

## AI-stöd
ChatGPT användes för kodförslag, felsökning, dokumentation och förenkling av kod. AI-genererad kod behöver granskas och testas.

Datakälla: https://openalex.org/ och https://docs.openalex.org/
