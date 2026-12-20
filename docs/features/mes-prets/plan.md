# Plan d'implémentation — Mes prêts

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-01 (retrouver mes emprunts), US-02 (retrouver les prêts de mon matériel).
- Hors plan (section 5 de la fiche) :
  - clôturer, annuler ou noter depuis la page ;
  - nom de l'autre personne, note et commentaire des avis ;
  - filtres, recherche, tri choisi, pagination, sous-groupes, mise en évidence des retards ;
  - rappels, notifications, export, montant, statistiques ;
  - page « Mes prêts » d'un autre utilisateur ;
  - fermeture des accès existants aux réservations.
- Les métriques se relèvent à la main, sans code. Les cibles restent une question ouverte de la fiche, qui ne bloque pas ce plan. Faire un premier relevé avant la mise en ligne, faute de valeur actuelle :

```bash
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
-- Métrique 1 : prêts terminés avec avis / prêts terminés
SELECT count(a.id) AS avec_avis, count(*) AS termines
FROM reservations r LEFT JOIN avis a ON a.reservation_id = r.id
WHERE r.statut = 'terminee';
-- Métrique 2 : prêts actifs en retard de plus de 7 jours / prêts actifs en retard
SELECT count(*) FILTER (WHERE date_fin < CURRENT_DATE - 7) AS plus_de_7_jours,
       count(*) AS en_retard
FROM reservations WHERE statut = 'active' AND date_fin < CURRENT_DATE;
SQL
```

## 2. Décisions retenues

Décisions de la section 7 de la fiche :

- Un seul accès renvoie les deux listes, identité tirée du jeton. Le site fait un seul appel.
- L'API renvoie le titre de l'annonce avec chaque réservation.
- Tout est renvoyé, sans plafond ni pagination.
- Le statut figure sur chaque ligne, sans sous-groupes. La mention d'avis n'apparaît que pour un prêt terminé, comme dans les critères de la fiche.

Décisions techniques prises en écrivant le plan :

- **Route API** : `GET /reservations/mes-prets`, 200 `MesPretsRead` `{"emprunts": [...], "prets": [...]}`, 401 sans jeton. Elle est déclarée avant `/{reservation_id}`, sinon « mes-prets » est lu comme un identifiant (422).
- **Contenu d'une ligne** (`PretRead`) : `id`, `item_id`, `item_titre`, `date_debut`, `date_fin`, `statut`, `a_un_avis`. Ni `borrower_id`, ni nom, ni note, ni commentaire. `ReservationRead` ne change pas.
- **Tri** : `date_debut` décroissante puis `id` décroissant, dans le repository. « La réservation la plus récente » se lit sur l'identifiant (section 6.1 de la fiche).
- **Titre** : propriété `Reservation.item_titre`, avec chargement `selectinload(Reservation.item)` pour éviter une requête par ligne.
- **Page du site** : `GET /mes-prets`, sans paramètre.
- **Libellés** : « Active », « Terminée », « Annulée » ; mention « Avis laissé » ou « Aucun avis » pour un prêt terminé seulement.
- **Lien de navigation** : affiché quand le cookie de jeton est présent, comme le bouton « Se déconnecter ».
- **Affichage du site** : vérifié par la recette manuelle (section 6), comme pour la feature « Avis ».
- **Migration** : aucune. Les index sur `reservations.item_id`, `reservations.borrower_id` et `items.owner_id` existent.

## 3. Étapes

### Étape 1 — Titre de l'annonce sur une réservation (prérequis)

- **Objectif** : disposer d'une forme de sortie qui porte le titre de l'annonce.
- **Fichiers touchés** :
  - `backend/app/models/reservation.py`
  - `backend/app/schemas/reservation.py`
  - `backend/tests/test_schemas.py`
- **Changements** :
  - Propriété `Reservation.item_titre` (`return self.item.titre`).
  - `PretRead` (`from_attributes=True`) avec les champs de la section 2.
  - `MesPretsRead` : `emprunts: list[PretRead]`, `prets: list[PretRead]`.
- **Tests à écrire** :
  - `test_pret_read_porte_le_titre_et_aucune_identite` : construit depuis une `Reservation` liée à un `Item`, avec l'ensemble exact des clés.
