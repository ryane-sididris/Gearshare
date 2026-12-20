# Fiche feature — Mes prêts

**Statut** : validée
**Auteurs** : Ryane Sid Idris
**Date** : 2026-12-20

## 1. Le problème

- **Problème** : un étudiant ne peut pas savoir ce qu'il a emprunté ni ce que son matériel a été
  prêté sans parcourir les annonces une par une.
- **Conséquence** : le propriétaire ne voit pas ses prêts en cours, il oublie de clôturer ceux qui
  sont rendus, et l'emprunteur ne peut alors pas laisser d'avis.
- **Signal** : d'abord le sujet GearShare (« consulter son historique de prêts »). Constaté aussi en
  testant : pour retrouver une réservation, il a fallu ouvrir chaque annonce.

## 2. L'hypothèse et la métrique

> *Si nous réunissons au même endroit tous les prêts d'un utilisateur, alors les propriétaires
> clôtureront plus vite les prêts rendus, et plus de prêts terminés recevront un avis.*

- **Métrique 1** : la part des prêts terminés qui reçoivent un avis.
- **Métrique 2** : parmi les prêts actifs dont la date de fin est dépassée, la part de ceux dont elle
  est dépassée depuis plus de 7 jours.
- **Valeur actuelle** : aucune. **Cible** : voir les questions ouvertes.

## 3. Les utilisateurs concernés

Les deux rôles, sans priorité. Une même personne voit les deux listes.

- **Emprunteur** : ce qu'il a en cours et jusqu'à quand, ses anciens prêts, et ceux qu'il n'a pas
  encore notés.
- **Propriétaire** : ce qui est sorti en ce moment, ce qu'il doit clôturer, et ses anciens prêts.

## 4. User stories et critères d'acceptation

Dans les critères, Alice possède du matériel, Bob l'emprunte, Carol est une autre utilisatrice.
« La page » désigne « Mes prêts ».

### US-01 — Retrouver mes emprunts

En tant qu'emprunteur, je veux voir tous mes emprunts au même endroit afin de savoir ce que j'ai en
cours, jusqu'à quand, et ce qu'il me reste à noter.

```text
AC-01.1   Given Bob a réservé du matériel sur deux annonces différentes
          When  il ouvre la page
          Then  les deux réservations figurent dans la liste « Mes emprunts »

AC-01.2   Given Bob a un emprunt
          When  il ouvre la page
          Then  la ligne montre le titre de l'annonce, la date de début et la date de fin

AC-01.3   Given Bob a un emprunt
          When  il suit le lien porté par le titre de l'annonce
          Then  la page de cette annonce s'affiche

AC-01.4   Given Bob a un emprunt actif, un terminé et un annulé
          When  il ouvre la page
          Then  chacun figure dans « Mes emprunts » avec son statut : « Active », « Terminée »,
                « Annulée »

AC-01.5   Given Bob a un emprunt terminé sur lequel il a laissé un avis
          When  il ouvre la page
          Then  la ligne indique qu'un avis a été laissé

AC-01.6   Given Bob a un emprunt terminé sans avis
          When  il ouvre la page
          Then  la ligne indique qu'aucun avis n'a été laissé

AC-01.7   Given Bob a plusieurs emprunts avec des dates de début différentes
          When  il ouvre la page
          Then  ils sont classés de la date de début la plus récente à la plus ancienne

AC-01.8   Given Bob n'a jamais rien réservé
          When  il ouvre la page
          Then  il lit « Vous n'avez encore rien emprunté. »

AC-01.9   Given Carol a des emprunts
          When  Bob ouvre la page
          Then  aucun emprunt de Carol n'apparaît dans « Mes emprunts »

AC-01.10  Given Bob est connecté
          When  il modifie l'adresse de la page pour désigner Carol
          Then  il ne voit que ses propres prêts

AC-01.11  Given un visiteur non connecté
          When  il ouvre la page
          Then  il est renvoyé vers la page de connexion, sans voir aucun prêt

AC-01.12  Given un visiteur renvoyé vers la connexion depuis la page
          When  il se connecte
          Then  il arrive sur la page

AC-01.13  Given la page affiche un emprunt de Bob
          When  Bob la consulte
          Then  elle ne propose ni d'annuler, ni de clôturer, ni de noter

AC-01.14  Given Bob a un emprunt sur une annonce devenue indisponible
          When  il ouvre la page
          Then  cet emprunt figure toujours dans la liste

AC-01.15  Given Bob a un emprunt sur une annonce qui a ensuite été supprimée
          When  il ouvre la page
          Then  cet emprunt n'apparaît plus

AC-01.16  Given Bob a deux emprunts qui commencent le même jour
          When  il ouvre la page
          Then  la réservation la plus récente est classée en premier

AC-01.17  Given Bob a une réservation dont la date de début est à venir
          When  il ouvre la page
          Then  elle figure dans « Mes emprunts » avec le statut « Active »

AC-01.18  Given un utilisateur connecté
          When  il affiche une page du site
          Then  la barre de navigation propose un lien « Mes prêts » qui mène à la page

AC-01.19  Given un visiteur non connecté
          When  il affiche une page du site
          Then  la barre de navigation ne propose pas le lien « Mes prêts »
```

