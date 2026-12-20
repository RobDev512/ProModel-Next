# ProModel Next · Entrega de continuidad VB15

Robert desarrolla una aplicación de escritorio gratuita y offline para simulación de eventos discretos. El objetivo inmediato es estabilizar el constructor visual. La última versión que Robert probó en Windows fue VB14 con 109 pruebas correctas. VB15 queda pendiente de verificación en su equipo.

## Arranque en una copia independiente

Extraer el paquete completo en una carpeta nueva. En Windows se ha usado Python 3.11.9. Ejecutar desde la carpeta que contiene src y tests.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe -m src.promodel_next
```

En Linux sin pantalla para pruebas se puede usar QT_QPA_PLATFORM=offscreen y PYTEST_DISABLE_PLUGIN_AUTOLOAD=1. En esta revisión se usó PySide6 Essentials 6.12.1. Se conserva requirements.txt del proyecto Windows. El paquete incluye ejemplos y muestras MOD/TXT necesarias para los tests. No incluye entorno virtual ni historial Git. Los archivos de investigación ignorados por Git deben acompañar futuras copias si se quieren ejecutar todas las pruebas.

## Mapa del código

Rutas relativas a src/promodel_next.

- __main__.py inicia la aplicación. ui/main_window.py conecta la navegación, el estado de cambios y el guardado. ui/widgets/window_chrome.py gestiona la ventana sin marco.
- ui/pages/workspace_page.py contiene WorkspacePage, WorkspaceView y ModelNode. graph_tool controla el modo activo. Distinguir graph_active de graph_tool igual a None, que también representa edición. La cruz usa ScrollHandDrag. La mano activa Seleccionar.
- ui/widgets/gallery.py contiene FIGURES, la búsqueda y el formato de arrastre. ui/figures contiene los SVG. ui/icons.py contiene los iconos de controles.
- ui/widgets/catalog_editor.py y ui/pages/project_pages.py gestionan formularios y tablas. models/builder.py aplica las validaciones y ediciones.
- models/project.py centraliza esquema y migración. io/project_file.py guarda de forma atómica. io/importers/promodel.py implementa importación parcial.
- models/graphics.py valida cada diseño. ui/widgets/composer.py dibuja figura y componentes. Revisar ambos y el lienzo al cambiar coordenadas.

## Contrato y límites del modelo

El archivo .pmnext usa JSON con version_esquema 6. Las figuras y diseños se asocian por ID, independientemente del nombre visible. Los componentes se guardan como [tipo, x, y, texto] con coordenadas enteras entre 0 y 100. En la tarjeta de 244 × 94 se dibujan en un espacio de 92 × 92 desplazado 150 a la derecha y 1 hacia abajo. Reinterpretar las coordenadas antiguas sobre todo el ancho desplazaría los puntos existentes. Mantener el mismo sistema en dibujo, detección, arrastre, borrador y Original. Preservar el editor de formularios y la compatibilidad con los esquemas previos.

En examples se incluye una copia de V5 con tres locaciones y tres entidades, cuatro puntos y un contador en Fila. Los originales de Robert quedan fuera de los cambios. No asumir que ha guardado V6 o posteriores.

## Flujo de entrega

La rama de trabajo de Robert es feature/visual-builder. Verificar git status antes de proponer commits en su copia local. No cerrar la versión, fusionar ni etiquetar sin acuerdo. Entregar actualizaciones con archivos completos, rutas relativas a la raíz, instrucciones de PowerShell, pruebas manuales y resultados reales. Mantener el español y las preferencias de botones cuadrados con iconos y ayudas emergentes. Leer CHANGELOG.md, docs/ROADMAP.md y docs/PRUEBAS_VB15.md antes de cambiar el alcance. El documento PMNEXT_SCHEMA_3.md es histórico.

## Actualización de navegación VB15

La ventana es redimensionable y el tamaño mínimo depende del monitor. Ajustar se ubica junto a Alejar. La navegación utiliza los dos ejes enviados por Qt sin retraso deliberado. La prueba automática examina los deltas antes de iniciar otra iteración del bucle. Revisar el estado real con git status y git remote -v en la copia de Robert. No inferir una URL ni asumir que existe un push. El ZIP conserva muestras de prueba que Git ignora.
