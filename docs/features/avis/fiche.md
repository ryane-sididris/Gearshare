# Fiche feature — Avis sur les prêts

**Statut** : validée
**Auteurs** : Ryane Sid Idris
**Date** : 2026-12-19

## 1. Le problème

- **Problème** : les étudiants hésitent à emprunter du matériel à un inconnu, faute de pouvoir
  juger de sa fiabilité : le matériel est-il en bon état, le prêteur est-il sérieux ? Le doute du
  prêteur envers l'emprunteur existe aussi, mais n'est pas traité dans cette version.
- **Signal** : lors d'une enquête, six répondants sur dix disent hésiter à emprunter du matériel à
  quelqu'un qu'ils ne connaissent pas. Plusieurs prêteurs regrettent de ne pas pouvoir « se faire
  une réputation ».

## 2. L'hypothèse et la métrique

> *Si les emprunteurs peuvent voir les avis laissés sur un prêteur après des prêts terminés, alors
> ils oseront plus emprunter à des inconnus, parce qu'ils auront une preuve que d'autres ont déjà
> emprunté sans problème.*

- **Métrique** : la part des réservations faites chez un prêteur avec qui l'emprunteur n'a jamais
  échangé, c'est-à-dire avec qui il n'a aucune réservation antérieure. À mesurer avant la mise
  en ligne, puis à comparer deux mois après.
- **Valeur actuelle** : non mesurée. **Cible** : à définir.
- **Limite du MVP** : la moyenne affichée porte sur une annonce, pas sur le prêteur (voir
  section 7). Le MVP ne teste donc l'hypothèse qu'en partie.

## 3. Les utilisateurs concernés

- **Emprunteur** : savoir, avant de réserver, si d'autres ont emprunté sans problème ; donner son
  avis après un prêt.
- **Prêteur (propriétaire du matériel)** : clôturer un prêt une fois le matériel rendu ; se faire
  une réputation.
- **Visiteur non connecté** : voir la note d'une annonce, qui est déjà publique.

## 4. User stories et critères d'acceptation

Les critères valent pour l'application, que l'action passe par le site ou par l'API.

### US-01 — Clôturer un prêt

En tant que prêteur, je veux clôturer un prêt une fois le matériel rendu afin qu'il soit reconnu
comme terminé.

```text
AC-01.1  Given une réservation active sur mon matériel
         When  je la clôture
         Then  elle est affichée comme terminée

AC-01.2  Given une réservation active sur mon matériel dont la date de fin n'est pas atteinte
         When  je la clôture, le matériel m'ayant été rendu en avance
         Then  elle est affichée comme terminée

AC-01.3  Given un visiteur non connecté
         When  il tente de clôturer une réservation
         Then  la clôture est refusée et la réservation reste inchangée

AC-01.4  Given une réservation active dont je suis l'emprunteur, sur le matériel d'un autre
         When  je tente de la clôturer
         Then  la clôture est refusée et la réservation reste active

AC-01.5  Given une réservation active qui ne me concerne ni comme emprunteur ni comme prêteur
         When  je tente de la clôturer
         Then  la clôture est refusée et la réservation reste active

AC-01.6  Given une réservation annulée sur mon matériel
         When  je tente de la clôturer
         Then  la clôture est refusée et la réservation reste annulée

AC-01.7  Given une réservation déjà terminée sur mon matériel
         When  je tente de la clôturer à nouveau
         Then  la clôture est refusée et la réservation reste terminée

AC-01.8  Given une réservation qui n'existe pas
         When  je tente de la clôturer
         Then  la clôture est refusée, la réservation étant signalée introuvable

AC-01.9  Given je suis sur le site, devant une réservation active sur mon matériel
         When  j'actionne le bouton « Clôturer »
         Then  la page affiche cette réservation comme terminée
         Vérification : recette manuelle (le frontend n'a pas de tests)

AC-01.10 Given je suis sur le site et je ne suis pas le propriétaire du matériel
         When  je consulte les réservations de l'annonce
         Then  aucun bouton « Clôturer » ne m'est proposé
         Vérification : recette manuelle (le frontend n'a pas de tests)

AC-01.11 Given une réservation active sur mon matériel dont la date de début n'est pas atteinte
         When  je la clôture
         Then  elle est affichée comme terminée

AC-01.12 Given une réservation clôturée avant sa date de fin
         When  un emprunteur réserve les jours restants
         Then  sa réservation est acceptée
```

