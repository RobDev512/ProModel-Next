# Motor 14 · Variables, atributos y expresiones

- **Variable:** un solo valor para todo el modelo.
- **Atributo:** un valor propio de cada pieza, que viaja con ella y desaparece al salir.

Pruebas automáticas: tests/test_motor14.py.

## Sintaxis

| Uso | Ejemplo |
|---|---|
| Asignar | `Total = Total + 1` |
| Sumar o restar | `INC Total` · `DEC Total, 2` |
| Tiempo calculado | `WAIT Peso * 0.8 min` · `USE Operario FOR Peso min` · `MOVE FOR Distancia / 50 min` |
| Distribución calculada | `WAIT N(Peso, 0.2) * Factor min` |
| Operadores | `+ - * / ^ MOD` y paréntesis |
| Funciones | `ROUND TRUNC ABS SQRT MIN MAX` |
| Reloj | `CLOCK()` en la unidad del modelo · `CLOCK(h)` |
| Piezas en una locación | `CONTENTS(Fila)` · `CONTENTS("Fila 1")` |

Las mayúsculas no importan. La unidad se escribe al final. Una variable entera descarta los decimales al asignar.

## Pasos manuales en Windows

1. Abre examples/PiezasConPeso.pmnext. En Variables y atributos aparecen En_sistema, Terminadas, Kilos y Peso, con el lugar donde se usan.
2. Ejecuta con F5 (480 min, semilla 42). Se esperan 98 generadas, 97 salidas y media 4.22 min. En Tablas, Variables por réplica muestra Terminadas 97, Kilos 341.494 y En_sistema con media 0.856573.
3. Añade la variable Meta, real, inicial 12.5. Cambia su tipo a Entera: queda en 12. Renómbrala a Objetivo y elimínala.
4. Renombra Peso a Masa. En Procesos y Arribos el texto cambia. Repite la corrida: mismos resultados.
5. Intenta eliminar Masa. El aviso indica dónde se usa.
6. Edita la ruta de Prensa y escribe `WAIT Masa * min`. Aparece un aviso ámbar; al corregirlo desaparece.
7. En Inicio, quita un modelo de Recientes con su botón ✕. El archivo sigue existiendo.
8. Regresión: ZonaProduccion da 98, 94 y 13.03 min.

No guardes los cambios en el ejemplo.

## Límites

- Todavía no hay condiciones IF; son el siguiente bloque.
- Los atributos no se pueden usar en Frecuencia, porque aún no existe la pieza.
- Un tiempo negativo detiene la corrida con una explicación; no se recorta a cero.
- El asistente ƒx no edita expresiones; se escriben en el campo.
- Los modelos guardados con el esquema 12 no se abren en v1.0.0-alpha.1.
