---
type: reference
title: AWI Skills
---

# AWI Skills

Cuando el operador tipea `/<comando>`, leé y ejecutá `.claude/skills/<comando>/SKILL.md`.
Si el archivo no existe, decile que el comando no está disponible.

`.claude/skills/shared/` no es una skill: es la carpeta de scripts que las demás importan.

## El día

| Comando | Qué hace |
|---|---|
| `/awi:today` | Hub diario — abrir el día, ver o refrescar el plan, cerrarlo. Se puede correr varias veces |
| `/awi:today-start` | Atajo a `/awi:today` → «Start my day» |
| `/awi:today-end` | Atajo a `/awi:today` → «End my day» |
| `/awi:break <motivo>` | Registra un descanso en el daily; `/awi:break back` marca la vuelta |
| `/awi:week` | El plan de la semana: tareas elegidas, modelo mental, avance |
| `/awi:week-review` | Ritual del viernes — repriorizar lo pendiente y elegir el lote de la semana que viene |
| `/awi:quarter` | Plan trimestral con objetivos, hitos de proyecto y hoja de ruta |
| `/awi:year` | Plan anual con objetivos estratégicos y metas por trimestre |
| `/awi:new <texto>` | Captura rápida — clasifica y archiva en el filetree |
| `/awi:history` | Actividad reciente de git, legible |
| `/awi:wrap-session` | Ritual de cierre — hilos abiertos, observaciones, publicación del contexto |

## Issues y planificación

| Comando | Qué hace |
|---|---|
| `/awi:triage` | Triar issues por la máquina de estados de roles de triage |
| `/awi:to-prd` | Convertir el contexto de la conversación en un PRD y publicarlo al tracker |
| `/awi:to-issues` | Partir un plan o PRD en issues agarrables por separado, en rebanadas verticales |
| `/awi:grill-with-docs` | Sesión de grilling contra el modelo de dominio; actualiza `CONTEXT.md` y ADRs sobre la marcha |
| `/awi:delegate-issue` | Despachar issues `ready-for-agent` a agentes en background |

## Código

| Comando | Qué hace |
|---|---|
| `/awi:improve-codebase-architecture` | Buscar oportunidades de profundizar módulos, guiado por `CONTEXT.md` y los ADRs |
| `/awi:write-a-skill` | Crear una skill nueva con estructura y divulgación progresiva |
| `/awi:zoom-out` | Pedir contexto más amplio o una perspectiva de más alto nivel |

## Instancia, usuarios y organizaciones

| Comando | Qué hace |
|---|---|
| `/awi:introduction` | Onboarding de primera vez — GitHub, idioma, preferencias, scaffold, y termina en `/awi:today` |
| `/awi:init` | Clonar todo lo activo en `user-submodules.json`, más los codebases activos de cada org |
| `/awi:user` | Gestión unificada — ver, cambiar, crear usuarios; materializa `my-awi-user` |
| `/awi:user-create <usuario>` | Crear un usuario nuevo y su perfil de persona |
| `/awi:user-login <usuario>` | Cargar el perfil de una persona para esta sesión |
| `/awi:org <nombre>` | Agregar una organización — desde cero o importando un repo existente |
| `/awi:repo-toggle <nombre>` | Prender o apagar cualquier repo de AWI: orgs, system repos, o un codebase suelto |
| `/awi:update` | Traer la última versión del harness publicada en `main` |

## Índices de contexto

| Comando | Qué hace |
|---|---|
| `/awi:check-index` | Auditar qué carpetas no tienen `.abstract.md` / `.overview.md`, sin modificar nada |
| `/awi:reindex` | Crear o actualizar esos archivos siguiendo la convención OpenViking L0/L1 |
| `/awi:layer-index` | Auditar y arreglar L0/L1 en `_system/`, `_data/users/` y `_data/organizations/` |
