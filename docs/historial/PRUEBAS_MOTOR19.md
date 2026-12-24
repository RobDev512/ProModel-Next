# Motor 19 · Escenarios e intervalos de confianza

Pruebas automáticas: tests/test_motor19.py. La t de Student se compara con tablas, y 4000 muestras al azar comprueban que un intervalo al 95 % contiene la media verdadera cerca de 95 de cada 100 veces. Cada escenario debe dar lo mismo que editar el modelo a mano.

Estado: validado en Windows el 23 de diciembre de 2026 junto con alpha 4, con 754 aprobadas y 3 omitidas. A mano se comprobaron el alto mínimo, el menú completo y la ejecución de Escenarios.

## Cómo trabaja

1. El modelo actual es la referencia. Cada escenario cambia solo los datos escritos.
2. Todos usan la duración, el calentamiento, la semilla y la confianza de la sección Simulación, y las mismas semillas por réplica.
3. La diferencia se calcula réplica a réplica. Si su intervalo no incluye el cero, la conclusión es Sube o Baja.
4. El promedio entre réplicas da el mismo peso a cada una. Por eso puede variar un poco del Tiempo medio de Resultados, que promedia todas las piezas juntas.

## Pasos manuales en Windows

1. Intenta reducir el alto de la ventana: se detiene en 800 puntos. El menú muestra sus 14 secciones sin desplazarse.
2. Abre examples/Escenarios.pmnext, entra a Escenarios y pulsa Ejecutar escenarios con 10 réplicas, 480 min y semilla 42.
3. En Tiempo medio se espera: Modelo actual 49.47; Un montacargas 88.67, Sube; Tres montacargas 42.24, Baja; Más demanda 72.81, Sube.
4. En Definir escribe «mucho» en una celda de unidades. Un aviso indica el formato y no cambia.
5. Ejecuta el modelo con 10 réplicas y F5. En Tablas, Salidas tiene media 72.30 e intervalo 69.48 a 75.12.
6. Regresión con 1 réplica: Montacargas 80, 68 y 32.95 min; ZonaProduccion 98, 94 y 13.03.

No guardes los ejemplos.

## Límites

- Hasta 20 escenarios. Se simulan uno tras otro, sin animación.
- Los resultados de la comparación no se guardan en el modelo.
- Cada comparación usa el nivel elegido por separado, sin corrección por comparar muchos escenarios a la vez.
- Los modelos guardados con el esquema 16 no se abren en v1.0.0-alpha.3.
