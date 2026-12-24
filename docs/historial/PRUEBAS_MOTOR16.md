# Motor 16 · Redes de caminos

Pruebas automáticas: tests/test_motor16.py. El camino más rápido se compara con todas las alternativas en 300 redes al azar, y MOVE ON con su MOVE FOR equivalente.

Estado: 603 aprobadas y 3 omitidas en Linux sin pantalla. Ejemplo, animación, edición, aviso, deshacer, trazo nuevo, tema claro y regresión de ZonaProduccion validados en Windows el 23 de diciembre de 2026. Después se movió la ayuda del dibujo a la línea inferior.

## Conceptos

- **Nodo:** punto de la red. **Tramo:** une dos nodos, con distancia, sentido y porcentaje de velocidad.
- **Acceso:** nodo por el que una locación entra y sale de la red.
- Tiempo de un tramo = distancia / (velocidad de la entidad por minuto × porcentaje).

## Pasos manuales en Windows

1. Abre examples/RedDeCaminos.pmnext y ejecuta con F5 (480 min, semilla 42). Se esperan 80 generadas, 68 salidas y media 39.62 min. En Tablas, el tramo N2 → N3 tiene 71 recorridos.
2. Pulsa Ver animación. Las cajas siguen los pasillos; las que van a Embarque usan el de abajo.
3. En Redes de caminos cambia a Mover y arrastra N3. Las distancias de sus tramos cambian. Ctrl+Z las restaura.
4. En Tramos haz clic en el sentido de N2 – N3 hasta que diga → N2. Aparece un aviso ámbar: ya no hay camino de Recepcion a Corte. Ctrl+Z.
5. Crea un modelo con dos locaciones, una entidad con velocidad y una ruta entre ellas. En Redes de caminos pulsa Nueva red, haz clic en la primera locación, en el fondo y en la segunda. Pulsa Usar en rutas (1).
6. En Lienzo gráfico la red aparece detrás de las locaciones. Al mover una, su línea punteada la sigue.
7. Regresión: ZonaProduccion da 98, 94 y 13.03 min; PiezasConPeso 98, 97 y 4.22; ClasificacionPorPeso 98, 97 y 4.81.

No guardes los ejemplos.

## Límites

- Las piezas se pueden rebasar y cruzar; los tramos no tienen capacidad.
- EXIT no se conecta a una red.
- Cada locación tiene un solo acceso por red, y una ruta usa una sola red.
- Los tramos son rectos; una curva se dibuja con más nodos.
- Los nodos no se mueven con las locaciones.
- Los modelos guardados con el esquema 13 no se abren en v1.0.0-alpha.2.
