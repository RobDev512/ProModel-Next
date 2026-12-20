# VB15 · Ventana y navegación

En la raíz con el entorno activo ejecuta python -m pytest tests -q y python -m src.promodel_next. Trabaja sobre una copia de V5.

1. Abre el lienzo. Ajustar debe aparecer a la izquierda del signo menos, fuera de la barra vertical. Cambia el zoom y pulsa Ajustar. Debe encuadrar el modelo sin quedar pulsado.
2. Desliza dos dedos diagonalmente desde reposo y cambia de dirección. Ambos ejes se aplican en cuanto Qt los entregue. Si Windows entrega inicialmente solo uno, anota el modelo de touchpad y la dirección inicial. Verifica que el porcentaje se mantiene y que el pellizco y Ctrl + rueda conservan el zoom progresivo.
3. Restaura con el botón superior o doble clic en el título. Arrastra un borde hasta el límite. Se busca una diagonal de 14.5 pulgadas a la proporción del monitor, según las dimensiones físicas reportadas. Se reserva margen en pantallas pequeñas y se conserva un mínimo de legibilidad de 950 × 640 unidades lógicas si cabe. Sin medidas fiables se usa una referencia de 96 puntos por pulgada.
4. Arrastra el título al otro monitor y comprueba que vuelve a calcularse el mínimo. Prueba Ctrl + Mayús + M en ambos sentidos, en ventana y maximizada. Revisa con escalas de Windows distintas. Maximizar debe respetar la barra de tareas.
5. Cierra y abre de nuevo. Revisa tamaño y posición restaurados. Comprueba que no reaparece el aviso QWindowsWindow::setGeometry en PowerShell.
6. Repite asignación, creación, edición y guardado de la guía VB14. En VB15 Ajustar cambió de ubicación.

La validación en Linux usa Qt virtual. La respuesta del controlador de Windows y la precisión física requieren comprobación en la laptop.
