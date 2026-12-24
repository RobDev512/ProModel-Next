# Motor 07 · Rutas y traslados

Abre cada ejemplo con una réplica, semilla 42, calentamiento 0 y 120 minutos. Ejecuta con F5. Revisa Resumen, Tablas y Animación.

| Modelo | Piezas | Prensa | PrensaB | Tiempo medio |
|---|---:|---:|---:|---:|
| PrensasALT.pmnext | 10 | 5 | 5 | 12 min |
| PrensasPROB.pmnext | 20 | 12 | 8 | 22.8 min |

La tabla Rutas suma los traslados iniciados, incluidos los de EXIT. Cada pieza recorre dos rutas en estos ejemplos. Al terminar todos los viajes el conteo de rutas dobla las salidas. Con un horizonte de 0.5 minutos por consola el ejemplo ALT tiene dos en tránsito y ocho en Fila.

## Editar en Procesos

Cada fila representa una salida del mismo par de entidad y locación. Usa bloque 1 y destinos distintos. Escribe la operación común en la primera fila y deja las demás vacías o repite la misma operación. La operación se ejecuta una sola vez.

- FIRST 1 seguido de una o más filas ALT toma el primer destino libre en orden. Si todos están ocupados, la pieza sigue en origen y espera la primera plaza que se libere. EXIT solo puede ir al final.
- PROB 70% y PROB 30% sortean un destino una vez por pieza. Si se ocupa, la pieza espera ese destino. Los pesos positivos deben sumar 100%. Cambia 30% por 25% y verifica el rechazo. Las frecuencias observadas pueden variar.
- Movimiento acepta 30 seg, MOVE FOR 1 min o MOVE FOR e(2)min. Sin unidad se usa la unidad del modelo. Vacío significa traslado instantáneo. El destino reserva plaza al partir. Su ocupación medida comienza al llegar. El origen se libera al partir. Un viaje a EXIT cuenta como salida al finalizar.
- La reproducción interpola viajes entre eventos registrados en la primera réplica. La velocidad sigue siendo por movimiento. Las estadísticas cubren toda la ejecución aunque la traza alcance su límite.
- Sigue vigente la restricción de rutas sin ciclos. Las reglas descritas son la sintaxis de ProModel Next. Falta validar equivalencia con modelos externos.

Control de regresión con PrensaFIFO.pmnext, 480 min y semilla 42. Se esperan 98 generadas, 94 salidas y 13.03 min.
