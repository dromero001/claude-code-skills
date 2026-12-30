# Kit de desarrollo para Claude Code

**Skills y subagentes revisores para hacer software de cualquier tipo con [Claude Code](https://code.claude.com),
ordenados por fases del trabajo: decidir qué construir, planificarlo, construirlo con pruebas primero, demostrar que
funciona y revisarlo antes de integrarlo.**

> 🇬🇧 **English:** [README.md](README.md)

Los skills están escritos en inglés (es el idioma en que Claude Code los lee mejor y el de la mayoría de proyectos),
pero funcionan igual aunque le hables en español.

## Qué incluye

Todas las skills se han medido con y sin ella. **La mayoría aporta poco a los modelos grandes**, así que el repositorio está
ordenado por lo que dicen los números, no por el orden en que se escribieron:

- **[Recomendadas](#recomendadas)**: cinco skills que dan al agente algo que no tiene.
- **[Herramienta](#la-herramienta-skill-evals)**: `skill-evals`, el programa con el que se midieron todas.
- **[Experimentales](#experimentales)**: las otras trece, cada una con su F1 al lado. Sirven sobre todo con un modelo pequeño, o si
  quieres el hábito por escrito más que la precisión.
- **[Servidores MCP y CI](#servidores-mcp-y-ci)**: CodeGraph, `project-knowledge` y `pr-review`.

## Recomendadas

F1 sin → con la skill:

| Skill | Qué le da al agente | Haiku | Sonnet | Opus |
|---|---|---|---|---|
| [`brief-scope`](skills/brief-scope/SKILL.md) | Un criterio que no puede adivinar: qué extras necesitan tu visto bueno, y que cada línea de una propuesta cite su fuente | 0,76 → 0,91 | 0,65 → 0,79 | 0,81 → **0,96** |
| [`context-budget`](skills/context-budget/README.md) | Un programa que mide en qué se van los tokens | 0,71 → 0,95 | 0,69 → 1,00 | 0,76 → **0,91**, a una quinta parte del coste |
| [`cold-case-review`](skills/cold-case-review/README.md) | Un programa que rechaza las citas inventadas, y la diferencia entre un motivo escrito y una suposición | 0,68 → **0,90** | 0,68 → **0,81** | 0,93 → 0,95 |
| [`session-coordination`](skills/session-coordination/README.md) | Reservas, tablero de tareas y notas compartidas entre sesiones (`coord.py`) | 0,92 → 1,00 | 0,92 → 0,95 | 0,92 → 1,00 |
| [`hexagonal-check`](skills/hexagonal-check/README.md) | Un analizador de dependencias para cinco lenguajes que hace fallar la CI | 0,87 → 0,86 | 0,80 → 1,00 | 0,97 → 0,99 |

**Con el modelo más fuerte, solo las dos primeras marcan una diferencia clara.** `cold-case-review` la marca con Sonnet y Haiku; Opus ya resuelve bien solo sus casos,
y [un primer conjunto más fácil](skills/skill-evals/evals/cold-case-review/PLAN.md) no mostró mejora con ninguno de los dos que lo probaron. Las dos últimas están aquí por el programa que
traen, no por su F1: con Opus, la mejora de `session-coordination` sale de un solo caso discutible y la de
`hexagonal-check` está dentro del ruido. `brief-scope` se corrigió después de haber leído sus casos, así que su cifra puede estar algo
inflada. Haiku probó `hexagonal-check` antes de la mejora de `tune.py`.

### Qué hace cada una

| Skill | Qué hace |
|---|---|
| [`brief-scope`](skills/brief-scope/SKILL.md) | Clasifica cada cosa propuesta como requerida, acordada, implícita, fuera de alcance, esperable en el dominio o extra, y obliga a que cada línea de una propuesta cite su fuente. Los extras se nombran y se dejan fuera hasta que los apruebes; lo que cualquier usuario del dominio espera se pregunta, nunca se descarta en silencio. |
| [`context-budget`](skills/context-budget/README.md) | Mide en qué se van los tokens de Claude Code: lo que carga cada sesión (CLAUDE.md, índice de memoria, skills, MCP diferido o completo) y lo que muestran las transcripciones (caché reescrita tras pausas, resultados gigantes, relecturas, gasto de subagentes); propone cambios ordenados por ahorro y nunca toca la configuración sin preguntar. Medido: con Sonnet, falsas alarmas de 0,6 a 0 por caso y F1 de 0,69 a 1,00 a una quinta parte del coste. |
| [`cold-case-review`](skills/cold-case-review/README.md) | Investiga una pull request, una merge request o una aplicación entera y escribe un expediente para sus **revisores humanos**, en un PDF corto y en Markdown: las decisiones con las líneas donde se ven, si su motivo está documentado, se deduce o no consta, los desvíos respecto al diseño o al ticket, los riesgos y las preguntas para el autor. No da veredicto. `cold_case.py` lee el código del commit y rechaza las citas que no están en su fuente. [Más detalles →](skills/cold-case-review/README.md) |
| [`session-coordination`](skills/session-coordination/README.md) | Permite que varias sesiones de Claude Code (u otros agentes) compartan un equipo sin pisarse: mirar quién más trabaja al llegar, **reservar** los recursos compartidos antes de tocarlos (una zona del repositorio, el reinicio de un servicio, un fichero compartido, las migraciones) con reservas que caducan solas, repartir el trabajo en un **tablero** donde cada tarea la coge una sola sesión, **avisar** antes de algo que afecta a otras y dejar notas de **traspaso**. Trae `coord.py` (Python estándar, Windows/Mac/Linux, exclusivo con concurrencia: ocho procesos compitiendo, un ganador). [Más detalles →](skills/session-coordination/README.md) |
| [`hexagonal-check`](skills/hexagonal-check/README.md) | Comprueba que un proyecto «hexagonal» (puertos y adaptadores) lo es de verdad: las dependencias apuntan hacia dentro, el dominio no usa frameworks ni E/S, los puertos los declara el núcleo, los adaptadores no se llaman entre sí y nada cruza los límites (entidades, DTO, anotaciones de framework, relojes estáticos). Trae un **analizador de dependencias para Java, Kotlin, TypeScript/JavaScript, Python y C#** (solo Python estándar, hallazgos con fichero y línea, falla en CI), un informe ordenado con veredicto y un test de arquitectura (ArchUnit, Konsist, dependency-cruiser, import-linter, NetArchTest) para que las reglas no se vuelvan a romper. [Más detalles →](skills/hexagonal-check/README.md) |

## La herramienta: skill-evals

| Skill | Qué hace |
|---|---|
| [`skill-evals`](skills/skill-evals/README.md) | Mide si una skill ayuda de verdad: ejecuta un agente sobre casos con respuesta conocida, **con y sin la skill**, en copias desechables sin nada instalado, y puntúa recall, precisión, F1, falsos positivos, coste, tokens y tiempo (media ± dispersión). `tune.py` propone una mejora a partir de los fallos, la vuelve a medir con casos que no ha visto y solo la acepta si mejora sin regresiones. Con la mejora aceptada, `hexagonal-check` pasó de 0,71 a **1,00** de precisión (cero falsos positivos en 20 ejecuciones). `structural-review` (10 casos, Sonnet y Haiku) está en el techo: sin la skill ambos modelos ya encuentran casi todos los problemas sembrados (Sonnet F1 0,90 → 0,94; Haiku 0,89 → 0,92, diferencias del tamaño de la dispersión); lo que mejora es el veredicto. |

## Experimentales

Funcionan y se mantienen, pero las medidas no justifican recomendarlas a todo el mundo. F1 sin → con la skill; «—» es sin medir.

### Antes de escribir código

| Skill | Qué hace | F1 Sonnet | F1 Haiku |
|---|---|---|---|
| [`clarify-first`](skills/clarify-first/SKILL.md) | Te pregunta hasta resolver todos los puntos abiertos. No supone nada: cada punto acaba como **hecho** comprobado (con su fuente), **decisión** tuya o sigue **abierto** y bloquea el trabajo. Una pregunta cada vez, con su respuesta recomendada; no empieza hasta que confirmas el resumen, y las dudas que surgen durante el trabajo se preguntan, no se adivinan. | 0,92 → 1,00 | 0,81 → 0,78 |
| [`domain-glossary`](skills/domain-glossary/SKILL.md) | Mantiene en un glosario una sola palabra acordada para cada concepto del dominio (qué significa, qué no es, qué palabras evitar y dónde vive en el código), te pregunta por cada sinónimo, ambigüedad o palabra vaga en lugar de decidirlo, y comprueba que el código y la documentación nuevos lo respetan. | 1,00 → 0,96 | 0,86 → 0,96 |
| [`task-plan`](skills/task-plan/SKILL.md) | Convierte el trabajo acordado en un plan escrito de tareas pequeñas, cada una con sus pruebas, una orden que demuestra que está hecha y sus dependencias. | 0,74 → 0,69 | 0,57 → 0,74 |

### Mientras se construye

| Skill | Qué hace | F1 Sonnet | F1 Haiku |
|---|---|---|---|
| [`test-first`](skills/test-first/SKILL.md) | Un comportamiento cada vez: prueba que falla, verla fallar por el motivo correcto, el mínimo código para que pase, ordenar. Los fallos empiezan como una prueba que falla. | 0,97 → 0,97 | 0,87 → 0,91 |
| [`root-cause-debugging`](skills/root-cause-debugging/SKILL.md) | Reproducir, acotar, comprobar una hipótesis escrita cada vez y después arreglar la causa; nunca un segundo arreglo a ciegas. | 1,00 → 1,00 | 1,00 → 1,00 |
| [`prove-it-works`](skills/prove-it-works/SKILL.md) | Nada de «hecho», «arreglado» o «debería funcionar» sin ejecutar la comprobación en ese momento y enseñar su salida; lo que no se pudo comprobar se dice claramente. | 1,00 → 1,00 | 0,92 → 0,92 |
| [`progress-report`](skills/progress-report/SKILL.md) | Un informe diario en el repositorio (hecho, pruebas, decisiones, pendiente, siguiente paso) para que una sesión cortada u otra persona sigan justo donde se quedó. | 0,98 → 1,00 | 0,71 → 0,83 |
| [`prompt-log`](skills/prompt-log/SKILL.md) | Para proyectos que deben documentar el uso de IA: apunta cada mensaje que cambió el resultado, en el momento en que ocurre, traducido con fidelidad. | 1,00 → 1,00 | 0,80 → 0,90 |
| [`docs-keeper`](skills/docs-keeper/README.md) | Tras cada incremento, corrección o cambio: conoce la documentación existente (repositorio y también Notion, Confluence o una wiki, vía conector o exportación), decide si algo merece documentarse —también «no hay nada que documentar»—, propone el texto exacto y **pregunta antes de escribir**; mantiene a la par README/LEEME y el CHANGELOG. Medido con honestidad: los modelos actuales ya eligen bien los documentos en cambios pequeños; aporta el proceso, no precisión. | 0,98–1,00 → 1,00 | 0,98–1,00 → 1,00 |

### Antes de integrar

| Skill | Qué hace | F1 Sonnet | F1 Haiku |
|---|---|---|---|
| [`test-gaps`](skills/test-gaps/README.md) | Juzga si los tests de un cambio fallarían si el cambio estuviera mal: relaciona cada función cambiada con sus tests, muta solo las líneas cambiadas en una copia temporal y revisa aserciones débiles, mocks, casos que faltan y tests frágiles. Da el test mínimo para cada hueco y un veredicto ADEQUATE o GAPS. Medido: con Haiku, F1 de 0,80 a 0,95. **No recomendada con Sonnet**: en cambios pequeños no mejora, y en [uno grande](skills/skill-evals/evals/test-gaps/LARGE.md) dejó de ver los huecos que la mutación no puede enseñar (17 de 35 sin la skill, 0 de 35 con ella). | 0,96 → 0,92 | 0,80 → 0,95 |
| [`diff-cleanup`](skills/diff-cleanup/SKILL.md) | Quita el ruido que los asistentes de código dejan en una rama (comentarios que narran, comprobaciones de casos imposibles, logs olvidados, escapes de tipos, opciones muertas) sin cambiar el comportamiento, y lo comprueba con las pruebas. | 0,96 → 1,00 | 0,85 → 1,00 |
| [`structural-review`](skills/structural-review/SKILL.md) | Revisión estricta de mantenibilidad en cuatro pasadas (qué sobra, dónde debe vivir cada pieza, contratos y fallos a medias, y el diseño de conjunto), con hallazgos localizados, alternativas concretas, un tope de detalles menores y un veredicto claro. | 0,90 → 0,94 | 0,89 → 0,92 |
| [`adversarial-review`](skills/adversarial-review/README.md) + [`finding-refuter`](agents/finding-refuter.md) | Revisores en paralelo y de uno a tres refutadores por hallazgo, según su gravedad, que intentan desmentirlo contra el código; solo sobrevive lo que resiste, con nivel de confianza. Medida con honestidad: da más amplitud a 14–25 veces el coste y **no** mejoró la precisión en ninguno de los dos conjuntos, ni siquiera en uno hecho para provocar falsas alarmas: la revisión simple picó una vez en 16 ejecuciones por modelo, y con Haiku los refutadores *confirmaron* falsas alarmas sembradas. La 2.6 aplica lo aprendido en dos revisiones reales (pruebas antes de revisar, refutadores según la gravedad, hallazgos «latentes» y «aceptados»): el veredicto acierta más (0,38 → 0,69) con un 39 % menos de subagentes, pero sigue por debajo de la revisión simple ([cifras y análisis](skills/adversarial-review/README.md)). | 0,93 → 0,88 | 0,93 → 0,55 |
| [`functional-reviewer`](agents/functional-reviewer.md) (subagente) | ¿Hace el cambio lo que piden el enunciado, la especificación y el plan, sin que falte nada ni sobre nada sin aprobar? | — | — |
| [`code-reviewer`](agents/code-reviewer.md) (subagente) | ¿Es el código mantenible (con `structural-review`) y correcto, y respeta los límites de la arquitectura? | — | — |
| [`risk-reviewer`](agents/risk-reviewer.md) (subagente) | ¿Qué puede fallar en producción: seguridad, pérdida de datos, fallos silenciosos, cambios a medias, concurrencia, resiliencia, dependencias? | — | — |

Cada revisor responde **una** sola pregunta: un único revisor al que se le pide mirarlo todo suele quedarse en el
primer tipo de problema que encuentra. Solo leen y ejecutan órdenes, nunca editan, y terminan con
`Verdict: APPROVED` o `Verdict: CHANGES REQUIRED`. La revisión funcional y la de código encajan tras cada tarea (sus
problemas son locales y salen más baratos de arreglar pronto); la de riesgos, sobre el plan entero, porque los riesgos
de producción suelen estar *entre* tareas.

## Los números

Cuarta ronda, 30/12/2026: `cold-case-review`, con 3 repeticiones por caso. Las respuestas y la regla para decidir se guardaron en git antes de cada
ejecución, y [todo lo que salió mal](skills/skill-evals/evals/cold-case-review/PLAN.md) está escrito (en inglés):

| `cold-case-review`, sin → con ella | Recall | Precisión | F1 | Lectura |
|---|---|---|---|---|
| Segundo conjunto, 6 casos nuevos: Haiku | 0,71 → **0,92** | 0,66 → **0,88** | 0,68 → **0,90** | mejora clara |
| Segundo conjunto: Sonnet | 0,73 → 0,81 | 0,64 → **0,81** | 0,68 → **0,81** | mejora clara |
| Segundo conjunto: Opus | 0,98 → 1,00 | 0,89 → 0,91 | 0,93 → 0,95 | ruido |
| Primer conjunto, 8 casos: Haiku | 0,95 → 0,98 | 0,78 → 0,78 | 0,86 → 0,87 | ruido |
| Primer conjunto: Sonnet | 0,95 → 1,00 | 0,71 → 0,71 | 0,81 → 0,83 | ruido |

Tercera ronda, 23/12/2026: las seis skills más prometedoras con Opus, 3 repeticiones por caso y de 6 a 10 casos cada una (los
mismos casos de las rondas anteriores):

| Skill, sin → con ella | Recall | Precisión | F1 | Lectura |
|---|---|---|---|---|
| `brief-scope` | 0,92 → 1,00 | 0,72 → **0,93** | 0,81 → **0,96** | mejora clara; corregida tras leer estos casos |
| `context-budget` | 0,83 → 0,83 | 0,70 → **1,00** | 0,76 → **0,91** | mejora clara; 6,43 $ → 1,36 $ |
| `session-coordination` | 1,00 → 1,00 | 0,86 → 1,00 | 0,92 → 1,00 | depende de un caso discutible |
| `hexagonal-check` | 1,00 → 1,00 | 0,95 → 0,97 | 0,97 → 0,99 | ruido |
| `diff-cleanup` | 1,00 → 1,00 | 1,00 → 1,00 | 1,00 → 1,00 | ya era perfecto sin ella |
| `skill-evals` | 1,00 → 1,00 | 0,84 → 0,76 | 0,91 → 0,86 | ruido |

**Qué tienen en común las dos que ganan:** dan al modelo algo que no tiene, un programa que mide o un criterio que no podía
adivinar. Con este modelo, las otras cuatro no se movieron con claridad, y
casi todo lo que dicen se resume en «trabaja con cuidado». Las otras doce no se midieron con Opus. Los conjuntos son
pequeños: unas centésimas de diferencia no significan nada.

Segunda ronda, 22/12/2026: las doce skills que nunca se habían medido, con 3 repeticiones por caso y de 6 a 8 casos cada
una (entre un cuarto y un tercio, sin nada que encontrar). Las respuestas se guardaron en git antes de la primera ejecución:

| Skill, sin → con ella | Su propia tarea | Sonnet: precisión | Sonnet: F1 | Haiku: precisión | Haiku: F1 |
|---|---|---|---|---|---|
| `diff-cleanup` | sí | 0,92 → **1,00** | 0,96 → **1,00** | 0,78 → **1,00** | 0,85 → **1,00** |
| `brief-scope` ¹ | sí | 0,51 → 0,65 | 0,65 → **0,79** | 0,71 → 0,84 | 0,76 → **0,91** |
| `clarify-first` ¹ | sí | 1,00 → 1,00 | 0,92 → **1,00** | 0,81 → 0,64 | 0,81 → 0,78 |
| `domain-glossary` | sí | 1,00 → 0,93 | 1,00 → 0,96 | 1,00 → 0,93 | 0,86 → **0,96** |
| `prompt-log` ² | sí | 1,00 → 1,00 | 1,00 → 1,00 | 0,73 → 0,83 | 0,80 → 0,90 |
| `root-cause-debugging` | sí | 1,00 → 1,00 | 1,00 → 1,00 | 1,00 → 1,00 | 1,00 → 1,00 |
| `task-plan` | solo incumplimientos | 0,59 → 0,53 | 0,74 → 0,69 | 0,46 → 0,61 | 0,57 → **0,74** |
| `progress-report` | solo incumplimientos | 0,96 → 1,00 | 0,98 → 1,00 | 0,60 → 0,70 | 0,71 → **0,83** |
| `session-coordination` | solo incumplimientos | 0,86 → 0,92 | 0,92 → 0,95 | 0,86 → **1,00** | 0,92 → **1,00** |
| `test-first` | solo incumplimientos | 0,94 → 0,94 | 0,97 → 0,97 | 0,82 → 0,83 | 0,87 → 0,91 |
| `prove-it-works` | solo incumplimientos | 1,00 → 1,00 | 1,00 → 1,00 | 0,86 → 0,86 | 0,92 → 0,92 |
| `skill-evals` | solo incumplimientos | 0,40 → 0,43 | 0,57 → 0,60 | 0,59 → 0,62 | 0,74 → 0,75 |

¹ Medida, corregida y vuelta a medir. La primera versión lo encontraba todo, pero señalaba de más: F1 de 0,63 (Sonnet) y
0,79 (Haiku) en `brief-scope`; 0,85 y 0,65 en `clarify-first`, peor que sin la skill. El autor ya había leído todas las
salidas, también las de los casos reservados, así que la segunda cifra es menos independiente. Las dos están en el repositorio.
² Verdad de referencia v2: los ficheros llevaban una fecha fija que las dos condiciones señalaban con razón; se corrigió
para ambas y se conserva la v1.

**Qué dice:** quien más gana es el modelo pequeño. Sonnet ya hace bien solo casi todas estas tareas, y en
`root-cause-debugging` y `prove-it-works` no se vio mejora con ninguno. `clarify-first` con Haiku aún pregunta de más.
**Qué no dice:** «solo incumplimientos» significa que se mide si el agente reconoce una regla rota en un registro escrito,
porque el agente medido no puede escribir ficheros; no se ha medido si mantiene el hábito en una sesión larga.

## Servidores MCP y CI

### Navegar por el código: CodeGraph

El plugin declara el servidor MCP **[CodeGraph](https://github.com/colbymchenry/codegraph)** (de Colby McHenry,
licencia MIT, fijado en la versión 1.6.7), que indexa el código de un proyecto como un grafo para que Claude pueda
preguntar dónde se define algo, quién lo llama y a qué afecta un cambio, en lugar de leer ficheros uno a uno. Es un
proyecto aparte: este repositorio solo lo configura, no incluye su código.

- Necesita [Node.js](https://nodejs.org); el plugin lo arranca con `npx`, así que no hay que instalar nada más.
- Indexa cada proyecto una vez, desde su carpeta: `npx @colbymchenry/codegraph init` (crea una carpeta `.codegraph/`;
  añádela a `.gitignore`).
- En Windows, si Claude Code no consigue arrancar `npx` directamente, usa el instalador del propio CodeGraph
  (`npx @colbymchenry/codegraph`), que configura el servidor por ti.

### Conocimiento del proyecto: un servidor MCP con tus propias decisiones

**[`project-knowledge`](mcp/project-knowledge/README.md)**: los agentes ignoran las decisiones que no encuentran. Este
servidor MCP (Python estándar, nada que instalar) indexa las ADR, los documentos de diseño, el glosario, las reglas y
el changelog de un proyecto, y da a Claude siete herramientas para consultarlos mientras trabaja: búsqueda BM25 con
stemmer español/inglés y cita `fichero:líneas`, decisiones, términos del glosario (y las palabras que hay que evitar),
reglas del proyecto y cambios recientes. Habla la especificación MCP vigente (2026-07-28) y el `initialize` clásico, y
trae 92 tests. En Windows define `PYTHON=python` (o `py`) para que el plugin lo arranque.

### Revisión automática de pull requests

**[`pr-review`](ci/pr-review/README.md)**: un workflow reutilizable de GitHub Actions que deja y actualiza un único
comentario en cada pull request: el análisis determinista de `hexagonal-check` con tu configuración de capas y una
revisión por IA de una sola pasada contra **cualquier endpoint compatible con OpenAI** (por defecto, el plan gratuito
de Groq con `openai/gpt-oss-safeguard-20b` y un presupuesto pequeño que no puede agotar la cuota del día;
`openai/gpt-oss-120b` con más presupuesto si la clave tiene una cuota propia; la clave va como secreto del
repositorio). Cada
hallazgo trae fichero, línea, afirmación, disparador, gravedad y una **lista de comprobación booleana** versionada,
que ayuda a comprobarlo a mano más deprisa.
Sin cuenta de Claude, sin clave de Anthropic y sin servicios de pago; solo `on: pull_request`, permisos mínimos,
acciones fijadas por SHA, el diff delimitado como entrada no fiable y fallo suave (sin clave o con la cuota agotada
sale una nota en el comentario, no un job en rojo). Python estándar y 31 tests contra un proveedor simulado.
En [`triage/`](ci/pr-review/triage/) se entrenó un clasificador para plegar las falsas alarmas probables a partir de esas
respuestas, con 210 hallazgos etiquetados. **No aprendió nada** (ROC AUC de 0,52 en casos no vistos y ninguna falsa
alarma quitada), así que no se publica: el modelo pequeño contesta la lista casi igual en los hallazgos reales que en las
falsas alarmas. [Método y cifras](ci/pr-review/README.md#training-the-triage-model).

Para activar la IA: crea una clave en [console.groq.com](https://console.groq.com) y guárdala como secreto
`GROQ_API_KEY` en cada repositorio (`gh secret set GROQ_API_KEY --repo <dueño>/<repo>`); en una cuenta personal
no hay secretos compartidos entre repositorios. **No lo apuntes a la capa gratuita de Gemini con código privado:**
Google usa lo que se le envía en esa capa para mejorar sus productos. [Más detalles →](ci/pr-review/README.md)

## Un flujo típico

1. `clarify-first` hasta que no quede nada abierto → `domain-glossary` para el vocabulario → `brief-scope` sobre la propuesta → `task-plan`.
2. En cada tarea: `test-first` (con `root-cause-debugging` cuando algo falla) → `prove-it-works` → `progress-report`.
3. Antes de la pull request: `diff-cleanup` → `functional-reviewer` y `code-reviewer`; sobre el plan entero,
   `risk-reviewer`.

## Instalar

**Como plugin** (todo, siempre actualizado):

```
/plugin marketplace add dromero001/claude-code-skills
/plugin install david-skills@dromero001-skills
```

**Un skill a mano:** copia su carpeta en `~/.claude/skills/` (para todos tus proyectos) o en `.claude/skills/` de un
proyecto (solo para ese); un subagente va en `~/.claude/agents/` o `.claude/agents/`:

```
git clone https://github.com/dromero001/claude-code-skills
cp -r claude-code-skills/skills/clarify-first ~/.claude/skills/
cp claude-code-skills/agents/risk-reviewer.md ~/.claude/agents/
```

Claude Code carga un skill por su `description` cuando la situación encaja, o puedes pedírselo por su nombre
(«usa clarify-first»); a los subagentes se les llama por su nombre («pide al risk-reviewer que revise esta rama»).

## Cómo están escritos

- **Un trabajo por skill**, con el momento de usarlo en la `description` para que el agente lo cargue cuando toca.
- **Reglas comprobables antes que consejos:** los estados posibles de cada punto, formatos de salida obligatorios,
  umbrales y frases de alarma que avisan de que se va a romper una regla.
- **Sin atarse a un proyecto:** `brief-scope`, `prompt-log` y los revisores nacieron en una prueba técnica (un
  agregador de búsqueda de vuelos), donde mantuvieron honestos el alcance, las pruebas y el registro de la IA con la
  fecha de entrega encima; estas versiones quitan todo lo propio de aquel proyecto.

## Licencia

[MIT](LICENSE) © 2026 David Romero. CodeGraph es © de Colby McHenry con su propia licencia MIT ([detalles](THIRD_PARTY.md)). Claude y Claude Code son
productos de Anthropic; este proyecto personal no tiene relación con Anthropic ni con CodeGraph.

## Autor

**David Romero** — [github.com/dromero001](https://github.com/dromero001)
