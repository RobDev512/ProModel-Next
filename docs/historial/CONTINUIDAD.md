# Licencia y publicación, v1.0.0-beta.2

Base: d34035b, etiqueta v1.0.0-beta.1. Robert eligió GPLv3 el 24 de diciembre de 2026: LICENSE, README.md, Acerca de, manual y LEEME.txt del instalador. El autor se nombra solo como Robert (RobDev512). Empaquetado/avisos.py genera ComponentesQt.txt y ComponentesPython.txt desde el código fuente oficial; repetirlo al cambiar de versión de Qt o de Python, y revisar MODULOS si la app usa otro módulo. FreeType se usa con la licencia FTL.

Se revisó el historial de Git de las ramas main y feature/visual-builder hasta d34035b: sin muestras de ProModel, instaladores, claves, correos personales ni rutas de usuario. El repositorio es público y main se unió con feature/visual-builder el 24 de diciembre de 2026, en 03b0eaa. Se trabaja en la rama y se une a main al cerrar cada versión.

La actualización de beta.1 a beta.2 desde Ayuda funcionó en Windows. Después se probó la app con acciones al azar y el motor con fórmulas de colas (M/M/1, M/G/1 y M/M/3): ver tests/test_beta3.py y el CHANGELOG. Siguiente: uso real de Robert, correcciones y v1.0.0.

# Importación completa, quinto bloque de v1.0.0-beta.1

Base: a9162c2. io/importers/texto.py separa las celdas del .txt; mod_parser.py entrega las mismas tablas desde el .mod; tablas.py (Traslado) las pasa al proyecto y logica.py limpia y traduce la lógica. Los avisos del importador son líneas de la descripción que empiezan con «• » y revision.py los muestra. Las reglas y distribuciones se traducen en la revisión; lo demás, al leer. txt_parser.py ya no se usa.

En el motor, el séptimo dato de una ruta es (tipo de regla, condición, asignaciones al salir, asignaciones al llegar). encaminar() ordena los destinos según la regla; sin_ruta guarda a quien no cumple ninguna condición y se revisa después de cada evento. models/movimientos.py separa el traslado de sus asignaciones: usar traslado() antes de interpretar un movimiento y cambiar() para modificarlo.

El .mod se dedujo comparando 20 modelos con su texto; las dos lecturas dan el mismo proyecto. Códigos vistos en los ejemplos de ProModel, sin comprobar con su texto: reglas MOST 2, ALT 8, RANDOM 11 y LU 12 y tipo Real 4. Todo valor desconocido detiene la lectura.

Comprobado en ProModel 2016 el 24 de diciembre de 2026: la frecuencia de una falla por reloj se cuenta desde el inicio programado de la anterior; con prioridad menor de 100 la locación termina su pieza antes de parar; sin fecha, la simulación empieza el lunes a las 0 horas; los turnos .sft ya no se aceptan, se usan .pmcal. De ahí salen "desde" y "termina" en models/turnos.py, opcionales y con esquema 19. En motor/paros.py, Puesto.esperan guarda los paros que aguardan a que la locación se vacíe.

# Rendimiento, cuarto bloque de v1.0.0-beta.1

Vigilante.escapa descarta rápido los bloqueos que se van a resolver; si no puede asegurarlo, decide el análisis completo de siempre. La agenda ordena tuplas y Movements escribe el registro por bloques. Modelo de 2160 horas con tres réplicas y animación registrada: de 7.9 a 5.5 s por réplica en Linux. tests/test_rendimiento.py compara cada atajo con el camino completo. Posible mejora: réplicas en paralelo, con procesos aparte; revisar antes su efecto en el ejecutable y el antivirus.

# Importación, lienzo y manual por páginas, tercer bloque de v1.0.0-beta.1

io/importers/revision.py propone una copia convertida de un modelo importado; ui/pages/import_review.py la muestra y approve() la aplica al proyecto abierto. El motor sigue rechazando importacion_parcial; solo la revisión aceptada la quita. Hasta entonces las tablas conservan la escritura de ProModel, y la conversión ocurre una sola vez, al aceptar. U, L y ER tienen parámetros con otro significado en ProModel: no simular nunca sin convertir. ui/pages/resize_frame.py dibuja los ocho puntos cuando graph_active es False; el asa única de Editar gráfico se conserva. El manual muestra un capítulo por página. docs/Manual de ProModel Next.pdf se genera con scripts/capturas_manual.py y una prueba falla si no corresponde al texto o a la versión. Ver docs/PRUEBAS_IMPORTACION.md.

