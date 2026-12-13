---
status: Accepted
---

# La sesión conserva su perfil

> **Estado: aceptado (2026-12-12).** Lo pidió el operador: «una sesión se asocie a un perfil AWI al iniciarse y se mantenga asociado a ese perfil (aunque current-user cambie de usuario)».

**Qué quiero:** que cada sesión de Claude Code trabaje con un solo perfil AWI de principio a fin.
**Qué querés que haga:** nada; si un push pregunta con qué perfil publicar, contestalo.
**Qué obtiene:** una sesión no escribe ni publica en el repo de otra persona porque otra sesión cambió de usuario.
**Por qué vale la pena:** el 12/12 una sesión de otro operador cambió `current-user.json` y una sesión que seguía abierta pasó a resolver su agenda y su repo con el perfil ajeno.

## El problema

`current-user.json` es uno por instancia y todas las sesiones lo leen en cada paso: `<user-root>`, el manifiesto que dice qué repos publicar, el command log. Un `gh auth switch` o un `/awi:user cambiar` en cualquier sesión lo reescribe, y las demás cambian de perfil en silencio, a mitad de una tarea.

## Decisión

1. **Al arrancar, la sesión se asocia al current-user** y guarda la asociación en `_data/sesiones/<session_id>.json` (fuera de git). Un resume o una compactación no la cambian. La escribe `context_autosync.py start`, antes de su ciclo, y el SessionStart le dice a la sesión cuál es su perfil.
2. **Todo lo que resolvía con `current-user.json` resuelve con el perfil de la sesión:** `manifest.load_submodules` (y con él `context_sync.py` e `init_orgs.py`), `log_command.py`, `current_user.py`, y `<user-root>` en CLAUDE.md (`sesion_perfil.py raiz`). Sin `CLAUDE_CODE_SESSION_ID` (un script a mano, un test) rige `current-user.json`, como antes.
3. **Publicar con un perfil que ya no es el current-user se pregunta.** El hook `perfil-push.py` responde `ask` a un `context_sync.py push` cuando los dos difieren, y dice con cuál sale. Si el operador quiere el otro, `--perfil <github-id>`.
4. **El ciclo automático no publica el repo de la sesión en ese caso**: un hook no puede preguntar. Lo trae, y avisa que quedó sin publicar.
5. **`/awi:user entrar` y `cambiar` reasocian sólo la sesión donde corren.** Es un pedido explícito en esa sesión; las otras conservan su perfil.

`current-user.json` queda con un solo papel: el perfil con el que arranca la próxima sesión.

## Consecuencias

- Dos operadores pueden tener sesiones abiertas a la vez en la misma instancia, cada una con su agenda.
- `gh` sigue siendo uno por máquina: a mitad de una sesión, la cuenta activa de `gh` puede no ser la del perfil de la sesión. El push de git usa la credencial de `gh` activa.
- Las asociaciones sin tocar en 30 días se borran solas.

## Agregado del 13/12: el usuario de AWI es la cuenta activa de GitHub

Lo pidió el operador: «Quiero que estar en el usuario de AWI y estar en el usuario de GitHub sea sinónimo. Un hook al inicio de cada sesión deberá corroborar el usuario de GitHub loggeado en WSL y asumir que ese es el usuario actual». Y, donde choque, manda lo anterior: la sesión conserva el perfil con el que arrancó.

1. **El SessionStart alinea `current-user.json` con la cuenta activa de `gh`** (`usuario_gh.alinear()`, la de `gh auth status`, sin el `GH_TOKEN` del entorno) y recién después asocia la sesión. Una sesión nueva arranca con la cuenta de GitHub activa; una que retoma conserva su perfil. Si `gh` no responde, `current-user.json` queda como estaba.
2. **Cambiar de cuenta es `/awi:user cambiar` o `entrar`**, a pedido del operador: hacen `gh auth switch` y el hook de `gh auth` alinea el resto. Nunca se cambia de cuenta para otra cosa.
3. **Una guarda puede permitir un comando sólo con una cuenta activa** (`salvo_gh_activo` en `guardas.json`, código en `guardas_org.py`). La primera es aprobar hashes de migraciones con la cuenta del operador: el agente los aprueba en el punto en que antes se los pedía, si esa cuenta está activa, y sin cambiar de cuenta para lograrlo. Un `gh auth switch`, un token de otra cuenta o un `GH_TOKEN=` armado a mano en el mismo comando anulan la excepción.
