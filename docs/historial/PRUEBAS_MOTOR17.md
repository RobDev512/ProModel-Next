# Motor 17 · Recursos móviles

Pruebas automáticas: tests/test_motor17.py. Un cálculo independiente reproduce los viajes de un montacargas con 60 piezas al azar, con tres bases, con y sin regreso, incluidas las interrupciones.

Estado: 625 aprobadas y 3 omitidas en Linux sin pantalla. Pasos manuales validados en Windows el 23 de diciembre de 2026, también con animación en vivo y en tema claro (panel de Recursos). Después de esa revisión se agrandó y afinó el dibujo de las unidades en la animación; Robert lo validó en Windows el mismo día.

## Cómo trabaja

1. La pieza termina su operación, aparta lugar en el destino y pide el recurso. Mientras espera, sigue ocupando su locación.
2. Va la unidad libre que llegue antes. Si iba de regreso a su base, termina el tramo en curso y cambia de rumbo.
3. Recoge la pieza, la lleva y la deja. Con THEN FREE queda libre; si nadie la pide, regresa a su base.

## Pasos manuales en Windows

1. Abre examples/Montacargas.pmnext y ejecuta con F5 (480 min, semilla 42). Se esperan 80 generadas, 68 salidas y media 32.95 min. En Tablas, Montacargas tiene 214 viajes con carga.
2. Pulsa Ver animación. Dos montacargas recorren los pasillos; la caja va encima cuando la llevan.
3. En Recursos cambia Unidades a 1 y ejecuta: 59 salidas y media 69.92 min. Con 3: 71 salidas y 31.43 min. Restaura con Ctrl+Z.
4. En el panel Movimiento de Montacargas borra la velocidad con carga y escribe 0. Aparece un aviso y se conserva la anterior.
5. Apaga «Se mueve por una red». Un aviso indica que transporta piezas y no cambia.
6. Regresión: RedDeCaminos da 80, 68 y 39.62 min; ZonaProduccion 98, 94 y 13.03.

No guardes los ejemplos.

## Límites

- Cada unidad lleva una pieza a la vez y las unidades pueden cruzarse en un tramo.
- Las solicitudes se atienden en orden de llegada, sin prioridades.
- Un recurso móvil trabaja en una sola red y no llega a EXIT.
- Los tiempos para recoger y dejar son fijos.
- Los modelos guardados con el esquema 14 no se abren en v1.0.0-alpha.2.