### US-02 — Laisser un avis

En tant qu'emprunteur, je veux noter un prêt terminé afin d'informer les futurs emprunteurs.

```text
AC-02.1  Given ma réservation est terminée et sans avis
         When  je donne une note entière de 1 à 5 sans commentaire
         Then  mon avis est enregistré

AC-02.2  Given ma réservation est terminée et sans avis
         When  je donne une note et un commentaire de 1 000 caractères au plus
         Then  mon avis est enregistré avec ce commentaire

AC-02.3  Given ma réservation est terminée et sans avis
         When  je donne une note et un commentaire vide
         Then  mon avis est enregistré sans commentaire

AC-02.4  Given un visiteur non connecté
         When  il tente de laisser un avis
         Then  l'avis est refusé

AC-02.5  Given je suis le prêteur d'une réservation terminée
         When  je tente de laisser un avis sur celle-ci
         Then  l'avis est refusé

AC-02.6  Given une réservation terminée qui ne me concerne pas
         When  je tente de laisser un avis sur celle-ci
         Then  l'avis est refusé

AC-02.7  Given ma réservation est encore active
         When  je tente de laisser un avis
         Then  l'avis est refusé

AC-02.8  Given ma réservation est annulée
         When  je tente de laisser un avis
         Then  l'avis est refusé

AC-02.9  Given une réservation qui n'existe pas
         When  je tente de laisser un avis sur celle-ci
         Then  l'avis est refusé, la réservation étant signalée introuvable

AC-02.10 Given j'ai déjà laissé un avis sur cette réservation
         When  j'en envoie un second
         Then  il est refusé et le premier reste inchangé

AC-02.11 Given j'ai laissé un avis
         When  je tente de le modifier
         Then  la modification est impossible et l'avis reste inchangé

AC-02.12 Given j'ai laissé un avis
         When  je tente de le supprimer
         Then  la suppression est impossible et l'avis est conservé

AC-02.13 Given ma réservation est terminée et sans avis
         When  j'envoie un avis sans note
         Then  l'avis est refusé avec un message sur la note

AC-02.14 Given ma réservation est terminée et sans avis
         When  j'envoie une note inférieure à 1 ou supérieure à 5
         Then  l'avis est refusé avec un message sur la note

AC-02.15 Given ma réservation est terminée et sans avis
         When  j'envoie une note non entière
         Then  l'avis est refusé avec un message sur la note

AC-02.16 Given ma réservation est terminée et sans avis
         When  j'envoie un commentaire de plus de 1 000 caractères
         Then  l'avis est refusé avec un message sur le commentaire

AC-02.17 Given je suis sur le site, emprunteur d'une réservation terminée et sans avis
         When  je remplis et envoie le formulaire d'avis
         Then  la page confirme que mon avis est enregistré
         Vérification : recette manuelle (le frontend n'a pas de tests)

AC-02.18 Given je suis sur le site et je ne suis pas l'emprunteur de la réservation
         When  je consulte les réservations de l'annonce
         Then  aucun formulaire d'avis ne m'est proposé pour elle
         Vérification : recette manuelle (le frontend n'a pas de tests)

AC-02.19 Given je suis sur le site et ma réservation a déjà un avis
         When  je consulte l'annonce
         Then  aucun formulaire d'avis ne m'est proposé pour elle
         Vérification : recette manuelle (le frontend n'a pas de tests)

AC-02.20 Given une réservation terminée dont je suis à la fois l'emprunteur et le propriétaire
                du matériel
         When  je tente de laisser un avis
         Then  l'avis est refusé
```

