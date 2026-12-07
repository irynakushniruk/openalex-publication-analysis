
-- Aktivera kontroll av främmande nycklar
PRAGMA foreign_keys = ON;


-- 1. Förlag
CREATE TABLE IF NOT EXISTS publishers (
    publisher_id TEXT PRIMARY KEY NOT NULL,
    publisher_name TEXT
);


-- 2. Publikationer
CREATE TABLE IF NOT EXISTS publications (
    doi TEXT PRIMARY KEY NOT NULL,
    title TEXT,
    publication_date TEXT,
    publication_year INTEGER,
    type TEXT,
    raw_type TEXT,
    source_name TEXT,
    source_type TEXT,
    host_organization_id TEXT,
    host_organization_name TEXT,
    publisher_id TEXT,
    FOREIGN KEY (publisher_id)
        REFERENCES publishers(publisher_id)
);


-- 3. Författare
CREATE TABLE IF NOT EXISTS authors (
    author_id TEXT PRIMARY KEY NOT NULL,
    openalex_id TEXT,
    author_name TEXT,
    orcid TEXT
);


-- 4. Institutioner
CREATE TABLE IF NOT EXISTS institutions (
    institution_id TEXT PRIMARY KEY NOT NULL,
    institution_name TEXT,
    ror TEXT,
    country_code TEXT,
    institution_type TEXT
);


-- 5. Koppling mellan publikationer och författare
CREATE TABLE IF NOT EXISTS authorships (
    authorship_id TEXT PRIMARY KEY NOT NULL,
    doi TEXT NOT NULL,
    author_id TEXT NOT NULL,
    author_order INTEGER,
    author_position TEXT,
    is_corresponding INTEGER,
    FOREIGN KEY (doi)
        REFERENCES publications(doi),
    FOREIGN KEY (author_id)
        REFERENCES authors(author_id)
);


-- 6. Koppling mellan författarskap och institutioner
CREATE TABLE IF NOT EXISTS affiliations (
    authorship_id TEXT NOT NULL,
    institution_id TEXT NOT NULL,
    PRIMARY KEY (authorship_id, institution_id),
    FOREIGN KEY (authorship_id)
        REFERENCES authorships(authorship_id),
    FOREIGN KEY (institution_id)
        REFERENCES institutions(institution_id)
);