Robert quiere compatibilidad total con los modelos de ProModel. io/importers/figuras.py cambia los números de la biblioteca estándar, desde 1, por figuras propias y reparte las posiciones. Resultados promedia los conteos entre réplicas, con conteo() y media() de ui/pages/report.py; antes los sumaba. El reloj de ProModel redondea cada tiempo muestreado: precision_reloj, models/reloj.py y Motor.redondear lo reproducen; vacío es exacto y conserva todos los resultados anteriores. En el .mod son tres enteros después de las réplicas: 2, 4 y la unidad, de 1 a 4 (segundo, minuto, hora, día). ProModel cuenta en horas la duración sin unidad: comprobado con un modelo de Robert, ver docs/PRUEBAS_IMPORTACION.md. Las muestras actuales solo contienen entidades, locaciones, arribos y procesos. Los ejemplos instalados con ProModel, en su carpeta Models, usan recursos, redes, variables, atributos y turnos, pero con firmas anteriores (96 A6 2A 42, D6 CB DE 41 y 8F EB 39 42) que mod_parser.py rechaza. El camino más corto es abrirlos en ProModel, guardarlos con la versión actual y exportar su texto.

Siguiente: rendimiento con modelos grandes, correcciones y cierre de v1.0.0-beta.1.

# Manual, segundo bloque de v1.0.0-beta.1

Base: 47ec9bb. Robert pidió el manual en dos formas: dentro de la app y en PDF. Un solo texto, src/promodel_next/ayuda/manual.md, con capítulos marcados por <!-- id: nombre -->. io/manual.py lo convierte a HTML; no es un lector de Markdown completo, solo admite lo que usa el manual. SECCIONES, en ui/manual.py, asocia cada sección del menú con su capítulo: al agregar una sección hay que agregarla ahí. El .spec incluye los ejemplos que cita el manual. Al agregar o cambiar una función, actualizar el capítulo; al cerrar una versión, repetir scripts/capturas_manual.py. Ver docs/PRUEBAS_MANUAL.md.

Robert decidió que un modelo importado se pueda simular después de revisarlo: ver el bloque anterior.

Siguiente: rendimiento con modelos grandes y correcciones.

# Ejecutable e instalador, primer bloque de v1.0.0-beta.1

Base: 998e28a, etiqueta v1.0.0-alpha.4. La versión visible es 1.0.0-beta.1 desde el 24 de diciembre de 2026; al cambiarla, cambiar también Empaquetado/version_info.txt y ProModelNext.iss. Robert pidió empaquetar como en TecNet Finder: Empaquetado con .spec, .iss y version_info.txt, principal.py en la raíz y compilación en Descargas. comprobacion.py es la autorrevisión, con el argumento oculto --comprobar. componente_qt_excluido, en el .spec, quita partes de Qt que la app no usa; si se usa un módulo nuevo de Qt, revisar esa lista. No cambiar el AppId del .iss: identifica la instalación. Validado en Windows el 23 de diciembre de 2026. Ver docs/PRUEBAS_EJECUTABLE.md.

Siguiente: manual, rendimiento y correcciones. Antes de publicar: avisos completos de Qt 6.12 y revisión del historial de Git.

# Cierre de v1.0.0-alpha.4

Base: 52f7941, v1.0.0-alpha.3. Robert pidió hacer alpha 4 en un solo bloque, así que un mismo commit incluye Motor 19 y lo siguiente. Esquema 17: Project.ciclos, en models/ciclos.py; el motor usa el evento ciclo y la clase Ciclo. motor/series.py acumula 240 promedios por medida; simular(series=False) las omite y los escenarios lo usan. io/excel.py escribe .xlsx sin dependencias; Report.book y CompareTab.book arman las hojas. io/recuperacion.py guarda copias en los datos locales de la persona, con un QLockFile por ventana. io/versiones.py elige el release y ui/updates.py descarga y comprueba; REPOSITORIO está ahí. 754 aprobadas y 3 omitidas en Linux y en Windows. Validado en Windows el 23 de diciembre de 2026; tests/conftest.py fija el estilo Fusion, igual que __main__, porque con ventanas reales Qt usaba el de Windows 11. Un libro exportado se abrió en Excel sin avisos. Ver docs/PRUEBAS_ALPHA4.md.

Para que funcione la actualización: repositorio público, revisado antes en todo su historial, y un release con etiqueta vX.Y.Z y un .exe o .msi. GitHub publica solo la huella SHA-256 de cada archivo.

Siguiente: v1.0.0-beta.1. Sin funciones nuevas: ejecutable e instalador, manual, rendimiento y correcciones.

# Motor 19 sobre v1.0.0-alpha.3

