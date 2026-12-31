# ProModel Next - Changelog

Historial de cambios y versiones de desarrollo de ProModel Next.

La primera versión pública oficial es v1.0.0.
Las versiones anteriores corresponden a hitos internos de desarrollo,
experimentación, validación y preparación del lanzamiento.

## [Unreleased]

Proyecto:

- Página propia en la carpeta site, publicada con GitHub Pages.
- Plan de la 1.2 a la 1.6 ampliado y agrupado por temas.

## [1.1.0] - 2026-12-30

Lo que faltaba de ProModel. Ver [notas de la versión](docs/versions/v1.1.0.md).

Avisos y ventana:

- Al abrir la app, una franja avisa si hay una versión nueva. Se puede omitir esa versión o desactivar el aviso en Ayuda. La app pregunta como máximo una vez por hora y, si no hay conexión, no muestra nada.
- Con la app cerrada, Windows revisa una vez al día y muestra una notificación por versión. Es una tarea programada de la persona, sin permisos de administrador: se elige al instalar, se cambia en Ayuda y la desinstalación la retira.
- Un botón cuadrado junto al título, o Ctrl+B, contrae la barra lateral y deja solo los iconos. La app recuerda cómo la dejaste.

Juntar, separar y pedir entidades:

- GROUP y UNGROUP, COMBINE, SPLIT, CREATE y RENAME. Con un nombre nuevo, la entidad empieza el proceso de ese nombre en la misma locación.
- JOIN, LOAD con UNLOAD, SEND y ORDER, con las reglas de ruta JOIN, LOAD y SEND para las entidades que esperan a que las pidan.
- Una ruta puede quedar «Sin salida» si la operación transforma a la entidad.
- Resultados cuenta las entidades creadas en el modelo y las unidas a otra.

Lógica:

- Ciclos WHILE y DO UNTIL, espera con WAIT UNTIL, variables locales con INT y REAL, y RETURN.
- Arreglos, subrutinas, macros y distribuciones de usuario. La sección Variables y atributos ahora se llama Variables y lógica y tiene una pestaña para cada uno.
- ACCUM admite una expresión como cantidad.
- El editor amplio tiene un menú Más con plantillas para todo lo nuevo.
- Cuatro ejemplos: EmpaqueEnCajas, Ensamble, CamionDeReparto y TallerDeMuebles.

Transportadores:

- Una locación puede ser un transportador, con largo, velocidad y acumulación. El tiempo y el cupo salen del largo de la banda y de las medidas de cada entidad.
- MOVE dentro de la operación separa lo que se hace al entrar de lo que se hace al final de la banda.
- La animación muestra cada entidad en su posición real sobre la banda.

Costos:

- Costo inicial de cada entidad, por hora de operación de cada locación, y por hora y por uso de cada recurso.
- Resultados muestra el costo promedio de cada salida y tablas por locación y por recurso, con lo que costó el tiempo sin usar.
- Ejemplo nuevo: Embotelladora.

ProModel:

- Importar lee archivos .mod de ProModel 2008 a 2016. De 154 modelos de prueba, incluidos los que trae ProModel, 153 se reconocen completos y 119 se pueden simular sin cambiar nada.
- Se importan arreglos, macros, subrutinas, distribuciones de usuario, tablas de funciones, ciclos de arribo, costos, fallas por uso, transportadores, medidas, redes medidas en tiempo, bloques con ROUTE y rutas que entregan varias entidades.
- Archivo › Exportar a ProModel escribe un .mod y dice qué cambia. ProModel 2016 lo abre y lo simula, pero no deja editarlo.
- La cantidad por arribo admite una expresión, y hay funciones para preguntar por capacidad, recursos y costo: CAP, FREECAP, UNITS, FREEUNITS, RESQTY, GETCOST y GROUPQTY.
- DO se puede cerrar también con WHILE. Varias rutas IF pueden llevar a la misma locación.

Imagen:

- Variables en el lienzo: Decorar › Variable muestra el valor de una variable durante toda la animación. Se importan y se exportan las que ProModel tiene en su diseño.
- Acerca de tiene el logo en grande, girando en 3D a sesenta cuadros por segundo, y un enlace al código. El modelo se hizo en Blender; la app solo reproduce la animación.

El archivo .pmnext pasa al esquema 21. Los modelos anteriores se abren y dan los mismos resultados.

Correcciones:

- En una red importada estaban cambiados los datos de rebasar y de medir en tiempo, y en un recurso móvil, sus velocidades vacío y con carga. Solo se notaba si eran distintos.
- La precisión del reloj de un .mod se reconoce también cuando el modelo está en horas, días o segundos.
- Al cambiar el nombre de una variable o un atributo, las reglas IF de las rutas conservaban el nombre anterior.
- La ventana del manual muestra el icono de la app.

## [1.0.0] - 2026-12-24

Primera versión oficial. Los resultados de la simulación son los mismos que en beta.2. Ver [notas de la versión](docs/versions/v1.0.0.md).

Correcciones al revisar beta.2 con miles de acciones al azar y con uso real:

- Un modelo sin nombre no se podía guardar ni tenía copia de recuperación. Ahora conserva el nombre anterior.
- La escala de una red aceptaba números enormes que después impedían guardar el modelo. El límite es 10,000.
- El cuadro de indicadores se cortaba en ventanas bajas. El resumen ahora se desplaza.
- Los conteos concuerdan: «1 registro», «1 réplica».
- Las descripciones de los ejemplos ya no mencionan nombres internos, y OperarioCompartido tiene figuras.

Orden del proyecto. La app no cambia.

- La raíz tiene cuatro carpetas: docs, Empaquetado, src y tests. Las pruebas se nombran por tema y docs separa lo vigente del historial. Ver [historial](docs/historial/LEEME.md).
- Nueva [guía de desarrollo](docs/DESARROLLO.md). El plan de versiones se resumió.
- Se retiraron las herramientas de investigación y el código sin uso.

