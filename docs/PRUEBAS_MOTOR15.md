# Motor 15 · Condiciones y editor de varias líneas

Pruebas automáticas: tests/test_motor15.py. Incluyen 2000 condiciones y 400 programas al azar comparados con Python.

Estado: 484 aprobadas y 3 omitidas en Linux sin pantalla. Condiciones, editor y regresiones comprobados en Windows el 22 de diciembre de 2026. Tres ajustes son posteriores a esa prueba y falta verlos en Windows: letra Consolas, inicio del texto visible en el formulario y paso 5.

## Sintaxis

| Uso | Ejemplo |
|---|---|
| Una instrucción por rama | `IF Peso > 4 THEN WAIT 5 min ELSE WAIT 2 min` |
| Varias instrucciones | `IF Peso > 4 THEN BEGIN WAIT 5 min; INC Pesadas END` |
| Varios casos | `IF Tipo = 1 THEN WAIT 1 min ELSE IF Tipo = 2 THEN WAIT 2 min ELSE WAIT 3 min` |
| Comparar | `= <> < > <= >=` (también `==` y `!=`) |
| Combinar | `AND OR NOT` y paréntesis |

NOT se evalúa antes que AND, y AND antes que OR. `{ }` equivale a `BEGIN END`. Las instrucciones se separan con punto y coma o salto de línea.

## Pasos manuales en Windows

1. Abre examples/ClasificacionPorPeso.pmnext y ejecuta con F5 (480 min, semilla 42). Se esperan 98 generadas, 97 salidas, media 4.81 min, Pesadas 29 y Ligeras 68.
2. Edita la ruta de Prensa y pulsa el botón de editor amplio junto a ƒx. El texto aparece en varias líneas, con colores y «Sintaxis correcta.»
3. Borra el 4 de la condición. Aparece un aviso ámbar; al escribirlo de nuevo desaparece.
4. Prueba la plantilla Condición e Insertar nombre. Cancela: la operación no cambia.
5. En la tabla Procesos, haz clic en la operación de Prensa: se abre el editor amplio. En una operación de una línea se edita la celda.
6. En el formulario de ruta escribe `WAIT Peso * min`. La ventana crece con el aviso y la consola no muestra `setGeometry` para ProcessDialog.
7. Regresión: ZonaProduccion da 98, 94 y 13.03 min; PiezasConPeso da 98, 97 y 4.22 min.

No guardes los cambios en el ejemplo.

## Límites

- Las condiciones no eligen el destino de la pieza; la ruta sigue usando FIRST o probabilidades.
- No hay ciclos (WHILE) ni espera hasta que se cumpla una condición (WAIT UNTIL).
- Un modelo con IF no se puede simular en una versión anterior a Motor 15.
