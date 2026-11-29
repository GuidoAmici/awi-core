#!/bin/bash
# headersHelper del MCP de Vercel: lee el token de Windows en cada conexión, en
# vez de heredar ${VERCEL_TOKEN_FULL} del entorno de la sesión (no estaba
# definida: el MCP mandaba un Bearer vacío, y con un header Authorization fijo
# Claude Code no cae a OAuth). Mismo criterio que supabase-newhaze-mcp.sh:
# registro de Windows, scope User, y si Windows no responde, el entorno.
#
# Sólo escribe en stdout el JSON de headers que espera Claude Code.
set -u

VAR=NewHaze_Vercel_TOKEN_FULL
token=""
if command -v powershell.exe >/dev/null 2>&1; then
    token="$(cd /mnt/c 2>/dev/null && timeout 8 powershell.exe -NoProfile -NonInteractive -Command "[Environment]::GetEnvironmentVariable('$VAR','User')" </dev/null 2>/dev/null | tr -d '\r\n')"
fi
case "$token" in
    '' | *%*) token="${!VAR:-}" ;;
esac

if [ -z "$token" ]; then
    echo "vercel MCP: no encontré $VAR (ni en las variables de usuario de Windows ni en el entorno)." >&2
    exit 1
fi

printf '{"Authorization": "Bearer %s"}\n' "$token"
