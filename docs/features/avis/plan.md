# Plan d'implémentation — Avis sur les prêts

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-01 (clôturer un prêt), US-02 (laisser un avis), US-03 (moyenne et nombre d'avis sur l'annonce).
- Hors plan (renvoyé à une itération suivante ou exclu) :
  - moyenne sur toutes les annonces d'un prêteur (V2) ;
  - refus de supprimer une annonce qui a des avis (V2) ;
  - détail des avis avec auteur et commentaire, avis du prêteur sur l'emprunteur (backlog) ;
  - réponse à un avis, notifications, modification et suppression, délai maximal, signalement et modération, tri et filtre par note, page de profil ;
  - mesure de la métrique (section 2 de la fiche), à faire après la livraison, sans code ni changement de schéma (voir ci-dessous).

**Mesure de la métrique, après la livraison**

- `reservations` n'a pas de date de création : noter à la mise en ligne le dernier `id` de réservation, seule frontière entre « avant » et « après ».
- « Antérieure » se lit sur l'ordre des `id`. Toutes les réservations antérieures comptent, quels que soient leur statut et le sens du prêt. Les réservations sur son propre matériel sont exclues.
- Valeur de référence : ajouter `AND r.id <= <dernier_id>` au `WHERE` final. Deux mois après la mise en ligne : `AND r.id > <dernier_id>`.
- Les réservations d'une annonce supprimée disparaissent (cascade) et faussent d'autant la valeur de référence.

```bash
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
SELECT count(*) AS total,
       count(*) FILTER (WHERE NOT EXISTS (
         SELECT 1 FROM reservations r2 JOIN items i2 ON i2.id = r2.item_id
         WHERE r2.id < r.id
           AND ((r2.borrower_id = r.borrower_id AND i2.owner_id = i.owner_id)
             OR (r2.borrower_id = i.owner_id AND i2.owner_id = r.borrower_id))
       )) AS chez_un_inconnu,
       max(r.id) AS dernier_id
FROM reservations r JOIN items i ON i.id = r.item_id
WHERE r.borrower_id <> i.owner_id;
SQL
```

## 2. Décisions retenues

Décisions de la section 7 de la fiche :

- La moyenne porte sur la seule annonce.
- Elle est calculée à chaque consultation, sans valeur stockée.
- La clôture est une action dédiée. `PATCH /reservations/{id}` reste limité à `annulee`.
- La suppression d'une annonce supprime ses réservations et leurs avis (cascade).
- L'avis est refusé quand l'emprunteur est aussi le propriétaire du matériel.

Décisions techniques prises en écrivant le plan :

- **Routes** :
  - `POST /reservations/{id}/cloture` : sans corps, 200 `ReservationRead` ;
  - `POST /reservations/{id}/avis` : 201 `AvisRead`.
