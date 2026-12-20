# Motor 03 · Ejecución y resultados

Cierra la app. Desde la raíz con el entorno activo, ejecuta el archivo sin extraer.

```powershell
python "$HOME\Downloads\ProModelNext-Motor03.zip"
python -m pytest tests -q
python -m src.promodel_next
```

1. Abre examples/PrensaFIFO.pmnext o PruebaVB19.pmnext. En Simulación elige minutos, 480, calentamiento 0, semilla 42 y una réplica. Pulsa F5. Comprueba 98 generadas, 94 salidas, 13.03 minutos de media y 77.67 % de utilización de Prensa. Fila y Prensa terminan con 3 y 1.
2. Cambia a 8 horas y 3 réplicas. En Réplicas revisa semillas 42, 43 y 44. La primera repite la corrida anterior. Los conteos se suman, los tiempos se ponderan por salidas medidas y las ocupaciones se promedian entre réplicas.
3. Con calentamiento 8 horas debe aparecer una advertencia. Con 1 hora solo se miden salidas desde el minuto 60. Los tiempos incluyen la vida completa de esas piezas. Las estadísticas por tipo usan la entidad de entrada para generadas y el tipo al salir para salidas.
4. Con 200000 minutos y 10 réplicas pulsa Cancelar. Debes permanecer en configuración sin publicar resultados parciales. La pestaña Resultados conserva la última corrida completa del mismo modelo.
5. Cambia la capacidad de Prensa y verifica que se descarten las estadísticas anteriores. En una copia elimina la ruta a EXIT y verifica el mensaje de ruta incompleta.
6. Comprueba legibilidad con 125 % y 150 % en Windows. Configuración y resultados duran solo la sesión del modelo. No se modifica el esquema 9. Las importaciones parciales siguen desactivadas en la interfaz. Ver PRUEBAS_MOTOR02.md para límites del motor.
