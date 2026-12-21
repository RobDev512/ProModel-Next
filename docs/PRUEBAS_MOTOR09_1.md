# Motor 09.1 · Corrección interna sobre Motor 09

Cierra ProModel Next. En la raíz con el entorno activo ejecuta en PowerShell cada línea por separado.

```powershell
python "$HOME\Downloads\ProModelNext-Motor09.1.zip"
python -X faulthandler -m pytest tests -q
$LASTEXITCODE
python -m src.promodel_next
```

1. Abre el selector de unidades, cambia el resaltado con flechas y pulsa Esc. Debe cerrar y conservar la unidad. Repite haciendo clic en una zona vacía y luego elige otra unidad con Enter. Prueba también las categorías de la galería y el selector de réplica.
2. Abre examples/Reproceso.pmnext con 480 minutos, calentamiento 0, tres réplicas y semilla 42. Activa registro y vista en vivo. Comprueba que las tres réplicas muestren los recorridos y que el reloj alcance el horizonte sin esperar en una pantalla vacía. Con velocidad 1× cada movimiento en vivo recibe 0.20 segundos visuales. Los tiempos físicos se interpolan entre registros. Si dos eventos coinciden, el reloj puede permanecer quieto mientras la pieza cruza el conector. No cambia el tiempo medido.
3. En Resumen se esperan 30 salidas y media de 4.83 min. En Ver animación prueba pausa, reanudación, avance, clic y arrastre de la barra, cambio de velocidad y cambio de réplica. La barra avanza también entre dos movimientos. A 1× la reproducción mantiene 0.50 segundos visuales por movimiento.
4. Prueba PrensaFIFO con 480 minutos, una réplica y semilla 42. Los traslados instantáneos deben verse en vivo. Terminar sin animación debe conservar las 94 salidas y 13.03 minutos de media.
5. El temporizador preciso de 16 ms solicita unas 62.5 actualizaciones por segundo. No es garantía de FPS físicos. Las corridas grandes pueden tardar más al mostrar cada movimiento. Usa el modo rápido si solo necesitas estadísticas.
