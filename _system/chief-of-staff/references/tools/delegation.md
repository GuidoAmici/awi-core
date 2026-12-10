# Delegation

La delegación vigente es la de dos niveles ([ADR 0024](../../../../docs/adr/0024-delegacion-en-dos-niveles-y-preguntas-con-numero-fijo.md)): la sesión despacha `trabajador` y `revisor` con el tool `Agent`, y las reglas de qué lleva el brief están en [`docs/agents/delegacion.md`](../../../../docs/agents/delegacion.md). `/awi:despertada <org>` es el flujo que lo usa a diario.

## Archivado

La tubería de delegados desatendidos con `claude -p` (`delegate_run.py`, perfiles de MCP, bandeja de entrada, `check-delegates` y las personas-agente de `agent_personas.py`) se archivó el 2026-12: la bandeja estaba vacía desde mayo. Se recupera del tag `archivo/rituales-2026-12`:

```bash
git checkout archivo/rituales-2026-12 -- .claude/skills/awi:delegate-issue .claude/skills/shared/scripts/agent_personas.py .claude/delegate-profiles
```