## [1.0.0-beta.2] - 2026-12-24

Preparación para publicar. Sin funciones nuevas. Ver [notas de la versión](docs/versions/v1.0.0-beta.2.md).

- Licencia GPLv3 para ProModel Next, visible en Acerca de, el instalador y el manual.
- Avisos de los componentes que Qt y Python llevan dentro, reunidos por Empaquetado/avisos.py desde su código fuente.
- README con descripción, instalación y licencia.

## [1.0.0-beta.1] - 2026-12-24

Primera beta: ejecutable, instalador, manual e importación de ProModel. Ver [notas de la versión](docs/versions/v1.0.0-beta.1.md).

### Importación completa de ProModel

- Un `.mod` o un `.txt` de ProModel 2016 trae ahora recursos fijos y móviles, redes con sus accesos, variables, atributos, fallas por reloj, turnos `.sft` y procesos con varias rutas. Ver [pruebas](docs/IMPORTACION.md).
- Convierte la entidad ALL, las variables locales, `RAND` y las reglas de ruta. Quita las instrucciones que solo muestran algo, como GRAPHIC y DISPLAY, y lo avisa.
- Si un `.mod` no se puede leer, usa el `.txt` del mismo nombre o explica cómo exportarlo.
- Reglas de ruta nuevas: TURN, RANDOM, MOST, LU, e IF con ELSE.
- ACCUM junta entidades antes de seguir. FREE ALL libera todos los recursos de una entidad.
- Fallas y turnos como en ProModel, comprobado en ProModel 2016: una falla se puede contar desde el inicio de la anterior y una locación puede terminar sus piezas antes de parar. Lo importado usa las dos opciones; en los modelos existentes no cambia nada. Esquema 19.
- La unidad de tiempo, la de distancia y el horario semanal o por fechas se leen del `.mod`.
- Los turnos se leen también de `.pmcal`, el formato de ProModel 2016.
- El movimiento admite asignaciones al salir y al llegar: `INC Salen; MOVE FOR 2 min; INC Llegan`.

### Manual

- Ayuda › Manual, sin internet. F1 lo abre en el capítulo de la sección actual. Ver [pruebas](docs/historial/PRUEBAS_MANUAL.md).
- Índice, búsqueda sin distinguir acentos y capturas en el tema de la app.
- Guardar en PDF, con índice y número de página, desde el mismo texto.
- Los ejemplos vienen con el programa y se abren como copia desde el manual.
- Un modelo sin archivo ya no aparece como «Proyecto guardado».
- Un capítulo por página, con flechas para pasar a la anterior y a la siguiente. La búsqueda recorre todas las páginas.
- El manual en PDF está en docs/ y se instala con la app, con acceso en el menú Inicio.

### Rendimiento

- Simular es cerca de 30 % más rápido en modelos con filas llenas. Los resultados son idénticos.

### Importación y lienzo

- Un modelo importado de ProModel ya se puede simular después de revisarlo. La revisión muestra lo que se convierte, lo que no se pudo leer y lo que falta. Ver [pruebas](docs/IMPORTACION.md).
- Convierte las distribuciones, las reglas, las unidades múltiples y la unidad de tiempo del formato de ProModel. El archivo original no se modifica.
- De un `.mod` se leen también la duración, en horas si no trae unidad, las réplicas, el acomodo y las figuras, que se cambian por las más parecidas de la app.
- Al importar un `.txt` se anotan las secciones que no se leyeron.
- Precisión del reloj en Simulación, como la de ProModel. Se lee del `.mod` y se guarda con el modelo. «Exacto», lo normal, no cambia ningún resultado. Esquema 18, con migración automática. Ver [pruebas](docs/IMPORTACION.md).
- Con varias réplicas, Resultados muestra promedios por réplica, como ProModel, en lugar de sumas. El cuadro de indicadores tiene los mismos campos que el de ProModel y destaca Total salidas. También cambian los indicadores del CSV y la hoja Resumen de Excel.
- Tiempo en operación promedio de cada entidad, sin esperas ni traslados. El costo aparece con «—» porque todavía no se calcula.
- El tiempo medio se muestra también en días cuando pasa de 24 horas.
- Con Seleccionar activo, ocho puntos cambian el tamaño de la locación o decoración elegida. Shift conserva la proporción.

### Ejecutable e instalador

- ProModelNext.exe abre sin Python ni PowerShell. La carpeta Empaquetado sigue la estructura de TecNet Finder. Ver [pruebas](docs/EMPAQUETADO.md).
- Instalador por usuario, sin permisos de administrador, con acceso directo y apertura de archivos .pmnext con doble clic.
- Autorrevisión que compara el ejecutable con el código fuente y rechaza cualquier diferencia de resultados.
- Icono propio, visible sobre fondos claros y oscuros.
- Los cuadros de abrir y guardar empiezan en la última carpeta usada o en Documentos, no en la del programa.
- Nueva ventana y Abrir en otra ventana funcionan también desde el ejecutable.
- PyInstaller se usa solo para empaquetar y está en requirements-build.txt.

## [1.0.0-alpha.4] - 2026-12-23

Análisis y seguridad del trabajo. Última alpha antes de las betas. Ver [notas de la versión](docs/versions/v1.0.0-alpha.4.md).

### Ciclos de arribo

- En Arribos, Ciclos de arribo reparte las llegadas en tramos que se repiten, con cantidad fija o al azar (Poisson) y una gráfica de llegadas por hora. Un arribo lo usa con la frecuencia `CICLO "Nombre"`.
- Esquema 17, con migración automática. Ejemplo `HoraPico.pmnext`.

### Series de tiempo

- Resultados › Series muestra cómo cambian las piezas en el sistema, el contenido de cada locación, el uso y la cola de cada recurso y las variables. Con varias réplicas dibuja el promedio y la banda entre la más baja y la más alta.

### Excel

