# Review des couches : verticale reservations (séance 4, TP 2, étape 7.4)

Relecture faite à froid, sans binôme. La grille a été remplie avec l'aide d'un assistant (Claude, hors Claude Code) qui a lu le code des réservations sur GitHub (commit `c8374b0`) ; le code lui-même a été écrit par Claude Code à partir d'un plan que j'ai validé, avec la requête de chevauchement que j'ai définie moi-même (voir `docs/cas-tests-chevauchement.md`).

| Point de contrôle | OK / KO | Ce que j'ai vérifié, ce que j'ai corrigé |
|---|---|---|
| Aucun SQL ni requête SQLAlchemy dans le router | OK | `routers/reservations.py` n'importe ni `select` ni `Session` : il construit le service avec `DbSession` et appelle `service.create/get/list/cancel`. Rien corrigé |
| Aucune `HTTPException` dans le service (uniquement les exceptions métier) | OK | `services/reservation.py` ne lève que `RessourceIntrouvable` et `ConflitMetier`. Rien corrigé |
| Aucun `commit()` dans le repository | OK | `add()` fait `add`, `flush`, `refresh` ; le commit est dans `get_db`. Rien corrigé |
| `response_model` sur les 4 routes | OK | `POST` (201), `GET` liste, `GET` détail et `PATCH` ont tous `response_model=ReservationRead`. Rien corrigé |
| Schéma de lecture construit depuis l'objet SQLAlchemy, sans champ interne | OK | `ReservationRead` a `from_attributes=True` et expose `id`, `item_id`, `borrower_id`, `date_debut`, `date_fin`, `statut`. `borrower_id` est exposé : choix assumé, ce n'est qu'un identifiant. Ajouté par rapport à l'ancien schéma : `borrower_id` et le statut `terminee` (sinon une ligne `terminee` aurait donné une 500) |
| La requête de chevauchement couvre les cinq cas, y compris l'englobant | OK | `find_chevauchements` : même item, `statut == "active"`, `date_debut < fin` et `date_fin > debut`. Testée sur 7 cas (voir `docs/cas-tests-chevauchement.md`), dont l'englobant (`5 → 20`, 409) et les deux jointives (201) |
| Pas de f-string dans une requête SQL | OK | Les requêtes utilisent `select(...).where(...)`. Les seules f-strings du code sont dans les messages d'exception |
| Pas de N+1 sur `GET /reservations` | OK | `ReservationRead` n'expose aucune relation : pas de chargement paresseux déclenché à la sérialisation |
| Migration relue, `downgrade()` testé | OK (sans objet) | Le modèle `Reservation` n'a pas changé depuis la migration initiale : `alembic check` répond « No new upgrade operations detected ». Aucune nouvelle migration, donc rien à tester |
| Aucune dépendance ajoutée sans justification | OK | `backend/requirements.txt` n'est pas modifié par cette étape |

## Ce que cette grille ne dit pas (limites que j'ai relevées)

- **Course entre deux requêtes simultanées.** Le service vérifie le chevauchement (`find_chevauchements`) puis insère. Deux requêtes en même temps sur le même créneau pourraient passer toutes les deux la vérification et créer deux réservations qui se chevauchent. Mon schéma de la séance 3 avait une contrainte `EXCLUDE` qui l'empêchait au niveau de la base ; elle n'est pas dans mes modèles SQLAlchemy ni dans ma migration, donc la base ne protège plus ce cas. Je ne l'ai pas testé : c'est un raisonnement.
- **`borrower_id` inexistant : 500.** Même défaut que pour `owner_id` à l'étape 4 : personne ne vérifie que l'utilisateur existe avant l'`INSERT`. Vérifié (500, base inchangée). La correction est une vérification dans le service.
- **Une réservation sur son propre item est autorisée** : il n'y a pas de règle « propriétaire », hors périmètre de cette étape.
- **`find_chevauchements` renvoie la liste complète** alors que le service n'a besoin que de savoir s'il y en a au moins une : sans conséquence ici, à optimiser si besoin.
- **`add()` sert aussi à enregistrer une réservation modifiée** (annulation) : le nom est trompeur, `save` serait mieux.
- **Aucun test automatisé** : mes tests de la séance 2 ne sont pas rebranchés sur la base (72 erreurs, voir `review-migrations.md`). Les vérifications de cette étape sont manuelles.