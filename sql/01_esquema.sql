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
