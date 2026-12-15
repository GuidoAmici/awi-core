# AWI — Agentic Workflow Integrator

> Gestor de contexto empresarial para Claude Code.

AWI ordena en un filetree de git la agenda, la documentación y las decisiones de cada organización con la que trabajás, y las deja al alcance de la sesión donde tomás la decisión. Es una fábrica de sistemas: el mismo motor opera tu espacio personal y el de cada empresa o cliente, cada uno en su propio repo.

Lo que lo distingue de una carpeta de notas es que **el agente sabe dónde va cada cosa**. Las reglas de esa distribución viven en [CLAUDE.md](CLAUDE.md), que es la fuente de verdad, y lo que sólo aplica a una parte del trabajo vive en [docs/agents/](docs/agents/).

---

## Qué hace

- **Captura y archiva.** `/awi:new reunión con Sara el viernes sobre el Q2` crea la nota de persona, la tarea y el enlace al proyecto en el workspace que corresponde.
- **Retoma.** `/awi:despertada <org>` lee el `agenda/estado.md` de la org y sigue el trabajo programado; `/awi:wrap-session` cierra la sesión dejando los hilos abiertos anotados.
- **Trabaja el tracker.** Los issues viven en GitHub, distribuidos por alcance: el repo del codebase, el workspace de la org, o `my-awi-user` para lo que cruza organizaciones.
- **Sincroniza el contexto entre operadores.** Traer y publicar las agendas de org no se pregunta: está anclado como paso de las skills que abren y cierran cada momento.

---

## Requisitos

| | Para qué |
|---|---|
| [Claude Code](https://claude.com/claude-code) | El agente que lo opera |
| Git | El sustrato: todo es un repo |
| Python 3.11+ | Los scripts que hacen la mecánica determinística |
| [`gh` CLI](https://cli.github.com/), autenticado | Identidad e issues. `gh auth status` tiene que responder |

---

## Instalación

```bash
git clone https://github.com/GuidoAmici/awi-core.git awi && \
cd awi && \
claude
```

Y adentro de la sesión:

```
/awi:init
```

Es un solo comando: explica qué es AWI, vincula tu cuenta de GitHub, toma tus preferencias, scaffoldea el repo y te deja listo para `/awi:new`. Después, `/awi:init` clona todo lo que tu manifiesto declare.

**AWI corre en Linux, macOS y WSL.** No se puede clonar en Windows nativo: los directorios de skills llevan `:` en el nombre, y NTFS no lo admite. Ver [ADR 0027](docs/adr/0027-las-skills-se-llaman-awi-por-su-directorio.md).

### El plugin de formato

Las reglas de **cómo escribe el agente** salieron a un plugin aparte, porque valen en cualquier sesión y no sólo acá. No tenés que acordarte de instalarlo: si en esta máquina falta, AWI te lo ofrece al abrir la sesión, y si decís que no, no vuelve a preguntar.

Para instalarlo a mano, o en una máquina sin AWI:

```
/plugin marketplace add GuidoAmici/awi-core
/plugin install answerable@awi
```

Ver [`plugins/answerable/`](plugins/answerable/).

---

## Comandos

Las skills viven bajo `/awi:`. La lista completa, agrupada por momento de uso, está en
[`tables/skills.md`](_system/_agentic-workflow-integrator/tables/skills.md).

El día típico son tres: `/awi:despertada` para retomar, `/awi:new` durante, `/awi:wrap-session` para cerrar. Los rituales de agenda (`today`, `week`, `quarter`, `year`, `break`) y la máquina de triage se archivaron: `git checkout archivo/rituales-2026-12 -- <ruta>` los recupera.

---

## Cómo está hecho

| Pieza | Dónde | Qué hace |
|---|---|---|
| Reglas | [CLAUDE.md](CLAUDE.md) | Fuente de verdad. Lo que rige en toda sesión |
| Reglas por rama | [docs/agents/](docs/agents/) | Tracker, worktrees, contexto compartido, Docker, delegación, decisiones |
| Skills | `.claude/skills/` | Un directorio por comando, con sus scripts al lado |
| Mecánica | `.claude/skills/shared/scripts/` | Lo determinístico —sync, manifiestos, scaffolding, escaneo de material sensible— con tests |
| Hooks | `.claude/hooks/` | Autenticación de `gh`, guard de worktrees, aviso de delegados terminados |
| Decisiones | [docs/adr/](docs/adr/) | 22 ADRs. El registro de por qué el sistema es como es |
| Dominio | [CONTEXT.md](CONTEXT.md) | El glosario: qué significa cada término y cuáles están prohibidos |

**El juicio va en las instrucciones y la mecánica en el código.** Cuándo pullear o cómo nombrar un commit es juicio y vive en markdown; pullear, abortar limpio ante un conflicto y reportar es mecánica y vive en Python con tests. La razón es empírica: una instrucción en prosa se cumple a veces, y para traer el contexto de otra persona «a veces» significa trabajar sobre datos viejos sin enterarse.

---

## Estructura

```
awi/
├── CLAUDE.md            # Las reglas — fuente de verdad
├── CONTEXT.md           # El glosario del dominio
├── _data/               # Datos del operador — gitignoreado, un repo por entrada
│   ├── users/<github-id>/            # Agenda, documentación, manifiesto privado
│   └── organizations/<nombre>/       # agenda/ documentation/ codebase/
├── _system/             # Documentación del framework
├── docs/                # adr/ decisiones · agents/ reglas por rama
├── plugins/answerable/  # El plugin de formato de respuesta
└── .claude/             # skills/ hooks/ rules/ settings.json
```

Cada entrada de `_data/` es **un clon de git aparte**, declarado en `user-submodules.json` y materializado por `git clone`. Nada acá es un submódulo — ver [ADR 0009](docs/adr/0009-manifiestos-json-en-lugar-de-submodulos.md). Que `_data/` esté en `.gitignore` es un requisito de corrección y no higiene: sin eso, un `git add -A` en la raíz se traga los hijos como repos embebidos.

---

## Desarrollo

```bash
python3 -m pytest -q tests && \
python3 .claude/skills/shared/scripts/vocab_check.py
```

240 tests y un chequeo de vocabulario que falla si un documento reintroduce un término que describe un mecanismo eliminado. Los dos corren en CI en cada push y PR a `main`, la única rama y la que reciben las instancias ([ADR 0026](docs/adr/0026-una-sola-rama-main.md)).

Toda decisión de arquitectura se registra como ADR en [docs/adr/](docs/adr/) antes de implementarse.

---

## Licencia

MIT.