### US-02 — Retrouver les prêts de mon matériel

En tant que propriétaire, je veux voir tous les prêts de mon matériel au même endroit afin de
repérer ce qui est sorti et ce que je dois clôturer.

```text
AC-02.1   Given deux annonces d'Alice ont chacune été réservées
          When  Alice ouvre la page
          Then  les deux réservations figurent dans « Prêts de mon matériel »

AC-02.2   Given le matériel d'Alice a été réservé
          When  Alice ouvre la page
          Then  la ligne montre le titre de l'annonce, la date de début et la date de fin

AC-02.3   Given le matériel d'Alice a été réservé
          When  elle suit le lien porté par le titre de l'annonce
          Then  la page de cette annonce s'affiche

AC-02.4   Given le matériel d'Alice a un prêt actif, un terminé et un annulé
          When  elle ouvre la page
          Then  chacun figure dans « Prêts de mon matériel » avec son statut

AC-02.5   Given un prêt terminé du matériel d'Alice a reçu un avis
          When  Alice ouvre la page
          Then  la ligne indique qu'un avis a été laissé, sans en montrer la note ni le commentaire

AC-02.6   Given un prêt terminé du matériel d'Alice n'a pas reçu d'avis
          When  Alice ouvre la page
          Then  la ligne indique qu'aucun avis n'a été laissé

AC-02.7   Given plusieurs prêts du matériel d'Alice ont des dates de début différentes
          When  elle ouvre la page
          Then  ils sont classés de la date de début la plus récente à la plus ancienne

AC-02.8   Given le matériel d'Alice n'a jamais été réservé
          When  elle ouvre la page
          Then  elle lit « Votre matériel n'a encore jamais été prêté. »

AC-02.9   Given Bob a réservé le matériel d'Alice
          When  Alice ouvre la page
          Then  la ligne ne montre pas le nom de Bob

AC-02.10  Given le matériel d'Alice a été réservé
          When  Carol ouvre la page
          Then  cette réservation n'apparaît dans aucune de ses deux listes

AC-02.11  Given un visiteur non connecté
          When  il ouvre la page
          Then  aucun prêt du matériel d'un utilisateur n'est affiché

AC-02.12  Given deux prêts du matériel d'Alice commencent le même jour
          When  elle ouvre la page
          Then  la réservation la plus récente est classée en premier
```

## 5. Hors périmètre

Ce que cette version ne fait **pas**, volontairement.

- Clôturer, annuler ou noter depuis la page : on passe par le lien vers l'annonce.
- Afficher le nom de l'autre personne.
- Afficher le contenu de l'avis (note, commentaire).
- Filtres, recherche, tri choisi par l'utilisateur, pagination.
- Rappels et notifications.
- Mise en évidence des retards.
- Sous-groupes « en cours », « à clôturer » ou « à noter » : le statut suffit.
- Export de l'historique, montant du prêt.
- Statistiques (nombre de prêts, revenus).
- La page « Mes prêts » d'un autre utilisateur.
- Fermer les accès existants aux réservations (page d'une annonce, liste de l'API) : limite connue
  depuis la séance 5.

**Limites acceptées**

- La suppression d'une annonce supprime ses réservations, qui disparaissent donc de l'historique des
  deux personnes.