- Exportar guarda un libro de Excel con todas las tablas, los intervalos y las series, con números sin redondear. También en Escenarios. Los CSV siguen disponibles. No requiere Excel ni paquetes nuevos.

### Guardado automático

- Cada minuto se guarda una copia aparte del modelo con cambios. Si la app se cierra de golpe, al abrirla ofrece recuperarlo. El archivo de la persona no cambia hasta que guarda. Se puede apagar en Archivo.

### Actualizaciones

- Ayuda › Buscar actualizaciones consulta los releases de GitHub solo cuando se pide, muestra las notas y descarga el instalador, que se abre solo si su huella SHA-256 coincide. Requiere que el repositorio sea público y que el release tenga instalador, previsto en las betas.

### Barra de herramientas

- Los botones son cuadrados y solo con icono; el nombre y el atajo aparecen en la ayuda emergente.

### Motor 19 · Escenarios e intervalos de confianza

- Sección Escenarios: una tabla donde cada columna es un escenario y cada fila un dato que cambia (unidades, capacidad, frecuencia y cantidad de arribo, operación o valor inicial). Una celda vacía conserva el valor del modelo.
- Ejecutar escenarios corre todos con las mismas semillas y compara cualquier indicador, con gráfica, intervalo de la diferencia y conclusión: sube, baja o sin diferencia clara. Se exporta a CSV.
- Con varias réplicas, Resultados y el CSV de detalle muestran intervalos de confianza al 90, 95 o 99 % y las réplicas aproximadas para llegar a ±5 %.
- Al renombrar o eliminar recursos, variables, locaciones, arribos o rutas se actualizan los escenarios.
- Esquema 16, con migración automática. Los modelos existentes dan los mismos resultados. Ejemplo `Escenarios.pmnext`.

### Ventana

- El alto mínimo es de 800 puntos cuando la pantalla tiene ese espacio.
- El menú lateral junta un poco sus renglones para que quepan todas las secciones.

## [1.0.0-alpha.3] - 2026-12-23

Movimiento y disponibilidad. Reúne Motor 16, Motor 17, Motor 18 y el control de velocidad de la animación. Ver [notas de la versión](docs/versions/v1.0.0-alpha.3.md).

### Cierre

- Acerca de muestra el estado de la versión actual; en alpha.2 seguía diciendo Alpha 1.
- El aviso de un tiempo de falla inválido incluye ejemplos.
- Prueba con redes, recursos móviles, turnos, fallas y condiciones en un mismo modelo.

### Motor 18 · Turnos, descansos y fallas

- Sección Turnos y fallas: turnos por días y horario, también nocturnos, con descansos y una vista de la semana. Se asignan a locaciones y recursos, y se elige el día y la hora en que empieza la simulación.
- Fallas con nombre, frecuencia y reparación, fijas o con distribución. En locaciones pueden contar el reloj o las horas de uso; en recursos, cada unidad falla por su cuenta.
- Una locación detenida no recibe piezas y pausa su operación, que sigue después con el tiempo que faltaba. Un recurso termina su servicio y deja de asignarse.
- La animación marca las locaciones fuera de turno o en falla, las unidades fuera y el día y la hora.
- Resultados y CSV de detalle: porcentaje disponible, fuera de turno y en falla, número de fallas y uso del tiempo disponible.
- Esquema 15, con migración automática. Los modelos existentes dan los mismos resultados. Ejemplo `TurnosYFallas.pmnext`.

### Pruebas

- Se ejecutan sin abrir ventanas y, con `-n auto`, repartidas entre los núcleos (pytest-xdist, solo para desarrollo).

### Velocidad de la animación

- Un solo botón muestra la velocidad y abre un panel con barra deslizable, botones − y +, y accesos directos, en Resultados y en la animación en vivo.
- De 0.1× a 10×, con 1× al centro: cada velocidad directa rápida tiene su equivalente lenta (0.5×, 0.2× y 0.1×), con valores intermedios como 0.25×.

### Motor 17 · Recursos móviles

- En Recursos, un recurso se puede mover por una red: base, velocidad con y sin carga, tiempos para recoger y dejar, figura y regreso a la base.
- `MOVE WITH recurso THEN FREE` en Movimiento: va la unidad libre más cercana, recoge la pieza y la lleva por el camino más rápido. Sin `THEN FREE`, la pieza conserva el recurso hasta `FREE`.
- `USE` y `GET` con un recurso móvil esperan a que llegue a la locación.
- `MOVE WITH recurso FOR tiempo THEN FREE` para recursos fijos.
- La animación muestra cada unidad, con la pieza encima cuando va cargada. Unidades y piezas se dibujan al tamaño real de la pantalla, sin bordes dentados.
- Resultados y CSV de detalle: viajes, distancia y porcentaje del tiempo con carga, en camino por piezas y de regreso.
- El diagnóstico de interbloqueos considera el lugar que una pieza apartó mientras espera transporte.
- Esquema 14, con migración automática. Los modelos existentes dan los mismos resultados. Ejemplo `Montacargas.pmnext`.

### Motor 16 · Redes de caminos

- Sección Redes de caminos: se dibujan nodos y tramos sobre las locaciones, con distancia medida del plano o escrita a mano, sentido único o doble y porcentaje de velocidad.
- `MOVE ON red` en Movimiento: la pieza sigue el camino más rápido entre los accesos de sus locaciones, según su velocidad. «Usar en rutas» lo escribe en las rutas conectadas.
- La red se ve en el lienzo gráfico y en la animación, y las piezas recorren sus tramos.
- Resultados y CSV de detalle: recorridos y piezas en promedio por tramo.
- Al renombrar una red se actualizan las rutas; no se puede eliminar una red en uso.
- Esquema 13, con migración automática. Los modelos existentes dan los mismos resultados. Ejemplo `RedDeCaminos.pmnext`.

## [1.0.0-alpha.2] - 2026-12-22