### US-03 — Voir la note d'une annonce

En tant que visiteur ou emprunteur, je veux voir la note moyenne et le nombre d'avis d'une annonce
afin de décider si je réserve.

```text
AC-03.1  Given une annonce qui a plusieurs avis
         When  je la consulte
         Then  je vois la moyenne de leurs notes, arrondie à une décimale

AC-03.2  Given une annonce qui a plusieurs avis
         When  je la consulte
         Then  je vois le nombre d'avis

AC-03.3  Given une annonce sans aucun avis
         When  je la consulte
         Then  je vois qu'elle n'a pas encore d'avis, et aucune note ne lui est attribuée

AC-03.4  Given un visiteur non connecté
         When  il consulte une annonce qui a des avis
         Then  il voit la moyenne et le nombre d'avis

AC-03.5  Given un prêteur qui a des avis sur une autre de ses annonces
         When  je consulte une annonce
         Then  ces avis ne comptent ni dans sa moyenne ni dans son nombre d'avis

AC-03.6  Given un avis avec un commentaire
         When  quelqu'un consulte l'annonce, y compris le prêteur
         Then  le texte du commentaire n'apparaît pas

AC-03.7  Given une annonce qui n'existe pas
         When  je tente de la consulter
         Then  elle est signalée introuvable et aucune note n'est affichée
```

## 5. Hors périmètre

Ce que cette version ne fait **pas**, volontairement.

