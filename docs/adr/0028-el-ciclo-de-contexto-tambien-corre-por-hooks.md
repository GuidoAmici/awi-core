# El ciclo de contexto también corre por hooks

> **Estado: aceptado (2026-12-07).** Lo pidió el operador. Complementa al
> [ADR 0020](0020-el-ciclo-de-contexto-se-ancla-en-las-skills.md), no lo reemplaza.

**Qué quiero:** que el contexto compartido y lo que se aprende del operador no dependan de que alguien corra `/awi:wrap-session`.
**Qué querés que haga:** nada.
**Qué obtiene:** al abrir la sesión, el contexto llega al día; al compactar, las inferencias y los dailies se registran y se publican solos.
**Por qué vale la pena:** en sesiones largas, con autocompact y despertadas automáticas, el cierre casi no corre, y cada compactación tiraba lo que no se había escrito.

## La decisión

Tres hooks en `.claude/settings.json` llaman a `context_autosync.py`, que usa la mecánica de `context_sync.py`:

| Evento | Qué hace |
|---|---|
| `SessionStart` (`startup`, `resume`) | Trae todos los repos de contexto y publica lo pendiente, antes del primer mensaje |
| `PreCompact` (`auto`, `manual`) | Publica y trae; su stdout le pide al resumen la sección «Para registrar (wrap)» |
| `SessionStart` (`compact`) | Le pide a la sesión registrar esa sección (inferencias, dailies) y publicarla |

## Por qué en dos tiempos

Escribir una inferencia sobre el operador necesita al modelo. `PreCompact` sólo acepta hooks de comando, y su única vía hacia el modelo es dirigir el resumen. Entonces el hook previo asegura que la información sobreviva dentro del resumen, y el posterior se la pide a la sesión, que ya está corriendo y tiene el contexto cargado.

## Lo que se acepta

- **Un mensaje de commit fijo con fecha** para lo que los hooks publican solos. El ADR 0020 y `docs/agents/contexto-compartido.md` piden mensajes propios. Se acepta porque el hook sólo atrapa sobrantes: lo que registra la sesión va con su mensaje.
- **Unos segundos antes del primer mensaje.** En paralelo, cinco repos sin novedades tardan unos 3 s; en serie eran 14 s.
- **Commitear el árbol sucio de otra sesión** que trabaja en paralelo sobre el mismo checkout. Son repos de agenda, y el escaneo de material sensible de `push` sigue corriendo.