Lógica del modelo y biblioteca de figuras. Reúne Motor 14, Motor 15 y las 96 figuras. Ver [notas de la versión](docs/versions/v1.0.0-alpha.2.md).

### Textos decorativos legibles

- Los textos decorativos se oscurecen o aclaran al mostrarse, solo lo necesario para leerse en el tema activo. El color guardado no cambia, y un texto sobre una imagen conserva el suyo.

### Biblioteca de 96 figuras

- Las figuras originales se rediseñan con un mismo estilo en perspectiva, salvo Tarima, que conserva su dibujo. El engrane mantiene su diseño, ahora con espesor. Todas conservan su clave, así que los modelos guardados muestran el dibujo nuevo sin cambios en el archivo.
- 72 figuras nuevas, todas SVG propios: maquinaria, manejo de materiales, transporte, edificios, componentes, embalaje y servicios como hospital, restaurante, tienda y banco.
- Categorías nuevas: Transporte, Edificios y Servicios. Algunas figuras cambian de categoría.
- El lienzo permite filtrar por categoría la barra de figuras.

### Motor 15 · Condiciones y editor de varias líneas

- `IF condición THEN ... ELSE ...` en Operación y en Lógica del arribo, con comparaciones, `AND`, `OR`, `NOT`, `ELSE IF` y bloques `BEGIN ... END` o `{ }`.
- Editor amplio para Operación y Lógica: varias líneas, colores, plantillas, inserción de nombres y aviso de errores mientras se escribe. En las tablas se abre solo al editar un texto de varias líneas.
- Al renombrar un recurso, variable o atributo también se actualizan las instrucciones dentro de condiciones.
- El formulario de rutas ajusta su alto en un solo paso, para evitar los avisos `setGeometry` en la consola.
- Sin cambio de esquema. Los modelos existentes dan los mismos resultados. Ejemplo `ClasificacionPorPeso.pmnext`.

### Motor 14 · Variables, atributos y expresiones

- Sección Variables y atributos: variables globales y atributos propios de cada pieza, enteros o reales, con valor inicial y los lugares donde se usan. Al renombrar se actualizan las operaciones.
- Asignaciones en Operación y en Lógica del arribo: `x = expresión`, `INC x`, `DEC x, 2`.
- Expresiones en WAIT, USE ... FOR, MOVE FOR y Frecuencia: aritmética, `MOD`, potencias, `ROUND`, `TRUNC`, `ABS`, `SQRT`, `MIN`, `MAX`, `CLOCK`, `CONTENTS` y distribuciones con parámetros calculados.
- Los formularios de arribo y ruta avisan de errores de sintaxis mientras se escribe, sin impedir guardar.
- Resultados y CSV de detalle: media en el tiempo, mínimo, máximo, valor final y cambios de cada variable.
- Inicio: botón para quitar un modelo de Recientes o limpiar la lista, sin borrar archivos.
- Esquema 12, con migración automática. Los modelos existentes dan los mismos resultados. Ejemplo `PiezasConPeso.pmnext`.

## [1.0.0-alpha.1] - 2026-12-22

Primera alpha de v1.0.0. Cierra Pre-Alpha 4 y reúne las entregas VB05 a VB22 y Motor 01 a 13. Ver [notas de la versión](docs/versions/v1.0.0-alpha.1.md).

### Inicio dinámico

- Sin modelo, Inicio da la bienvenida y ofrece los modelos recientes; las demás secciones se desactivan hasta abrir uno.
- Con un modelo abierto muestra su nombre, estado, archivo y resumen, con accesos para continuar en el lienzo, ejecutar, cerrar o cambiar de modelo.
- Sin modelo, las opciones de Construir y Simulación › Configuración también se desactivan.
- Archivo › Nueva ventana (Ctrl+Shift+N) y Abrir en otra ventana (Ctrl+Shift+O). Cada ventana es independiente y comparte los recientes.
- Al guardar, avisa si el archivo cambió en otra ventana o programa después de abrirlo.
- La aplicación acepta un archivo al iniciar: `python -m src.promodel_next Modelo.pmnext`.
- Las pruebas usan ajustes propios y ya no modifican el tema ni los recientes de la persona.
- Los botones y menús estándar de Qt aparecen en español (Guardar, Descartar, Cancelar, Copiar).

### Motor 13

- Detección de interbloqueos entre recursos y locaciones durante la corrida, también cuando siguen llegando piezas. Una cola larga o una estación lenta no se marcan.
- Aviso en Resultados con la primera réplica afectada, el minuto, qué retiene y qué espera cada pieza, y cuántas piezas ya no pueden avanzar. Tabla de detalle, CSV de detalle y salida de consola (`interbloqueos`).
- El error «Bloqueo de recursos sin eventos pendientes» ahora incluye esa misma explicación.
- Ejemplo `Interbloqueo.pmnext`.
- El asistente ƒx cambia de alto una sola vez al elegir distribución, para evitar los avisos `QWindowsWindow::setGeometry` en la consola.
- Sin cambios en el esquema 11 ni en los resultados de los modelos existentes.

### Motor 12.1

- Galería de distribuciones en el asistente ƒx: tarjetas con miniatura, nombre y notación, resalte animado, selección marcada y uso completo con teclado. Se cierra con Esc, clic fuera o al cambiar de aplicación.
- Separación de 7 px entre cada campo de tiempo y su botón ƒx en Frecuencia, Operación y Movimiento.
- Sin cambios en el motor, las expresiones guardadas ni los resultados.

### Pre-Alpha 4 · Validación

- Validados en Windows el contador, la luz de estado y el medidor en vivo y en reproducción con una y dos réplicas. La lista de Pre-Alpha 4 queda completa; la versión visible no cambia.

### Ajustes posteriores

- ZonaProduccion: el contador, la luz y el medidor de Prensa se mueven a la izquierda de la figura para que no la tapen en la vista Gráfico. Los resultados no cambian.
- Asistente ƒx: la columna de etiquetas toma el ancho del nombre más largo, así que «Desviación de ln(t)» ya no se recorta.
- Galería de distribuciones: la notación de tarjetas y botón sube un punto.

