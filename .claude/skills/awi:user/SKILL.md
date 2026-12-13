---
name: awi:user
description: Manages AWI users on this machine: create, log in, log out, switch, prefs.
argument-hint: "<crear|entrar|salir|cambiar|prefs> [login]"
allowed-tools: Read, Write, Bash, Glob, AskUserQuestion
model: sonnet
---

# /awi:user — Usuarios de esta máquina

Los procedimientos compartidos (**Authenticate and materialise**, **Sync**, **Deactivate**, **Regenerate config**) están en [Sesión de usuario](../shared/references/user-session.md). Las rutas salen de `paths.py` (`USERS_DIR`); el usuario activo es `_data/users/current-user.json`. Sin subcomando, preguntá cuál.

## entrar [login]

1. Con `login`: buscá entre los usuarios ya materializados el que coincida por `login` o `github-id` en el frontmatter de `_data/users/*/awi-user-profile.md`. Si está, es un `cambiar`: seguí ese procedimiento. Si no está, o no se dio `login`, seguí en el paso 2.
2. Si hay otro usuario activo, corré **Sync** para él; su clon queda en disco: entrar con otra cuenta es un cambio, no una salida. Después corré **Authenticate and materialise**.
3. Asociá esta sesión al perfil: `python3 .claude/skills/shared/scripts/sesion_perfil.py asociar --github-id <id>`. Las otras sesiones abiertas conservan el suyo.
4. Mostrá el primer vistazo de la sesión desde `_data/users/<id>/awi-user-profile.md` (rol, preferencias activas, patrones de largo plazo) y la última entrada de `agenda/user-profile-inference/`, en 3 a 5 viñetas.

## crear

1. Corré **Authenticate and materialise**.
2. Entrevista del perfil, **una pregunta a la vez**, esperando cada respuesta: rol o área de responsabilidad; cómo prefiere trabajar (async o sync, detalle o panorama, estructurado o flexible); temas o dominios de interés; cómo quiere que Claude se comunique (tono, idioma, largo).
3. Volcá las respuestas en `_data/users/<id>/awi-user-profile.md`, sección `## Preferences`. Commit y push dentro del repo del usuario.

## salir

1. Leé `_data/users/current-user.json`. Si no existe: «No hay usuario activo.» y cortá.
2. Corré **Sync**, **Regenerate config** y **Deactivate** del usuario actual, y borrá `current-user.json`.
3. Decí: `Salió @<login>. /awi:user entrar para volver.`

## cambiar [login]

Cambiar de cuenta es esto y sólo esto: un pedido del operador por esta skill. Nunca se cambia de cuenta para otra cosa, por ejemplo para aprobar un hash con la cuenta de otro ([ADR 0031](../../../docs/adr/0031-la-sesion-conserva-su-perfil.md)).

1. Listá los directorios de `_data/users/` que tengan un repo clonado (`.git`) y no sean el usuario actual; con `login`, elegí ése. Si no hay ninguno: «No hay otros usuarios; usá `/awi:user entrar`.»
2. Si hay usuario actual, corré **Sync** para él. **No** corras **Deactivate**: su clon queda en `_data/users/<id>/`, así volver es inmediato y no se pierde nada sin subir. Sólo `salir` borra un clon.
3. Activá al elegido en `gh` (el usuario de AWI y la cuenta activa de GitHub son lo mismo): `gh auth switch --user <login>`. El hook `gh-auth-post.py` clona su repo si falta y reescribe `current-user.json`. Si `gh` no tiene esa cuenta, es un `entrar`.
4. Confirmá que `current-user.json` quedó en el elegido, asociá esta sesión al elegido (`python3 .claude/skills/shared/scripts/sesion_perfil.py asociar --github-id <id>`; las otras sesiones conservan su perfil), mostrá el primer vistazo del perfil (como en `entrar`) y corré **Regenerate config**.

## prefs

1. Sin `current-user.json`: «No hay usuario activo; `/awi:user entrar`.» y cortá.
2. Mostrá `Sesión de: <nombre> (@<login>) — _data/users/<id>/` y las secciones Preferences y Long-term patterns de `awi-user-profile.md`.
3. Preguntá si quiere editar algo. Si sí, `Write` y luego **Sync**.