- Les avis du prêteur sur l'emprunteur.
- L'affichage du détail de chaque avis, avec son auteur et son commentaire.
- La réponse du prêteur à un avis.
- Les notifications.
- La modification et la suppression d'un avis.
- Un délai maximal pour laisser un avis.
- Le signalement et la modération.
- Le tri et le filtre des annonces par note.
- La page de profil du prêteur.
- La moyenne sur toutes les annonces d'un prêteur (V2).

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Nouvelle table des avis : lien vers la réservation avec contrainte `UNIQUE` (un seul avis), `CHECK` sur la note (1 à 5), commentaire facultatif, contraintes nommées. Nouvelle migration avec `downgrade`. Le statut `terminee` est déjà autorisé par la contrainte existante. |
| Modèle métier (règles, où elles sont vérifiées) | Clôture dans `ReservationService`. Nouveau service pour les avis (emprunteur, réservation terminée, pas de doublon). Forme des données (note, longueur, commentaire vide) dans les schémas Pydantic. Moyenne et nombre par annonce calculés à chaque consultation, sans valeur stockée. |
| API (routes, codes de statut) | Action dédiée pour clôturer une réservation ; créer un avis (201) ; exposer moyenne (une décimale) et nombre sur l'annonce, sans authentification. 401, 404, 403, 409 (statut incompatible, doublon), 422, dans l'ordre 404, 403, 409. La modification de réservation existante reste limitée à `annulee`. |
| Autorisation (qui a le droit de quoi) | Clôture : propriétaire du matériel seul (l'annulation, elle, reste ouverte aux deux). Avis : emprunteur de la réservation seul, et refusé s'il est aussi le propriétaire du matériel. Identité tirée du jeton. Lecture de la moyenne : publique. |
| Frontend (écrans, formulaires) | Page de l'annonce : moyenne et nombre d'avis, bouton « Clôturer », formulaire d'avis, messages de confirmation et d'erreur. Aujourd'hui, toute erreur 409 à l'annulation affiche « déjà annulée », ce qui sera faux pour une réservation terminée. |
| Prérequis absents de l'existant | Voir ci-dessous. |

**Prérequis absents de l'existant**

1. **Clôture d'un prêt** : le statut `terminee` est prévu (base, schéma, affichage) mais aucun code
   ne l'attribue. Sans clôture, aucun avis n'est possible.
2. **Identité de l'utilisateur dans le site** : le frontend sait seulement qu'un jeton existe, pas à
   qui il appartient. Il en a besoin pour ne proposer le bouton et le formulaire qu'à la bonne
   personne (l'API expose déjà l'utilisateur courant, le frontend ne l'appelle pas).
3. **Savoir si une réservation a déjà un avis** : cette information devra être fournie au site.
4. **Mesure de la métrique** : l'application n'a ni messagerie ni trace d'échanges. « N'avoir jamais
   échangé » est donc défini par l'absence de réservation antérieure entre les deux personnes.

### 6.2. Risques

- **Sécurité** : l'avis sur son propre matériel est refusé, mais un utilisateur peut encore gonfler
  sa note avec un second compte, puisqu'il clôture lui-même (risque connu). Un prêteur peut aussi
  ne pas clôturer un prêt qui s'est mal passé, ce qui empêche l'avis et biaise la moyenne vers le
  haut.
- **Clôture avant la date de début** : autorisée dans le MVP. Elle ouvre un avis sur un prêt qui
  n'a pas eu lieu (risque accepté).
- **Suppression d'annonce** : elle supprime en cascade les réservations, donc les avis. Un prêteur
  peut effacer une mauvaise note en recréant son annonce, alors qu'un avis ne peut pas être
  supprimé autrement. Risque accepté pour le MVP ; le refus de la suppression passe en V2.
- **Données existantes** : aucune annonce n'aura d'avis au départ. Les réservations passées restent
  « actives » tant qu'elles ne sont pas clôturées.
- **Performance** : faible, la moyenne ne porte que sur les avis d'une annonce. Indexer le chemin
  des avis vers l'annonce.

### 6.3. Taille estimée

**M** : une table et sa migration, deux actions nouvelles (clôture, avis), un calcul sur l'annonce,
et trois ajouts au site, dont la connaissance de l'utilisateur courant. Les nombreux cas de refus
pèsent surtout sur les tests.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Sur quoi porte la moyenne ? | La seule annonce | Toutes les annonces du prêteur | **Option A pour le MVP** : l'avis porte autant sur le matériel que sur le prêteur, et c'est plus simple à calculer et à tester. L'option B passe en V2. |
| Comment obtenir la moyenne ? | Calculée à chaque consultation | Stockée sur l'annonce et mise à jour à chaque avis | **Option A** : elle est toujours juste, il n'y a rien à synchroniser, et le calcul ne porte que sur les avis d'une annonce. |
| Comment clôturer via l'API ? | Étendre la modification de réservation existante à la valeur `terminee` | Action de clôture dédiée | **Option B** : la règle d'autorisation diffère de l'annulation (propriétaire seul), et une route par action est plus claire qu'un `if` sur la valeur du statut. |
| Que deviennent les avis si l'annonce est supprimée ? | Supprimés avec elle (cascade actuelle) | Suppression de l'annonce refusée s'il existe des avis | **Option A pour le MVP** : cascade actuelle conservée, le risque d'effacer une mauvaise note est accepté. L'option B passe en V2. |
| Le prêteur peut-il réserver et noter son propre matériel ? | Laisser possible | Refuser l'avis quand emprunteur et prêteur sont la même personne | **Option B** : ferme le cas le plus simple pour un petit coût. Le second compte reste un risque connu. |

## 8. MVP et itérations suivantes

- **MVP** : US-01 (clôturer), US-02 (laisser un avis), US-03 (moyenne et nombre sur l'annonce).
- **V2** : moyenne sur toutes les annonces du prêteur ; suppression d'une annonce refusée s'il existe
  des avis.
- **Plus tard / backlog** : détail des avis avec auteur, avis du prêteur sur l'emprunteur.

## 9. Questions ouvertes

- Enquête : combien de répondants, à quelle date, et combien de prêteurs ont exprimé le regret ?
- Quelle est la cible de la métrique ?
