-- Exécuté par l'image postgres au premier démarrage seulement (volume vide).
-- Crée la base utilisée par pytest (TEST_DATABASE_URL), séparée de la base de développement.
CREATE DATABASE gearshare_test;
