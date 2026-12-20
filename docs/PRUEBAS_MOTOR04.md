# Motor 04 · Gráficas y reproducción

Cierra la aplicación. Desde la raíz del proyecto con el entorno activo ejecuta el ZIP directamente.

```powershell
python "$HOME\Downloads\ProModelNext-Motor04.zip"
python -m pytest tests -q
python -m src.promodel_next
```

1. Abre examples/PrensaFIFO.pmnext. En Simulación escribe Base, 480 minutos, calentamiento 0, semilla 42 y 1 réplica. Marca registro y pausa. F5 o F10 abre Resultados. Se esperan 98 generadas, 94 salidas y 13.03 min de media.
2. Alterna entre Tablas y Gráficas. Comprueba ocupación media 1.85 en Fila y 0.78 en Prensa. Utilización de Prensa 77.67 %. Fila tiene capacidad infinita y se excluye de porcentajes. El tiempo medio aparece como raya si no hay salidas medidas.
3. Animación reproduce la primera réplica ya calculada. Avanza un paso, reproduce, cambia velocidad, pausa, desplaza la barra y reinicia. Al final se esperan 287 movimientos, 94 salidas, 3 en Fila y 1 en Prensa. Los eventos internos sin traslado no se dibujan. La interpolación visual dura lo mismo por movimiento. El reloj muestra el instante del último movimiento aplicado y al completar el registro muestra el horizonte.
4. En una copia agrega varios puntos de entidad, contador, medidor y estado en una locación. Asigna una figura a Pieza. Ejecuta otra vez. Los puntos muestran entidades por orden de entrada hasta agotar los lugares visibles. Sin puntos hay cinco lugares automáticos. La cifra incluye todas. El color indica vacía (azul grisáceo), ocupada (turquesa) o llena (ámbar). Un medidor INF muestra infinito. No se distingue bloqueo de servicio activo.
5. Desmarca la pausa y ejecuta. Se abre la reproducción automática. Cambiar de vista pausa el reloj. Desmarca el registro para desactivar la animación y comprueba que los indicadores no cambian. En 3 réplicas se esperan 320 generadas y 299 salidas. Las gráficas incluyen todas las réplicas.
6. Prueba Guardar y ejecutar en una copia nueva. Si cancelas Guardar como no inicia la corrida. Comprueba también la cancelación y la validación de Motor 03.
7. Con 200000 minutos y registro activo el visor avisa de registro parcial. Se conservan hasta 50000 traslados de la primera réplica. El cálculo continúa hasta el horizonte para todas las réplicas. El movimiento desde el arribo se registra al entrar en la primera locación. La espera externa no se anima.

Los decimales del reloj afectan solo la presentación. El nombre, configuración, gráficas y reproducción duran la sesión del modelo. No se modifica el esquema 9. La vista usa la distribución del lienzo al ejecutar. Tras cambiar posiciones o figuras, vuelve a ejecutar para verlas actualizadas.
