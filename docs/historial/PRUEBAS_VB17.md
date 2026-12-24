# VB17 · Tamaño de componentes y deshacer y rehacer

En la raíz, con el entorno activo, ejecuta `python -m pytest tests -q` y después `python -m src.promodel_next`. Trabaja sobre una copia de un modelo (Guardar como). Esperado: 140 passed y 3 skipped si examples solo contiene PrimerModelo.

1. **Barra.** Al final de la barra izquierda hay una fila con Deshacer y Rehacer. Al abrir un modelo ambos están desactivados.
2. **Tamaño de Región.** Coloca una Región, pulsa Editar gráfico (la flecha) y haz clic en el centro de la región. Aparece un aro amarillo y un asa cuadrada en la esquina inferior derecha. Arrastra el asa: la región crece o se encoge con la esquina superior izquierda fija. No baja de un tamaño mínimo ni sale de la tarjeta.
3. **Correa y Medidor.** Repite con una Correa / fila (alárgala) y un Medidor (hazlo alto). Las rayas de la correa se reparten a lo largo y el medidor se llena hasta la mitad.
4. **Mover sin cambiar tamaño.** Arrastra desde el centro un componente ya agrandado: se mueve y conserva su tamaño. Con el borrador y con Original (en la Región, pulsando su borde) se quita aunque sea grande.
5. **Deshacer por operación.** Coloca un punto, arrástralo lejos, cambia el tamaño de una región y borra un componente. Pulsa Ctrl+Z cuatro veces: cada pulsación revierte una operación completa, no cada paso del arrastre. Ctrl+Y (o Ctrl+Mayús+Z) las rehace en orden. Los botones se activan y desactivan según haya pasos.
6. **Locaciones y figuras.** Mueve una locación y deshazlo: regresa a su lugar. Asigna una figura o un color desde la paleta y deshazlo.
7. **Formularios.** Cambia el gráfico de una locación desde su formulario (Editar gráfico) y acepta. En el lienzo, Ctrl+Z revierte ese cambio.
8. **Rehacer se descarta.** Deshaz algo y haz una operación nueva: Rehacer se desactiva.
9. **Reinicio.** Crea una locación nueva o abre otro modelo: el historial se vacía.
10. **Guardar.** Guarda con Guardar como, cierra y abre. Los tamaños se conservan. Un archivo guardado en VB16 (esquema 7) abre bien y, al guardarlo, pasa al esquema 8.
11. **Editor de formularios.** En Editar gráfico de una locación, selecciona una región o correa con un clic, arrastra su asa y acepta. El lienzo muestra el mismo tamaño.

Límites: el historial no cubre cambios de catálogo (crear, renombrar o borrar registros); esos lo reinician. El tamaño de los demás componentes (punto, contador, estado, etiqueta) sigue fijo.