### Motor 12

- Normal positiva, gamma, Weibull y lognormal para frecuencias, esperas y traslados.
- Asistente de tiempos con histograma independiente y ejemplo TallerDistribuciones.

### VB22
- Galería visual, controles de tamaño y posición agrupados, color visible y cuatro formas nuevas.
- Supr con confirmación para registros. Historial compartido de modelo y lienzo.
- Transiciones de 160 ms para estado y medidor en ejecución y reproducción. El motor y los conteos siguen siendo discretos.

### VB21
- Decoración editable con textos, rectángulos, elipses e imágenes incrustadas. Historial y animación.
- Esquema 11 y ejemplo ZonaProduccion. Usar Guardar como para preservar los originales.
- La prueba de movimiento en vivo admite varios bloques de preparación antes de medir el primer cuadro.

### VB20

Vistas Híbrido, Esquemático y Gráfico en lienzo y reproducción. Respaldo local verificado y limpieza opcional de instaladores.

### Motor 11
- Edición de Nombre y Unidades con altura de fila y márgenes ajustados.
- GET y FREE por pieza entre locaciones, USE de varias unidades y secuencias de instrucciones.
- Solicitudes FIFO completas, liberación parcial y diagnóstico de recursos retenidos al salir.
- Indicadores de capacidad en el lienzo y de uso y cola en ambas animaciones. Ejemplo Cuadrilla.


### Motor 10
- Catálogo de recursos estáticos con edición directa y actualización de referencias USE.
- Esquema 10 con lectura de las versiones 1 a 9. Las versiones anteriores no abren archivos guardados con el nuevo esquema.
- Cola compartida por orden de solicitud, captura de una unidad y liberación antes de resolver la salida.
- Estadísticas por réplica, gráfica de utilización, CSV detallado y ejemplo OperarioCompartido.

### Motor 09.4
- Ajuste automático de la ventana de animación por réplica, durante la ejecución y en Resultados. El cálculo conserva la duración configurada.
- Al desactivar el ajuste se mantiene el reloj completo de Motor 09.3.

### Motor 09.3
- Tiempo uniforme durante toda la réplica, incluso sin eventos. A 1× se representan 60 segundos de pantalla por réplica.
- La reproducción muestra la unidad elegida y permite buscar por tiempo. Paso conserva el avance por movimiento.
- Pruebas de reloj y resultados con 480 minutos, 8 horas y 480 horas.

### Motor 09.2
- Selectores compartidos en los formularios de flujo del lienzo.
- Reloj acelerado durante el tramo final sin eventos, confirmación al 100 % y desvanecimiento final en vivo.
- El ajuste diferido de columnas se cancela al destruir la tabla.

### Motor 09.1 · 2026-12-21

- Cierre de selectores con Esc y clic fuera. Animación en vivo por movimiento y avance continuo de la barra a intervalos de 16 ms. Sin cambios estadísticos.

### Motor 09 · 2026-12-21

- Indicadores por entidad, salidas y medias destacadas, tres gráficas horizontales y dos opciones CSV.
- Animación para todas las réplicas. Trazas temporales, avance automático, selector por semilla y trayectorias compartidas con los conectores.
- Interruptores, selector de unidad y línea de reproducción actualizados.

### Motor 08 · 2026-12-20

- Edición directa de Arribos y Procesos, reglas rápidas y avisos de validación.
- Reproceso, distribuciones uniforme y triangular, MOVE DIST y minutos de traslado por origen.
- Reloj en vivo, modo rápido, exportación CSV y resumen con gráfica vertical por réplica.

### Motor 07 · 2026-12-20

- Rutas ALT y PROB, viajes con reserva, balance de piezas en tránsito, tabla de rutas y reproducción posterior.
- Ejemplos PrensasALT y PrensasPROB. Se conserva el esquema 9.

### Motor 06 · 2026-12-20

- Selector de velocidad con indicador deslizante. Miniaturas sin círculo superpuesto y trayectos ajustados a los puntos manuales.
- Se evita reaplicar el mismo tema global al crear ventanas. Limpieza de Qt al terminar pytest para investigar el error nativo posterior al resumen en Windows.

### Motor 05 · 2026-12-20

- Resumen adaptable con tres tablas y cinco gráficas, modos por formato y cinco velocidades visibles.
- Ejecución cooperativa con QTimer para evitar el cruce de hilos durante la cancelación. Falta verificar el fallo nativo en Windows.

### Motor 04 · 2026-12-20

- Resultados incluye tablas, cinco gráficas y reproducción opcional del primer recorrido. Los traslados se registran al cambiar de locación, con ID de pieza y reloj del motor.
- Pausa, velocidad por movimiento, paso, reinicio, búsqueda, puntos de entidad y ocupación dinámica. Límite visual de 50000 movimientos.
- Nombre de ejecución, decimales visuales, pausa inicial, F10 y Guardar y ejecutar. Sin cambios de formato.

### Motor 03 · 2026-12-20

- Simulación desde F5, menú y barra. Duración, unidad, calentamiento, semilla y hasta 100 réplicas por sesión.
- Validación previa, ejecución en segundo plano y cancelación. Resultados por locación, entidad y réplica con barras de utilización.
- Se descartan resultados al cambiar el modelo lógico. Sin migración ni cambios de versión pública.

### Motor 02 acumulativo · 2026-12-20

- Instalación directa del ZIP sobre VB19 o Motor 01 con respaldo y verificación.
- Simulación FIFO de archivos .pmnext con tiempos constantes o exponenciales, bloqueo, calentamiento y métricas en consola. Se conserva el esquema 9.
- Corrección del lanzamiento a v1.0.0. Las actualizaciones funcionales empiezan en v1.1.0.

### Motor 01 · 2026-12-20

