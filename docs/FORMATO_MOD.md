# ProModel Next — MOD format, investigación 0.1

## Alcance
Perfil experimental de solo lectura basado en 4 actividades y 16 muestras R00–R15 de ProModel 2016 9.3.0.2051. No es una especificación oficial ni un formato universal. No incluye código o bibliotecas propietarios. No se distribuyen las muestras originales. Mantener datos privados fuera del repositorio. Revisar las condiciones de licencia aplicables antes de ampliar la investigación.

## Observaciones verificadas
- Firma observada `88 AF 67 42`; otras versiones de ejemplos usan firmas distintas y se rechazan.
- Cadenas: longitud uint16 little-endian seguida de bytes compatibles con Windows-1252; no terminador obligatorio.
- R01: duración en 0x18, entidad en 0x110, contador de locaciones en 0x166, capacidad Prensa en 0x21B, arribo en 0x242 y operación en 0x2D5. Estas posiciones son específicas de R01.
- R02/R03/R04/R12 cambian un byte en la propiedad controlada. R09 y R10 tienen cabecera idéntica pese a contenidos distintos; no se conoce el algoritmo de los 16 bytes variables.
- La duración es texto; R13 contiene `2400 min`. Para `2400` sin unidad no inferimos la unidad desde el binario.
- Las entidades tienen contador y registros con nombre, velocidad y dos cadenas de dimensiones. El lector recorre tamaños variables, pero salta bloques todavía opacos.
- Las locaciones tienen contador, nombre, datos gráficos variables y capacidad textual. El lector reconoce un patrón final de registro con índice consecutivo de base cero; rechaza coincidencias ambiguas. Es una heurística de este perfil, no una gramática general de los gráficos.
- Arribos: contador, referencias de base uno, frecuencia, ocurrencias, cantidad y primera vez. El valor vacío se conserva. Se saltan 49 bytes por registro y 4 al final de sección; significado pendiente.
- Procesos: referencias a entidad y locación, operación opcional, ruta simple, salida explícita o vacía, movimiento opcional y cantidad de ruta. Destino cero equivale a EXIT en las muestras. Se interpretan los prefijos de registros según las actividades observadas, no como reglas universales.
- R00, R05 y R06 contienen un registro vacío final de 47 bytes que incrementa el contador de procesos; se reconoce su patrón exacto y se omite con un contador explícito. No se interpreta su función interna.

## Ampliación · 24 de diciembre de 2026

Siete ejemplos más, comparados con su exportación de texto. El orden del archivo es: cabecera, archivos externos, tres catálogos que deben estar vacíos, variables, atributos, tres catálogos vacíos, entidades, locaciones, arribos, redes, recursos y procesos; después de otra firma van los textos del fondo y, al final, los turnos.
- Tipos: 2 entero, 4 real. Entidad de un proceso: índice y clase, 1 entidad y 3 ALL.
- Reglas: 1 FIRST, 3 TURN, 9 probabilidad, 10 condición. Vistas solo en ejemplos antiguos: 2 MOST, 8 ALT, 11 RANDOM, 12 LU.
- Red: nodos con posición, tramos con factor, distancia y puntos, accesos como locación y nodo, y mapa de siguientes nodos, que se omite.
- Recurso: red o cero, nombre, unidades y, si es móvil, nodos de base, descanso y fuera de turno, tiempos de carga y descarga en segundos y dos velocidades.
- Después de las réplicas: unidad de tiempo en el byte 2 (1 segundos, 2 minutos, 3 horas, 4 días) y de distancia en el 29 (1 pies, 2 metros). E08 está en horas y metros.
- Un recurso con el primer byte de su final en 1 regresa a su base.
- Con horario semanal o por fechas, la cabecera guarda inicio y fin, cada uno con segundo, minuto, hora, día, mes, año, día de la semana y semana; de ahí sale la duración.

## Descripción completa · 30 de diciembre de 2026

`src/promodel_next/io/formato_mod.py` describe cada registro una sola vez, para leerlo y para escribirlo. Con ella se leyeron 153 de 154 archivos y, los de la versión 2016, se volvieron a escribir idénticos byte por byte hasta el final de los procesos. Lo que decía la primera investigación sobre patrones y tamaños queda sustituido por ese archivo.

- Los primeros cuatro bytes son un número con la versión: 27.85 (2008), 42.66 (2010), 46.48 (2012), 54.19 (2014) y 57.92 (2016). Cambian pocos campos entre ellas.
- Orden: cabecera, macros, archivos externos, arreglos, subrutinas, vistas, variables, atributos, tablas de funciones, ciclos, distribuciones, entidades, locaciones, arribos, redes, recursos y procesos.
- Una banda es un gráfico de tipo 2 con marcas de transportador, acumulación y orientación, y sus textos de velocidad y largo.
- En una red, un byte dice si mide velocidad y distancia, el siguiente si se puede rebasar, y el último si ProModel debe calcular los caminos. Exportar usa esa marca y no escribe la tabla de caminos.
- En un bloque de rutas, el segundo byte de la primera ruta marca «entidad nueva».

### Sello de los archivos

Los 16 bytes que siguen a la versión son un sello de ProModel. Si no es el que espera, abre, simula e imprime el modelo, pero apaga Editar y Construir. Es una protección de ProModel y no se imita: los archivos exportados llevan ceros.

## Verificación reproducible

tests/test_exportar.py escribe y lee los ejemplos de la app, sin muestras privadas, y compara sus resultados. tests/test_importar_*.py usan además las muestras si están en tests/muestras.
