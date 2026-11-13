# Choix : comment appliquer les migrations au démarrage (séance 4, TP 2, étape 6.2)

Rédigé avec l'aide d'un assistant (Claude, hors Claude Code) : mes réponses brutes ont été relues et corrigées là où elles étaient fausses ou incomplètes. Le choix final et sa justification sont les miens.

Besoin : après `git clone`, `cp .env.example .env` et `docker compose up`, la base doit être migrée toute seule avant que l'API reçoive sa première requête.

## Mes réponses aux quatre questions

**1. Que se passe-t-il au deuxième `docker compose up`, quand la base est déjà à jour ?**
Alembic regarde dans la table `alembic_version`, voit que la base est déjà à `head` et ne fait rien. Pas d'erreur, le backend démarre normalement. (Je l'avais déjà vu avec `alembic current`, qui lit la même table.)

**2. Si une migration échoue, que voit-on dans `docker compose ps` et dans les logs ? Le backend démarre-t-il quand même ?**
- Option 1 (`entrypoint.sh`) : le script s'arrête sur l'erreur et le conteneur `backend` passe en `Exited (1)`. L'erreur se lit dans `docker compose logs backend`. Ça suppose que le script utilise `set -e` : sans lui, `alembic` échoue mais le shell continue vers `exec uvicorn`, et le backend démarrerait quand même avec un schéma incomplet.
- Option 2 (service `migrate`) : c'est `migrate` qui est en `Exited (1)`, et l'erreur se lit dans `docker compose logs migrate`. Le `backend` ne démarre pas, à condition que son `depends_on` utilise `condition: service_completed_successfully`. Dans `docker compose ps -a`, il apparaît alors en `Created`, jamais démarré. Avec un `depends_on` simple, il démarrerait quand même.
- Dans les deux cas, PostgreSQL annule la migration (DDL transactionnel, vu au 3bis).

**3. En production, que se passerait-il si trois instances du backend démarraient en même temps sur une base pas encore migrée ?**
Les trois lancent la migration en même temps. Aucune n'a de verrou : elles lisent toutes `alembic_version` vide et veulent toutes créer `users`. La première réussit, les deux autres plantent avec une erreur du type « relation users already exists » (selon le moment, ce peut aussi être une violation de contrainte sur `alembic_version`). Ce problème existe avec l'option 1, parce que chaque backend lance sa propre migration. Il n'existe pas avec l'option 2 si `migrate` ne tourne qu'une fois par déploiement.

**4. Mon backend tourne en `--reload` : mon option fonctionne-t-elle toujours ?**
Oui, mais le `--reload` ne relance que `uvicorn`, pas les migrations. Les deux options ne réagissent pas à une migration ajoutée pendant que la pile tourne : avec `entrypoint.sh`, le script ne tourne qu'au démarrage du conteneur, et le redémarrage du worker par `--reload` ne redémarre pas le conteneur. Le montage `./backend/alembic:/code/alembic` rend le nouveau fichier visible dans le conteneur, mais il n'est appliqué qu'au prochain `docker compose up` (avec l'option 2, `docker compose run --rm migrate` suffit).

## Mon choix : un service `migrate`

Je prends le service `migrate`, construit depuis la même image que le backend, avec `depends_on: db` en `service_healthy` ; le `backend` attend `migrate` avec `condition: service_completed_successfully`.

Raison : quand une migration échoue, je veux voir `migrate` en `Exited (1)` et `backend` sans démarrer (`Created`) dans `docker compose ps -a`. Je sais tout de suite que c'est la migration qui a planté et pas l'API, et je lis l'erreur dans `docker compose logs migrate`. Avec `entrypoint.sh`, je ne verrais que `backend` en `Exited (1)` et je ne saurais pas tout de suite si c'est la migration ou le code qui a cassé. Le service `migrate` évite aussi la course entre plusieurs instances du backend.

Ce que ça coûte : un service de plus dans le `docker-compose.yml`, et la bonne condition dans le `depends_on` du backend. Si elle est mal écrite (par exemple `service_started`), le backend démarrerait même si la migration échoue, donc je la vérifierai en cassant volontairement une migration.