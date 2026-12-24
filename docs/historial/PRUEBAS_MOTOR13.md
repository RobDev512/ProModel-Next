# Motor 13 · Interbloqueos

Un interbloqueo ocurre cuando varias piezas se esperan entre sí y ninguna puede avanzar. El motor lo detecta y lo explica; no lo resuelve ni cambia la simulación. Pruebas automáticas: tests/test_motor13.py.

## Pasos manuales en Windows

1. Abre examples/Interbloqueo.pmnext y ejecuta con F5 (480 min, sin calentamiento, 1 réplica, semilla 42). Se esperan 98 generadas, 52 salidas y media 4.38 min. Aparece un aviso ámbar: desde el minuto 296.86, la Pieza 53 retiene lugar en Fresa y espera lugar en Torno, y la Pieza 54 al revés. Al final hay 46 piezas detenidas.
2. Cambia entre Resumen, Tablas, Gráficas y Ver animación. El aviso sigue visible. En Tablas, la última tabla muestra las dos piezas. En la animación, después del minuto 296.86 ninguna pieza sale de Torno ni de Fresa.
3. Ejecuta con 3 réplicas. El aviso indica cuántas réplicas tienen interbloqueo y describe la primera. La tabla incluye las de todas.
4. Exporta CSV con el filtro Detalle. Al final aparece la sección Interbloqueo. El CSV de indicadores no cambia.
5. En Procesos, cambia el destino del retrabajo (Fresa, PROB 10%) de Torno a Fila y ejecuta con 1 réplica. Ya no aparece el aviso y salen 97 piezas de 98. No guardes el cambio en el ejemplo.
6. Regresión: ZonaProduccion con 480 min y semilla 42 da 98, 94 y 13.03 min, sin aviso.
7. En el asistente ƒx cambia entre las ocho distribuciones. La consola no debe mostrar avisos QWindowsWindow::setGeometry.

## Límites

- Se registran hasta 50 interbloqueos por réplica.
- El número de pieza es el orden de generación en la réplica.
- Si la agenda se vacía con piezas esperando recursos, la corrida se detiene con un error que incluye la explicación, igual que antes.
