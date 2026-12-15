# Viajes Aventura – Sistema de gestión para agencia de viajes

Aplicación de escritorio en **Python + Tkinter + PostgreSQL** que gestiona destinos turísticos,
paquetes y reservas de clientes, con acceso seguro por roles.

Evaluación Unidad 4 – Programación Orientada a Objetos (INACAP).
Equipo: David Colman y Benjamín Iglesias.

---

## Funcionalidades

### El administrador puede

- Registrar, modificar, eliminar, listar y buscar **destinos**.
- Crear **paquetes** con varios destinos, fechas y cupos.
- Ver el costo de cada paquete, que se calcula automáticamente.
- Consultar todas las **reservas** y filtrarlas por cliente.
- Revisar la auditoría de accesos en la pestaña **Seguridad**.
- Cambiar su contraseña.

### El cliente puede

- Crear su propia cuenta.
- Ver los paquetes vigentes que aún tienen cupos disponibles.
- Reservar un paquete indicando la cantidad de personas.
- Consultar su historial de reservas.
- Cancelar una reserva, lo que libera sus cupos.
- Cambiar su contraseña.

### Cómo se calculan los montos

- **Costo de un paquete** = suma del costo base de sus destinos × (1 + cargo de la agencia %).
- **Total de una reserva** = costo del paquete × cantidad de personas.
  Este total queda fijo al momento de reservar.

---

## 1. Requisitos

Necesita tener instalados dos programas:

**Python 3.10 o superior**

- En Windows, durante la instalación marque la casilla **"Add Python to PATH"**.
- Tkinter (la librería de ventanas) ya viene incluida en Windows.
- En Linux, instale Tkinter aparte con: `sudo apt install python3-tk`

**PostgreSQL 14 o superior**

- El instalador para Windows incluye **pgAdmin** (herramienta gráfica) y la consola
  **SQL Shell (psql)**. Ambas se usan más adelante.

---

## 2. Instalación

### Paso 1 – Crear la base de datos y su usuario

Abra **pgAdmin** (o **SQL Shell (psql)**) conectado como `postgres`, abra la herramienta de
consultas sobre la base `postgres` y ejecute (cambie la clave por una propia):

```sql
CREATE ROLE viajes_app LOGIN PASSWORD 'elija_una_clave';
CREATE DATABASE viajes_aventura OWNER viajes_app;
```

### Paso 2 – Instalar las librerías de Python

Descomprima el proyecto, abra una terminal en su carpeta y ejecute:

```bash
python -m venv venv
venv\Scripts\activate          # Windows   (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
```
Sabrá que el entorno quedó activado porque la línea de comandos empieza con `(venv)`.

> **Si PowerShell muestra "la ejecución de scripts está deshabilitada en este sistema"**,
> permita los scripts solo para esa ventana (no cambia nada permanente) y vuelva a activar:
>
> ```powershell
> Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
> .\venv\Scripts\Activate.ps1
> ```
>
> Al cerrar PowerShell la política vuelve a su valor original, así que deberá repetirlo
> cada vez que abra una ventana nueva.

Se instalan `psycopg2-binary` (conexión a PostgreSQL), `bcrypt` (contraseñas) y `python-dotenv`
(configuración).

### Paso 3 – Configurar la conexión

Copie el archivo `.env.example` con el nombre `.env` y escriba la clave del paso 1:

```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=viajes_aventura
DB_USER=viajes_app
DB_PASSWORD=elija_una_clave
DB_SSLMODE=prefer
```

El archivo `.env` contiene credenciales: no se comparte ni se sube a un repositorio
(`.gitignore` ya lo excluye).

### Paso 4 – Crear las tablas y cargar los datos de ejemplo

Elija **una** de las dos opciones. Ambas crean las 6 tablas y cargan 6 destinos y 3 paquetes.

**Opción A – pgAdmin (más simple en Windows)**

1. En pgAdmin, clic derecho en la base **viajes_aventura** › **Query Tool**.
2. Botón **Open File** (ícono de carpeta) › elija `sql/instalar_pgadmin.sql`.
3. Ejecute con **F5**.

**Opción B – consola psql**

```bash
psql -U viajes_app -d viajes_aventura -f sql/01_esquema.sql
psql -U viajes_app -d viajes_aventura -f sql/02_datos_prueba.sql
```

> En Windows, si `psql` no se reconoce, use la ruta completa, por ejemplo
> `"C:\Program Files\PostgreSQL\16\bin\psql.exe"`, o use la opción A.

