# Motor 10 · Recursos estáticos

Guarda los modelos antiguos con Guardar como si necesitas seguir usándolos con Motor 09. El esquema 10 conserva las demás tablas y agrega recursos.

1. Abre examples/OperarioCompartido.pmnext. Revisa Recursos y Procesos. En Prensa hay capacidad para dos piezas y una sola unidad de Operario. Ambas llegan al minuto cero. La operación USE Operario FOR 5 min toma una unidad, espera cinco minutos y la libera antes de resolver la ruta.
2. Ejecuta 20 minutos, sin calentamiento, una réplica. En Resumen comprueba dos salidas, 7.50 min de media y 50 % de uso del recurso. En Tablas revisa dos capturas, dos liberaciones, una unidad libre y 2.50 min de espera media. La gráfica muestra la utilización media entre réplicas.
3. Cambia Unidades a 2 con doble clic y Enter. Repite. Deben aparecer dos salidas, 5 min de media, espera cero y 25 % de uso por unidad. Exporta el CSV detallado.
4. Vuelve a una unidad y ejecuta cuatro minutos. Se espera una pieza en cola y otra en servicio. Las dos ocupan espacio en la locación.
5. Renombra Operario a Tecnico. Comprueba la operación en Procesos y en el formulario de ruta del lienzo. Guardar como y reabrir. Intenta eliminar el recurso en uso y revisa el aviso. Para desvincularlo elige Sin recurso o escribe WAIT 5 min.
6. Comprueba PrensaFIFO a 480 min y semilla 42. Debe dar 98 generadas y 94 salidas.

Una operación común por grupo de rutas, en la primera fila. Se admite una unidad de un recurso por operación. El nombre no lleva espacios. Las solicitudes se atienden en orden FIFO. La espera media incluye ceros y solo considera capturas desde el fin del calentamiento, descontando la espera previa al corte. La utilización es el tiempo ocupado acumulado dividido entre las unidades y el intervalo medido. Los conteos incluyen toda la corrida. GET/FREE independientes, desplazamiento de operarios y turnos quedan pendientes.