Base: 52f7941, 687 aprobadas y 3 omitidas en Windows. Hacia v1.0.0-alpha.4; la versión visible no cambia. Esquema 16: Project.escenarios, descrito en models/escenarios.py, que también valida, aplica y corrige referencias. motor/estadistica.py calcula la t de Student, intervalos, réplicas sugeridas e indicadores. ui/pages/scenarios.py: Experiment corre los escenarios con el diálogo Progress. window_minimum fija 800 de alto, pedido por Robert. 711 aprobadas y 3 omitidas en Linux. Validado en Windows con el cierre de alpha 4. Ver docs/PRUEBAS_MOTOR19.md.

Siguiente: series de tiempo y exportación a Excel; después, guardado automático y actualización desde la app.

# Cierre de v1.0.0-alpha.3

Base: 671de71, 680 aprobadas y 3 omitidas en Windows. Versión visible 1.0.0-alpha.3 en src/promodel_next/__init__.py; APP_STATUS debe cambiar con ella y tests/test_alpha1.py lo comprueba. Esquema 15 sin cambios. 687 aprobadas y 3 omitidas. Validado en Windows el 23 de diciembre de 2026, incluida una corrida con ventanas reales. Ver docs/PRUEBAS_ALPHA3.md y docs/versions/v1.0.0-alpha.3.md. Robert hace el commit y la etiqueta v1.0.0-alpha.3.

Siguiente: v1.0.0-alpha.4, escenarios, intervalos de confianza, series de tiempo, Excel y guardado automático; al final, actualización desde la app.

# Motor 18 sobre la velocidad de la animación

Base: 1ee730f, 631 aprobadas y 3 omitidas en Windows. Hacia v1.0.0-alpha.3. Esquema 15: Project.turnos y Project.disponibilidad, descritos en models/turnos.py, que también valida, edita y calcula el calendario semanal. motor/paros.py detiene locaciones y recursos: Cuenta es un tiempo que se pausa y cuya versión descarta avisos viejos; Puesto es una locación; los recursos cambian Grupo.fuera. Los arribos pasaron a prioridad 1 para que un cambio de turno en el mismo minuto se atienda antes; los modelos anteriores no cambian. ui/pages/shifts.py es la página; Trace.paro y Stage.stopped dibujan los paros. 680 aprobadas y 3 omitidas. Validado en Windows el 23 de diciembre de 2026. Ver docs/PRUEBAS_MOTOR18.md.

Pruebas rápidas: python -m pip install -r requirements.txt una vez; después python -m pytest tests -q -n auto. No abren ventanas: tests/conftest.py usa la pantalla virtual de Qt y le carga las fuentes de Windows, que no encuentra sola. Con ventanas reales: $env:QT_QPA_PLATFORM="windows" antes de ejecutar, y Remove-Item Env:QT_QPA_PLATFORM al terminar. Conviene hacerlo una vez antes de cerrar cada versión.

Siguiente: cierre de v1.0.0-alpha.3.

# Velocidad de la animación sobre Motor 17

Base: 05a9f8c, 625 aprobadas y 3 omitidas en Windows. ui/pages/speed.py reemplaza el selector de cinco botones de playback.py: Speed es el botón, SpeedPanel el panel emergente y STEPS la lista de velocidades. Las pruebas que elegían 10× con el botón 4 usan speed.choose(10). La barra conserva el foco para que las flechas funcionen después de usar los botones. 631 aprobadas y 3 omitidas en Linux. Validado en Windows el 23 de diciembre de 2026 en Resultados y en vivo, con ambos temas; la corrección del foco se hizo después de esa revisión. Pruebas: tests/test_velocidad.py.

Siguiente: Motor 18, turnos, descansos y fallas; después, cierre de v1.0.0-alpha.3.

# Motor 17 sobre Motor 16

Base: eaf56ed, 603 aprobadas y 3 omitidas en Windows. Hacia v1.0.0-alpha.3. Esquema 14: Project.moviles, descrito en models/moviles.py; Project.recursos sigue siendo nombre a unidades. motor/flota.py lleva la posición de cada unidad; los viajes se calculan al empezar, sin eventos extra, y el regreso a la base se interrumpe al final del tramo en curso. En simulador, transferir aparta el destino y pide el recurso; el evento cargar inicia el viaje con partir. Vigilante.apartados guarda el lugar reservado por quien espera transporte. ui/pages/mobile.py es el panel de Recursos; Trace.movil y Stage.vehicle dibujan las unidades; Stage.stamp ajusta cada icono al tamaño en pantalla. 625 aprobadas y 3 omitidas en Linux. Validado en Windows el 23 de diciembre de 2026. Ver docs/PRUEBAS_MOTOR17.md.

