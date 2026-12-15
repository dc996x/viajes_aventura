-- =====================================================================
-- INSTALACIÓN DESDE pgAdmin: esquema + datos de prueba en un solo archivo.
-- (Equivale a ejecutar 01_esquema.sql y 02_datos_prueba.sql; se genera a
--  partir de ellos, no lo edite a mano.)
--
-- 1. En pgAdmin, clic derecho en la base viajes_aventura > Query Tool
-- 2. Botón "Open File" (carpeta) > elegir este archivo
-- 3. Ejecutar con F5
-- =====================================================================

-- Las tablas quedan a nombre del usuario de la aplicación, aunque se
-- ejecute conectado como postgres
SET ROLE viajes_app;

-- =====================================================================
-- Sistema Viajes Aventura - Esquema de base de datos (PostgreSQL 14+)
-- Crea las 5 tablas del sistema con sus claves y restricciones.
-- Ejecutar con:  psql -U <usuario> -d viajes_aventura -f sql/01_esquema.sql
-- =====================================================================

-- El archivo está en UTF-8 (tildes y eñes); en Windows la consola usa otra codificación.
SET client_encoding = 'UTF8';

DROP TABLE IF EXISTS accesos CASCADE;
DROP TABLE IF EXISTS reservas CASCADE;
DROP TABLE IF EXISTS paquete_destino CASCADE;
DROP TABLE IF EXISTS paquetes CASCADE;
DROP TABLE IF EXISTS destinos CASCADE;
DROP TABLE IF EXISTS usuarios CASCADE;

-- Usuarios del sistema (clientes y administradores). RF-01, RF-03, RF-05
CREATE TABLE usuarios (
    id             SERIAL       PRIMARY KEY,
    nombre         VARCHAR(100) NOT NULL,
    rut            VARCHAR(12)  NOT NULL UNIQUE,
    email          VARCHAR(120) NOT NULL UNIQUE,
    telefono       VARCHAR(20),
    password_hash  VARCHAR(255) NOT NULL,          -- hash bcrypt (60 car.), nunca la clave (RNF-01);
                                                   -- 255 deja espacio si se cambia de algoritmo
    rol            VARCHAR(15)  NOT NULL
                   CHECK (rol IN ('CLIENTE', 'ADMINISTRADOR')),
    creado_en      TIMESTAMP    NOT NULL DEFAULT NOW()
);

-- Destinos turísticos. RF-06 a RF-10
CREATE TABLE destinos (
    id           SERIAL         PRIMARY KEY,
    nombre       VARCHAR(100)   NOT NULL,
    pais         VARCHAR(60)    NOT NULL,
    ciudad       VARCHAR(60)    NOT NULL,
    descripcion  TEXT           NOT NULL DEFAULT '',
    costo_base   NUMERIC(12, 2) NOT NULL CHECK (costo_base > 0)
);

-- Paquetes turísticos. RF-11 a RF-16
CREATE TABLE paquetes (
    id                SERIAL        PRIMARY KEY,
    nombre            VARCHAR(100)  NOT NULL,
    fecha_inicio      DATE          NOT NULL,
    fecha_fin         DATE          NOT NULL,
    cupos_totales     INTEGER       NOT NULL CHECK (cupos_totales > 0),
    cupos_reservados  INTEGER       NOT NULL DEFAULT 0,
    cargo_agencia     NUMERIC(5, 2) NOT NULL DEFAULT 10
                      CHECK (cargo_agencia BETWEEN 0 AND 100),
    CONSTRAINT chk_fechas CHECK (fecha_fin >= fecha_inicio),
    -- La base de datos impide sobrevender aunque falle la aplicación (RNF-07)
    CONSTRAINT chk_cupos  CHECK (cupos_reservados BETWEEN 0 AND cupos_totales)
);

-- Relación muchos a muchos paquete <-> destino (agregación del diagrama de clases)
CREATE TABLE paquete_destino (
    paquete_id  INTEGER NOT NULL REFERENCES paquetes(id) ON DELETE CASCADE,
    destino_id  INTEGER NOT NULL REFERENCES destinos(id) ON DELETE CASCADE,
    PRIMARY KEY (paquete_id, destino_id)
);

