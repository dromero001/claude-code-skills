# contacts-import

Importa un CSV de contactos (columnas `name` y `email`) a la lista de correo.

> 🇬🇧 [README.md](README.md)

## Uso

`python -m contacts_import contactos.csv`

## Problemas conocidos

- Los ficheros que Excel guarda como "CSV UTF-8" empiezan con una marca de orden de bytes (BOM); la
  importación falla con `KeyError: 'name'`. Solución: guardar el fichero otra vez como "CSV" normal o
  quitar la BOM.
- Los ficheros muy grandes (más de un millón de filas) se cargan enteros en memoria.
