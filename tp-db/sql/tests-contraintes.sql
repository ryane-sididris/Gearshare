INSERT INTO avis (reservation_id, note, commentaire) VALUES (1, 5, 'Vélo nickel');
INSERT INTO tags (libelle) VALUES ('sport');

-- 1. Note à 6 → attendu : avis_note_plage
INSERT INTO avis (reservation_id, note) VALUES (2, 6);

-- 2. Deuxième avis sur la réservation 1 → attendu : avis_reservation_unique
INSERT INTO avis (reservation_id, note) VALUES (1, 4);

-- 3. Tag en double → attendu : tags_libelle_unique
INSERT INTO tags (libelle) VALUES ('sport');

-- 3 bis. Tag en majuscules → attendu : tags_libelle_minuscules
INSERT INTO tags (libelle) VALUES ('Sport');

-- 4. Avis sur réservation inexistante → attendu : avis_reservation_id_fkey
INSERT INTO avis (reservation_id, note) VALUES (999, 3);

-- 5. Chevauchement sur l'Appareil photo (actif du 15 au 20/09)
--    → attendu : reservations_pas_de_chevauchement
INSERT INTO reservations (item_id, borrower_id, date_debut, date_fin)
VALUES (4, 1, '2026-09-18', '2026-09-22');

-- Contre-tests (doivent RÉUSSIR)
-- 5a. Même période mais annulée : ne bloque pas
INSERT INTO reservations (item_id, borrower_id, date_debut, date_fin, statut)
VALUES (4, 1, '2026-09-18', '2026-09-22', 'annulee');
-- 5b. Commence le jour où l'autre finit (fin exclue) : autorisé
INSERT INTO reservations (item_id, borrower_id, date_debut, date_fin)
VALUES (4, 1, '2026-09-20', '2026-09-22');