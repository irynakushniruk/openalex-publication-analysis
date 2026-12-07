import sqlite3
import numpy as np
import pandas as pd
import hdbscan
import plotly.express as px

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.manifold import TSNE
from sklearn.preprocessing import normalize

# 1. Hämta publikationsdata

conn = sqlite3.connect("publications.db")

publications = pd.read_sql_query("""
    SELECT doi, title, publication_date
    FROM publications
    WHERE title IS NOT NULL
    ORDER BY doi
""", conn)

conn.close()

# Ta bort tomma titlar
publications = publications[
    publications["title"].str.strip() != ""
].reset_index(drop=True)

print(f"Antal publikationer: {len(publications)}")

# 2. Omvandla titlar till numeriska vektorer

vectorizer = TfidfVectorizer(
    stop_words="english",
    max_features=10000,
    min_df=3,
    ngram_range=(1, 2)
)

X = vectorizer.fit_transform(publications["title"])

print(f"TF-IDF: {X.shape}")

# 3. Reducera dimensionaliteten med SVD

svd = TruncatedSVD(
    n_components=50,
    random_state=42
)

X_reduced = svd.fit_transform(X)

X_reduced = normalize(X_reduced)

print(f"SVD: {X_reduced.shape}")

print(
    f"Förklarad varians: "
    f"{svd.explained_variance_ratio_.sum():.2%}"
)

# 4. Skapa en tvådimensionell representation med t-SNE

print("Beräknar t-SNE...")

tsne = TSNE(
    n_components=2,
    perplexity=30,
    learning_rate="auto",
    init="pca",
    max_iter=1000,
    random_state=42
)

X_tsne = tsne.fit_transform(X_reduced)

publications["tsne_x"] = X_tsne[:, 0]
publications["tsne_y"] = X_tsne[:, 1]

print(f"t-SNE: {X_tsne.shape}")
print("t-SNE är klar.")

# 5. Identifiera kluster med HDBSCAN

print("Beräknar HDBSCAN...")

clusterer = hdbscan.HDBSCAN(
    min_cluster_size=30,
    min_samples=10,
    metric="euclidean"
)

labels = clusterer.fit_predict(X_reduced)

publications["cluster"] = labels
publications["cluster_probability"] = clusterer.probabilities_

n_clusters = len(set(labels) - {-1})
n_noise = (labels == -1).sum()

print(f"Antal kluster: {n_clusters}")
print(f"Antal klassificerade publikationer: {len(labels) - n_noise}")
print(f"Antal brusobjekt: {n_noise}")
print(f"Andel brus: {n_noise / len(labels):.1%}")

# 6. Identifiera viktiga termer och namnge klustren

feature_names = vectorizer.get_feature_names_out()

cluster_topics = {}
cluster_names = {-1: "Ej klassificerade"}
cluster_summary = []

for cluster_id in sorted(set(labels)):

    if cluster_id == -1:
        continue

    mask = labels == cluster_id

    # Beräkna genomsnittlig TF-IDF
    mean_tfidf = np.asarray(
        X[mask].mean(axis=0)
    ).ravel()

    # Välj de fem viktigaste termerna
    top_indices = mean_tfidf.argsort()[-5:][::-1]

    top_terms = feature_names[top_indices]

    topic = ", ".join(top_terms)

    # Skapa ett kort namn med två nyckeltermer
    short_name = ", ".join(top_terms[:2])

    cluster_name = f"{cluster_id} – {short_name}"

    cluster_topics[cluster_id] = topic
    cluster_names[cluster_id] = cluster_name

    cluster_summary.append({
        "cluster": cluster_id,
        "cluster_name": cluster_name,
        "n_publications": int(mask.sum()),
        "topic": topic
    })

    print(
        f"Kluster {cluster_id} "
        f"({mask.sum()} publikationer): {topic}"
    )

# Lägg till klusternamn och nyckeltermer

publications["topic"] = (
    publications["cluster"]
    .map(cluster_topics)
    .fillna("Ej klassificerad")
)

publications["cluster_label"] = (
    publications["cluster"].map(cluster_names)
)

# 7. Spara resultaten

publications.to_csv(
    "publication_topics.csv",
    index=False
)

cluster_summary = pd.DataFrame(
    cluster_summary,
    columns=[
        "cluster",
        "cluster_name",
        "n_publications",
        "topic"
    ]
)

cluster_summary = cluster_summary.sort_values(
    "n_publications",
    ascending=False
)

cluster_summary.to_csv(
    "cluster_summary.csv",
    index=False
)

print("Resultaten har sparats.")

# 8. Visa resultatet i ett interaktivt diagram
fig = px.scatter(publications.sort_values("cluster"),
    x="tsne_x", y="tsne_y", color="cluster_label",
    hover_name="title", hover_data=["doi", "topic"],
    color_discrete_map={"Ej klassificerade": "lightgray"},
    title="Forskningslandskap – KI och KU, 2020")
fig.update_traces(marker=dict(size=5))
fig.write_html("research_landscape.html")
print("Visualiseringen är klar.")
