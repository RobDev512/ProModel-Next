# v1.0.0-alpha.1 · Inicio dinámico

Pruebas automáticas: tests/test_alpha1.py.

1. Abre la aplicación. La versión es 1.0.0-alpha.1. Inicio da la bienvenida, lista hasta cinco modelos recientes que aún existen, y las demás secciones están apagadas.
2. Haz clic en un reciente. Se abre en Modelo y todas las secciones se activan.
3. Vuelve a Inicio. Muestra nombre, estado, ruta, conteos y los botones Continuar en el lienzo, Ejecutar simulación y Cerrar modelo. El modelo abierto no aparece entre los recientes.
4. Cambia el nombre del modelo y vuelve a Inicio. El título cambia y dice Cambios sin guardar.
5. Pulsa Cerrar modelo. El aviso muestra Guardar, Descartar y Cancelar. Con Descartar vuelve la bienvenida.
6. Sin modelo, el menú Construir y Simulación › Configuración aparecen desactivados. Con un modelo se activan.
7. Usa Archivo › Nueva ventana. Aparece otra ventana de ProModel Next, desplazada, sin consola adicional. Cerrar una no cierra la otra.
8. Usa Archivo › Abrir en otra ventana y elige un modelo. La ventana nueva lo abre y la original no cambia.
9. Abre una copia del mismo modelo en dos ventanas. Cambia y guarda en una; luego cambia y guarda en la otra. Aparece «El archivo cambió». Con No se conserva lo guardado por la primera.
10. Repite el paso 3 con el tema claro. El fondo y los textos se leen bien.
