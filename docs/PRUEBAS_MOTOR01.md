# Motor 01 · Reloj y agenda

En PowerShell, desde la raíz de VB19 con el entorno virtual activo, ejecuta cada comando por separado.

```powershell
python -m pytest tests/test_motor01.py -q
python -m src.promodel_next.motor --semilla 42
python -m src.promodel_next.motor --semilla 42
python -m src.promodel_next.motor --semilla 43
python -m pytest tests -q
python -m src.promodel_next
```

1. Deben pasar las 14 pruebas del núcleo.
2. La demostración imprime Llegada A en 0, Fin A y Llegada B en 5, Fin B en 10. Deben quedar 0 pendientes. El fin tiene prioridad -1 y la llegada 0.
3. La muestra de la semilla 42 debe repetirse (0.65595569). Con 43 cambia la muestra. El calendario de esta demostración usa tiempos fijos.
4. Con los ejemplos de VB19 se esperan 190 pruebas aprobadas. Sin los tres ejemplos locales se esperan 187 aprobadas y 3 omitidas.
5. Abre PruebaVB19.pmnext y comprueba Fila → Prensa → EXIT. La interfaz continúa igual. El botón de simulación aún no se conecta al motor.

## Contrato del núcleo

Cada réplica crea un Motor con semilla entera. El reloj arranca en cero y usa la unidad del modelo. programar recibe tiempo absoluto y en recibe una demora. Los eventos pendientes se ordenan por instante, prioridad numérica ascendente y orden de inserción. siguiente consulta sin consumir y paso devuelve el siguiente evento o None.

ejecutar recibe un horizonte absoluto inclusivo y una función que atiende cada evento. La función puede programar eventos, incluso al instante actual, pero no avanzar el reloj. Al completar, el reloj queda en el horizonte aunque la agenda esté vacía. Si se alcanza el límite y quedan eventos dentro del horizonte, LimiteEventos conserva el siguiente evento. Si el manejador falla, el evento actual ya se consumió y no se revierten sus efectos. Para repetir desde cero, crea otra réplica.

Usa nombres de flujo estables por fuente, por ejemplo arribo seguido del ID persistente. Mantén las mismas semillas y nombres al comparar ejecuciones. El ejemplo no interpreta todavía archivos ni calcula métricas.