- Ces deux routes vont dans le router des réservations, qui exige déjà un jeton. Aucune route `PUT`, `PATCH` ou `DELETE` n'existe pour un avis (réponse 405).
- **Ordre des contrôles** pour un avis : 404 (réservation), puis 403 (pas l'emprunteur, ou emprunteur propriétaire), puis 409 (statut différent de `terminee`, ou avis existant). Le 401 et le 422 sortent avant le service.
- **Table `avis`** : contraintes `avis_reservation_unique`, `avis_note_valide` et `avis_commentaire_longueur`, clé étrangère `ON DELETE CASCADE`. L'index de `UNIQUE (reservation_id)` et l'index existant sur `reservations.item_id` couvrent le chemin des avis vers l'annonce.
- **Note** : entier strict de 1 à 5 (`"4"`, `4.0` et `true` sont refusés). Les messages d'erreur sur la note et le commentaire sont en français.
- **Commentaire** : le schéma retire les espaces et retours à la ligne en début et en fin (`strip`), puis enregistre `null` s'il ne reste rien. La limite de 1 000 caractères s'applique après ce nettoyage.
- **Note de l'annonce** : `nb_avis` et `note_moyenne` (nombre JSON, ou `null` sans avis) sont exposés par `GET /items/{id}` seulement, via `ItemDetailRead`. La liste, la création et la modification gardent `ItemRead`.
- **Arrondi** : `round(avg(note), 1)` de PostgreSQL (4,25 donne 4,3).
- **Avis existant** : `ReservationRead` gagne le booléen `a_un_avis`.
- **Utilisateur courant sur le site** : `GET /auth/me`, déjà exposé par l'API.
- **Doublon simultané** : la contrainte `UNIQUE` le bloque, et `AvisService` traduit l'erreur d'unicité en `ConflitMetier` (409).

## 3. Étapes

### Étape 1 — Clôturer un prêt par l'API (prérequis)

- **Objectif** : permettre au propriétaire du matériel de passer une réservation active à `terminee`.
- **Fichiers touchés** :
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/test_cloture.py` (nouveau)
  - `backend/tests/test_autorisation.py`
- **Changements** :
  - `ReservationService.cloturer(reservation_id, *, current_user_id)` : 404, puis 403 si l'appelant n'est pas propriétaire de l'item, puis 409 si le statut n'est pas `active`. Aucun contrôle sur les dates.
  - Route `POST /reservations/{reservation_id}/cloture`.
  - Ajouter la route à `test_toute_route_protegee_renvoie_le_meme_401_a_un_anonyme`.
  - `find_chevauchements` ne change pas : il ignore déjà les réservations non actives (AC-01.12).
- **Tests à écrire** (dates relatives à `date.today()` pour 01.2, 01.11 et 01.12) :
  - `test_ac_01_1_proprietaire_cloture_une_reservation_active` : 200, puis relecture `terminee`.
  - `test_ac_01_2_cloture_avant_la_date_de_fin` : fin dans le futur, statut `terminee`.
  - `test_ac_01_3_anonyme_ne_peut_pas_cloturer` : 401, statut inchangé.
  - `test_ac_01_4_emprunteur_ne_peut_pas_cloturer` : 403, reste `active`.
  - `test_ac_01_5_tiers_ne_peut_pas_cloturer` : 403, reste `active`.
  - `test_ac_01_6_reservation_annulee_non_cloturable` : 409, reste `annulee`.
  - `test_ac_01_7_reservation_terminee_non_recloturable` : 409, reste `terminee`.
  - `test_ac_01_8_reservation_inexistante_introuvable` : 404.
  - `test_ac_01_11_cloture_avant_la_date_de_debut` : début dans le futur, statut `terminee`.
  - `test_ac_01_12_jours_restants_reservables_apres_cloture` : une nouvelle réservation sur les jours restants renvoie 201.
  - `test_patch_vers_terminee_reste_refuse` : 422 sur `PATCH` avec `terminee`.
- **Critères d'acceptation couverts** : AC-01.1 à 01.8, AC-01.11, AC-01.12.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest
  ```

### Étape 2 — Table des avis et migration

- **Objectif** : créer la table `avis` et son modèle, avec les règles garanties par la base.
- **Fichiers touchés** :
  - `backend/app/models/avis.py` (nouveau)
  - `backend/app/models/reservation.py`
  - `backend/app/models/__init__.py`
  - `backend/alembic/versions/<revision>_table_avis.py` (nouveau, `down_revision = "fb7cff9f4df1"`)
  - `backend/tests/test_avis_modele.py` (nouveau)
- **Changements** :
  - `Avis` : `id`, `reservation_id` (non nul, clé étrangère `ondelete="CASCADE"`), `note` (`Integer`, non nul), `commentaire` (`Text`, nullable).
  - Contraintes : `UniqueConstraint("reservation_id", name="avis_reservation_unique")`, `avis_note_valide` (`note BETWEEN 1 AND 5`), `avis_commentaire_longueur` (`char_length(commentaire) <= 1000`).
  - Relation un à un `Reservation.avis` / `Avis.reservation` avec `cascade="all, delete-orphan"`, `passive_deletes=True` et `lazy="selectin"` côté réservation. Sans cette cascade, l'ORM peut tenter de mettre `reservation_id` à `NULL` quand une annonce est supprimée.
  - Toutes les contraintes sont nommées, clés comprises : `avis_pkey` et `avis_reservation_id_fkey` en plus des trois ci-dessus (`Base` n'a pas de convention de nommage).
  - Générer la migration avec `--autogenerate`, puis la relire. Elle doit contenir :
    - `upgrade` : `create_table('avis', ...)` avec `UniqueConstraint('reservation_id', name='avis_reservation_unique')`, `CheckConstraint('note BETWEEN 1 AND 5', name='avis_note_valide')`, `CheckConstraint('char_length(commentaire) <= 1000', name='avis_commentaire_longueur')`, la clé primaire et la clé étrangère nommées ;
    - `downgrade` écrit : `op.drop_table('avis')` ;
    - aucune opération sur une table existante.
- **Tests à écrire** :
  - `test_note_hors_bornes_refusee_par_la_base` (0 et 6).
  - `test_second_avis_refuse_par_la_base`.
  - `test_commentaire_trop_long_refuse_par_la_base`.
  - `test_supprimer_une_annonce_avec_avis_supprime_les_avis` : 204, plus aucun avis.
- **Critères d'acceptation couverts** : aucun directement (socle de US-02).
- **Vérification** : les tests utilisent `create_all`, la migration se vérifie donc à part. Le `downgrade` supprime la table : à ne jouer que tant qu'elle est vide.

  ```bash
  docker compose run --rm backend alembic revision --autogenerate -m "table avis"
  docker compose run --rm migrate
  docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "\d avis"'
  docker compose run --rm backend alembic downgrade -1
  docker compose run --rm migrate
  docker compose run --rm backend alembic check
  docker compose run --rm backend pytest
  ```

### Étape 3 — Exposer `a_un_avis` sur les réservations (prérequis)

- **Objectif** : fournir au site l'information qu'une réservation a déjà un avis.
- **Fichiers touchés** :
  - `backend/app/models/reservation.py`
  - `backend/app/schemas/reservation.py`
  - `backend/tests/test_reservations.py`
- **Changements** :
  - Propriété `Reservation.a_un_avis` (`return self.avis is not None`).
  - Champ `a_un_avis: bool` dans `ReservationRead`.
  - Ajouter `"a_un_avis": False` au dictionnaire exact attendu par `test_creer_reservation_valide_renvoie_201_et_statut_active`.
- **Tests à écrire** :
  - `test_reservation_avec_avis_est_signalee` : avis inséré par la session avec `Avis(reservation=...)`, `a_un_avis` vaut `true` en lecture et en liste.
- **Critères d'acceptation couverts** : aucun directement (prérequis de AC-02.19).
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest
  ```

### Étape 4 — Laisser un avis par l'API

- **Objectif** : permettre à l'emprunteur de noter une fois un prêt terminé.
- **Fichiers touchés** :
  - `backend/app/schemas/avis.py` (nouveau)
  - `backend/app/repositories/avis.py` (nouveau)
  - `backend/app/services/avis.py` (nouveau)
  - `backend/app/routers/reservations.py`
  - `backend/tests/test_avis.py` (nouveau)
  - `backend/tests/test_autorisation.py`
- **Changements** :
  - `AvisCreate` (`extra="forbid"`) :
    - `note: int = Field(default=None, validate_default=True)`, avec un validateur `mode="before"` qui exige `type(v) is int` entre 1 et 5 (une note absente reçoit ainsi le message français) ;
    - `commentaire: str | None = None`, avec un validateur qui applique `strip()`, convertit le résultat vide en `None`, puis refuse plus de 1 000 caractères.
  - `AvisRead` : `id`, `reservation_id`, `note`, `commentaire`.
  - `AvisRepository` : `get_by_reservation`, `add` (sans commit). `add` insère dans un point de sauvegarde (`with self.db.begin_nested()`), pour que la session reste utilisable après un refus de la base, puis expire `reservation.avis` pour que `a_un_avis` soit à jour.
  - `AvisService(avis, reservations, items).creer(reservation_id, payload, *, current_user_id)`, dans l'ordre de la section 2.
  - Créer l'objet avec `Avis(reservation_id=reservation.id, ...)`, et non par la relation : avec `delete-orphan`, affecter la relation pourrait remplacer un avis existant au lieu d'échouer.
  - Avis simultanés : le service intercepte `sqlalchemy.exc.IntegrityError` autour de `add`. Si la contrainte en cause (`exc.orig.diag.constraint_name`) est `avis_reservation_unique`, il lève `ConflitMetier` avec le même message que pour un second avis. Toute autre erreur est relancée.
  - Route `POST /reservations/{reservation_id}/avis` (201), ajoutée au test des 401.
- **Tests à écrire** :
  - `test_ac_02_1_note_sans_commentaire_enregistree` (notes 1 et 5).
  - `test_ac_02_2_note_avec_commentaire_de_1000_caracteres_enregistree`.
  - `test_ac_02_3_commentaire_vide_enregistre_sans_commentaire` (chaîne vide, puis espaces et retours à la ligne seuls).
  - `test_ac_02_4_anonyme_ne_peut_pas_noter` : 401.
  - `test_ac_02_5_preteur_ne_peut_pas_noter` : 403.
  - `test_ac_02_6_tiers_ne_peut_pas_noter` : 403.
  - `test_ac_02_7_reservation_active_non_notable` : 409.
  - `test_ac_02_8_reservation_annulee_non_notable` : 409.
  - `test_ac_02_9_reservation_inexistante_introuvable` : 404.
  - `test_ac_02_10_second_avis_refuse_et_premier_inchange` : 409.
  - `test_ac_02_11_avis_non_modifiable` : `PUT` et `PATCH` renvoient 405, avis inchangé.
  - `test_ac_02_12_avis_non_supprimable` : `DELETE` renvoie 405, avis conservé.
  - `test_ac_02_13_note_absente_refusee` : 422 sur `note`.
  - `test_ac_02_14_note_hors_bornes_refusee` (0, 6, -1).
  - `test_ac_02_15_note_non_entiere_refusee` (4.5, 4.0, `"4"`, `true`).
  - `test_ac_02_16_commentaire_de_1001_caracteres_refuse` : 422 sur `commentaire`.
  - `test_ac_02_20_emprunteur_proprietaire_ne_peut_pas_noter` : 403.
  - `test_avis_simultane_renvoie_409` : après un premier avis, `get_by_reservation` est neutralisé (`monkeypatch`) pour simuler la course ; la seconde requête atteint la base, reçoit 409 et le premier avis est inchangé.
  - Chaque refus vérifie aussi qu'aucun avis n'a été créé.
- **Critères d'acceptation couverts** : AC-02.1 à 02.16, AC-02.20.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest
  ```

### Étape 5 — Moyenne et nombre d'avis sur l'annonce (API)

- **Objectif** : exposer publiquement la moyenne et le nombre d'avis d'une annonce.
- **Fichiers touchés** :
  - `backend/app/repositories/avis.py`
  - `backend/app/services/avis.py`
  - `backend/app/schemas/item.py`
  - `backend/app/routers/items.py`
  - `backend/tests/test_note_annonce.py` (nouveau)
  - `backend/tests/test_items.py`
  - `backend/tests/test_autorisation.py`
- **Changements** :
  - `AvisRepository.resume_par_item(item_id)` : `count(Avis.id)` et `round(avg(Avis.note), 1)`, joints à `Reservation` et filtrés sur `item_id`.
  - `AvisService.resume_annonce(item_id)`.
  - `ItemDetailRead(ItemRead)` : `nb_avis: int`, `note_moyenne: float | None`.
  - `GET /items/{item_id}` : `ItemService.get` (404), puis `resume_annonce`, puis assemblage de la réponse. La route reste publique.
  - Adapter les deux comparaisons qui égalent le `GET` au résultat du `POST` (`test_item_cree_est_relisible_par_get` et `test_un_refus_ne_modifie_rien`) en ajoutant `nb_avis: 0` et `note_moyenne: None`.
- **Tests à écrire** :
  - `test_ac_03_1_moyenne_arrondie_a_une_decimale` : notes 5, 5, 4, résultat 4.7.
  - `test_ac_03_2_nombre_d_avis_affiche`.
  - `test_ac_03_3_annonce_sans_avis_sans_note` : 0 et `null`.
  - `test_ac_03_4_visiteur_voit_moyenne_et_nombre`.
  - `test_ac_03_5_avis_des_autres_annonces_ignores`.
  - `test_ac_03_6_commentaire_non_expose` : texte absent de `GET /items/{id}`, `GET /items`, `GET /reservations` et `GET /reservations/{id}`, y compris pour le prêteur.
  - `test_ac_03_7_annonce_inexistante_introuvable` : 404, sans `note_moyenne`.
- **Critères d'acceptation couverts** : AC-03.1 à 03.7.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest
  ```

### Étape 6 — Site : utilisateur courant et bouton « Clôturer » (prérequis)

- **Objectif** : faire connaître au site l'utilisateur courant et proposer la clôture au seul propriétaire.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/pages.py`
  - `frontend/app/routers/reservations.py`
  - `frontend/app/templates/items/detail.html`
- **Changements** :
  - `api_client.get_me(token)` et `api_client.cloturer_reservation(token, reservation_id)`.
  - `render_item_detail` passe `moi` au template (`None` pour un visiteur, sans appel à l'API).
  - Bouton « Clôturer » si `r.statut == "active"` et `moi.id == item.owner.id`.
  - Route `POST /reservations/{reservation_id}/cloture` (champ caché `item_id`), puis redirection avec `?ok=cloture`.
  - Message `"cloture"` ajouté à `MESSAGES_OK`.
  - Sur 409, la clôture affiche « Cette réservation n'est plus active : elle ne peut pas être clôturée. »
  - Remplacer `MESSAGE_DEJA_ANNULEE`, faux pour une réservation terminée, par « Cette réservation n'est plus active : elle ne peut pas être annulée. »
- **Tests à écrire** : aucun (le frontend n'a pas de tests).
- **Critères d'acceptation couverts** : AC-01.9, AC-01.10 (recette manuelle).
- **Vérification** : la commande ci-dessous se termine sans erreur, puis jouer les points 1 et 2 de la recette.

  ```bash
  docker compose run --rm frontend python -c "from app.main import app; from app.templating import templates; templates.env.get_template('items/detail.html')"
  ```

### Étape 7 — Site : formulaire d'avis

- **Objectif** : proposer le formulaire à l'emprunteur d'un prêt terminé et sans avis.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/pages.py`
  - `frontend/app/routers/reservations.py`
  - `frontend/app/templates/items/detail.html`
- **Changements** :
  - `api_client.creer_avis(token, reservation_id, note, commentaire)`.
  - Formulaire affiché si `r.statut == "terminee"`, `r.borrower_id == moi.id`, `moi.id != item.owner.id` et `not r.a_un_avis`.
  - Champs : note de 1 à 5 (`required`), commentaire (`textarea`, `maxlength="1000"`, facultatif), `item_id` caché.
  - Route `POST /reservations/{reservation_id}/avis`, avec `note: int | None = None`. Le backend juge la saisie.
  - Remplacer les `\r\n` du commentaire par `\n` avant l'envoi : sinon un texte accepté par `maxlength` peut dépasser 1 000 caractères côté API.
  - Succès : redirection avec `?ok=avis` (« Votre avis est enregistré. »).
  - 409 et 422 : réafficher la page avec les messages de l'API et la saisie, dans un paramètre `saisie_avis` distinct de `saisie`.
- **Tests à écrire** : aucun (le frontend n'a pas de tests).
- **Critères d'acceptation couverts** : AC-02.17 à 02.19 (recette manuelle).
- **Vérification** : la commande ci-dessous, puis les points 3 à 5 de la recette.

  ```bash
  docker compose run --rm frontend python -c "from app.main import app; from app.templating import templates; templates.env.get_template('items/detail.html')"
  ```

### Étape 8 — Site : note de l'annonce

- **Objectif** : afficher la moyenne et le nombre d'avis sur la page de l'annonce, pour tous.
- **Fichiers touchés** :
  - `frontend/app/templates/items/detail.html`
- **Changements** :
  - Hors du bloc `connecte` : « Note : X / 5 (N avis) » si `item.nb_avis`, sinon « Pas encore d'avis. ».
- **Tests à écrire** : aucun.
- **Critères d'acceptation couverts** : affichage sur le site de AC-03.1 à 03.4 (testés par l'API à l'étape 5).
- **Vérification** : sur une annonce neuve, la commande affiche « Pas encore d'avis » (remplacer `<id>`). Jouer ensuite le point 6 de la recette.

  ```bash
  curl -s http://localhost:8080/items/<id> | grep "Pas encore d'avis"
  ```

## 4. Traçabilité critères → tests

Les critères marqués « recette manuelle » sont vérifiés à la main, comme la fiche le demande : aucun test automatisé n'est écrit.

| Critère | Test | Étape |
|---|---|---|
| AC-01.1 | `test_ac_01_1_proprietaire_cloture_une_reservation_active` | 1 |
| AC-01.2 | `test_ac_01_2_cloture_avant_la_date_de_fin` | 1 |
| AC-01.3 | `test_ac_01_3_anonyme_ne_peut_pas_cloturer` | 1 |
| AC-01.4 | `test_ac_01_4_emprunteur_ne_peut_pas_cloturer` | 1 |
| AC-01.5 | `test_ac_01_5_tiers_ne_peut_pas_cloturer` | 1 |
| AC-01.6 | `test_ac_01_6_reservation_annulee_non_cloturable` | 1 |
| AC-01.7 | `test_ac_01_7_reservation_terminee_non_recloturable` | 1 |
| AC-01.8 | `test_ac_01_8_reservation_inexistante_introuvable` | 1 |
| AC-01.9 | recette manuelle, étape 6 | 6 |
| AC-01.10 | recette manuelle, étape 6 | 6 |
| AC-01.11 | `test_ac_01_11_cloture_avant_la_date_de_debut` | 1 |
| AC-01.12 | `test_ac_01_12_jours_restants_reservables_apres_cloture` | 1 |
| AC-02.1 | `test_ac_02_1_note_sans_commentaire_enregistree` | 4 |
| AC-02.2 | `test_ac_02_2_note_avec_commentaire_de_1000_caracteres_enregistree` | 4 |
| AC-02.3 | `test_ac_02_3_commentaire_vide_enregistre_sans_commentaire` | 4 |
| AC-02.4 | `test_ac_02_4_anonyme_ne_peut_pas_noter` | 4 |
| AC-02.5 | `test_ac_02_5_preteur_ne_peut_pas_noter` | 4 |
| AC-02.6 | `test_ac_02_6_tiers_ne_peut_pas_noter` | 4 |
| AC-02.7 | `test_ac_02_7_reservation_active_non_notable` | 4 |
| AC-02.8 | `test_ac_02_8_reservation_annulee_non_notable` | 4 |
| AC-02.9 | `test_ac_02_9_reservation_inexistante_introuvable` | 4 |
| AC-02.10 | `test_ac_02_10_second_avis_refuse_et_premier_inchange` | 4 |
| AC-02.11 | `test_ac_02_11_avis_non_modifiable` | 4 |
| AC-02.12 | `test_ac_02_12_avis_non_supprimable` | 4 |
| AC-02.13 | `test_ac_02_13_note_absente_refusee` | 4 |
| AC-02.14 | `test_ac_02_14_note_hors_bornes_refusee` | 4 |
| AC-02.15 | `test_ac_02_15_note_non_entiere_refusee` | 4 |
| AC-02.16 | `test_ac_02_16_commentaire_de_1001_caracteres_refuse` | 4 |
| AC-02.17 | recette manuelle, étape 7 | 7 |
| AC-02.18 | recette manuelle, étape 7 | 7 |
| AC-02.19 | recette manuelle, étape 7 | 7 |
| AC-02.20 | `test_ac_02_20_emprunteur_proprietaire_ne_peut_pas_noter` | 4 |
| AC-03.1 | `test_ac_03_1_moyenne_arrondie_a_une_decimale` | 5 |
| AC-03.2 | `test_ac_03_2_nombre_d_avis_affiche` | 5 |
| AC-03.3 | `test_ac_03_3_annonce_sans_avis_sans_note` | 5 |
| AC-03.4 | `test_ac_03_4_visiteur_voit_moyenne_et_nombre` | 5 |
| AC-03.5 | `test_ac_03_5_avis_des_autres_annonces_ignores` | 5 |
| AC-03.6 | `test_ac_03_6_commentaire_non_expose` | 5 |
| AC-03.7 | `test_ac_03_7_annonce_inexistante_introuvable` | 5 |

## 5. Migration et retour arrière

- La migration est réversible : `downgrade` supprime la table `avis`. Elle ne modifie aucune table existante.
- Données existantes : aucune annonce n'a d'avis au départ. Les réservations passées restent `active` tant qu'elles ne sont pas clôturées.
- Pour annuler la feature après livraison :
  - revenir sur le code, frontend et backend ensemble ;
  - avant de retirer le fichier de migration, jouer `alembic downgrade fb7cff9f4df1`, ce qui perd définitivement les avis (les exporter avant) ;
  - à défaut, conserver la migration et le modèle : la table reste en place sans gêner ;
  - les réservations déjà clôturées restent `terminee`, un statut que le code antérieur sait lire et afficher.

## 6. Recette manuelle

Préparation : `docker compose up --build`, puis trois comptes (A propriétaire, B emprunteur, C tiers), une annonce de A et une réservation de B.

1. En visiteur, puis avec B, puis avec C : aucun bouton « Clôturer » sur la page de l'annonce (AC-01.10).
2. Avec A : cliquer « Clôturer ». La réservation s'affiche « Terminée » et la confirmation apparaît (AC-01.9).
3. En visiteur, avec A, puis avec C : aucun formulaire d'avis pour cette réservation (AC-02.18). Faire aussi réserver A sur sa propre annonce et clôturer : aucun formulaire (AC-02.20).
4. Avec B : envoyer une note et un commentaire de plusieurs lignes. La page confirme l'enregistrement (AC-02.17).
5. Avec B : recharger la page. Le formulaire a disparu (AC-02.19).
6. En visiteur : la moyenne et le nombre d'avis sont visibles, le commentaire ne l'est pas. Une annonce sans avis affiche « Pas encore d'avis ».
7. Ouvrir la même réservation active dans deux onglets de A, clôturer dans l'un, puis cliquer « Annuler » dans l'autre : le message dit que la réservation n'est plus active.

Limite connue de la page : elle liste au plus 100 réservations par annonce. Au-delà, les boutons des plus récentes n'apparaissent pas.
