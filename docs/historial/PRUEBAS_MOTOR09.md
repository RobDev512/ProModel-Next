# Motor 09 · Indicadores y animación

Con la aplicación cerrada y el entorno virtual activo, ejecuta desde la raíz del proyecto en PowerShell.

```powershell
python "$HOME\Downloads\ProModelNext-Motor09.zip"
python -X faulthandler -m pytest tests -q
$LASTEXITCODE
python -m src.promodel_next
```

1. Abre examples/Reproceso.pmnext. Selecciona 120 minutos, 0 de calentamiento, semilla 42 y 3 réplicas. Activa registro y vista en vivo. Verifica que los interruptores indiquen su estado, que el selector abra debajo del campo y que las tres réplicas avancen en orden. A 10× cada réplica pequeña tarda unos dos segundos.
2. En Resumen verifica una fila para Pieza con 30 salidas, media ponderada de 4.83 min y total de 144.94 min. Debe haber tres gráficas horizontales. La gráfica combinada muestra una barra por entidad y dos por réplica. Hay 10 salidas por réplica y medias de 5.03, 5.02 y 4.45 min. Los conteos comparten escala y los tiempos tienen su propia escala. Con una sola entidad y una réplica se ven tres barras. Ocupación se escala respecto al máximo observado. Utilización se mide de 0 a 100 % y excluye locaciones ilimitadas.
3. En Ver animación cambia la réplica en el selector inferior. Comprueba la semilla, reinicio, pausa, paso, arrastre y clic en la línea de reproducción. Al reproducir hasta el final debe avanzar a la réplica siguiente. Observa el trayecto Fila a Prensa a 0.5×. Dentro de la tarjeta se conecta el punto de entidad con el borde. Fuera sigue el mismo segmento dibujado. Los traslados instantáneos solo se interpolan durante la reproducción posterior.
4. Comprueba las dos opciones del diálogo de exportación. Indicadores CSV contiene una fila por entidad y Detalle CSV agrega locaciones y réplicas. Usa nombres nuevos para conservar tus exportaciones anteriores.
5. Pulsa Terminar sin animación durante la segunda réplica. Debe conservar los resultados y las tres trazas. Al desactivar el registro se deshabilita la reproducción.
6. Repite PrensaFIFO.pmnext, 480 minutos, 1 réplica y semilla 42. Espera 98 generadas, 94 salidas y 13.03 min.

El registro utiliza temporales al pasar de 512 KiB por réplica. Requiere espacio de disco y se libera al descartar los resultados. No se guarda en el modelo. Siguen vigentes los límites de eventos del motor. Para sesiones largas sin reproducción, desactiva el registro.

En Windows comprueba el tamaño de los controles al cambiar de pantalla. Un mensaje monitorData con 96 DPI indica que Qt usó una densidad de respaldo. No se ha validado ese comportamiento en monitores físicos.
