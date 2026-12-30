# Importar de ProModel

Pruebas automáticas: tests/test_importar_*.py y tests/test_lienzo_ocho_puntos.py. Las muestras privadas de ProModel se usan si están en tests/muestras; si no, esas pruebas se omiten.

## Pasos manuales en Windows

1. Importa un `.mod`. La revisión pide la unidad de tiempo solo si algún tiempo no trae la suya. La duración sin unidad se propone en horas.
2. Elige Después. El modelo se puede consultar, F5 está desactivado y Archivo › Revisar importación vuelve a abrir la revisión.
3. Acepta con «Ya lo revisé, permitir simular» y presiona F5. Guarda como, cierra y abre: sigue permitiendo simular.
4. Importa un `.txt`. Si tiene secciones que no se leyeron, la revisión las nombra.
5. En el lienzo, con Seleccionar, haz clic en una locación: aparecen ocho puntos. Cambia el tamaño desde una esquina y desde un lado.
6. Haz lo mismo con un texto y una figura de Decorar. Prueba Shift en una esquina.
7. Ctrl+Z deshace cada cambio en un solo paso.
8. Con Editar gráfico los ocho puntos se ocultan y la figura se edita como antes.

## Recursos, redes, variables, fallas y turnos

Siete ejemplos de ProModel, guardados con la versión 2016 y exportados también a texto: E01 recurso fijo y TURN, E02 variables, E03 red y ACCUM, E04 atributos y condiciones, E05 fallas, ALL e IF, E06 recurso móvil, E07 turno. El `.mod` y el `.txt` de cada uno, y los de las actividades y variantes anteriores, dan el mismo modelo: 20 pares.

1. Importa E06_RecursoRed.mod: el lienzo muestra la red, y Recursos, tres unidades de Operator con base en N1.
2. Simúlalo en vivo: los operarios acuden, cargan y se mueven por la red.
3. Importa E07_Turnos.mod con el `.sft` en la misma carpeta: Turnos y fallas muestra el horario y sus tres descansos.
4. Quita el `.sft` e importa otra vez: la revisión dice qué turno falta y de quién es.
5. En Procesos, cambia una regla a IF sin condición: la app pide completarla.

## Fallas, turnos y recursos en ProModel 2016

Corridas del 24 de diciembre de 2026 con los ejemplos.

| Medida | ProModel | ProModel Next |
|---|---|---|
| E05, paros del torno, cada 120 min | 122, 245 y 366 | Al salir la pieza que tenía en 120, 240 y 360 |
| E05, paros de la fresa, cada 200 min | 207 y 401 | Al salir la pieza que tenía en 200 y 400 |
| E06, 2000 horas, salidas | 5,956.67 con 3 réplicas | 5,984 ± 87 con 30 réplicas |
| E06, tiempo en el sistema | 160.28 min | 170 ± 31 min |
| E06, operarios ocupados, con viajes | 50 % | 50.4 % |
| E07, inicio y fin | Lunes 8:00 a viernes 17:00 | Igual |

E07 no corre en ProModel 2016 porque su turno es un `.sft` antiguo; aquí sí se lee.

## Comparación con ProModel 2016

Modelo de siete locaciones, 2160 horas y tres réplicas. Aquí, semillas 42 a 44. ProModel, valores de las tablas de Output Viewer.

| Medida, promedio de tres réplicas | ProModel | ProModel Next |
|---|---|---|
| Piezas que llegan | 66,564 | 66,293 |
| Salidas | 31,755.67 | 31,802.33 |
| Tiempo en el sistema | 23.60 días | 23.32 días |
| Contenido medio de Recepción | 17,372 | 17,199 |
| Utilización de Lavado | 85.30 % | 85.31 % |
| Utilización de AlmacenPintura | 93.58 % | 93.53 % |
| Utilización de Pintura | 99.99 % | 99.96 % |
| Utilización de AlmacenHorno | 99.46 % | 99.38 % |
| Utilización de Horno | 99.99 % | 99.97 % |
| Utilización de Inspección | 73.47 % | 73.76 % |
| Lavado en parte y lleno | 56.91 y 43.09 % | 56.9 y 43.1 % |

ProModel usa horas en la duración sin unidad, y lo dice en Opciones de simulación. Ese modelo tiene el reloj en 0.001 día: cada tiempo se redondea a múltiplos de 1.44 min y la media de `e(2)` baja a 1.958. Sin ese redondeo entraban 64,889 piezas y el tiempo en el sistema quedaba en 22.83 días.

Lo que resta es del tamaño esperado entre corridas con números al azar distintos.

## Resultados con varias réplicas

