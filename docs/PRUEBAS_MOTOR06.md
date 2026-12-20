# Motor 06 · Reproducción y cierre de las pruebas

En PowerShell desde la raíz con el entorno activo ejecuta `python -X faulthandler -m pytest tests -q` y enseguida `$LASTEXITCODE`. Debe devolver 0 y terminar sin mensajes fatales. En Motor 05 Windows mostró 217 aprobadas y 3 omitidas antes de un fallo nativo al salir. La limpieza de Qt al final de la sesión es una mitigación pendiente de validar en Windows.

1. Abre PrensaFIFO, asigna Montacargas a Fila y Tambor a Pieza. Coloca un punto cerca del borde inferior y otro en el interior. Ejecuta 480 minutos con semilla 42.
2. En Animación usa Paso, Reproducir y Pausa. Comprueba que el tambor llegue al punto y salga de él. Los puntos manuales admiten superposición intencional sobre la figura. En los bordes se desplaza solo la miniatura hacia dentro. Si hay más entidades que puntos, el contador da la ocupación total.
3. Alterna 0.5×, 10× y 2× rápidamente y cambia de pestaña. La selección debe coincidir con el fondo al regresar.
4. Quita los puntos y repite. Las posiciones automáticas deben dejar espacio para el montacargas. La capacidad original 1 produce 94 salidas y 13.03 minutos de media.
