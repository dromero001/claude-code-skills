# csvtool

Estadísticas de una columna (número, mínimo, máximo, media) de un fichero CSV, desde la línea de órdenes.
Python 3.10+, solo la biblioteca estándar.

> 🇬🇧 [README.md](README.md)

## Uso

```console
$ python -m csvtool ventas.csv --column importe
count: 4
min: 3.5
max: 20.0
mean: 9.875
```

| Opción | Significado |
|---|---|
| `--column NOMBRE` | columna que se resume (obligatoria) |
| `--json` | escribe el resultado en JSON |
