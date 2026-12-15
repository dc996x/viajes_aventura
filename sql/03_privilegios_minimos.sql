-- =====================================================================
-- OPCIONAL (recomendado en producción): usuario de la aplicación con
-- PRIVILEGIOS MÍNIMOS. Si alguien obtiene sus credenciales del .env, no
-- puede borrar tablas, crear objetos, eliminar usuarios ni alterar la
-- auditoría.
--
-- Ejecutar conectado como postgres a la base viajes_aventura:
--   psql -U postgres -d viajes_aventura -f sql/03_privilegios_minimos.sql
-- Luego, en el .env:  DB_USER=viajes_runtime  y  DB_PASSWORD=<la clave de abajo>
-- 'viajes_app' queda solo para administrar el esquema (crear tablas, migraciones).
-- =====================================================================

CREATE ROLE viajes_runtime LOGIN PASSWORD 'cambie_esta_clave_runtime';

GRANT CONNECT ON DATABASE viajes_aventura TO viajes_runtime;
GRANT USAGE ON SCHEMA public TO viajes_runtime;

-- Solo lo que la aplicación necesita, tabla por tabla
GRANT SELECT, INSERT, UPDATE         ON usuarios        TO viajes_runtime;  -- sin DELETE
GRANT SELECT, INSERT, UPDATE, DELETE ON destinos        TO viajes_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON paquetes        TO viajes_runtime;
GRANT SELECT, INSERT, DELETE         ON paquete_destino TO viajes_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON reservas        TO viajes_runtime;
GRANT SELECT, INSERT                 ON accesos         TO viajes_runtime;  -- auditoría inalterable
GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO viajes_runtime;

-- Nadie más que el dueño puede crear objetos en el esquema
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
