---
status: Accepted
supersedes: 0027-las-skills-se-llaman-awi-por-su-directorio.md
---

# Una skill por tema, con subcomandos

> **Estado: aceptado (2026-12-10).** Lo pidió el operador (respuesta 319). Reemplaza al
> [ADR 0027](0027-las-skills-se-llaman-awi-por-su-directorio.md) en lo de «una skill, un
> trabajo»; el prefijo `awi:` por directorio lo conserva.

**Qué quiero:** que el menú de `/` tenga una entrada por tema y no una por operación.
**Qué querés que haga:** nada; es la regla con que se escriben las skills de aquí en adelante.
**Qué obtiene:** de 15 skills `awi:` a 8, y ~1,5 KB menos de listado fijo en cada sesión.
**Por qué vale la pena:** en 30 días el grupo `user-*` se usó ~6 veces, `org-*` y `repo-*` casi nada, y cada skill pagaba su línea en el listado de todas las sesiones.

## El problema

El [ADR 0027](0027-las-skills-se-llaman-awi-por-su-directorio.md) partió `awi-user` (un menú de cinco operaciones) en cinco skills, para que cada una «hiciera una sola cosa». El resultado fue 5 + 2 + 2 skills con un solo uso real por grupo, y cada una con su descripción en el listado que se carga siempre ([ADR 0029](0029-lo-que-se-carga-siempre-es-lo-que-se-usa-siempre.md)). La regla confundía el tamaño del trabajo con el número de skills.

## Decisión

**Una skill por tema; las operaciones son subcomandos en `argument-hint`.** El tema es lo que el operador nombra de corrido («los usuarios», «las orgs», «los repos»); el subcomando, lo que quiere hacer con él. Una skill sigue haciendo una sola *clase* de cosas, pero no una sola operación.

| Antes | Ahora |
|---|---|
| `user-create`, `user-login`, `user-logout`, `user-switch`, `user-prefs` | `/awi:user <crear\|entrar\|salir\|cambiar\|prefs>` |
| `org-new`, `org-import` | `/awi:org <nueva\|importar> <nombre>` |
| `repo-status`, `repo-toggle` | `/awi:repo [nombre] [on\|off]` (usa `toggle_repo.py`, el que tiene tests; `toggle_submodule.py` sale) |
| `introduction` | `/awi:init` (con `_data/` vacío sigue el onboarding de `primera-vez.md`) |

Quedan 8 skills `awi:`: `despertada`, `wrap-session`, `update`, `init`, `user`, `org`, `repo`, `new`.

**Cuándo partir una skill:** cuando sus subcomandos no comparten procedimiento ni contexto, o cuando el texto de la skill pasa de lo que se lee entero sin costo (unos 4 KB). Dos skills que se citan una a la otra para decir «para lo otro, usá esa» son una skill.

## Consecuencias

- Los comandos viejos dejan de existir (`/awi:user-login` pasa a ser `/awi:user entrar`). `command-log.jsonl` conserva las entradas viejas con su nombre de entonces, y los ADRs y el `CHANGELOG` siguen nombrando las skills que había.
- `tests/test_skills_namespace.py` lista los nombres fusionados: un documento que nombre uno falla el test.
- El ADR 0027 queda como `Superseded`: lo que sigue valiendo de él (el prefijo sale del directorio, `:` no se usa en Windows nativo) está dicho acá.