### Paso 5 – Usuario con privilegios mínimos (opcional, recomendado)

Crea el usuario `viajes_runtime`, que solo puede leer y escribir lo que la aplicación necesita:
no puede borrar tablas, eliminar usuarios ni modificar la auditoría. Si alguien obtuviera el
`.env`, el daño posible queda limitado.

1. Abra `sql/03_privilegios_minimos.sql` y reemplace `cambie_esta_clave_runtime` por una clave propia.
2. Ejecútelo conectado como `postgres` **a la base viajes_aventura** (pgAdmin: Query Tool sobre
   viajes_aventura; o `psql -U postgres -d viajes_aventura -f sql/03_privilegios_minimos.sql`).
3. En el `.env`, cambie `DB_USER=viajes_runtime` y `DB_PASSWORD=<la clave del punto 1>`.

Si omite este paso, la aplicación funciona igual con `viajes_app`.

### Paso 6 – Crear el administrador

```bash
python scripts/crear_admin.py
```

Pide nombre, RUT, email y contraseña (la contraseña no se muestra al escribirla).

---

## 3. Uso

```bash
python main.py
```

**Administrador:** ingrese con la cuenta del paso 6.

1. **Destinos:** complete el formulario y pulse *Guardar*. Para editar o eliminar, seleccione
   una fila de la tabla.
2. **Paquetes:** complete nombre, fechas (DD-MM-AAAA), cupos y cargo, y elija los destinos con
   **Ctrl + clic**. El costo por persona se calcula mientras completa el formulario.
3. **Reservas:** lista de todas las reservas, con filtro por nombre, RUT o email del cliente.
4. **Seguridad:** últimos 200 intentos de inicio de sesión, correctos y fallidos.

**Cliente:** en la pantalla de inicio pulse *"¿No tiene cuenta? Regístrese"*.

1. **Paquetes disponibles:** seleccione un paquete, indique las personas y pulse *Reservar*.
2. **Mis reservas:** historial con estado y total; permite cancelar una reserva confirmada.

**Contraseñas:** mínimo 8 caracteres con letras y números. Se rechazan las contraseñas comunes
(como `Clave123` o `Password1`) y las que contienen su nombre, email o RUT.
Ejemplo válido: `Cordillera.42`.

**Reglas de acceso:**
- Tras 5 intentos fallidos, el email queda bloqueado 5 minutos.
- La sesión se cierra tras 15 minutos sin actividad.
- Cada usuario puede cambiar su clave con el botón **Cambiar contraseña**.

---

## 4. Seguridad implementada

### Contraseñas y acceso

- **Almacenamiento de contraseñas:** solo se guarda el hash **bcrypt** (costo 12, salt único),
  nunca la contraseña. Los hashes antiguos de menor costo se refuerzan automáticamente al
  iniciar sesión.
- **Política de claves:** entre 8 y 72 bytes, con letras y números, sin claves comunes ni datos
  personales.
- **Fuerza bruta:** tras 5 intentos fallidos en 15 minutos, el acceso se bloquea por 5 minutos.
  El bloqueo se guarda en la base, así que se mantiene aunque se reinicie el programa.
- **Enumeración de cuentas:** si el email no existe o si la clave es incorrecta, la respuesta es
  la misma (mensaje, tiempo de espera y bloqueo). Así no se puede averiguar qué emails están
  registrados.
- **Sesión:** expira tras 15 minutos de inactividad. Cada operación revisa en la capa de
  servicios que la sesión siga activa y que el usuario tenga permiso.

### Base de datos

- **Inyección SQL:** todas las consultas son SQL fijo con parámetros `%s`.
- **Credenciales:** están en el archivo `.env`, fuera del código. La conexión usa TLS si el
  servidor lo ofrece (para un servidor en red, use `DB_SSLMODE=require`).
- **Integridad de los datos:** las transacciones usan `SELECT ... FOR UPDATE` y restricciones
  `CHECK`, `UNIQUE` y claves foráneas, por lo que no se pueden vender más cupos de los que hay.

### Registro y errores

- **Auditoría:** la tabla `accesos` registra cada intento de inicio de sesión (nunca la
  contraseña). Con el usuario `viajes_runtime` esa tabla no se puede modificar.
- **Errores:** el usuario ve un mensaje claro con un código; el detalle técnico queda en
  `logs/app.log`.

---

## 5. Pruebas automáticas

