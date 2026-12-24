# Motor 05 · Comprobación en Windows

Desde la raíz con el entorno activo, ejecuta cada instrucción por separado.

1. Usa `python -X faulthandler -m pytest tests -v` y conserva el nombre de la última prueba si Windows vuelve a interrumpir el proceso. El error de acceso de Motor 04 sigue pendiente de confirmación en Windows.
2. Ejecuta `python -m src.promodel_next`. Abre examples/PrensaFIFO.pmnext, usa 480 minutos, calentamiento 0, semilla 42 y una réplica. Espera 98 generadas, 94 salidas y media de 13.03 minutos. Con capacidad 2 en Prensa espera 4.31 minutos.
3. Restaura capacidad 1 y prueba tres réplicas. Comprueba 320 generadas, 299 salidas y 21.93 minutos. Alterna entre Resumen, Tablas y Gráficas. Cuenta tres tablas y cinco gráficas. Reduce el ancho y revisa el desplazamiento.
4. En Animación prueba las cinco velocidades, pausa y paso. El cambio de velocidad solo afecta a la reproducción.
5. Cancela varias veces una corrida de 900000 minutos. Repite el caso de 480 minutos y confirma sus valores.
