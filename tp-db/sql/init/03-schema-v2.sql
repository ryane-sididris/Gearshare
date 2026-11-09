CREATE EXTENSION IF NOT EXISTS btree_gist;

-- Règles 1 et 2 : avis
-- « Après une réservation terminée » n'est PAS garanti ici :
-- un CHECK ne peut pas lire la table reservations. Géré côté application.
CREATE TABLE avis (
    id             SERIAL PRIMARY KEY,
    reservation_id INTEGER     NOT NULL,
    note           SMALLINT    NOT NULL,
    commentaire    TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT avis_reservation_id_fkey
        FOREIGN KEY (reservation_id) REFERENCES reservations(id) ON DELETE CASCADE,
    CONSTRAINT avis_reservation_unique UNIQUE (reservation_id),
    CONSTRAINT avis_note_plage CHECK (note BETWEEN 1 AND 5)
);
-- Pas d'index supplémentaire : l'UNIQUE crée déjà un index sur reservation_id.

-- Règle 3 : tags (N-N)
CREATE TABLE tags (
    id      SERIAL PRIMARY KEY,
    libelle VARCHAR(50) NOT NULL,
    CONSTRAINT tags_libelle_unique UNIQUE (libelle),
    CONSTRAINT tags_libelle_minuscules CHECK (libelle = lower(libelle))
);

CREATE TABLE item_tags (
    item_id INTEGER NOT NULL,
    tag_id  INTEGER NOT NULL,
    CONSTRAINT item_tags_pkey PRIMARY KEY (item_id, tag_id),
    CONSTRAINT item_tags_item_id_fkey
        FOREIGN KEY (item_id) REFERENCES items(id) ON DELETE CASCADE,
    CONSTRAINT item_tags_tag_id_fkey
        FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
);
-- La PK (item_id, tag_id) couvre item_id, pas tag_id :
CREATE INDEX idx_item_tags_tag_id ON item_tags (tag_id);

-- Règle 4 : pas deux réservations actives qui se chevauchent sur un même item.
-- Choix : date de fin EXCLUE ('[)'), cohérent avec nb_jours = date_fin - date_debut.
-- Un prêt du 10 au 12 libère l'item pour un prêt commençant le 12.
-- Les réservations annulee / terminee ne bloquent rien (WHERE).
ALTER TABLE reservations
    ADD CONSTRAINT reservations_pas_de_chevauchement
    EXCLUDE USING gist (
        item_id WITH =,
        daterange(date_debut, date_fin, '[)') WITH &&
    ) WHERE (statut = 'active');

-- Index sur les clés étrangères de 01-schema.sql (PostgreSQL ne les crée pas)
CREATE INDEX idx_items_owner_id           ON items (owner_id);
CREATE INDEX idx_reservations_item_id     ON reservations (item_id);
CREATE INDEX idx_reservations_borrower_id ON reservations (borrower_id);