Siguiente: Motor 18, turnos, descansos y fallas; después, cierre de v1.0.0-alpha.3.

# Motor 16 sobre v1.0.0-alpha.2

Base: 43eecd9, etiqueta v1.0.0-alpha.2, 590 aprobadas y 3 omitidas en Windows. Hacia v1.0.0-alpha.3; la versión visible no cambia. Esquema 13: Project.redes, descrito en models/redes.py, que también valida, edita y busca el camino más rápido. simulador usa recorrido() para la duración y suma los tramos al salir, sin eventos extra. ui/pages/networks.py es la página; road.py dibuja la red, la capa del lienzo (NetworkLayer) y el recorrido animado (NetworkPath). Deshacer usa el historial del lienzo, que guarda el modelo completo. 603 aprobadas y 3 omitidas. Validado en Windows el 23 de diciembre de 2026. Ver docs/PRUEBAS_MOTOR16.md.

Siguiente: Motor 17, recursos móviles sobre la red; después, turnos, descansos y fallas.

# Cierre de v1.0.0-alpha.2

Base: a614982, 584 aprobadas y 3 omitidas en Windows. Versión visible 1.0.0-alpha.2 en src/promodel_next/__init__.py. ui/pages/decor.py: readable ajusta el color de los textos decorativos según el fondo solo al dibujar; text_background lo omite sobre imágenes. En la nube: 590 aprobadas y 3 omitidas. La etiqueta v1.0.0-alpha.2 la crea Robert. Ver docs/versions/v1.0.0-alpha.2.md y docs/PRUEBAS_ALPHA2.md.

Siguiente: v1.0.0-alpha.3, redes de caminos, recursos móviles, turnos, descansos y fallas.

# Biblioteca de 96 figuras sobre Motor 15

