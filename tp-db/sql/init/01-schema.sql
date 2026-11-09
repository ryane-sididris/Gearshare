CREATE TABLE users (
    id            SERIAL PRIMARY KEY,
    email         VARCHAR(255) NOT NULL UNIQUE,
    password_hash TEXT         NOT NULL,
    display_name  VARCHAR(80)  NOT NULL,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE items (
    id          SERIAL PRIMARY KEY,
    owner_id    INTEGER       NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    titre       VARCHAR(120)  NOT NULL,
    description TEXT,
    tarif_jour  NUMERIC(10,2) NOT NULL,
    disponible  BOOLEAN       NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ   NOT NULL DEFAULT now(),
    CONSTRAINT items_tarif_jour_positif CHECK (tarif_jour > 0)
);

CREATE TABLE reservations (
    id          SERIAL PRIMARY KEY,
    item_id     INTEGER     NOT NULL REFERENCES items(id) ON DELETE CASCADE,
    borrower_id INTEGER     NOT NULL REFERENCES users(id),
    date_debut  DATE        NOT NULL,
    date_fin    DATE        NOT NULL,
    statut      VARCHAR(20) NOT NULL DEFAULT 'active',
    CONSTRAINT reservations_statut_valide
        CHECK (statut IN ('active', 'annulee', 'terminee')),
    CONSTRAINT reservations_dates_coherentes
        CHECK (date_fin > date_debut)
);