# Staging: la copia de pruebas de la web

Staging es una segunda web en Render, con su propia base de datos llena de
alumnos inventados. Sirve para ver los cambios antes de que lleguen a los
alumnos. Despliega la rama `staging`; producción sigue desplegando `main`.

## Crear staging (una sola vez)

Antes de empezar tiene que existir la rama `staging` en GitHub.

### 1. Base de datos en Neon

1. En [Neon](https://console.neon.tech) crea un **proyecto nuevo** llamado
   `webclases-staging`. No uses una *branch* del proyecto actual: una branch
   lleva dentro los datos de los alumnos reales.
2. Abre **Connect** y copia la cadena que empieza por `postgresql://`.

### 2. Servicio en Render

1. En [Render](https://dashboard.render.com) crea un **Web Service** nuevo con
   el repositorio `webclases-rocedg`.
2. Rellena:

   | Campo | Valor |
   | --- | --- |
   | Name | `webclases-staging` |
   | Language | Python 3 |
   | Branch | `staging` |
   | Region | la misma que producción |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `python scripts/seed_staging.py --if-empty && gunicorn app:app` |
   | Instance Type | Free |

3. Añade estas cinco variables de entorno:

   | Variable | Valor |
   | --- | --- |
   | `APP_ENV` | `staging` |
   | `DATABASE_URL` | la cadena del paso 1 |
   | `SECRET_KEY` | un texto largo al azar. No copies la de producción. |
   | `STAGING_PASSWORD` | una contraseña que elijas, de 8 caracteres o más |
   | `PYTHON_VERSION` | `3.13.5` |

   `PYTHON_VERSION` hace falta: los servicios nuevos de Render usan Python 3.14
   y la versión de `psycopg2-binary` del proyecto no tiene instalador para 3.14.
4. Crea el servicio y espera al final del despliegue.

### 3. Comprobar

1. En **Logs** debe salir `Staging listo: 7 alumnos inventados...`.
2. Entra con `demo-profesor` y tu `STAGING_PASSWORD`.
3. En **Panel** solo debe haber alumnos que empiezan por `demo-`.

No copies ninguna variable de producción y no pongas `APP_ENV` en producción.

## Cuentas de prueba

Todas usan la contraseña `STAGING_PASSWORD`.

| Usuario | Para ver |
| --- | --- |
| `demo-profesor` | El panel del profesor. |
| `demo-ana` | Práctica constante, con casi todo bien. |
| `demo-bruno` | Muchos fallos en T0-T2. |
| `demo-carla` | Práctica de 2.º (T7-T16). Si 2.º no está en la rama, practica 1.º. |
| `demo-elena` | Una cuenta que acaba de empezar. |
| `demo-nuevo` | La web sin ningún dato. |
| `demo-david` | Una cuenta desactivada: no puede entrar. |
| `demo-pruebas` | La usan los tests automáticos. |

## Volver a crear los datos

Hazlo para deshacer lo que has tocado, para cambiar `STAGING_PASSWORD` o cuando
se añadan temas nuevos:

1. En los ajustes del servicio de Render, quita `--if-empty` del Start Command,
   guarda y despliega de nuevo.
2. Cuando termine, vuelve a poner `--if-empty`. Sin él, los datos se rehacen
   cada vez que la web se despierta.

Solo se borran las cuentas `demo-`. Las que crees a mano se quedan.

## Si algo falla

- **`Datos de prueba NO creados`** en los logs: el mensaje dice qué falta. Si
  dice que hay usuarios que no son de prueba, `DATABASE_URL` apunta a la base
  equivocada. El script no ha escrito nada y la web no arranca, a propósito.
- **Falla la instalación de `psycopg2-binary`**: falta `PYTHON_VERSION`.
- **Tarda un minuto en abrir**: el plan gratuito se duerme tras 15 minutos sin
  visitas. Las 750 horas gratuitas al mes se reparten entre todos los servicios
  gratuitos de la cuenta ([límites](https://render.com/docs/free)).

## Tests de navegador

`e2e/` abre la web con un Chromium real, como alumno y como profesor. Comprueba:

- las páginas principales, en ordenador y en móvil;
- todas las lecciones en el visor;
- respuestas correctas, incorrectas y raras, y el cambio de unidades;
- que en todos los ejercicios cargan las fórmulas y los dibujos.

GitHub los pasa solos en cada pull request (pestaña **Actions**). Al final de
cada ejecución, en **Artifacts**, están las capturas.

En tu ordenador:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-e2e.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m pytest e2e
```

Las capturas quedan en `tmp/e2e-screenshots/`. Los tests crean su propia base
temporal; no tocan la tuya.

Para pasarlos contra staging ya desplegado, con el mismo código que hay en la
rama `staging`:

```powershell
$env:E2E_BASE_URL = "https://webclases-staging.onrender.com"  # la dirección que dé Render
$env:STAGING_PASSWORD = "la contraseña de staging"
.\.venv\Scripts\python.exe -m pytest e2e
```

Los tests no juzgan si algo queda bonito o se explica bien: eso se mira en las
capturas o en staging.
