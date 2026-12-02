# Go2Redeem Automation — Bloque 2

## Objetivo

Este bloque añade el archivo histórico del TXT de entrada y registra su identidad en SQLite antes de procesarlo. El archivo se copia sin transformar a `data/archive/` y se calcula su SHA-256 por bloques.

## Cambios

- Nuevo `src/archive.py`: copia binaria, hash SHA-256 y comprobación de que el origen no cambió durante la lectura.
- `config.py`: nueva variable `ARCHIVE_DIRECTORY`, por defecto `data/archive`.
- `database.py`: migración versionada 2, tabla `source_files` y relación opcional desde `executions`.
- `main.py`: archiva el archivo configurado antes de leerlo; registra nombre, ruta, tamaño y hash; vincula la ejecución con el archivo.
- `.env.example` y `.gitignore` actualizados.

## Comportamiento

- Los archivos archivados se nombran por SHA-256 y extensión, por lo que repetir el mismo contenido no crea otra copia con la misma extensión.
- SQLite identifica contenido idéntico mediante SHA-256 y mantiene `times_seen`.
- Una ejecución nueva puede volver a procesar un archivo ya visto; los duplicados de registros siguen controlándose en `process_batch`.
- El archivo original de entrada no se mueve ni se modifica.

## Actualización

Haz una copia de seguridad de `data/automation.db` antes de instalar este bloque. La migración añade `source_files` y `executions.source_file_id`; no borra tablas ni filas existentes.

Añade a tu `.env` si quieres configurar otra ubicación:

```dotenv
ARCHIVE_DIRECTORY=data/archive
```

Si no añades esa variable, se utilizará `data/archive` automáticamente.

## Pruebas

```powershell
py -m unittest discover -s tests -v
```

Este bloque todavía no controla el navegador ni descarga el archivo. Archiva el TXT configurado en `INPUT_FILE`, preparando el mismo punto de entrada para el futuro descargador.
