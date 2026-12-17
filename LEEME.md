# Skills para Claude Code

**Un pequeño conjunto de skills de [Claude Code](https://code.claude.com) que uso en mis proyectos: uno que pregunta
antes de suponer, dos que mantienen honestos el alcance y el registro del uso de IA, y dos para revisar y limpiar
código.**

> 🇬🇧 **English:** [README.md](README.md)

Los skills están escritos en inglés (es el idioma en que Claude Code los lee mejor y el de la mayoría de proyectos),
pero funcionan igual aunque le hables en español.

| Skill | Qué hace | Cuándo usarlo |
|---|---|---|
| [`clarify-first`](skills/clarify-first/SKILL.md) | Te pregunta hasta resolver todos los puntos abiertos. No supone nada: cada punto acaba como **hecho** comprobado (con su fuente), **decisión** tuya o sigue **abierto** y bloquea el trabajo. Una pregunta cada vez, con su respuesta recomendada; no empieza hasta que confirmas el resumen. | Antes de cualquier tarea que no sea trivial, o para poner a prueba un plan |
| [`brief-scope`](skills/brief-scope/SKILL.md) | Clasifica cada cosa propuesta como requerida, acordada, implícita, fuera de alcance, esperable en el dominio o extra, y obliga a que cada línea de una propuesta cite su fuente. Los extras se nombran y se dejan fuera hasta que los apruebes; lo que cualquier usuario del dominio espera se pregunta, nunca se descarta en silencio. | Proyectos con enunciado o especificación, sobre todo cuando «que parezca de producción» tienta al agente a añadir cosas |
| [`prompt-log`](skills/prompt-log/SKILL.md) | Apunta cada mensaje que cambió el resultado en un fichero por sesión, en el momento en que ocurre, traducido con fidelidad. | Proyectos que deben documentar cómo se usó la IA (prácticas, pruebas técnicas, auditorías) |
| [`structural-review`](skills/structural-review/SKILL.md) | Revisión estricta de mantenibilidad en cuatro pasadas (qué sobra, dónde debe vivir cada pieza, contratos y fallos a medias, y el diseño de conjunto), con hallazgos localizados, alternativas concretas, un tope de detalles menores y un veredicto claro. | En cada revisión de código, junto a la de corrección |
| [`diff-cleanup`](skills/diff-cleanup/SKILL.md) | Quita el ruido que los asistentes de código dejan en una rama (comentarios que narran, comprobaciones de casos imposibles, logs olvidados, escapes de tipos, opciones muertas) sin cambiar el comportamiento, y lo comprueba con las pruebas. | Antes de un commit o una pull request |

## Subagentes revisores

Tres [subagentes](https://code.claude.com/docs/es/sub-agents), cada uno con **una** sola pregunta: un único revisor
al que se le pide mirarlo todo suele quedarse en el primer tipo de problema que encuentra. Solo leen y ejecutan
órdenes; nunca editan ficheros, y cada uno termina con `Verdict: APPROVED` o `Verdict: CHANGES REQUIRED`.

| Revisor | Pregunta que responde | Cuándo |
|---|---|---|
| [`functional-reviewer`](agents/functional-reviewer.md) | ¿Hace el cambio lo que piden el enunciado, la especificación y el plan, sin que falte nada ni sobre nada sin aprobar? | Tras cada tarea y sobre el plan entero |
| [`code-reviewer`](agents/code-reviewer.md) | ¿Es el código mantenible (con `structural-review`) y correcto, y respeta los límites de la arquitectura? | Tras cada tarea y sobre el plan entero |
| [`risk-reviewer`](agents/risk-reviewer.md) | ¿Qué puede fallar en producción: seguridad, pérdida de datos, fallos silenciosos, cambios a medias, concurrencia, resiliencia? | Sobre el plan entero, antes de publicar |

La revisión funcional y la de código van tras cada tarea porque sus problemas son locales y salen más baratos de
arreglar pronto; la de riesgos va sobre el plan entero porque los riesgos de producción suelen estar *entre* tareas.

## Instalar

**Como plugin** (todos los skills, siempre actualizados):

```
/plugin marketplace add dromero001/claude-code-skills
/plugin install david-skills@dromero001-skills
```

**Un skill a mano:** copia su carpeta en `~/.claude/skills/` (para todos tus proyectos) o en `.claude/skills/` de un
proyecto (solo para ese), por ejemplo:

```
git clone https://github.com/dromero001/claude-code-skills
cp -r claude-code-skills/skills/clarify-first ~/.claude/skills/
```

Claude Code carga un skill por su `description` cuando la situación encaja, o puedes pedírselo por su nombre
(«usa clarify-first»).

## Cómo están escritos

- **Un trabajo por skill**, con el momento de usarlo en la `description` para que el agente lo cargue cuando toca.
- **Reglas comprobables antes que consejos:** estados posibles de cada punto, un formato de salida obligatorio,
  umbrales y frases de alarma que avisan de que se va a romper la regla.
- **Sin atarse a un proyecto:** `brief-scope` y `prompt-log` nacieron en una prueba técnica (un agregador de búsqueda
  de vuelos), donde mantuvieron honestos el alcance y el registro de la IA con la fecha de entrega encima; estas
  versiones quitan todo lo propio de aquel proyecto.

## Licencia

[MIT](LICENSE) © 2026 David Romero. Claude y Claude Code son productos de Anthropic; este proyecto personal no tiene
relación con Anthropic.

## Autor

**David Romero** — [github.com/dromero001](https://github.com/dromero001)
