# ratesync

Descarga los tipos de cambio cada hora.

> 🇬🇧 [README.md](README.md)

## Cómo se comporta

Si el servidor de tipos no contesta, ratesync espera y lo vuelve a intentar, hasta 3 veces (tras 1, 2 y 4
segundos), antes de saltarse esa hora.
