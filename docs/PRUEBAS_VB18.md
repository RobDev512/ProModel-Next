# VB18 · Tamaño de las locaciones

En la raíz, con el entorno activo, ejecuta `python -m pytest tests -q` y después `python -m src.promodel_next`. Trabaja sobre una copia de un modelo (Guardar como). Esperado: 151 passed y 3 skipped si examples solo contiene PrimerModelo.

1. **Sin cambios visibles.** Abre un modelo guardado antes de VB18. Las tarjetas, figuras y componentes se ven exactamente igual que antes.
2. **Asa de la tarjeta.** Pulsa Editar gráfico (la flecha) y haz clic en una locación. Además de las asas blancas de la figura aparece un cuadro azul en la esquina inferior derecha de la tarjeta.
3. **Agrandar.** Arrastra el asa azul. La tarjeta crece con la esquina superior izquierda fija; la figura crece con la altura y se queda a la derecha; el nombre y la capacidad se centran en vertical. No baja de 244 × 94 ni pasa de 720 × 360. Las flechas de conexión siguen el nuevo borde.
4. **Componentes.** Con puntos en las esquinas de la figura, agranda y encoge la tarjeta: los puntos siguen sobre las mismas esquinas. Un medidor junto a la barra de color o una etiqueta junto al nombre se quedan junto a ellos: acompañan al texto, no se estiran ni se encima sobre él.
5. **Colocar en tarjeta grande.** Coloca componentes cerca de cualquier borde de la tarjeta grande. Aparecen donde pulsas y completos dentro de la tarjeta.
6. **Deshacer.** Ctrl+Z revierte el cambio de tamaño completo en un solo paso; Ctrl+Y lo rehace.
7. **Formulario.** Abre la locación, entra a Editar gráfico y cambia el ancho y alto de la sección Tarjeta. El tablero se ajusta y la figura y sus puntos lo siguen. Acepta y guarda: el lienzo muestra el mismo tamaño. Las entidades no tienen estos campos.
8. **Guardar.** Guarda con Guardar como, cierra y abre: el tamaño se conserva. Un archivo de VB17 (esquema 8) abre bien y al guardarlo pasa al esquema 9.
9. **Editor gráfico.** Los componentes se eligen con botones cuadrados de icono (el elegido queda resaltado) y cada uno tiene su ayuda emergente. Los campos numéricos usan botones − y + del mismo estilo; mantenerlos presionados repite. El − se desactiva en el mínimo y el + en el máximo; el giro da la vuelta (0° − 15° = 345°). Abajo, Color, Original, Borrar y Ver son botones cuadrados; Cancelar (✕) y Aceptar (✓, azul) están a la derecha.
10. **Regresión.** Repite colocar, mover, borrar, Original, cambiar tamaño de región y Deshacer en una tarjeta grande y en una normal.

Límites: los componentes de tamaño fijo (punto, contador, estado, etiqueta) no escalan con la tarjeta. Al agrandar una tarjeta puede quedar encima de otra; muévela con la mano.
