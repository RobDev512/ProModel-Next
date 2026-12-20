# Validación de Visual Builder 13

Cierra la versión anterior. Desde la raíz, ejecuta en PowerShell con el entorno activo.

```powershell
python -m pytest tests -q
python -m src.promodel_next
```

Usa Guardar como para trabajar sobre una copia de PruebaVisualBuilderV5.pmnext.

| Acción | Resultado esperado |
|---|---|
| Abrir, minimizar y restaurar desde la barra de tareas | Ventana maximizada con acceso a minimizar y cerrar |
| Arrastrar bordes o hacer doble clic en el título | No se reduce ni cambia el tamaño |
| Clic en Caja y otro clic en Caja | Se apaga el resaltado y el clic sobre un bloque deja su figura intacta |
| Elegir Caja y después Tambor | Solo Tambor queda activo |
| Pulsar la mano y arrastrar sobre Fila | Cambia la vista sin modificar coordenadas ni marcar cambios |
| Pulsar Esc o Seleccionar y arrastrar Fila | Se mueve únicamente Fila |
| Doble clic en el fondo libre | Formulario de locación con figura vacía. Cancelar deja el modelo intacto |
| Repetir, nombrar y aceptar | El nuevo bloque queda centrado en el punto elegido |
| Doble clic en un bloque existente | Se abre su edición |
| Pulsar Nueva entidad sin figura activa | Permite crear sin figura |
| Abrir el icono junto a Ajustar | Galería con búsqueda y filtros. Probar arrastre al bloque y a una tarjeta |
| Seleccionar una figura y pulsar espacio libre arriba y abajo | Se crean locación y entidad respectivamente |
| Aplicar tres puntos, borrar uno y colorear | Persisten dos puntos y el cambio de color conserva tamaño y giro |
| Rueda, Ctrl + rueda, touchpad y pellizco | Desplazamiento en ambos ejes y zoom solo con modificador o gesto |
| Guardar, cerrar y reabrir | Se conservan posiciones, figuras y componentes |

Repetir en tema claro y oscuro. Probar con escalado de Windows al 125 y 150 %. Ante un fallo registrar tamaño de pantalla, escala, pasos, captura y salida de PowerShell.
