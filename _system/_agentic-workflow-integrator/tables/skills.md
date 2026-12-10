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
| `/awi:today` | Hub diario — mira cómo está el día y abre el ritual que corresponde. Se puede correr varias veces |
| `/awi:today-start` | Check-in de la mañana: energía, horario, bloques, orgs y compromisos |
| `/awi:today-plan` | Armar o refrescar el plan del día. Requiere check-in |
| `/awi:today-end` | Retrospectiva: planeado contra real, energía y traspaso a mañana. Cierra el día |
| `/awi:break-start <motivo>` | Registra el inicio de un descanso y publica el contexto |
| `/awi:break-end` | Cierra el descanso, trae el contexto y muestra los totales |
| `/awi:week` | El plan de la semana: tareas elegidas, modelo mental, avance |
| `/awi:week-review` | Ritual del viernes — repriorizar lo pendiente y elegir el lote de la semana que viene |
| `/awi:quarter` | Plan trimestral con objetivos, hitos de proyecto y hoja de ruta |
| `/awi:year` | Plan anual con objetivos estratégicos y metas por trimestre |
| `/awi:new <texto>` | Captura rápida — clasifica y archiva en el filetree |
| `/awi:history` | Actividad reciente de git, legible |
| `/awi:wrap-session` | Ritual de cierre — hilos abiertos, observaciones, publicación del contexto |
| `/awi:despertada <org>` | Retomar el trabajo programado de una org desde su `agenda/estado.md` y reportar corto |

## Issues y planificación

| Comando | Qué hace |
|---|---|
| `/awi:triage-list [rol]` | Ver qué issues piden atención, o cuáles están en un rol |
| `/awi:triage-issue <#N>` | Triar un issue por la máquina de estados de roles |
| `/awi:triage-override <#N> <rol>` | Forzar un rol sin evaluar el issue |
| `/mattpocock-skills:to-spec` | Convertir el contexto de la conversación en una spec (PRD) y publicarla al tracker |
| `/mattpocock-skills:to-tickets` | Partir un plan o spec en issues agarrables por separado, en rebanadas verticales |
| `/mattpocock-skills:grill-with-docs` | Sesión de grilling contra el modelo de dominio; actualiza `CONTEXT.md` y ADRs sobre la marcha |
| `/awi:grill-triage` | Panel de tres fases para un issue que va a `ready-for-agent`; lo invoca `/awi:triage-issue` |
| `/awi:delegate-issue` | Despachar issues `ready-for-agent` a agentes en background |

## Código

| Comando | Qué hace |
|---|---|
| `/mattpocock-skills:improve-codebase-architecture` | Buscar oportunidades de profundizar módulos, guiado por `CONTEXT.md` y los ADRs |

## Instancia, usuarios y organizaciones

| Comando | Qué hace |
|---|---|
| `/awi:introduction` | Onboarding de primera vez — GitHub, idioma, preferencias, scaffold, y termina en `/awi:today` |
| `/awi:init` | Clonar todo lo activo en `user-submodules.json`, más los codebases activos de cada org |
| `/awi:user-login` | Loguear esta máquina con la cuenta de GitHub y cargar el perfil; materializa `my-awi-user` |
| `/awi:user-create` | Crear un usuario y completar su perfil con una entrevista |
| `/awi:user-switch` | Cambiar a otro usuario ya materializado en la máquina |
| `/awi:user-logout` | Sincronizar y sacar de la máquina al usuario actual |
| `/awi:user-prefs` | Ver y editar las preferencias del usuario actual |
| `/awi:org-new <nombre>` | Crear una organización desde cero |
| `/awi:org-import <nombre>` | Traer una organización desde un repo de GitHub existente |
| `/awi:repo-toggle <nombre>` | Prender o apagar cualquier repo de AWI: orgs, system repos, o un codebase suelto |
| `/awi:repo-status` | Listar qué repos de AWI están prendidos o apagados |
| `/awi:update` | Traer la última versión del harness publicada en `main` |

## Índices de contexto

| Comando | Qué hace |
|---|---|
| `/awi:index-audit` | Auditar qué carpetas no tienen `.abstract.md` / `.overview.md`, sin modificar nada |
| `/awi:index-fix` | Crear o actualizar esos archivos siguiendo la convención OpenViking L0/L1 |