- La page d'une annonce n'affiche que 100 réservations, les plus anciennes : au-delà, on ne peut plus
  y clôturer ni noter les prêts récents depuis le site.
- Aucune date de clôture n'est enregistrée : la métrique 2 ne donne qu'un état à l'instant du relevé,
  et la rapidité de clôture ne se mesure pas directement.
- Sans plafond ni pagination, un très long historique donne une très longue page.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Aucune table ni migration nécessaire pour l'affichage. Les réservations sont déjà indexées par annonce et par emprunteur, les annonces par propriétaire. |
| Modèle métier (règles, où elles sont vérifiées) | Nouvelle lecture : les réservations d'un emprunteur, et celles des annonces d'un propriétaire, par date de début décroissante puis identifiant décroissant, sans plafond. Statut et « avis laissé » existent déjà. |
| API (routes, codes de statut) | Une seule nouvelle route en lecture, réservée aux connectés (401 sinon), qui renvoie les deux listes avec le titre de l'annonce pour chaque réservation. |
| Autorisation (qui a le droit de quoi) | Identité tirée du jeton uniquement. Aucun paramètre ne désigne un utilisateur. |
| Frontend (écrans, formulaires) | Une page à deux listes, sans formulaire, un lien dans la barre de navigation et un seul appel à l'API. Le renvoi vers la connexion puis le retour existent déjà. |
| Prérequis absents de l'existant | Voir ci-dessous. |

**Prérequis absents de l'existant**

- La liste des réservations ne se filtre que par annonce : ni par emprunteur, ni par propriétaire.
- Une réservation ne fournit pas le titre de son annonce, seulement son identifiant.
- La liste est triée par ordre de création, pas par date de début.
- La liste existante est plafonnée (20 par défaut, 100 au plus) : elle ne permet pas de tout renvoyer.
- Aucune date de clôture ni d'avis n'est enregistrée.

### 6.2. Risques

- **Sécurité** : un filtre mal posé exposerait les prêts d'autrui. Les accès existants laissent déjà
  tout utilisateur connecté lister les réservations (hors périmètre).
- **Données existantes** : aucune modification. Un utilisateur qui a réservé son propre matériel
  verra cette réservation dans les deux listes, et ne pourra jamais la noter.
- **Performance** : sans plafond, la réponse et la page grossissent avec l'historique. Le risque est
  accepté. Le titre est fourni par l'API pour éviter un appel par annonce.
- **Parcours** : la page d'une annonce ne désigne pas la réservation d'où l'on vient : il faut la
  retrouver par ses dates. Voir aussi la limite des 100 réservations (section 5).
- **Mesure** : voir la limite sur la date de clôture (section 5).

### 6.3. Taille estimée

**M** : pas de migration, mais un nouvel accès en lecture, des règles de visibilité à tester pour
deux rôles et une nouvelle page.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Comment fournir les deux listes ? | Un accès par liste (emprunts, prêts) | Un seul accès qui renvoie les deux | **B** : une seule route renvoie les emprunts et les prêts, identité tirée du jeton. Le site fait un seul appel. |
| Comment obtenir le titre de l'annonce ? | L'API le renvoie avec chaque réservation | Le site va chercher chaque annonce | **A** : sinon le site ferait un appel par annonce (N+1). |
| Que faire d'un long historique, sans pagination ? | Tout renvoyer | Plafonner et l'indiquer sur la page | **A** : sans plafond, l'historique d'un étudiant reste petit. Le risque d'une très longue liste est noté. |
| Comment repérer « en cours », « à clôturer » et « à noter » ? | Le statut, et la mention d'avis sur les prêts terminés, suffisent | Des sous-groupes dans chaque liste | **A** : le statut suffit. Une réservation future reste « Active » et « à clôturer » n'existe pas dans cette version. |

## 8. MVP et itérations suivantes

- **MVP** : US-01 et US-02. Les deux sont nécessaires : la métrique 2 dépend du propriétaire, la
  métrique 1 de la clôture puis de l'emprunteur.
- **V2** : non défini.
- **Plus tard / backlog** : les éléments hors périmètre pourront être réexaminés, aucun n'est planifié.

## 9. Questions ouvertes

- Quelles cibles pour les deux métriques ?
