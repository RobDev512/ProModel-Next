# Motor 08 · Guía de uso y verificación

1. Con la aplicación cerrada, desde la raíz del proyecto y con el entorno activo, ejecuta el ZIP con Python. Corre python -X faulthandler -m pytest tests -q y verifica que $LASTEXITCODE sea 0. Abre la aplicación con python -m src.promodel_next.
2. Abre examples/Reproceso.pmnext. En Arribos y Procesos usa clic o F2, Enter para guardar, Esc para cancelar y Tab para avanzar. F4 abre la ficha de la fila para eliminar. El botón + y el lienzo conservan los formularios. El orden de Procesos determina la prioridad. En el formulario de proceso usa FIRST 1, ALT o PROB para rellenar la regla.
3. Cambia PROB 30% a PROB 25% y pulsa F5. Debe aparecer un aviso de suma inválida. Restaura 30%.
4. Configura 120 minutos, sin calentamiento, semilla 42, una réplica. Marca registro, animación en vivo y pausa inicial. Ejecuta y prueba reproducir, pausa y 10×. El reloj usa la unidad elegida. Deben salir 10 piezas con media 5.03 min. En Tablas busca 14 viajes a Prensa, 10 a EXIT y 4 retornos a Fila. En Resumen los viajes consumen 14 y 2 minutos respectivamente por origen.
5. Repite con Terminar sin animación y después sin registro. Los números se conservan. Sin registro se desactiva la reproducción. Con registro, Ver animación permite reiniciar y avanzar paso a paso. La vista en vivo recorre el horizonte en unos 20 segundos a 1× si el equipo lo permite. La reproducción posterior usa velocidad por movimiento. Al agotar 50000 movimientos se termina el cálculo sin vista en vivo y queda una traza parcial.
6. Prueba tres réplicas y exporta el resumen CSV. La tabla agrupa entidades, locaciones y réplicas. La gráfica apila salidas por entidad dentro de cada réplica y muestra los minutos en otra escala. La media usa las salidas medidas y el total suma sus tiempos. Viaje total suma minutos dentro de la ventana de medición, incluso viajes en curso. Traslados cuenta partidas de toda la corrida, incluidas las instantáneas a EXIT.
7. PrensaFIFO, 480 min y una réplica con semilla 42 debe conservar 98 generadas, 94 salidas y 13.03 min.

## Sintaxis propia

U(4,6)min usa mínimo y máximo. TRI(1,2,3)min usa mínimo, moda y máximo. Se admiten en frecuencia, WAIT y MOVE FOR. Usa punto decimal. MOVE DIST 150 emplea la velocidad de la entidad de salida en unidades de distancia del modelo por minuto. No calcula distancia desde los píxeles del lienzo.

El motor exige un camino a EXIT y rechaza ciclos sin avance mínimo de tiempo. Tener salida en el grafo no garantiza que se elija ni evita interbloqueos por capacidad. Los modelos siguen limitados a un bloque, FIFO y una unidad por locación. La configuración es de sesión. El calendario semanal, reportes por lotes y costos siguen pendientes.