Base: f1a2a25. 23 figuras rediseñadas, Tarima sin cambios y 72 nuevas: ui/figures/*.svg y GROUPS en ui/widgets/gallery.py. Las claves se guardan en los modelos, así que no se renombran ni se quitan; las categorías solo ordenan. WorkspacePage.quick_category filtra la barra del lienzo ocultando filas. Los símbolos de salud usan cruz azul porque la cruz roja es un emblema protegido. 584 aprobadas y 3 omitidas. Validada en Windows el 22 de diciembre de 2026. Ver docs/PRUEBAS_FIGURAS96.md.

Siguiente: cierre de v1.0.0-alpha.2, con autorización de Robert.

# Motor 15 sobre Motor 14

Base: 43f52c2, 435 aprobadas y 3 omitidas en Windows. Hacia v1.0.0-alpha.2; la versión visible no cambia. Esquema 12 sin cambios. motor/instrucciones.py divide el texto y genera pasos planos con IF y JUMP; un texto sin IF sigue la división anterior. motor/expresiones.py suma comparaciones y lógica; leer(condicion=True) exige una condición. ui/widgets/logic_editor.py es el editor amplio y usa revisar_textos. FlowDialog.fit fija el alto en un solo paso. En una celda de varias líneas, la tabla abre ese mismo editor. 484 aprobadas y 3 omitidas en Windows. Validado el 22 de diciembre de 2026. Ver docs/PRUEBAS_MOTOR15.md.

Siguiente: segunda colección de figuras y cierre de v1.0.0-alpha.2.

# Motor 14 sobre v1.0.0-alpha.1

Base: cbc00e4, etiqueta v1.0.0-alpha.1, 374 aprobadas y 3 omitidas en Windows. Trabajo hacia v1.0.0-alpha.2; la versión visible no cambia hasta el cierre. Esquema 12: Project.variables y Project.atributos, diccionarios de nombre a {tipo, inicial}. models/simbolos.py valida, renombra y busca usos. motor/expresiones.py compila expresiones sin eval. simulador.tiempo intenta primero _tiempo, así que los tiempos anteriores conservan valores y secuencias aleatorias; solo lo que no reconoce pasa a Lector. Las asignaciones son pasos SET. Contexto da acceso a variables, atributos de la pieza, reloj y ocupación. ui/pages/symbols.py contiene la sección. Ver docs/PRUEBAS_MOTOR14.md. Validado en Windows el 22 de diciembre de 2026, salvo la lista de tipos, ensanchada después de esa prueba. El campo Operación queda corto para varias instrucciones: Motor 15 debe incluir un editor de varias líneas.

Siguiente: Motor 15, condiciones IF ... THEN ... ELSE; después, segunda colección de figuras. Pendiente menor: mostrar variables en el lienzo durante la animación.

# v1.0.0-alpha.1 sobre Motor 13

Base: c03d789, 364 aprobadas y 3 omitidas en Windows. Versión visible 1.0.0-alpha.1. ui/pages/home.py contiene HomePage; MainWindow.refresh_home() la actualiza desde update_window_state y desactiva las secciones 1 a 11 sin modelo. MainWindow.model_actions agrupa las entradas de menú que requieren modelo; agregar ahí las nuevas. open_window lanza otro proceso con el mismo intérprete (revisar al empaquetar). changed_outside compara la huella del archivo antes de guardar. __main__.use_spanish carga qtbase_es para los textos estándar de Qt. Ver docs/PRUEBAS_ALPHA1.md y docs/versions/v1.0.0-alpha.1.md. Validado en la interfaz de Windows el 22 de diciembre de 2026; la etiqueta la crea Robert.

Siguiente bloque, v1.0.0-alpha.2: variables, atributos, expresiones y condiciones, y la segunda colección de figuras.

# Motor 13 sobre Motor 12.1

Base: feature/visual-builder, 51c7263, 356 aprobadas y 3 omitidas en Windows. Motor 13 añade motor/interbloqueos.py (sin Qt). El simulador avisa a Vigilante cuando una pieza queda bloqueada o se libera; revisar() se llama después de cada evento con bloqueos nuevos. El análisis supone que toda pieza activa liberará lo que tiene, así que solo marca bloqueos permanentes. El resultado incluye interbloqueos = {casos, detenidas}. ResultsPage.show_jams muestra el aviso y la tabla, y Report.detail lo agrega al CSV. El error por agenda vacía se conserva con la explicación. Ver docs/PRUEBAS_MOTOR13.md. Validado en la interfaz de Windows el 22 de diciembre de 2026; el CSV de detalle solo tiene prueba automática.

TimeEditor.fit_height fija el alto del asistente en un solo paso; su layout usa SetNoConstraint. Si se agregan controles, llamar a fit_height y no a adjustSize.

# Motor 12.1 sobre Motor 12

Base confirmada por Robert: feature/visual-builder, 7af05b6 (VB22 + Motor 12), 348 aprobadas y 3 omitidas en Windows. Motor 12.1 sustituye el combo de distribuciones del asistente ƒx por una galería de tarjetas con miniaturas (ui/widgets/distribution_picker.py) y separa 7 px el botón ƒx de su campo (FX_GAP en flow_editor.py). El motor, las expresiones, el esquema 11 y los resultados no cambian. Ver docs/PRUEBAS_MOTOR12_1.md. Validado por Robert en Windows con 354 aprobadas y 3 omitidas; commit c8096cc. Mantener 0.1.0-prealpha.3.

El 22 de diciembre de 2026 se validaron en Windows los indicadores de Pre-Alpha 4 en vivo y en reproducción (ver la revisión de cierre en ROADMAP.md). La lista de Pre-Alpha 4 está completa. Pendiente: decisión de Robert sobre el cambio de versión y la etiqueta. Se movieron los componentes de Prensa en ZonaProduccion para no tapar la figura en Gráfico, las etiquetas del asistente ƒx toman el ancho del nombre más largo y la notación de la galería subió un punto. Siguiente bloque propuesto: Motor 13, detección acotada de interbloqueos.

La galería es un único widget Qt.Popup pintado: el foco, el teclado y el cierre dependen de él. Además del cierre nativo, un filtro de aplicación la cierra con Esc, clic fuera y cambio de aplicación, y el selector la oculta al ocultarse. Las miniaturas son ilustrativas; el histograma muestra los parámetros reales. El orden de CARDS debe coincidir con FAMILIES de time_editor.py; el módulo se niega a cargar si difieren.

# Motor 12 sobre VB22

Robert confirmó VB22 en Windows con 334 aprobadas y 3 omitidas. Mantener 0.1.0-prealpha.3 y el cierre de Pre-Alpha 4 pendiente. Motor 12 añade N positiva, GAMMA, WEIBULL y LOGN con asistente ƒx. Ver PRUEBAS_MOTOR12.md. Pendiente validación Windows de Motor 12. El contenido inferior es histórico.

# ProModel Next · VB22 sobre VB21

Robert verificó VB21 en Windows con 322 pruebas aprobadas y 3 omitidas. VB22 agrega galería, formas, historial del modelo, eliminación con Supr y transiciones de indicadores. Ver docs/PRUEBAS_VB22.md. Sigue el esquema 11 con nuevos tipos de decoración que requieren VB22. Último commit confirmado por Robert 2bdb365, previo a VB21. Confirmar Windows antes de cerrar Pre-Alpha 4.

# ProModel Next · VB21 sobre VB20.1 y Motor 11

Última base confirmada por Robert en feature/visual-builder, 2bdb365. VB20.1 pasó 311 pruebas en Windows con 3 omitidas. VB21 es una entrega local sin publicar. Ver docs/PRUEBAS_VB21.md. Se guarda esquema 11 con decoraciones portátiles y se leen versiones 1 a 10. Falta validar en Windows y acordar el cierre de Pre-Alpha 4. No se cambió la versión pública.

## Historial anterior

# ProModel Next · VB20 sobre Motor 11

Motor 11 validado en Windows con 305 aprobadas y 3 omitidas. Confirmar VB20 con docs/PRUEBAS_VB20.md. Próximo bloque propuesto VB21 para gráficos personalizados, textos y decoración. Revisar los indicadores dinámicos antes del cierre de Pre-Alpha 4.

Robert desarrolla un simulador de eventos discretos gratuito y offline para Windows. Base de Git comprobada al iniciar esta entrega en feature/visual-builder, commit 8f3d321 (Motor 06). Motor 11 es una entrega interna sin etiqueta ni commit. El objetivo público es v1.0.0. Ver docs/ROADMAP.md.

El núcleo vive en src/promodel_next/motor. Leer docs/PRUEBAS_MOTOR02.md y tests/test_motor02.py. No depende de Qt. El simulador ya ejecuta Actividad0 por consola. F5 ejecuta el modelo abierto en bloques mediante QTimer en el hilo de interfaz. ui/pages/simulation.py gestiona réplicas, cancelación y visor. Ver docs/PRUEBAS_MOTOR03.md. El esquema actual es 10. Motor 04 usa registrar en motor/simulador.py para enviar movimientos a Trace en ui/pages/playback.py. Los cálculos se mantienen separados de la reproducción Qt. Ver docs/PRUEBAS_MOTOR04.md y docs/ROADMAP.md.

## Arranque en una copia independiente

Extraer el paquete completo en una carpeta nueva. En Windows se ha usado Python 3.11.9. Ejecutar desde la carpeta que contiene src y tests.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe -m src.promodel_next
```

En Linux sin pantalla para pruebas se puede usar QT_QPA_PLATFORM=offscreen y PYTEST_DISABLE_PLUGIN_AUTOLOAD=1. VB16 se revisó con PySide6 6.12.0 y Python 3.13. Se conserva requirements.txt del proyecto Windows. El paquete incluye ejemplos y muestras MOD/TXT necesarias para los tests. No incluye entorno virtual ni historial Git. Los archivos de investigación ignorados por Git deben acompañar futuras copias si se quieren ejecutar todas las pruebas.

## Mapa del código

Rutas relativas a src/promodel_next.

- __main__.py inicia la aplicación. ui/main_window.py conecta la navegación, el estado de cambios y el guardado. ui/widgets/window_chrome.py gestiona la ventana sin marco.
- ui/pages/workspace_page.py contiene WorkspacePage, WorkspaceView y ModelNode. La barra de herramientas (graph_panel) es una cuadrícula de dos columnas. graph_tool controla el modo activo. Distinguir graph_active de graph_tool igual a None, que también representa edición. La cruz usa ScrollHandDrag. La mano activa Seleccionar.
- ui/widgets/gallery.py contiene FIGURES, la búsqueda y el formato de arrastre. ui/figures contiene los SVG. ui/icons.py contiene los iconos de controles.
- ui/widgets/catalog_editor.py y ui/pages/project_pages.py gestionan formularios y tablas. models/builder.py aplica las validaciones y ediciones.
- models/project.py centraliza esquema y migración. io/project_file.py guarda de forma atómica. io/importers/promodel.py implementa importación parcial.
- models/graphics.py es la única fuente de geometría de componentes: medidas de la tarjeta, conversión, colocación (place), detección (item_at), borrador (hit_box), borde de región (on_region_border), migración (migrate_legacy) y validación. No depende de Qt.
- ui/widgets/controls.py tiene square_button (botón cuadrado de icono, el de la barra del lienzo) y Stepper (campo numérico con − y + propios, con ciclo opcional). Usarlos en diálogos nuevos en lugar de QSpinBox y botones de texto.
- ui/widgets/composer.py dibuja la tarjeta con render_card y los textos con paint_card_texts. Los usan el lienzo y el editor de formularios, así que ambos se ven igual. label_width mide etiquetas y contadores con la fuente real.

## Contrato y límites del modelo

El archivo .pmnext usa JSON con version_esquema 10. Las figuras y diseños se asocian por ID, independientemente del nombre visible.

Los componentes se guardan como [tipo, u, v, texto] o, desde el esquema 8, como [tipo, u, v, texto, ancho, alto] para Región, Correa / fila y Medidor (graphics.RESIZABLE). Ancho y alto son el tamaño completo normalizado de 1 a 10000 sobre la tarjeta; resize mantiene fija la esquina superior izquierda y respeta MIN_EXTENTS. Usar item_extent para cualquier medida de un componente guardado. u y v son enteros de 0 a 10000 que normalizan el centro del componente sobre toda la tarjeta: 0 es el borde izquierdo o superior y 10000 el derecho o inferior. En la tarjeta actual de 244 × 94, px = u · 244 / 10000 y py = v · 94 / 10000. Usar siempre item_to_card y place de models/graphics.py; no repetir fórmulas en la interfaz. Las funciones aceptan un parámetro surface para que una futura tarjeta redimensionable conserve la posición relativa.

Los esquemas 5 y 6 guardaban [tipo, x, y, texto] con x e y de 0 a 100 dentro del recuadro de la figura, dibujado a escala 0.92 y desplazado 150 a la derecha y 1 hacia abajo. Al abrirlos, migrate_legacy convierte cada punto con figure_to_item. El error es menor de 0.013 unidades lógicas y una prueba compara el dibujo píxel a píxel con VB15. El original solo cambia si se guarda encima, así que se prueba con Guardar como.

El tamaño visual de los componentes no cambia: se dibujan a escala 0.92, como en VB15. Al colocar o arrastrar, place mueve el centro lo justo para que el dibujo completo quede dentro de la tarjeta. Los puntos migrados no se ajustan y pueden sobresalir como antes. Con componentes presentes, los textos de la tarjeta se dibujan como trazado con un contorno delgado del color de la superficie (draw_text en composer.py); no se usa recuadro opaco para no ocultar componentes. Sin componentes, la tarjeta se dibuja igual que en VB15.

Desde el esquema 9 el diseño de una locación puede llevar "tamano": [ancho, alto] entre CARD_MIN (244 × 94) y CARD_MAX (720 × 360); card_size lo lee y set_card_size lo fija, sin guardar el tamaño original. Toda función de geometría recibe surface: en el lienzo es node.surface() y en el editor Board.surface. figure_box(surface) da el recuadro de la figura, que crece con la altura y queda a la derecha; en el tamaño original coincide con FIGURE_ORIGIN y FIGURE_SCALE. resized_card devuelve un diseño nuevo con otro tamaño: los componentes sobre la figura la siguen (posición y tamaño); los demás acompañan a los textos (misma distancia al borde izquierdo, mismo desplazamiento vertical que text_offset y mismo tamaño). La figura conserva sus asas de ancho, alto y giro en figure_center(surface). Ancho y alto siguen expresados en porcentaje de ese recuadro. Preservar el editor de formularios y la compatibilidad con los esquemas previos.

Los ejemplos de VB (PruebaVisualBuilder, V3 y V5) no están en el repositorio de Robert; viven en la carpeta «ProModel Next - Contexto Claude\examples». tests/test_canvas16.py genera su propio archivo de esquema 6 con los puntos de V5 y omite los ejemplos ausentes. V5 (esquema 6) tiene tres locaciones y tres entidades, cuatro puntos y un contador en Fila. Los originales de Robert quedan fuera de los cambios. No asumir que ha guardado V6 o posteriores.

## Deshacer y rehacer (VB17)

WorkspacePage guarda un historial del estado gráfico (graficos, figuras y posiciones_graficas). history_sync registra como un paso todo lo que cambió desde el último registro; se llama al pulsar y al soltar en el lienzo, tras asignar figuras, al cerrar formularios y en set_project. Así un arrastre completo es un paso y los cambios hechos desde tablas o formularios también se pueden deshacer. Si cambian los ID de los catálogos, o se abre otro proyecto, el historial se reinicia. set_project es un envoltorio de build_project que aplica esa regla.

## Arribos y rutas (VB19)

models/builder.py tiene editar_arribo, eliminar_arribo, editar_proceso y eliminar_proceso. Validan nombres contra los catálogos (devuelven el nombre canónico), normalizan EXIT y limpian las posiciones de EXIT y de arribos borrados. ui/widgets/flow_editor.py tiene ArrivalDialog y ProcessDialog sobre FlowDialog; los errores se muestran en el formulario. En el lienzo, ModelConnection guarda processes (IDs) o arrival_id, y su shape() es una franja de 12 px para el clic. ModelNode.shape() es la tarjeta. Las herramientas «Nuevo arribo» y «Nueva ruta» están en graph_buttons; la ruta se arrastra con graph_drag ("route", nodo) y termina en finish_route. pick_process elige entre rutas agrupadas en una flecha. El historial incluye arribos y procesos y su firma son solo los ID de entidades y locaciones.

## Flujo de entrega

La rama de trabajo de Robert es feature/visual-builder. Verificar git status antes de proponer commits en su copia local. Metodología acordada: Claude edita directamente los archivos de la carpeta de trabajo y resume los cambios; no hace commits ni push hasta que Robert compruebe en Windows que la entrega funciona. No cerrar la versión, fusionar ni etiquetar sin acuerdo. Reportar cada cambio con rutas relativas a la raíz, instrucciones de PowerShell, pruebas manuales y resultados reales. Mantener el español y las preferencias de botones cuadrados con iconos y ayudas emergentes. Leer CHANGELOG.md, docs/ROADMAP.md, docs/PRUEBAS_VB15.md y docs/PRUEBAS_VB16.md antes de cambiar el alcance. El documento PMNEXT_SCHEMA_3.md es histórico.

## Actualización de navegación VB15

La ventana es redimensionable y el tamaño mínimo depende del monitor. Ajustar se ubica junto a Alejar. La navegación utiliza los dos ejes enviados por Qt sin retraso deliberado. La prueba automática examina los deltas antes de iniciar otra iteración del bucle. Revisar el estado real con git status y git remote -v en la copia de Robert.
Motor 05 reúne tablas y gráficas en dashboard.py. Ver docs/PRUEBAS_MOTOR05.md para validar cancelación y reproducción en Windows.
Motor 06 cambia playback.py y añade limpieza al cierre de pytest. Ver docs/PRUEBAS_MOTOR06.md. Comprobar salida nativa de Windows después del resumen.

Motor 07 mantiene esquema 9. Revisar docs/PRUEBAS_MOTOR07.md y tests/test_motor07.py. La validación de Windows de Motor 06 terminó con 220 aprobadas, 3 omitidas y salida 0. Motor 07 validado en Windows con 239 aprobadas, 3 omitidas y salida 0.

Motor 08 conserva el esquema 9. Ver docs/PRUEBAS_MOTOR08.md, tests/test_motor08.py y ui/pages/report.py. La ejecución en vivo usa el reloj del generador y la traza de la primera réplica. Verificar salida nativa en Windows.

Motor 09 registra todas las réplicas con temporales por sesión. Ver docs/PRUEBAS_MOTOR09.md, tests/test_motor09.py, report.py, playback.py, movements.py y visual_controls.py. No se ha cambiado el esquema ni el cálculo de estadísticas.

Motor 09 validado en Windows con 260 pruebas aprobadas, 3 omitidas y salida 0. Motor 09.1 cambia el ritmo visual en vivo y el cierre de selectores. Ver docs/PRUEBAS_MOTOR09_1.md. Recursos sigue pendiente.

Motor 09.1 validado en Windows con 265 aprobadas y 3 omitidas. Motor 09.2 validado en Windows con 267 aprobadas y 3 omitidas. Ver docs/PRUEBAS_MOTOR09_2.md.

Motor 09.3 sustituye el avance por movimiento y el cierre acelerado por tiempo uniforme. Ver docs/PRUEBAS_MOTOR09_3.md.

Motor 09.3 validado en Windows con 270 aprobadas y tres omitidas. Motor 09.4 ajusta la reproducción al intervalo activo de cada réplica por defecto. Ver docs/PRUEBAS_MOTOR09_4.md.

Motor 09.4 confirmado en Windows con 275 aprobadas y tres omitidas. Motor 10 añade Project.recursos, un diccionario de nombres y unidades con migración de versiones 1 a 9. El motor comparte grupos FIFO entre procesos. USE Operario FOR 5 min reserva una unidad hasta fin de servicio. Ver docs/PRUEBAS_MOTOR10.md y tests/test_motor10.py. Motor 10 verificado en Windows con 289 pruebas aprobadas, 3 omitidas y salida 0.

Motor 11 conserva el esquema 10. Las operaciones se almacenan como texto y los recursos estáticos viajan como asignaciones por identificador de pieza. Indicadores en lienzo y animación. Ver docs/PRUEBAS_MOTOR11.md. Pendientes movilidad, redes, turnos y revisión del cierre de Pre-Alpha 4. Sin etiqueta ni commit.
