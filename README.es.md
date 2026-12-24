# OBEY: STOP and LEARN

**¿Tu IA no te respeta? ¿Hace lo que quiere? ¿Falla, cambia una palabra y te entrega lo mismo?**

Ponle un freno. **Si falla dos veces, no hay tercer intento hasta que investigue de verdad.** Tú eliges cuánto: desde lo básico hasta un ejército de agentes.

Un plugin para Claude Code.

[Read in English](README.md)

A veces Claude repite lo mismo con cambios mínimos, una y otra vez. Escribirle "investiga primero" en `CLAUDE.md` sirve hasta que se le olvida, y "lee una guía" se cumple con un manual básico. Este plugin usa hooks: la revisión corre aunque Claude no se acuerde.

## Qué hace

| Cuándo | Qué pasa |
|---|---|
| Algo falla una vez | Claude recibe un aviso: buscar la causa, pensar tres y cambiar algo concreto |
| Lo mismo falla dos veces seguidas | **El tercer intento queda bloqueado** hasta investigar |
| Dices que un resultado generado salió mal ("no sirve", "sigue mal") | No puede volver a generar hasta investigar |
| Edita el mismo archivo 6 veces en un pedido | Recibe un aviso de que puede estar dando vueltas (no se bloquea) |

Claude te pregunta cuánto investigar, y el hook lo mide en el registro de la sesión:

| Nivel | Búsquedas | Páginas o guías abiertas | Enlaces en el informe | Agentes |
|---|---|---|---|---|
| 1 básico | 1 | 1 | sin informe | 0 |
| 2 medio | 3 | 3 | 4 | 0 |
| 3 avanzado | 6 | 6 | 10 | 0 |
| 4 extremo | 6 | 6 | 20 | 3 |
| 5 atómico | 6 | 6 | 35 | 6 |
| + periférica | 3 más | | | |

La **búsqueda periférica** mira alrededor del problema y debe traer al menos tres opciones nuevas que no estabas buscando. El informe exige tres causas posibles y un "Antes / Ahora" con un método distinto. Escribe `nivel 0` para seguir sin investigar.

## Instalar

```
/plugin marketplace add VikingoGarage/obey-stop-learn
/plugin install obey-stop-learn@obey-stop-learn
```

Después abre una sesión nueva. Necesita Python 3.8 o más nuevo y `sh` (en Windows, Git Bash). Sin Python el freno queda apagado y no rompe nada.

## Ajustes

Crea `~/.claude/obey-stop-learn/levels.json` solo con lo que quieras cambiar:

```json
{
  "failures_to_block": 3,
  "levels": { "2": { "name": "medio", "searches": 2, "sources": 2, "links": 2, "agents": 0 } }
}
```

Los informes se guardan en `~/.claude/obey-stop-learn/reports/`. Para usar otra carpeta, define `OBEY_STOP_LEARN_HOME`.

## Límites

- Mide cantidad y estructura, **no calidad**. La investigación la juzgas tú con el resumen.
- Los niveles 4 y 5 lanzan varios agentes y gastan mucho de tu plan.
- No ve un trabajo remoto que falla después de aceptado, ni un mal resultado del que nadie se queja. Díselo a Claude.
- Reconoce las quejas por frases en español e inglés, así que algunas se le escapan.
- Nunca bloquea las herramientas que controlan el navegador o el escritorio.
- Si falla un script suelto, hace el nivel 1 sin preguntarte.
- Lee el formato de registro de Claude Code, que puede cambiar entre versiones. Si no lo entiende, deja pasar.

## Privacidad y seguridad

Los hooks corren en tu computadora: sin red y sin telemetría. Leen el final del registro de la sesión y la carpeta de informes, y no escriben nada. Todo el código está en [`hooks/brake.py`](hooks/brake.py). Léelo antes de instalar, como con cualquier hook.

## Pruebas

```
python tests/test_brake.py
```

## Créditos

Hecho con Claude Code. Dos ideas salieron de mirar otros proyectos, sin copiar código: descartar varias hipótesis y cambiar de método ([tanweai/pua](https://github.com/tanweai/pua)), y notar las vueltas al editar (`loop-detect.sh` de `@tansuasici/claude-code-kit`).

Por Bévolo Iván ([VikingoGarage](https://github.com/VikingoGarage)). Licencia MIT.
