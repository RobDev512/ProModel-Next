# Motor 09.3 · Tiempo simulado

La vista en vivo y la reproducción recorren el horizonte completo. La velocidad 1× equivale a 60 segundos de pantalla por réplica, sin contar pausas, transición o retrasos del equipo. Los intervalos sin eventos conservan el ritmo. Los traslados instantáneos dejan un rastro visual breve que no altera los tiempos del modelo.

1. Abrir examples/Reproceso.pmnext y configurar 480 minutos, 3 réplicas, semilla 42, calentamiento 0 y registro en vivo.
2. A 1× comprobar 120, 240, 360 y 480 minutos a los 15, 30, 45 y 60 segundos de cada réplica. Al acabar las salidas debe seguir avanzando el reloj.
3. En Resultados comprobar 30 salidas y media 4.83 min. Ir a Ver animación y arrastrar la barra al 75 %. Debe indicar unos 360 minutos. Retroceder al inicio y reproducir a 10×. Cada réplica recorre 480 minutos en unos 6 segundos.
4. Repetir con 8 horas y comprobar que a mitad indique 4 horas. 480 horas son 28 800 minutos.
5. Comprobar pausa, paso por movimiento, reinicio y terminar sin animación. El botón Paso avanza al próximo movimiento o al horizonte si ya no quedan movimientos.
