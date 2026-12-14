#!/bin/bash
# Levanta Docker en WSL2: el Docker Engine nativo de la distro si está instalado
# (servicio docker de systemd), y si no, Docker Desktop con la integración WSL.
# Usage: bash .claude/hooks/docker-up.sh [status] [--timeout N] [--no-wsl-fix]
#
# Con Docker Desktop, que corre en Windows, WSL2 le habla de dos formas
# muy distintas, que conviene no confundir:
#
#   integración WSL   un cliente docker LINUX dentro de la distro, hablándole al
#                     engine por socket. Es la forma rápida y la que esperan las
#                     herramientas (supabase CLI, testcontainers).
#   interop           el shim /mnt/c/.../resources/bin/docker, un script sh que
#                     cruza a Windows en cada llamada. Funciona, pero es lento y
#                     traduce rutas de forma distinta.
#
# Que `docker` aparezca en el PATH NO significa que la integración esté
# prendida: el shim de interop también aparece. Se distingue por dónde vive el
# binario — bajo /mnt/c es interop.
#
# La integración se prende en settings-store.json, que Docker Desktop lee al
# arrancar. Por eso se edita con Docker CERRADO: hacerlo con Docker corriendo
# lo pisa al salir.
#
# Salidas: 0 = daemon respondiendo. 1 = no arrancó dentro del timeout, o Docker
# Desktop no está instalado donde se lo espera.

set -uo pipefail

TIMEOUT=180
MODO="up"
ARREGLAR_WSL=1
while [[ $# -gt 0 ]]; do
  case "$1" in
    status) MODO="status"; shift ;;
    --timeout) TIMEOUT="$2"; shift 2 ;;
    --no-wsl-fix) ARREGLAR_WSL=0; shift ;;
    *) shift ;;
  esac
done

# Docker Engine nativo en la distro (paquetes docker.io o docker-ce): el daemon
# es un servicio de systemd que arranca con WSL, sin Docker Desktop. Va antes que
# todo lo de Desktop: si el engine está caído, abrir Docker Desktop y prenderle
# la integración desharía la instalación nativa.
if systemctl cat docker.service &>/dev/null; then
  activo() { [[ "$(systemctl is-active docker 2>/dev/null)" == "active" ]]; }
  responde() { docker ps -q &>/dev/null; }
  sin_permiso() {
    echo "Docker Engine está prendido pero $(id -un) no puede usar /var/run/docker.sock." >&2
    echo "  Falta el grupo docker: «sudo usermod -aG docker $(id -un)» y abrir una terminal nueva." >&2
  }
  if responde; then echo "Docker Engine (nativo) corriendo."; exit 0; fi
  if activo; then sin_permiso; exit 1; fi
  if [[ "$MODO" == "status" ]]; then
    echo "Docker Engine (nativo) está caído ($(systemctl is-active docker 2>/dev/null))."
    exit 1
  fi
  echo "Docker Engine (nativo) está caído. Levantándolo…"
  if ! sudo -n systemctl start docker 2>/dev/null; then
    echo "Levantarlo pide sudo con contraseña: que el operador corra «sudo systemctl start docker»." >&2
    exit 1
  fi
  INICIO=$SECONDS
  while (( SECONDS - INICIO < TIMEOUT )); do
    if responde; then echo "Docker Engine respondiendo tras $(( SECONDS - INICIO )) s."; exit 0; fi
    activo && ! responde && { sin_permiso; exit 1; }
    sleep 2
  done
  echo "Docker Engine no respondió en ${TIMEOUT} s: «journalctl -u docker -n 50» dice por qué." >&2
  exit 1
fi

# --- Docker Desktop -----------------------------------------------------------

SHIM="/mnt/c/Program Files/Docker/Docker/resources/bin/docker.exe"
DESKTOP_EXE="C:\\Program Files\\Docker\\Docker\\Docker Desktop.exe"
SETTINGS="/mnt/c/Users/$(powershell.exe -NoProfile -Command '$env:USERNAME' 2>/dev/null | tr -d '\r\n')/AppData/Roaming/Docker/settings-store.json"
DISTRO="${WSL_DISTRO_NAME:-Ubuntu}"

cliente_docker() {
  local encontrado
  encontrado="$(command -v docker 2>/dev/null)"
  if [[ -n "$encontrado" ]]; then echo "$encontrado"; return; fi
  [[ -x "$SHIM" ]] && echo "$SHIM"
}

DOCKER="$(cliente_docker)"
if [[ -z "$DOCKER" ]]; then
  echo "No encuentro el cliente de docker (ni en PATH ni en $SHIM)." >&2
  exit 1
