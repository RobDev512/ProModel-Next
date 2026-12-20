# VB14 · Navegación del lienzo

Usa una copia del modelo V5. En Windows ejecuta python -m pytest tests -q y después python -m src.promodel_next.

1. Comprueba los tres primeros iconos de la izquierda. La mano selecciona y mueve bloques, la cruz desplaza la vista y las cuatro esquinas encuadran el modelo.
2. Desplaza la vista sobre Fila. Debe permanecer en las mismas coordenadas. Esc devuelve la selección.
3. Pulsa + varias veces y luego −. Comprueba que el zoom progresa suavemente y se estabiliza. Prueba Ctrl + rueda sobre un punto reconocible. Debe permanecer bajo el cursor salvo límites de la vista.
4. Desliza dos dedos en diagonal, en círculos y en ambos sentidos. El porcentaje debe mantenerse. Prueba el pellizco por separado.
5. Comprueba que Nueva locación permanece fija dentro del lienzo. Ábrela sin figura y cancela. Selecciona una figura y repite. Debe venir preseleccionada. Guarda y comprueba la reapertura.
6. Comprueba que Biblioteca abre la galería y que el panel inferior sigue creando entidades.
7. Con dos pantallas extendidas usa Ver > Mover a la siguiente pantalla o Ctrl+Mayús+M. Repite para volver. Prueba distintos factores de escala y minimizar. Con una pantalla la acción se desactiva.
8. Comprueba selección repetida, arrastre, herramientas y persistencia según la guía VB13. La mano ha cambiado de función y la galería está sobre el panel derecho.

Las pruebas de escritorio virtual no sustituyen la validación de gestos y controladores de Windows.
