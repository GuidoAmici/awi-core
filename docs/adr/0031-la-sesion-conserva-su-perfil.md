---
status: Accepted
---

# La sesión conserva su perfil

> **Estado: aceptado (2026-12-12).** Lo pidió el operador: «una sesión se asocie a un perfil AWI al iniciarse y se mantenga asociado a ese perfil (aunque current-user cambie de usuario)».

**Qué quiero:** que cada sesión de Claude Code trabaje con un solo perfil AWI de principio a fin.
**Qué querés que haga:** nada; si un push pregunta con qué perfil publicar, contestalo.
**Qué obtiene:** una sesión no escribe ni publica en el repo de otra persona porque otra sesión cambió de usuario.
**Por qué vale la pena:** el 12/12 una sesión de Rocío cambió `current-user.json` y la sesión de Guido, que seguía abierta, pasó a resolver su agenda y su repo con el perfil de ella.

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
- `gh` sigue siendo uno por máquina: la cuenta activa de `gh` puede no ser la del perfil de la sesión. Este ADR no lo cambia; el push de git usa la credencial de `gh` activa.
- Las asociaciones sin tocar en 30 días se borran solas.