- **Critères d'acceptation couverts** : aucun directement (prérequis de AC-01.2 et AC-02.2).
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest tests/test_schemas.py
  ```

### Étape 2 — Lectures par emprunteur et par propriétaire (prérequis)

- **Objectif** : lire toutes les réservations d'un emprunteur ou des annonces d'un propriétaire, dans l'ordre voulu.
- **Fichiers touchés** :
  - `backend/app/repositories/reservation.py`
  - `backend/tests/test_mes_prets_repository.py` (nouveau)
- **Changements** :
  - `list_par_emprunteur(borrower_id)` : filtre sur `Reservation.borrower_id`.
  - `list_par_proprietaire(owner_id)` : jointure avec `Item`, filtre sur `Item.owner_id`.
  - Les deux : `order_by(Reservation.date_debut.desc(), Reservation.id.desc())`, `selectinload(Reservation.item)`, sans `limit`, sans filtre sur le statut ni sur `disponible`.
  - Placer les deux méthodes **avant** `def list` : après elle, l'annotation `list[Reservation]` désigne la méthode et l'import échoue.
- **Tests à écrire** :
  - `test_lecture_par_emprunteur_filtre_et_trie` : dates créées dans le désordre, et deux débuts identiques.
  - `test_lecture_par_proprietaire_filtre_et_trie` : même principe.
  - `test_les_lectures_ne_sont_pas_plafonnees` : 101 réservations insérées, 101 renvoyées.
- **Critères d'acceptation couverts** : aucun directement (socle de AC-01.7, 01.9, 01.16, 02.7, 02.10, 02.12).
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest tests/test_mes_prets_repository.py
  ```

### Étape 3 — Route `GET /reservations/mes-prets`

- **Objectif** : renvoyer à l'utilisateur connecté ses emprunts et les prêts de son matériel.
- **Fichiers touchés** :
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/test_mes_prets.py` (nouveau)
  - `backend/tests/test_autorisation.py`
- **Changements** :
  - `ReservationService.mes_prets(*, current_user_id)`, qui renvoie les deux listes. La placer avant `def list`, pour la même raison qu'à l'étape 2.
  - Route avec `response_model=MesPretsRead` et `CurrentUser`, déclarée avant `/{reservation_id}`. Aucun paramètre.
  - Ajouter `("get", "/reservations/mes-prets", None)` à `test_toute_route_protegee_renvoie_le_meme_401_a_un_anonyme`.
- **Tests à écrire** (les tests de tri créent les réservations dans un ordre différent de celui des dates) :
  - `test_ac_01_1_deux_reservations_de_bob_dans_ses_emprunts` : deux annonces.
  - `test_ac_01_2_emprunt_avec_titre_et_dates`.
  - `test_ac_01_4_emprunts_actif_termine_annule_avec_leur_statut`.
  - `test_ac_01_5_emprunt_note_signale` : avis posé par l'API.
  - `test_ac_01_6_emprunt_termine_sans_avis_signale`.
  - `test_ac_01_7_emprunts_classes_par_date_de_debut_decroissante`.
  - `test_ac_01_9_emprunts_de_carol_absents`.
  - `test_ac_01_10_parametre_designant_carol_ignore` : `?borrower_id=`, `?owner_id=` et `?user_id=` ne changent rien.
  - `test_ac_01_14_emprunt_sur_annonce_indisponible_conserve`.
  - `test_ac_01_15_emprunt_sur_annonce_supprimee_absent`.
  - `test_ac_01_16_meme_jour_reservation_la_plus_recente_en_premier` : deux annonces.
  - `test_ac_01_17_reservation_a_venir_active` : dates relatives à `date.today()`.
  - `test_ac_02_1_reservations_de_deux_annonces_dans_les_prets`.
  - `test_ac_02_2_pret_avec_titre_et_dates`.
  - `test_ac_02_4_prets_actif_termine_annule_avec_leur_statut`.
  - `test_ac_02_5_avis_signale_sans_note_ni_commentaire` : clés exactes, commentaire absent du corps.
  - `test_ac_02_6_pret_termine_sans_avis_signale`.
  - `test_ac_02_7_prets_classes_par_date_de_debut_decroissante`.
  - `test_ac_02_9_pret_sans_identite_de_l_emprunteur` : clés exactes, ni « Bob » ni son email.
  - `test_ac_02_10_reservation_d_alice_absente_des_listes_de_carol`.
  - `test_ac_02_11_anonyme_ne_recoit_aucun_pret` : 401.
  - `test_ac_02_12_meme_jour_reservation_la_plus_recente_en_premier`.
  - `test_reservation_sur_son_propre_materiel_figure_dans_les_deux_listes` (section 6.2).
- **Critères d'acceptation couverts** : côté API, ceux des tests ci-dessus.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest
  ```

