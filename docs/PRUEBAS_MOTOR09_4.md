# Motor 09.4 · Ajuste a la actividad

1. Abrir examples/Reproceso.pmnext. Elegir 480 minutos, calentamiento 0, semilla 42 y tres réplicas. Activar registro, ajuste y animación en vivo.
2. La app calcula cada réplica en bloques antes de mostrarla. La barra recorre el intervalo entre primer y último movimiento, sin alterar los tiempos entre ellos. Si aún hay traslados al finalizar, incluye el horizonte. A 1× la duración en pantalla se estima a partir del número de movimientos, entre 2 y 60 segundos para intervalos positivos. Las réplicas vacías o instantáneas se resuelven al instante.
3. Comprobar los finales aproximados de 55.96, 50.46 y 45.92 minutos. Revisar pausa y velocidad. En Resultados se esperan 30 salidas y 4.83 minutos de media. La utilización conserva el denominador de 480 minutos.
4. Ver animación debe usar los mismos límites. Al 50 % de la primera réplica el reloj marca unos 27.98 minutos.
5. Desactivar el ajuste y volver a simular para ver 480 minutos completos. Comparar los resultados numéricos. Probar cancelar y terminar sin animación.
