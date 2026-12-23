# Motor 12 · Tiempos aleatorios

1. Abre examples/TallerDistribuciones.pmnext. Con 480 minutos, sin calentamiento, una réplica y semilla 42, espera 95 generadas, 92 salidas y media de 4.68 min. Repite con la misma semilla.
2. Abre la ficha de un arribo con F4. Pulsa ƒx junto a Frecuencia. Gamma con forma 2 y escala 2.5 min tiene media teórica de 5 min. Las 512 muestras de vista previa usan su propio generador con semilla 42. Cancelar conserva el texto. Una escala cero debe bloquear Aplicar.
3. En Procesos abre una ficha y prueba ƒx en Operación y Movimiento. Guarda una copia, vuelve a abrir y verifica unidades. La primera llegada sigue siendo fija. Con varias esperas o MOVE DIST, edita directamente.
4. Comprueba PrensaFIFO con la misma configuración. Espera 98 generadas, 94 salidas y 13.03 min.

## Convenciones propias de ProModel Next

Usa punto decimal y coma entre argumentos. N(3, 0.6) min indica media y desviación de la normal original. Se repiten las muestras no positivas hasta 128 intentos, por lo que la media efectiva puede cambiar. GAMMA y WEIBULL reciben forma y escala temporal en ese orden. La forma admite de 0.01 a 1000000. LOGN(15, 0.3) seg usa mediana en segundos y desviación del logaritmo natural sin unidades. Los dos parámetros deben ser positivos. Valores extremos pueden exceder la precisión disponible.

También se admiten tiempo fijo, E, U y TRI. Las expresiones se guardan como texto en el esquema 11. Las versiones anteriores a Motor 12 no ejecutan las cuatro distribuciones nuevas.