### Étape 4 — Page « Mes prêts »

- **Objectif** : afficher les deux listes à l'utilisateur connecté.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/reservations.py`
  - `frontend/app/templates/reservations/mes_prets.html` (nouveau)
- **Changements** :
  - `api_client.mes_prets(token)` : `GET /reservations/mes-prets`.
  - Route `GET /mes-prets` : un seul appel. Le 401 suit le gestionnaire global, qui renvoie déjà vers `/connexion?suivant=%2Fmes-prets`.
  - Template : titre « Mes prêts », `<section id="emprunts">` (« Mes emprunts ») et `<section id="prets">` (« Prêts de mon matériel »).
  - Chaque ligne : titre lié à `/items/{item_id}`, dates, statut. La mention d'avis n'apparaît que pour un prêt terminé, comme dans la fiche. Aucun formulaire ni bouton.
  - Listes vides : « Vous n'avez encore rien emprunté. » et « Votre matériel n'a encore jamais été prêté. »
  - L'ordre reçu de l'API est conservé.
- **Tests à écrire** : aucun (recette manuelle).
- **Critères d'acceptation couverts** : AC-01.2 à 01.6, 01.8, 01.11 à 01.13, 02.2 à 02.6, 02.8, 02.11.
- **Vérification** :

  Recette manuelle, points 1 à 7 (section 6), sauf le lien de navigation (étape 5).

### Étape 5 — Lien « Mes prêts » dans la barre de navigation

- **Objectif** : rendre la page accessible depuis tout le site aux utilisateurs connectés.
- **Fichiers touchés** :
  - `frontend/app/templates/base.html`
- **Changements** :
  - Lien `<a href="/mes-prets">Mes prêts</a>` sous la condition `request.cookies.get("access_token")`.
