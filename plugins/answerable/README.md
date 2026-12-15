# answerable

Una respuesta larga puede tener todo lo que el lector necesita y aun así no decirle
dónde está nada. `answerable` le da forma fija: cinco bloques con encabezado, cada
ítem abierto por su TLDR, preguntas con número fijo, ningún identificador sin enlace ni paráfrasis y todo comando
dirigido a vos listo para pegar.

**Qué querés que haga:** instalarlo y abrir una sesión — no hay configuración.
**Qué obtenés:** respuestas que se contestan con «191. A».
**Por qué vale la pena:** aceptar una de tres propuestas deja de costar un párrafo.

## Instalación

```bash
cd /donde/quieras && \
claude
```

Y adentro de la sesión:

```
/plugin marketplace add GuidoAmici/awi-core
/plugin install answerable@awi
```

El plugin no tiene repo propio: `GuidoAmici/answerable` no existe. Se instala desde `GuidoAmici/awi-core`, cuyo marketplace se llama `awi`. No hace falta estar logueado en GitHub.

## Qué hace

Un hook de `SessionStart` inyecta [`rules/answerable.md`](rules/answerable.md) al
abrir cada sesión. No hay skills, no hay comandos y no hay estado: las reglas rigen
desde el primer turno o no rigen. Lo inyectado es la norma, corta; el porqué y los
ejemplos están en [`rules/answerable-detalle.md`](rules/answerable-detalle.md), que el
agente lee cuando duda.

Las cuatro reglas son independientes y se aplican juntas:

| Regla | Qué produce |
|---|---|
| Cinco bloques | Qué hice · Qué tenés que saber · Hilos abiertos · Qué propongo · Qué necesito de vos, con número fijo en cada pregunta |
| El TLDR va primero | Leer sólo las negritas alcanza para tener la respuesta entera |
| Ningún identificador viaja desnudo | `#47` siempre llega clickeable, con qué es y por qué se menciona |

En las respuestas, los issues y PRs los vuelve clickeables el mod
[linkify](https://github.com/babarot/claude-linkify), no `answerable`. AWI lo
instala solo; fuera de AWI, sin linkify esas referencias quedan como texto:

```
/plugin marketplace add babarot/claude-linkify
/plugin install linkify@claude-linkify
```

Linkify pide una versión de Claude Code con mods (2.1.291 o posterior).
| Los comandos se pegan y corren | Un bloque que copiás sin editar ni una ruta |

## Origen

Salió de [AWI](https://github.com/GuidoAmici/awi-core), donde las reglas vivían
dentro del harness y por eso sólo regían en un repo. Acá viajan a cualquier sesión.

## Licencia

MIT.