- Núcleo independiente de Qt con agenda, reloj, prioridades y flujos aleatorios reproducibles. Demostración por consola y 14 pruebas nuevas.
- Lanzamiento previsto v1.0.0, con hasta cuatro alphas y tres betas por objetivo. Ver docs/ROADMAP.md.
- Sin cambios en la interfaz ni en el esquema 9. El motor aún no ejecuta proyectos.

### Visual Builder 19 · 2026-12-20

- Arribos y rutas de proceso se crean, editan y eliminan. En el lienzo hay dos herramientas nuevas en su propia fila de la barra: Nuevo arribo (clic en la locación donde llegan las entidades; sobre un arribo existente, lo edita) y Nueva ruta (arrastrar desde la locación de origen hasta otra locación o EXIT; un clic sin arrastrar abre el formulario para elegir el destino). Las herramientas se quedan activas.
- El borrador del lienzo también quita arribos y rutas. Si una flecha agrupa varias rutas, un menú pregunta cuál. Doble clic sobre un arribo o una flecha abre su formulario.
- Formularios de arribo y de ruta con validación (nombres existentes, cantidad entera positiva, primera vez no negativa, INF o entero en ocurrencias, frecuencia obligatoria y paréntesis balanceados) y errores dentro del formulario. La ruta propone la entidad que llega a la locación de origen; «Sale como» la sigue.
- Las tablas de Arribos y Procesos dejan el modo de consulta: doble clic para editar o eliminar y botón + para agregar.
- Deshacer y rehacer también cubren arribos y rutas. El historial ahora solo se reinicia al cambiar entidades o locaciones.
- La posición de EXIT se elimina cuando ya ninguna ruta termina en EXIT, y la de un arribo al borrarlo, para que el proyecto siempre se pueda guardar.
- El área de clic de cada bloque es su tarjeta, sin el margen de las asas: las flechas entre locaciones vecinas se pueden pulsar.
- Editor gráfico con herramientas persistentes como el lienzo: Seleccionar (mover y cambiar tamaño), los siete componentes, Color (clic en la figura), Borrar (clic en cada componente) y Original (borde de una región o figura sin color) se quedan activas hasta elegir otra. Abajo quedan Ver, Cancelar y Aceptar.
- Esquema sin cambios (9). Pruebas nuevas en tests/test_flow19.py. Validación manual en docs/PRUEBAS_VB19.md.

### Visual Builder 18 · 2026-12-20

- Las locaciones cambian de tamaño, de 244 × 94 (el original) a 720 × 360. En el lienzo, con Editar gráfico, la tarjeta seleccionada muestra un asa azul en su esquina inferior derecha; la esquina superior izquierda queda fija. En el editor gráfico del formulario hay campos de ancho y alto de la tarjeta.
- La figura crece con la altura de la tarjeta y se mantiene a la derecha; el texto se centra en vertical y gana ancho. En el tamaño original todo se ve igual que antes (prueba píxel a píxel).
- Al cambiar el tamaño, los componentes que estaban sobre la figura la siguen y crecen con ella. Los demás acompañan a los textos: conservan su distancia al borde izquierdo, se desplazan en vertical igual que los textos y mantienen su tamaño. Así un medidor junto a la barra de color no termina encima del nombre.
- Esquema 9: el diseño de una locación puede guardar "tamano": [ancho, alto]. El tamaño original no se guarda. Los archivos del esquema 8 abren sin conversión.
- Las locaciones sin posición guardada se colocan evitando el tamaño real de las tarjetas grandes. Cambiar el tamaño se puede deshacer en un solo paso.
- Editor gráfico rediseñado con el estilo del lienzo: los componentes se eligen con botones cuadrados de icono, los campos numéricos usan botones − y + propios en lugar de las flechas nativas (el giro da la vuelta: 0° − 15° = 345°) y las acciones de abajo son botones cuadrados con ayudas emergentes, con Aceptar resaltado. Nuevo módulo ui/widgets/controls.py con square_button y Stepper.
- Pruebas nuevas en tests/test_canvas18.py y tests/test_composer18.py; las pruebas de esquema ya no dependen del número de versión. Validación manual en docs/PRUEBAS_VB18.md.

### Visual Builder 17 · 2026-12-20

- Región, Correa / fila y Medidor cambian de tamaño. Al seleccionarlos con Editar gráfico aparece un asa cuadrada en su esquina inferior derecha; la esquina opuesta queda fija. Cada tipo tiene un tamaño mínimo y el componente no sale de la tarjeta. Funciona igual en el editor de formularios.
- Esquema 8. Los componentes ajustables pueden guardar ancho y alto normalizados sobre la tarjeta: [tipo, u, v, texto, ancho, alto]. Sin tamaño propio conservan el de siempre. Los archivos del esquema 7 abren sin conversión; uno guardado con VB17 no abre en VB16.
- Deshacer y rehacer en el lienzo con Ctrl+Z, Ctrl+Y (o Ctrl+Mayús+Z) y dos botones nuevos al final de la barra izquierda. Cada operación completa es un solo paso: colocar, arrastrar un componente o una locación, cambiar tamaño, borrar, asignar figura o color, y los cambios gráficos hechos desde formularios o tablas. El historial guarda hasta 100 pasos y se reinicia al abrir otro proyecto o al cambiar los catálogos.
- Pruebas nuevas en tests/test_canvas17.py. Validación manual en docs/PRUEBAS_VB17.md.

### Visual Builder 16 · 2026-12-19

