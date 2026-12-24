# Motor 18 · Turnos, descansos y fallas

Pruebas automáticas: tests/test_motor18.py. El calendario se compara minuto a minuto con el horario en turnos al azar, y las salidas de una locación con turno, contra un cálculo independiente que avanza por cuartos de minuto en 25 modelos al azar. Las fallas se comprueban con casos a mano y con la disponibilidad teórica MTBF / (MTBF + MTTR).

Estado: 680 aprobadas y 3 omitidas en Windows y en Linux. Pasos manuales validados en Windows el 23 de diciembre de 2026.

## Cómo trabaja

1. El minuto cero corresponde al día y la hora elegidos en la sección.
2. Una locación fuera de turno, en descanso o en falla no recibe piezas y pausa sus operaciones. Al volver, siguen con el tiempo que faltaba. Las piezas ya terminadas pueden salir.
3. Un recurso termina el servicio en curso y deja de asignarse. Con fallas, las demás unidades siguen atendiendo, y la reparación empieza cuando la unidad queda libre.
4. La siguiente falla se cuenta desde que termina la reparación. «Horas de uso» solo avanza mientras la locación trabaja.

## Pasos manuales en Windows

1. Abre examples/TurnosYFallas.pmnext y ejecuta con F5 (480 min, semilla 42). Se esperan 80 generadas, 70 salidas y media 28.35 min. En Tablas, la Prensa está disponible 79.32 %, con 4 fallas.
2. Pulsa Ver animación. A las 10:00 la Prensa se marca «Fuera de turno» y el Inspector tiene unidades fuera. En una falla se marca «En falla».
3. En Turnos y fallas escribe el descanso 20:00-20:15. Un aviso indica que debe quedar dentro del turno y no cambia.
4. En Asignación y fallas añade una falla a la Prensa y pulsa Ctrl+Z para deshacerla.
5. Cambia el inicio a sábado y ejecuta: 0 salidas. Regresa a lunes.
6. Regresión: Montacargas da 80, 68 y 32.95 min; ZonaProduccion 98, 94 y 13.03.

No guardes los ejemplos.

## Límites

- Los descansos cuentan como tiempo fuera de turno en los resultados.
- Un traslado o un viaje que ya empezó termina aunque inicie un descanso o una falla.
- Las fallas usan tiempos fijos o distribuciones, sin variables ni atributos.
- Cada elemento tiene un solo turno, igual todas las semanas y sin días festivos.
- Los modelos guardados con el esquema 15 no se abren en versiones anteriores.
