# VB19 · Arribos y rutas editables; editor gráfico con herramientas persistentes

En la raíz, con el entorno activo, ejecuta `python -m pytest tests -q` y después `python -m src.promodel_next`. Trabaja sobre una copia (Guardar como). Esperado: 173 passed y 3 skipped si examples solo contiene PrimerModelo.

1. **Barra.** Debajo de Original hay una fila con Nuevo arribo y Nueva ruta, antes de Deshacer y Rehacer. Todo cabe sin desplazamiento.
2. **Construir Actividad0 desde cero.** Nuevo modelo; crea las locaciones Fila (capacidad INF) y Prensa (1) y la entidad Pieza.
   - Nuevo arribo → clic en Fila. El formulario trae Fila; escribe frecuencia `e(5)min` y acepta. Aparece el bloque de arribo con su flecha punteada.
   - Nueva ruta → arrastra de Fila a Prensa y acepta. Aparece la flecha.
   - Nueva ruta → clic en Prensa sin arrastrar; operación `wait e(4)min`, Hacia EXIT; acepta. Aparecen EXIT y la flecha.
   - Las herramientas se quedan activas entre usos; Esc vuelve a Seleccionar.
3. **Validación.** En un arribo deja la frecuencia vacía o pon cantidad 0: el formulario muestra el error en rojo y no se cierra.
4. **Editar.** Con Seleccionar, doble clic en el arribo y en cada flecha: se abre su formulario con los datos. Cambia algo y acepta. Si una flecha agrupa dos rutas, aparece un menú para elegir.
5. **Borrar.** Con el borrador, clic en una flecha y en el bloque de arribo: desaparecen. Al borrar la única ruta a EXIT, también desaparece EXIT.
6. **Deshacer.** Ctrl+Z revierte cada alta, cambio o borrado de arribos y rutas; Ctrl+Y los rehace.
7. **Tablas.** En Arribos y Procesos, el botón + agrega y el doble clic edita o elimina. Los cambios se ven en el lienzo.
8. **Flechas vecinas.** Con locaciones casi pegadas, la flecha entre ellas se puede pulsar con el borrador y con doble clic.
9. **Guardar.** Guarda con Guardar como, cierra y abre: arribos y rutas se conservan. Renombrar Pieza o Prensa actualiza arribos y rutas.
10. **Editor gráfico.** Abre una locación → Editar gráfico. Arriba están las herramientas: Seleccionar, los siete componentes, Color, Borrar y Original. Cada una queda resaltada y activa hasta elegir otra: con un componente, cada clic agrega uno; con Borrar, cada clic borra; con Original, el borde de una región la quita y la figura pierde el color; con Color, un clic en la figura abre el selector. Seleccionar mueve y cambia tamaño con el asa. Abajo quedan Ver, Cancelar y Aceptar.

Límites: rutas con varias salidas (ALT, probabilidades) y lógica de movimiento estructurada siguen pendientes. Los cambios de entidades o locaciones reinician el historial de deshacer.
