---
name: fiche-feature
description: >-
  Rédige la fiche d'une nouvelle fonctionnalité de GearShare dans
  docs/features/<nom>/fiche.md. À utiliser quand on demande de cadrer, spécifier,
  décrire, écrire la spec ou la PRD d'une feature, ou d'en définir les user
  stories et les critères d'acceptation, avant tout plan ou tout code. Ne sert
  ni à planifier l'implémentation ni à coder.
---

# Rédiger une fiche feature

## Procédure

1. Ne rédige rien tout de suite. Pose d'abord des questions, une série à la fois,
   et attends la réponse avant la série suivante :
   1. le problème, le signal qui le révèle, l'hypothèse et sa métrique ;
   2. les utilisateurs concernés et ce qu'ils cherchent ;
   3. les cas de refus ;
   4. ce qui est hors périmètre.
2. Lis le code concerné (modèles, services, routers, frontend) pour remplir
   l'évaluation technique. Signale explicitement tout prérequis absent de
   l'existant, dans la fiche et dans ta réponse.
3. Remplis docs/templates/fiche-feature.md, sans retirer de section, et écris le
   résultat dans docs/features/<nom>/fiche.md (<nom> court, en minuscules, avec
   des tirets). Si la fiche existe déjà, demande avant de la remplacer.
4. Termine en listant ce qu'il me reste à trancher.

## Règles

- Le problème est formulé sans solution. L'hypothèse a une métrique.
- Chaque user story a au moins un critère de refus.
- Les critères d'acceptation ne mentionnent ni route, ni code HTTP, ni table, ni
  nom de classe : ils décrivent ce qu'on observe de l'extérieur. La technique va
  dans la section « Évaluation technique ».
- Chaque critère a un identifiant (AC-01.1, AC-01.2…) et un seul comportement,
  pour qu'un test puisse le vérifier.
- Dans « Options et compromis », propose des options mais laisse la colonne
  « Décision et raison » vide : c'est à moi de trancher.
- N'invente ni réponse ni chiffre. Ce que je n'ai pas dit va dans « Questions
  ouvertes ».
- La fiche est écrite au statut « brouillon ». Ne la passe jamais à « validée »,
  même si je dis qu'elle me convient : c'est moi qui change le statut.
- Tu n'écris que la fiche : ni plan, ni code, ni migration.
