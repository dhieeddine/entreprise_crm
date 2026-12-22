-- Création des 4 bases de données logiques sur l'instance PostgreSQL unique.
-- Chaque microservice est strictement propriétaire de sa propre base.

CREATE DATABASE auth_db;
CREATE DATABASE customer_db;
CREATE DATABASE sales_db;
CREATE DATABASE notification_db;
