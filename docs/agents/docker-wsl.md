# Docker apagado lo levantás vos

Todo lo que dependa de contenedores —el stack local de Supabase, los tests que lo usan, el barrido de stacks, los runners de CI que levantan Supabase— falla con `failed to connect to the docker API` o `Cannot connect to the Docker daemon` si el daemon no responde.

**Eso no es un pedido para el operador.** Si necesitás Docker y está caído, levantalo:

```bash
bash .claude/hooks/docker-up.sh
```

Si ya estaba corriendo sale enseguida sin tocar nada. `docker-up.sh status` responde sin levantar nada. Sale con 1 sólo cuando hace falta el operador de verdad, y el mensaje dice qué hacer; recién ahí se lo pedís.

El script reconoce las dos formas de tener Docker en WSL2, y prueba primero la nativa.

## Docker Engine nativo (recomendado)

El engine vive dentro de la distro (paquetes `docker.io`, `docker-compose-v2` y `docker-buildx` de Ubuntu) como el servicio `docker` de systemd, habilitado: **arranca solo con WSL**, sin Docker Desktop ni una sesión de Windows abierta. Por eso los runners de CI encuentran Docker apenas arrancan.

- El cliente es `/usr/bin/docker` (del paquete) y el socket `/var/run/docker.sock`, del grupo `docker`. El usuario tiene que estar en ese grupo; si no, el daemon corre pero `docker ps` da permiso denegado, y el script lo dice.
- Si el servicio está caído, el script intenta `sudo -n systemctl start docker`. Sin sudo sin contraseña, sale con 1 y le pide al operador ese comando.
- Las imágenes y los volúmenes viven en `/var/lib/docker`, dentro del disco de la distro (`ext4.vhdx`).
- `docker` no anda desde PowerShell: el engine es sólo de WSL.

Con el engine nativo, el script **nunca abre Docker Desktop**: prenderle la integración WSL pisaría el `/usr/bin/docker` del paquete.

## Docker Desktop (si la distro no tiene el servicio `docker`)

Docker Desktop corre en Windows y WSL2 le habla por un named pipe. Cuando está cerrado —después de un `wsl --shutdown`, al reiniciar la máquina— el script lo lanza por `powershell.exe` y espera al **daemon**, no al proceso: la app abre mucho antes de que el engine acepte conexiones.

Que `docker` esté en el PATH no quiere decir que la integración esté prendida. Hay dos caminos de WSL2 al engine de Desktop:

| | Dónde vive el cliente | Cómo es |
|---|---|---|
| **Integración WSL** | `/usr/bin/docker` | binario Linux, habla por socket. Rápido, y es lo que esperan `supabase` CLI y testcontainers |
| **Interop** | `/mnt/c/…/resources/bin/docker` | script `sh` que cruza a Windows en cada llamada. Anda, pero es lento y traduce rutas distinto |

**Bajo `/mnt/c` es interop**, y entonces la integración está apagada. El script la prende escribiendo la distro en `IntegratedWslDistros` de `settings-store.json`, sólo con Docker **cerrado** —Desktop lee ese archivo al arrancar y lo pisa al salir—. Con Docker ya corriendo avisa y no reinicia nada: hay contenedores vivos.

La compactación de los discos de WSL, el de Docker incluido, está en [discos-wsl.md](discos-wsl.md).