- Los componentes se pueden colocar, seleccionar, mover y borrar en toda la tarjeta de la locación, no solo en el recuadro de la figura. Funciona igual en el lienzo y en el editor de formularios.
- Esquema 7. Cada componente guarda su centro normalizado sobre la tarjeta, de 0 a 10000 en cada eje. La posición es relativa y se conserva si en el futuro cambia el tamaño de las locaciones.
- Migración automática desde los esquemas 1 a 6. Los puntos antiguos se convierten sin desplazarse: el error máximo es de 0.013 unidades lógicas y el dibujo coincide píxel a píxel con VB15. El archivo original solo cambia si se guarda encima.
- La geometría está centralizada en models/graphics.py: conversión, colocación, detección, borrador y Original. Dibujo de tarjeta compartido en ui/widgets/composer.py (render_card y paint_card_texts).
- Cuando una locación tiene componentes, la categoría, el nombre y el detalle llevan un contorno delgado del color de la tarjeta: se leen sobre los componentes y estos siguen viéndose entre las letras. Sin componentes, la tarjeta se ve igual que en VB15. (Corrige la primera versión de VB16, cuyo respaldo opaco ocultaba etiquetas y correas.)
- Al colocar o arrastrar, el componente queda completo dentro de la tarjeta. Los puntos migrados conservan su posición exacta aunque sobresalgan.
- El editor de formularios muestra la tarjeta completa, con el nombre de la locación. Las entidades conservan el editor cuadrado de figura.
- La barra de herramientas del lienzo usa dos columnas en la misma posición y cabe completa sin desplazamiento.
- El menú (Archivo, Construir, Simulación, Ver y Ayuda) pasa a la barra de título, junto al nombre de la aplicación. El encabezado ocupa una sola franja y el título del modelo se recorta con puntos suspensivos si no cabe.
- En el Lienzo gráfico, el título, el resumen y los controles de zoom comparten una fila y se reducen los márgenes superiores. El lienzo gana unos 58 píxeles de altura.
- Pruebas nuevas en tests/test_canvas16.py; cinco pruebas existentes adaptadas. Las pruebas de VB16 no dependen de los ejemplos locales: generan su propio archivo de esquema 6 y omiten los ejemplos que no existan. Validación manual en docs/PRUEBAS_VB16.md.

### Visual Builder 15 · 2026-12-19

- Ajustar está junto a Alejar. Los deltas de desplazamiento de ambos ejes se consumen en el mismo evento, sin temporizador de inercia. El zoom sigue animado.
- Vuelven la restauración de ventana, el redimensionamiento, el movimiento por la barra de título y el guardado de geometría. El mínimo se calcula por monitor. Se mantiene el cambio de pantalla por menú y atajo.
- El esquema permanece en 6. Validación manual en docs/PRUEBAS_VB15.md.


### Visual Builder 14 · 2026-12-19

- Zoom progresivo, combinación de desplazamientos en dos ejes y margen adicional de navegación.
- Selección, desplazamiento y ajuste en la barra izquierda. Biblioteca y zoom alineados con la paleta derecha. Nueva locación permanece fija en el lienzo.
- Ver > Mover a la siguiente pantalla mediante Ctrl+Mayús+M. Conserva el modo maximizado.
- Pruebas de regresión en docs/PRUEBAS_VB14.md. El formato de archivo sigue en 6.

### Pre-Alpha 4 en desarrollo · Visual Builder 13 · 2026-12-19

- VB13 reúne Seleccionar, Ajustar y la galería en una fila. Un segundo clic desactiva la figura elegida. La mano desplaza el lienzo incluso desde un bloque. Esc devuelve el control a Seleccionar.
- Doble clic sobre el fondo en modo Seleccionar abre una locación sin figura en esa posición. Nueva entidad sigue en la barra inferior.
- La ventana principal inicia maximizada en el área útil y bloquea la restauración manual. Los formularios conservan su tamaño independiente.
- VB10–12 incorporaron paletas laterales, herramientas persistentes, borrador, color y creación por zona con clic o arrastre.
- VB05–09 incorporaron 24 SVG, asignaciones desde tablas y formularios, editor gráfico e indicadores de locación.
- VB01–04 incorporaron edición de catálogos, validaciones e identificadores persistentes.

El esquema era 6 hasta VB15; VB16 lo eleva a 7. La versión visible sigue en 0.1.0-prealpha.3 mientras se valida la siguiente entrega. Consulta docs/ROADMAP.md para los pendientes.

### Compatibilidad futura

- Investigacion adicional del formato binario MOD.
- Recuperacion de propiedades graficas originales.
- Exportacion directa al formato MOD.
- Validacion de modelos exportados en ProModel original.
- Exportacion de datos y graficos en formatos abiertos.

---

## [0.1.0-prealpha.3] - 2026-11-26

**Nombre:** Model Workspace
**Estado:** Pre-Alpha #3
**Distribucion:** Interna

### Agregado

- Barra de titulo personalizada.
- Controles vectoriales de ventana.
- Esquinas redondeadas mediante DWM.
- Animaciones de ventana.
- Desplazamiento suave en la navegacion.
- Logo vectorial de ProModel Next.
- Icono personalizado de ventana.
- Lienzo grafico interactivo.
- Cuadricula de trabajo.
- Zoom y desplazamiento del lienzo.
- Herramientas de seleccion y ajuste.
- Representacion automatica de locaciones.
- Representacion automatica de arribos.
- Representacion de salidas EXIT.
- Conexiones automaticas de procesos.
- Bloques seleccionables y arrastrables.
- Actualizacion dinamica de conexiones.
- Persistencia de posiciones graficas.
- Esquema PMNEXT version 2.
- Migracion desde el esquema 1.
- Deteccion de cambios graficos sin guardar.

### Mejorado

- Interfaz clara y oscura.
- Contenedores redondeados para tablas.
- Distribucion adaptable de columnas.
- Informacion responsiva del modelo.
- Navegacion entre modulos.
- Identidad visual de la aplicacion.

### Validacion

- 12 pruebas del formato nativo.
- 8 pruebas de importadores.
- 8 pruebas de persistencia y lienzo.
- 28 pruebas automatizadas exitosas.
- 0 pruebas fallidas.

### Limitaciones

- Importacion MOD parcial.
- Exportacion MOD pendiente.
- Posiciones originales MOD no recuperadas.
- Biblioteca grafica avanzada pendiente.
- Edicion completa de modelos pendiente.
- Motor de simulacion pendiente.
- Identificadores graficos basados en indices.
- Zoom y posicion de camara no persistentes.