-- Reservas de clientes. RF-17 a RF-22
CREATE TABLE reservas (
    id          SERIAL         PRIMARY KEY,
    cliente_id  INTEGER        NOT NULL REFERENCES usuarios(id) ON DELETE RESTRICT,
    paquete_id  INTEGER        NOT NULL REFERENCES paquetes(id) ON DELETE RESTRICT,
    fecha       TIMESTAMP      NOT NULL DEFAULT NOW(),
    personas    INTEGER        NOT NULL CHECK (personas > 0),
    total       NUMERIC(12, 2) NOT NULL CHECK (total >= 0),  -- precio congelado al reservar
    estado      VARCHAR(12)    NOT NULL DEFAULT 'CONFIRMADA'
                CHECK (estado IN ('CONFIRMADA', 'CANCELADA'))
);

-- Auditoría de accesos: cada intento de inicio de sesión (nunca la contraseña).
-- Permite el bloqueo persistente por intentos fallidos y detectar ataques.
CREATE TABLE accesos (
    id      BIGSERIAL    PRIMARY KEY,
    email   VARCHAR(120) NOT NULL,
    exito   BOOLEAN      NOT NULL,
    motivo  VARCHAR(30)  NOT NULL,
    fecha   TIMESTAMP    NOT NULL DEFAULT NOW()
);

-- Índices para las consultas frecuentes (RNF-09)
CREATE INDEX idx_accesos_email_fecha ON accesos(email, fecha DESC);
CREATE INDEX idx_reservas_cliente ON reservas(cliente_id);
CREATE INDEX idx_reservas_paquete ON reservas(paquete_id);
CREATE INDEX idx_paquete_destino_destino ON paquete_destino(destino_id);

-- =====================================================================
-- Datos de prueba: destinos y paquetes de ejemplo.
-- Los usuarios NO se cargan aquí porque sus contraseñas deben quedar en
-- hash bcrypt: usar  python scripts/crear_admin.py  y la pantalla de registro.
-- =====================================================================

-- El archivo está en UTF-8 (tildes y eñes); en Windows la consola usa otra codificación.
SET client_encoding = 'UTF8';

INSERT INTO destinos (nombre, pais, ciudad, descripcion, costo_base) VALUES
  ('Torres del Paine',     'Chile',     'Puerto Natales',          'Trekking y glaciares en la Patagonia.',     180000),
  ('San Pedro de Atacama', 'Chile',     'San Pedro de Atacama',    'Desierto, géiseres y observación de estrellas.', 150000),
  ('Isla de Pascua',       'Chile',     'Hanga Roa',               'Moáis y cultura Rapa Nui.',                 420000),
  ('Cusco y Machu Picchu', 'Perú',      'Cusco',                   'Ciudad inca y santuario histórico.',        260000),
  ('Bariloche',            'Argentina', 'San Carlos de Bariloche', 'Lagos, montaña y chocolate.',               230000),
  ('Cartagena de Indias',  'Colombia',  'Cartagena',               'Ciudad amurallada y playas del Caribe.',    310000);

INSERT INTO paquetes (nombre, fecha_inicio, fecha_fin, cupos_totales, cargo_agencia) VALUES
  ('Patagonia Total', '2027-01-10', '2027-01-20', 20, 12),
  ('Norte Mágico',    '2027-02-05', '2027-02-10', 15, 10),
  ('Ruta Andina',     '2027-03-01', '2027-03-12', 12, 15);

INSERT INTO paquete_destino (paquete_id, destino_id) VALUES
  (1, 1), (1, 5),     -- Patagonia Total: Torres del Paine + Bariloche
  (2, 2),             -- Norte Mágico: San Pedro de Atacama
  (3, 2), (3, 4);     -- Ruta Andina: San Pedro de Atacama + Cusco

RESET ROLE;
