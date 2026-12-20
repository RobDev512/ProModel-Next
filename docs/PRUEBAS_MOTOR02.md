# Motor 02 acumulativo · VB19 o Motor 01

Cierra la aplicación. Desde PowerShell en la raíz del proyecto con el entorno activo, ejecuta el ZIP directamente, sin extraerlo.

```powershell
python "$HOME\Downloads\ProModelNext-Motor02.zip"
python -m pytest tests -q
python -m src.promodel_next.motor examples/PrensaFIFO.pmnext --minutos 480 --semilla 42
python -m src.promodel_next.motor --semilla 42
```

El instalador comprueba la raíz, respalda archivos reemplazados en un ZIP en la carpeta superior y registra archivos nuevos en NUEVOS.txt. Comprueba la copia y ejecuta el ejemplo. Si falla la prueba de arranque, revierte los archivos que escribió. El segundo uso sin cambios actualiza cero archivos. El último comando conserva la demostración inicial.

PrensaFIFO y PruebaVB19 deben dar 98 piezas generadas, 94 salidas, 3 en Fila y 1 en Prensa. Repite con otra semilla. Los proyectos se leen sin guardarse. Duración y calentamiento se indican en minutos. El horizonte predeterminado es 480, independiente de la duración guardada.

Cada arribo genera un lote. Las piezas sin lugar esperan fuera en orden FIFO. Una pieza terminada conserva su plaza mientras espera un destino lleno. Los fines se procesan antes de nuevos arribos simultáneos. Una plaza equivale a un servidor. Las ocupaciones medias son integrales temporales divididas por la ventana observada. La utilización es una fracción e incluye bloqueo. El tiempo medio incluye espera externa y se calcula sobre las salidas observadas desde el calentamiento, contando su vida completa. Si no hubo salidas medidas se devuelve null.

Para comparar con M/M/1 usa --minutos 200000 --calentamiento 10000 y semillas del 1 al 8. En estas ocho réplicas se obtuvo utilización media 0.79655, ocupación de Fila 3.016 y tiempo medio en sistema 19.094 minutos. Las referencias estacionarias son 0.8, 3.2 y 20. Es una comprobación de aproximación, no una prueba de equivalencia con ProModel.

Alcance: una unidad por locación, capacidad entera o INF, FIFO, una salida FIRST 1 por par entidad y locación, rutas sin ciclos, primera llegada fija, intervalos positivos, operación vacía o WAIT con constante o e(media). Se admiten segundos, minutos y horas. Sin movimiento explícito ni lógica adicional. Límite predeterminado de un millón de eventos y de entidades generadas. El botón de la interfaz sigue pendiente.
