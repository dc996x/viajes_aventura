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
