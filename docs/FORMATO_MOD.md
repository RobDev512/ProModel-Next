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

## Limitaciones y criterios de rechazo
El lector no interpreta toda la cabecera, unidades de duración implícitas, estadísticas, propiedades gráficas completas, reglas de rutas múltiples, lógica de arribos, recursos, turnos, escenarios, atributos ni otros bloques. Los JSON son de investigación, no ejecutables. No se genera ni modifica MOD. El lector rechaza firmas distintas, longitudes inválidas, referencias fuera de rango, patrones incompatibles y finales de locación ambiguos. Puede aceptar casos fuera de las muestras cuyos campos opacos difieran: una lectura exitosa no prueba compatibilidad total.

## Verificación reproducible
`verify_mod.py` compara nombres/velocidades, nombres/capacidades, 6 campos de arribos y 6 campos de procesos con los JSON de referencia cuando existen. También valida el cambio esperado de cada R00–R15 y rechaza cabeceras inválidas y archivos truncados al byte 24.

Resultado de esta ronda: 20/20 leídos; 4 actividades contrastadas con JSON, 16 variantes comprobadas. Los 54 registros de las actividades coinciden en los campos proyectados, no en la totalidad de las propiedades de ProModel.

## Próximos pasos
1. Probar muestras adicionales independientes, incluyendo locaciones con gráficos distintos, recursos, rutas múltiples y modelos sin arribos.
2. Diseñar esquema canónico de proyecto con versión y validación. Separar importación parcial de modelos ejecutables.
3. Integrar importación TXT validada en la aplicación antes de activar importación MOD general. Implementar motor propio y pruebas de eventos discretos.
