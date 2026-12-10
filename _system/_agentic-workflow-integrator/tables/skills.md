---
type: reference
title: AWI Skills
---

# AWI Skills

Cuando el operador tipea `/<comando>`, leé y ejecutá `.claude/skills/<comando>/SKILL.md`.
Si el archivo no existe, decile que el comando no está disponible.

Toda skill vive en un directorio `awi:<nombre>`, y ese nombre es el que muestra el menú de `/`: ver [ADR 0027](../../../docs/adr/0027-las-skills-se-llaman-awi-por-su-directorio.md).

`.claude/skills/shared/` no es una skill: guarda los scripts que las demás importan y, en `references/`, los procedimientos que varias comparten.

Las `mattpocock-skills:<nombre>` no tienen copia local: vienen del plugin `mattpocock-skills@mattpocock` y se actualizan solas al abrir la sesión (`plugin_autoupdate.py`, lanzado por `context_autosync.py start`).

## El día

| Comando | Qué hace |
|---|---|
| `/awi:new <texto>` | Captura rápida — clasifica y archiva en el filetree |
| `/awi:wrap-session` | Ritual de cierre — hilos abiertos, observaciones, publicación del contexto |
| `/awi:despertada <org>` | Retomar el trabajo programado de una org desde su `agenda/estado.md` y reportar corto |

## Issues y planificación

| Comando | Qué hace |
|---|---|
| `/mattpocock-skills:to-spec` | Convertir el contexto de la conversación en una spec (PRD) y publicarla al tracker |
| `/mattpocock-skills:to-tickets` | Partir un plan o spec en issues agarrables por separado, en rebanadas verticales |
| `/mattpocock-skills:grill-with-docs` | Sesión de grilling contra el modelo de dominio; actualiza `CONTEXT.md` y ADRs sobre la marcha |

## Código

| Comando | Qué hace |
|---|---|
| `/mattpocock-skills:improve-codebase-architecture` | Buscar oportunidades de profundizar módulos, guiado por `CONTEXT.md` y los ADRs |

## Instancia, usuarios y organizaciones

| Comando | Qué hace |
|---|---|
| `/awi:init` | Clonar todo lo activo en `user-submodules.json`; con `_data/` vacío, onboarding de primera vez (GitHub, idioma, preferencias, scaffold) |
| `/awi:user <crear\|entrar\|salir\|cambiar\|prefs>` | Usuarios de esta máquina: login con la cuenta de GitHub, perfil, cambio de usuario y preferencias |
| `/awi:org <nueva\|importar> <nombre>` | Crear una organización desde cero o traerla desde su repo de GitHub |
| `/awi:repo [nombre] [on\|off]` | Sin argumentos lista qué repos de AWI están prendidos; con nombre prende o apaga una org, un repo de sistema o un codebase |
| `/awi:update` | Traer la última versión del harness publicada en `main` |