### Documentacion

- [Documentacion de Pre-Alpha 3](docs/versions/v0.1.0-prealpha.3.md)

---

## [0.1.0-prealpha.2] - 2026-11-25

**Nombre:** Project Foundation<br>
**Estado:** Pre-Alpha #2<br>
**Distribución:** Interna

### Agregado

- Modelo de datos independiente de ProModel Next.
- Formato nativo de proyectos `.pmnext`.
- Esquema de almacenamiento JSON versión 1.
- Guardado seguro mediante archivos temporales.
- Apertura y validación de proyectos nativos.
- Integración del importador experimental MOD.
- Integración del importador TXT.
- Creación de nuevos proyectos.
- Apertura y cierre de proyectos.
- Funciones Guardar y Guardar como.
- Detección de cambios sin guardar.
- Historial de los últimos diez proyectos.
- Página de información general del modelo.
- Edición del nombre y descripción del proyecto.
- Tabla de entidades.
- Tabla de locaciones.
- Tabla de arribos.
- Tabla de procesos.
- Advertencias de importación parcial.
- Barra de herramientas funcional.
- Atajos de teclado.
- Biblioteca propia de iconos vectoriales SVG.
- Apertura maximizada por defecto.
- Persistencia de la posición y tamaño de ventana.
- Persistencia del tema seleccionado.

### Mejorado

- Diseño de la ventana principal.
- Navegación lateral entre módulos.
- Temas claro y oscuro.
- Paleta de colores.
- Tipografía y jerarquía visual.
- Distribución de componentes.
- Diseño de los botones de inicio.
- Presentación de las tablas.
- Distribución de columnas.
- Tarjetas de información del modelo.
- Apariencia de los controles deshabilitados.
- Organización modular del código fuente.

### Corregido

- Problemas de importación de módulos durante las pruebas.
- Inconsistencias visuales de los iconos estándar.
- Falta de diferenciación de botones deshabilitados.
- Distribución excesiva de los botones de inicio.
- Posición inicial de la ventana principal.
- Recuperación de preferencias de ventana.

### Validación

- 12 pruebas automatizadas del formato nativo.
- 8 pruebas automatizadas de los importadores.
- 20 pruebas automatizadas exitosas.
- 0 pruebas automatizadas fallidas.
- Última ejecución de Pytest: 0.17 segundos.
- 20 modelos MOD verificados en el laboratorio.
- 16 variantes controladas verificadas.
- 4 modelos contrastados con exportaciones JSON.
- Importación directa de modelos MOD desde la interfaz.
- Validación manual de la administración de proyectos.
- Validación manual de los temas claro y oscuro.
- Validación manual de las preferencias de ventana.

### Limitaciones conocidas

- Importación MOD experimental y parcial.
- Propiedades gráficas originales parcialmente desconocidas.
- Tablas disponibles únicamente en modo de consulta.
- Editor gráfico todavía no implementado.
- Motor de simulación todavía no implementado.
- Exportación directa MOD pendiente.
- Barra de título nativa de Windows.
- Las pruebas automatizadas aún no cubren toda la interfaz gráfica.

### Historial de desarrollo

- `9d5ae83` - Native Project Format.
- `bb82a2e` - Desktop Project Management.

### Documentación

- [Documentación de Pre-Alpha #2](docs/versions/v0.1.0-prealpha.2.md)

---

## [0.1.0-prealpha.1] - 2026-11-25

**Nombre:** The Beginning<br>
**Estado:** Pre-Alpha #1<br>
**Distribución:** Interna

### Agregado

- Arquitectura inicial del proyecto.
- Entorno virtual Python 3.11.9.
- PySide6 6.12.0.
- Pytest 9.2.0.
- Ventana principal.
- Menú principal.
- Navegación entre módulos.
- Pantalla de bienvenida.
- Implementación de temas claro y oscuro.
- Roadmap de desarrollo.
- Laboratorio de compatibilidad con ProModel 2016.
- Inventario de archivos originales de ProModel.
- Importador experimental TXT.
- Importador experimental MOD.
- Herramientas de lectura binaria.
- Herramientas de análisis estructural.
- Herramientas de comparación diferencial.
- Herramientas de validación de modelos.
- Especificación binaria inicial del formato MOD.

### Investigación y compatibilidad

- Identificación de ProModel 2016 versión 9.3.0.2051.
- Inventario de 520 archivos originales.
- Localización de 232 modelos de referencia.
- Análisis inicial de la estructura binaria MOD.
- Primera ronda de experimentos R00-R06.
- Segunda ronda de experimentos R07-R15.
- Identificación experimental de cadenas binarias.
- Identificación de contadores de entidades y locaciones.
- Recuperación experimental de capacidades.
- Recuperación experimental de frecuencias de arribo.
- Recuperación experimental de operaciones y enrutamientos.

### Validación

- Apertura de la aplicación en Windows.
- 4 modelos TXT importados correctamente.
- 20 modelos MOD analizados correctamente.
- 16 variantes controladas verificadas.
- 4 modelos contrastados con exportaciones JSON.
- 0 fallos en el conjunto experimental.

### Limitaciones conocidas

- Administración de proyectos pendiente.
- Formato nativo de proyectos pendiente.
- Módulos visuales provisionales.
- Editor visual pendiente.
- Motor de simulación pendiente.
- Importación MOD parcial y experimental.
- Exportación MOD no implementada.
- Compatibilidad general con ProModel no garantizada.

### Historial de desarrollo

- `f87be87` - Initial Project Foundation.

### Documentación

- [Documentación de Pre-Alpha #1](docs/versions/v0.1.0-prealpha.1.md)

---

- [Plan de versiones](ROADMAP.md)
- [Guía de desarrollo](docs/DESARROLLO.md)
- [Notas de cada versión](docs/versions/)