- **Tests à écrire** : aucun (recette manuelle).
- **Critères d'acceptation couverts** : AC-01.18, AC-01.19.
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest
  ```

  Puis recette manuelle, point 1 (section 6).

## 4. Traçabilité critères → tests

Les tests de l'étape 3 sont dans `backend/tests/test_mes_prets.py`. L'affichage du site (étapes 4 et 5) se vérifie par la recette manuelle : les critères du site ont été vérifiés par cette recette (section 6), jouée le 20/12 avec trois comptes, tout conforme. La fiche « Avis » utilise les mêmes numéros : filtrer par fichier plutôt que par `-k`.

| Critère | Test | Étape |
|---|---|---|
| AC-01.1 | `test_ac_01_1_deux_reservations_de_bob_dans_ses_emprunts` | 3 |
| AC-01.2 | `test_ac_01_2_emprunt_avec_titre_et_dates` ; recette manuelle (étape 4) | 3, 4 |
| AC-01.3 | recette manuelle (étape 4) | 4 |
| AC-01.4 | `test_ac_01_4_emprunts_actif_termine_annule_avec_leur_statut` ; recette manuelle (étape 4) | 3, 4 |
| AC-01.5 | `test_ac_01_5_emprunt_note_signale` ; recette manuelle (étape 4) | 3, 4 |
| AC-01.6 | `test_ac_01_6_emprunt_termine_sans_avis_signale` ; recette manuelle (étape 4) | 3, 4 |
| AC-01.7 | `test_ac_01_7_emprunts_classes_par_date_de_debut_decroissante` | 3 |
| AC-01.8 | recette manuelle (étape 4) | 4 |
| AC-01.9 | `test_ac_01_9_emprunts_de_carol_absents` | 3 |
| AC-01.10 | `test_ac_01_10_parametre_designant_carol_ignore` | 3 |
| AC-01.11 | recette manuelle (étape 4) | 4 |
| AC-01.12 | recette manuelle (étape 4) | 4 |
| AC-01.13 | recette manuelle (étape 4) | 4 |
| AC-01.14 | `test_ac_01_14_emprunt_sur_annonce_indisponible_conserve` | 3 |
| AC-01.15 | `test_ac_01_15_emprunt_sur_annonce_supprimee_absent` | 3 |
| AC-01.16 | `test_ac_01_16_meme_jour_reservation_la_plus_recente_en_premier` | 3 |
| AC-01.17 | `test_ac_01_17_reservation_a_venir_active` | 3 |
| AC-01.18 | recette manuelle (étape 5) | 5 |
| AC-01.19 | recette manuelle (étape 5) | 5 |
| AC-02.1 | `test_ac_02_1_reservations_de_deux_annonces_dans_les_prets` | 3 |
| AC-02.2 | `test_ac_02_2_pret_avec_titre_et_dates` ; recette manuelle (étape 4) | 3, 4 |
| AC-02.3 | recette manuelle (étape 4) | 4 |
| AC-02.4 | `test_ac_02_4_prets_actif_termine_annule_avec_leur_statut` ; recette manuelle (étape 4) | 3, 4 |
| AC-02.5 | `test_ac_02_5_avis_signale_sans_note_ni_commentaire` ; recette manuelle (étape 4) | 3, 4 |
| AC-02.6 | `test_ac_02_6_pret_termine_sans_avis_signale` ; recette manuelle (étape 4) | 3, 4 |
| AC-02.7 | `test_ac_02_7_prets_classes_par_date_de_debut_decroissante` | 3 |
| AC-02.8 | recette manuelle (étape 4) | 4 |
| AC-02.9 | `test_ac_02_9_pret_sans_identite_de_l_emprunteur` | 3 |
| AC-02.10 | `test_ac_02_10_reservation_d_alice_absente_des_listes_de_carol` | 3 |
| AC-02.11 | `test_ac_02_11_anonyme_ne_recoit_aucun_pret` ; recette manuelle (étape 4) | 3, 4 |
| AC-02.12 | `test_ac_02_12_meme_jour_reservation_la_plus_recente_en_premier` | 3 |

## 5. Migration et retour arrière

- Aucune migration ni modification de données, donc aucun `downgrade`.
- Pour annuler la feature après livraison, revenir sur le code des étapes 1 à 5, frontend et backend ensemble.

## 6. Recette manuelle

Préparation : `docker compose up --build`, trois comptes (Alice, Bob, Carol), deux annonces d'Alice.

1. En visiteur : pas de lien « Mes prêts ». Ouvrir `http://localhost:8080/mes-prets` : la connexion s'affiche. Se connecter avec Bob : la page « Mes prêts » s'affiche, avec les deux messages de liste vide et le lien « Mes prêts » dans la barre, sur cette page comme sur les autres.
2. Avec Bob, réserver les deux annonces à des dates différentes, dont une future. La page les classe de la plus récente à la plus ancienne, avec le titre, les dates et le statut « Active ». Aucun bouton ni formulaire sur les lignes. Annuler l'une des réservations depuis l'annonce : la page affiche « Annulée ».
3. Suivre le titre d'une ligne : la page de l'annonce s'affiche.
4. Avec Alice : les deux prêts figurent dans « Prêts de mon matériel », avec le titre, les dates et le statut, sans le nom de Bob et sans bouton. Suivre un titre : la page de l'annonce s'affiche.
5. Avec Alice, clôturer un prêt depuis l'annonce : les deux pages affichent « Terminée » et « Aucun avis ». Avec Bob, le noter. Les deux pages affichent « Terminée » et « Avis laissé », sans note ni commentaire.
6. Avec Carol : les deux listes sont vides. Avec Bob, ajouter `?borrower_id=<id de Carol>` à l'adresse : rien ne change.
7. Rendre une annonce indisponible : la ligne reste. La supprimer : la ligne disparaît.

Limites connues (section 5 de la fiche) : la page d'une annonce n'affiche que 100 réservations, et une page « Mes prêts » très chargée n'est pas paginée.
