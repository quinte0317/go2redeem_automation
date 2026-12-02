# Go2Redeem Automation — Bloque 1

## Objetivo

Este bloque separa el procesamiento de datos originales de la generación de datos sintéticos de prueba. El flujo normal ya no importa ni ejecuta `generator.py` ni `MockIntegrationClient`.

## Cambios

- `validator.py`: los registros inválidos no reservan email/documento para las comprobaciones posteriores; la comparación de email/documento dentro del archivo no distingue mayúsculas/minúsculas.
- `database.py`: incorpora migración versionada, tabla `original_records` y tabla `rejected_records`.
- `main.py`: guarda y exporta registros originales; genera un informe de rechazados por ejecución.
- `generator.py` y `mock_client.py`: se conservan para pruebas locales, pero no se ejecutan en el flujo principal.
- La tabla antigua `processed_records` no se borra ni se convierte en registros originales. Sus filas sintéticas permanecen como histórico heredado.

## Regla de duplicados en este bloque

1. Dentro de un archivo, el validador detecta emails y documentos repetidos.
2. Entre ejecuciones, SQLite omite filas idénticas en todos sus campos (hash SHA-256).
3. Un registro con cambios en cualquier campo se considera distinto. No se aplica una regla de unicidad por email/documento entre ejecuciones hasta confirmarla con la empresa.

## Instalación y ejecución en Windows

Desde la carpeta raíz del proyecto:

```powershell
py -m pip install -r requirements.txt
py -m unittest discover -s tests -v
py src/main.py
```

El archivo de entrada sigue configurado mediante `INPUT_FILE` y por defecto es `data/entrada.txt`.

## Salidas

- `output/registros_originales.csv`: histórico de registros originales guardados.
- `output/registros_rechazados_ejecucion_<ID>.csv`: rechazados de esa ejecución, sin sobrescribir informes anteriores.
- `data/automation.db`: ejecuciones, originales y rechazados.

## Base de datos anterior

Antes de aplicar este bloque en el proyecto de trabajo, cierra el programa y copia `data/automation.db` a una ubicación de respaldo. La inicialización no elimina las tablas anteriores; crea las nuevas tablas y registra la versión del esquema. Los registros sintéticos antiguos no pueden convertirse de forma fiable en datos originales.

## Alcance pendiente

Este bloque todavía lee `data/entrada.txt`. No automatiza el navegador ni descarga el archivo. Eso corresponde a los siguientes bloques, una vez que el procesamiento y la persistencia estén asentados.