1. Ejecuta con 3 réplicas: el título dice «Promedio de 3 réplicas» y Total salidas es el promedio.
2. Con una réplica los números son enteros, como antes.
3. Cambia Precisión del reloj con resultados en pantalla: la app pide ejecutar otra vez.

## Conversiones

| ProModel | ProModel Next |
|---|---|
| `U(media, semirrango)` | `U(mínimo, máximo)` |
| `T(a, b, c)` | `TRI(a, b, c)` |
| `L(media, desviación)` | `LOGN(mediana, sigma)` |
| `ER(media, k)` | `GAMMA(k, media / k)` |
| `G(a, b)` y `W(a, b)` | `GAMMA(a, b)` y `WEIBULL(a, b)` |
| Número de flujo al final | Se omite |
| Regla «Más tiempo» | Orden de llegada |
| `TURN 1`, `0.3 1`, `IF x < 5, 1` | `TURN`, `PROB 30%`, `IF x < 5` |
| `RAND(x)` | `U(0, x)` |
| Entidad ALL | Una fila por cada entidad que pasa |
| Variable local | Atributo |
| Varias unidades | Una locación con la capacidad total |
| `ROUTE 2` | `Bloque_ruta = 2` y rutas con `IF Bloque_ruta = 2` |
| Ruta con cantidad 3, u otro bloque | `SPLIT 3 AS` o `CREATE 3 AS` en la operación |
| Dos procesos de una entidad en la misma locación | Uno, con el atributo `Paso_proceso` |
| Tabla de funciones | Subrutina con `RETURN` |
| Atributo de locación | Arreglo con una casilla por locación |

## ProModel 2016 con modelos exportados

Corridas del 30 de diciembre de 2026: ocho horas, una réplica en ProModel y 40 aquí, con su desviación estándar.

| Ejemplo | Salidas en ProModel | Salidas aquí | Tiempo en ProModel | Tiempo aquí |
|---|---|---|---|---|
| Embotelladora, transportadores | 314 | 314.4 ± 17.2 | 10.22 min | 10.33 ± 0.78 min |
| Montacargas, red y recurso móvil | 72 | 71.0 ± 4.3 | 61.58 min | 46.37 ± 17.24 min |
| HoraPico, ciclo de arribo | 148 | 143.6 ± 12.1 | 38.29 min | 37.33 ± 4.71 min |

También terminaron sin errores Ensamble, TallerDeMuebles, EmpaqueEnCajas, CamionDeReparto, ClasificacionPorPeso y TurnosYFallas.

E05 durante 400 horas, con su banda de inspección: 5,913 salidas en ProModel y 5,899 aquí.

Pasos manuales:

1. Abre Embotelladora, elige Archivo › Exportar a ProModel y guarda.
2. Ábrelo en ProModel 2016 y presiona F10. Editar y Construir aparecen apagados.
3. Importa ese mismo archivo aquí: da los mismos resultados que el original con el reloj en Exacto.

## Límites

- De 154 modelos de prueba, uno no se lee por su red de grúas y dos son submodelos sin entidades. De los demás, 32 usan algo sin equivalente: `MATCH`, `READ`, `OWNEDRESOURCE`, `ENTITY( )`, `GET` en el movimiento, `LOAD … IFF`, o las reglas UNTIL FULL, BACKUP, EMPTY, DEP y CONTINUE. La revisión señala la fila.
- El texto de ProModel no dice qué locaciones son transportadores ni las medidas de las entidades.
- Una falla solo se importa si su lógica es un tiempo. Las que cuentan entradas y los tiempos de preparación se omiten, con aviso. En un turno, todos sus días tienen el mismo horario.
- Las prioridades y las redes donde no se puede rebasar se tratan como normales, con aviso.
- Una red medida en tiempo se convierte a distancias, y todo lo que se mueve en ella va a 100 por minuto.
- La cantidad al azar de un ciclo de arribo se cambia por su promedio.
- La velocidad y el largo de una fila que no es transportador no se usan.
- Se reconoce la precisión del reloj de 0.01 y 0.001, en cualquiera de sus unidades. Con otra, la revisión avisa y no se redondea.
- Las figuras se reconocen solo si el modelo usa la biblioteca estándar, PROMOD.GLB, de ProModel 2016.
- ProModel pierde las llegadas que no caben; aquí esperan afuera.
- Beta, Poisson y otras distribuciones sin equivalente se deben cambiar a mano.
- El tamaño normal de una locación es el mínimo. Los arribos y EXIT no cambian de tamaño.
- No se exportan turnos, escenarios ni lo agregado con Decorar, salvo las variables. ProModel muestra solo el valor, sin el nombre, y cada variable en un solo lugar.
- Una variable importada entra con el tamaño y el color de esta app, cerca de donde estaba y sin tapar locaciones.
