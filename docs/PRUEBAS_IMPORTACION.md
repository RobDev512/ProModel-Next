# Importación revisada y tamaño en el lienzo · Hacia v1.0.0-beta.1

Pruebas automáticas: tests/test_importacion.py y tests/test_redimensionar.py. Las muestras privadas de ProModel se usan si están en research/promodel; si no, esas pruebas se omiten.

Estado: 907 aprobadas y 3 omitidas en Linux, con 33 archivos reales de ProModel importados, revisados y simulados. Pendiente en Windows real.

## Pasos manuales en Windows

1. Importa un `.mod`. La revisión pide la unidad de tiempo solo si algún tiempo no trae la suya. La duración sin unidad se propone en horas.
2. Elige Después. El modelo se puede consultar, F5 está desactivado y Archivo › Revisar importación vuelve a abrir la revisión.
3. Acepta con «Ya lo revisé, permitir simular» y presiona F5. Guarda como, cierra y abre: sigue permitiendo simular.
4. Importa un `.txt`. Si tiene secciones que no se leyeron, la revisión las nombra.
5. En el lienzo, con Seleccionar, haz clic en una locación: aparecen ocho puntos. Cambia el tamaño desde una esquina y desde un lado.
6. Haz lo mismo con un texto y una figura de Decorar. Prueba Shift en una esquina.
7. Ctrl+Z deshace cada cambio en un solo paso.
8. Con Editar gráfico los ocho puntos se ocultan y la figura se edita como antes.

## Comparación con ProModel 2016

Modelo de siete locaciones, 2160 horas y tres réplicas. Aquí, semillas 42 a 44. ProModel, valores de las tablas de Output Viewer.

| Medida, promedio de tres réplicas | ProModel | ProModel Next |
|---|---|---|
| Piezas que llegan | 66,564 | 66,293 |
| Salidas | 31,755.67 | 31,802.33 |
| Tiempo en el sistema | 23.60 días | 23.32 días |
| Contenido medio de Recepción | 17,372 | 17,199 |
| Utilización de Lavado | 85.30 % | 85.31 % |
| Utilización de AlmacenPintura | 93.58 % | 93.53 % |
| Utilización de Pintura | 99.99 % | 99.96 % |
| Utilización de AlmacenHorno | 99.46 % | 99.38 % |
| Utilización de Horno | 99.99 % | 99.97 % |
| Utilización de Inspección | 73.47 % | 73.76 % |
| Lavado en parte y lleno | 56.91 y 43.09 % | 56.9 y 43.1 % |

ProModel usa horas en la duración sin unidad, y lo dice en Opciones de simulación. Ese modelo tiene el reloj en 0.001 día: cada tiempo se redondea a múltiplos de 1.44 min y la media de `e(2)` baja a 1.958. Sin ese redondeo entraban 64,889 piezas y el tiempo en el sistema quedaba en 22.83 días.

Lo que resta es del tamaño esperado entre corridas con números al azar distintos.

## Resultados con varias réplicas

1. Ejecuta con 3 réplicas: el título dice «Promedio de 3 réplicas» y Total salidas es el promedio.
2. Con una réplica los números son enteros, como antes.
3. Cambia Precisión del reloj con resultados en pantalla: la app pide ejecutar otra vez.

## Conversiones

| ProModel | ProModel Next |
|---|---|
| `U(media, semirrango)` | `U(mínimo, máximo)` |
| `T(a, b, c)` | `TRI(a, b, c)` |
| `L(media, desviación)` | `LOGN(mediana, sigma)` |
| `ER(media, k)` | `GAMMA(k, media / k)` |
| `G(a, b)` y `W(a, b)` | `GAMMA(a, b)` y `WEIBULL(a, b)` |
| Número de flujo al final | Se omite |
| Regla «Más tiempo» | Orden de llegada |
| Varias unidades | Una locación con la capacidad total |

## Límites

- Solo se leen entidades, locaciones, arribos y procesos. De un `.mod` no se sabe qué otras partes tiene el archivo.
- La comparación con ProModel se hizo con un solo modelo.
- Solo se reconoce la precisión del reloj de 0.001, en cualquiera de sus unidades. Con otra, la revisión avisa y no se redondea.
- Las figuras se reconocen solo si el modelo usa la biblioteca estándar, PROMOD.GLB, de ProModel 2016.
- Los ejemplos que trae ProModel están guardados en versiones anteriores del formato y todavía no se pueden leer.
- Beta, Poisson y otras distribuciones sin equivalente se deben cambiar a mano.
- El tamaño normal de una locación es el mínimo. Los arribos y EXIT no cambian de tamaño.