```bash
python -m unittest discover -s tests -t . -v
```

- `test_modelo.py`, `test_validador.py`, `test_servicios.py`: no necesitan base de datos.
  Tardan unos segundos porque bcrypt es lento a propósito (así frena los ataques).
- `test_integracion_bd.py`: prueba contra PostgreSQL real. Usa una base **aparte**, que se borra
  en cada ejecución. Si no está configurada, estas pruebas se omiten. Para activarlas:

```sql
CREATE DATABASE viajes_test OWNER viajes_app;
```

y agregue al `.env` la línea `DB_NAME_TEST=viajes_test`. Las pruebas de integración necesitan
crear tablas, así que ejecútelas con `DB_USER=viajes_app`.

---

## 6. Estructura del proyecto (arquitectura en capas)

```
viajes_aventura/
├── main.py                       Punto de entrada
├── requirements.txt              Librerías de Python
├── .env.example                  Plantilla de configuración
├── app/
│   ├── config.py                 Lectura del .env
│   ├── registro_eventos.py       Log técnico de errores (logs/app.log)
│   ├── modelo/                   Clases del dominio
│   │   ├── usuario.py            Usuario (abstracta), Cliente, Administrador
│   │   ├── destino.py            Destino
│   │   ├── paquete_turistico.py  PaqueteTuristico: costo y cupos
│   │   └── reserva.py            Reserva, EstadoReserva
│   ├── dao/                      Acceso a datos: único lugar con SQL
│   │   ├── conexion_bd.py        ConexionBD (Singleton) y transacciones
│   │   ├── base_dao.py           BaseDAO (abstracta)
│   │   ├── acceso_dao.py         Auditoría de accesos y bloqueo
│   │   └── *_dao.py              UsuarioDAO, DestinoDAO, PaqueteDAO, ReservaDAO
│   ├── servicios/                Reglas de negocio, permisos y validación
│   │   ├── auth_service.py       Registro, login, sesión y cambio de contraseña
│   │   ├── validador.py          RUT (módulo 11), email, contraseñas, montos, fechas
│   │   └── *_service.py          Destinos, paquetes y reservas
│   └── vista/                    Interfaz Tkinter (solo llama a servicios)
├── sql/
│   ├── 01_esquema.sql            Tablas, restricciones e índices
│   ├── 02_datos_prueba.sql       Destinos y paquetes de ejemplo
│   ├── 03_privilegios_minimos.sql  Usuario viajes_runtime (opcional)
│   └── instalar_pgadmin.sql      01 + 02 en un solo archivo, para pgAdmin
├── scripts/crear_admin.py        Alta del administrador
└── tests/                        Pruebas unitarias y de integración
```

---

## 7. Solución de problemas

Busque el mensaje que aparece en pantalla y siga la solución indicada.

### Durante la instalación

**`python` no se reconoce (Windows)**
- Causa: Python no quedó agregado al PATH.
- Solución: reinstale Python marcando "Add Python to PATH", o escriba `py` en lugar de `python`.

**`ModuleNotFoundError: psycopg2` o `bcrypt`**
- Causa: no se instalaron las librerías, o el entorno virtual no está activado.
- Solución: active el entorno y ejecute `pip install -r requirements.txt` (paso 2).

**`ModuleNotFoundError: tkinter` (Linux)**
- Solución: ejecute `sudo apt install python3-tk`.

**"permission denied" al ejecutar el paso 4**
- Causa: las tablas se intentaron crear con un usuario que no es dueño de la base.
- Solución: créelas conectado como `viajes_app`.

**"role viajes_runtime already exists" en el paso 5**
- Causa: el usuario ya fue creado antes.
- Solución: no hace falta hacer nada; puede continuar.

### Al iniciar el programa

**"Faltan variables en el archivo .env"**
- Causa: no existe el archivo `.env`.
- Solución: cree `.env` copiando `.env.example` (paso 3).

**"No se pudo conectar a la base de datos"**
- Causa: PostgreSQL está detenido, o el usuario o la clave del `.env` son incorrectos.
- Solución: inicie PostgreSQL y revise los datos del `.env`.

### Durante el uso

**"El acceso con este email está bloqueado"**
- Causa: hubo 5 intentos fallidos de inicio de sesión.
- Solución: espere 5 minutos y vuelva a intentarlo.

**"Error de datos … código XXXXXXXX"**
- Solución: busque ese código en `logs/app.log` para ver el detalle técnico del error.
