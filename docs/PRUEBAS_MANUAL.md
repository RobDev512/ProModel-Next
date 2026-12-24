# Manual de uso · Hacia v1.0.0-beta.1

Pruebas automáticas: tests/test_manual.py. Comprueban que el tutorial y la tabla de ejemplos den los números escritos, que las instrucciones y tiempos del texto sean válidos, que los atajos existan y que cada sección tenga su capítulo.

Estado: 898 aprobadas y 3 omitidas en Linux. El ejecutable de Windows, creado con Wine, incluye el manual, sus imágenes y los 16 ejemplos que cita. Pendiente en Windows real.

## Archivos

- src/promodel_next/ayuda/manual.md: el único texto. Lo usan la ventana y el PDF.
- docs/Manual de ProModel Next.pdf: el PDF guardado. Se crea con el mismo comando que las capturas.
- src/promodel_next/ayuda/img: capturas en tema claro y oscuro. Se vuelven a crear con `python scripts/capturas_manual.py`, por ejemplo al cambiar la versión.
- src/promodel_next/io/manual.py y ui/manual.py: lectura, ventana y PDF.

## Pasos manuales en Windows

1. En Arribos presiona F1: el manual abre en Arribos. En Escenarios, en Escenarios.
2. Usa las flechas de abajo, o Alt+← y Alt+→. La primera página solo tiene la siguiente y la última solo la anterior. El índice marca la página.
3. Busca «animacion», sin acento. Quedan los capítulos que lo mencionan, y Enter avanza a la siguiente coincidencia.
4. Abre el ejemplo HoraPico desde el manual y ejecuta con F5: 138, 134 y 38.40. Al pulsar Guardar pide un nombre.
5. Cambia el tema con el manual abierto: cambian el texto y las capturas.
6. Guardar en PDF crea el archivo. Revisa el índice, las imágenes y los números de página.
7. Sigue el capítulo «Tu primer modelo» desde cero: 98, 94 y 13.03.
8. Cierra la app con el manual abierto: se cierran los dos.

## Límites

- En el PDF, los enlaces a ejemplos y el índice son solo texto.