fi

daemon_ok() { "$DOCKER" ps -q &>/dev/null; }

# Docker Desktop corriendo = su distro publica el socket compartido.
SOCKET_DESKTOP="/mnt/wsl/docker-desktop/shared-sockets/guest-services/docker.proxy.sock"
desktop_corriendo() { [[ -S "$SOCKET_DESKTOP" ]]; }

# Integración prendida. Con Docker Desktop corriendo, la integración es lo que
# crea /var/run/docker.sock en la distro: ésa es la prueba. El cliente en el
# PATH no lo es — /usr/bin/docker es un symlink a cli-tools que sobrevive con la
# integración apagada (pasó el 2026-12-07: el script dijo «prendida», esperó
# 180 s al daemon y pidió atención manual sin decir cuál). Con Docker cerrado no
# hay socket, así que se mira el cliente como antes.
integracion_ok() {
  if desktop_corriendo; then
    [[ -S /var/run/docker.sock ]]
    return
  fi
  local encontrado
  encontrado="$(command -v docker 2>/dev/null)" || return 1
  [[ -n "$encontrado" && "$encontrado" != /mnt/c/* ]]
}

aviso_integracion_apagada() {
  echo "Docker Desktop está corriendo, pero la integración WSL de «$DISTRO» está apagada (no hay /var/run/docker.sock)." >&2
  echo "  Prendela en Docker Desktop: Settings → Resources → WSL integration → «$DISTRO» → Apply & restart." >&2
}

estado_integracion() {
  integracion_ok && echo "prendida" || echo "apagada (usando el shim de interop)"
}

# Sólo con Docker cerrado: escribe la distro actual en la lista de integradas.
prender_integracion() {
  [[ -f "$SETTINGS" ]] || { echo "  No encuentro settings-store.json; dejo la integración como está." >&2; return 1; }
  python3 - "$SETTINGS" "$DISTRO" <<'PY'
import json, sys
ruta, distro = sys.argv[1], sys.argv[2]
with open(ruta, encoding="utf-8-sig") as fh:
    cfg = json.load(fh)
distros = cfg.get("IntegratedWslDistros") or []
if not isinstance(distros, list):
    distros = []
if distro not in distros:
    distros.append(distro)
cfg["IntegratedWslDistros"] = distros
cfg["EnableIntegrationWithDefaultWslDistro"] = True
with open(ruta, "w", encoding="utf-8") as fh:
    json.dump(cfg, fh, indent=2)
print(f"  Integración WSL habilitada para «{distro}» en settings-store.json.")
PY
}

if [[ "$MODO" == "status" ]]; then
  daemon_ok && echo "Docker corriendo. Integración WSL: $(estado_integracion)." && exit 0
  if desktop_corriendo && ! integracion_ok; then aviso_integracion_apagada; exit 1; fi
  echo "Docker está caído. Integración WSL: $(estado_integracion)."
  exit 1
fi

if daemon_ok; then
  echo "Docker ya está corriendo. Integración WSL: $(estado_integracion)."
  # No se reinicia Docker por su cuenta para arreglar la integración: hay
  # contenedores vivos y bajarlos sorprendería a quien los esté usando.
  integracion_ok || echo "  Para prenderla hace falta reiniciar Docker: cerralo y volvé a correr este script."
  exit 0
fi

command -v powershell.exe &>/dev/null || {
  echo "Docker está caído y no hay powershell.exe para levantarlo desde WSL." >&2
  exit 1
}

# Desktop ya abierto y sin integración: esperar al daemon no sirve, y prenderla
# exige reiniciar Docker con contenedores vivos. Lo decide el operador.
if desktop_corriendo && ! integracion_ok; then
  aviso_integracion_apagada
  exit 1
fi

echo "Docker está caído. Levantando Docker Desktop…"
if (( ARREGLAR_WSL )) && ! integracion_ok; then
  prender_integracion || true
fi

powershell.exe -NoProfile -Command "Start-Process -FilePath '$DESKTOP_EXE'" >/dev/null 2>&1

# Docker Desktop abre la app mucho antes de que el engine acepte conexiones:
# se espera al daemon, no al proceso.
INICIO=$SECONDS
while (( SECONDS - INICIO < TIMEOUT )); do
  if daemon_ok; then
    echo "Docker respondiendo tras $(( SECONDS - INICIO )) s. Integración WSL: $(estado_integracion)."
    exit 0
  fi
  sleep 5
done

echo "Docker no respondió en ${TIMEOUT} s. Puede necesitar atención manual (login, actualización pendiente)." >&2
exit 1
