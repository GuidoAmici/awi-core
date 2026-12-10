# Los discos de WSL sólo crecen: se compactan solos

Los VHDX de Ubuntu y de Docker crecen con el uso y nunca devuelven espacio: borrar 20 GB adentro de Linux deja el archivo igual en C:. El 2026-10-17 C: llegó a **0 bytes libres** —el archivo de paginación creció con la memoria agotada y se comió lo último—, y WhatsApp y Discord perdieron la sesión: hubo que reenlazarlos desde el celular.

[`compactar-wsl.ps1`](../../.claude/skills/shared/scripts/windows/compactar-wsl.ps1) borra los `node_modules` de `~/GitHub` que ningún proceso esté usando, apaga WSL y compacta cada VHDX con `diskpart`. Corre en Windows, no en WSL —tiene que apagarlo—, así que la copia que se ejecuta vive en `%USERPROFILE%\scripts\` y ésta es la fuente.

| Modo | Quién lo corre | Qué hace |
|---|---|---|
| manual | `Compactar WSL.cmd` del Escritorio | pregunta antes de borrar y antes de apagar WSL |
| `-Auto` | la tarea programada *Compactar WSL automatico*, cada 15 min | nada, salvo que C: tenga menos de 15 GB libres **y** estén cerrados WSL, VS Code, Cursor y Docker Desktop |

Con C: bajo el mínimo y WSL abierto, `-Auto` no apaga nada: avisa con una notificación de Windows, como mucho cada 2 h, para que el operador cierre todo cuando termine. Si una compactación no alcanzó a subir C: sobre el mínimo, no se repite hasta 6 h después. Si arrancar WSL para borrar levantó un runner de Actions que tomó un job, se posterga.

La tarea se instala una vez con `instalar-compactacion-automatica.cmd`, que pide permisos de administrador esa única vez: la tarea nace con privilegios elevados y después no pregunta. Al cambiar el script, copiá los dos archivos a `%USERPROFILE%\scripts\`.

Los worktrees de ramas terminadas son la otra parte del disco que nadie suelta: los borra `worktree.py sweep` ([worktrees-paralelos.md](worktrees-paralelos.md)).
