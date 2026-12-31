# Guía de desarrollo

Punto de partida para continuar ProModel Next. Para saber cómo se usa la app, lee el [manual](Manual%20de%20ProModel%20Next.pdf).

## Dónde está cada cosa

| Carpeta | Contenido |
|---|---|
| src/promodel_next/models | Datos del modelo, validación y migración de archivos anteriores. Sin interfaz. |
| src/promodel_next/motor | Simulación, expresiones y estadística. Sin interfaz. |
| src/promodel_next/io | Archivos .pmnext, Excel, manual, copias de recuperación y búsqueda de versiones. |
| src/promodel_next/io/importers | Lectura de .mod y .txt de ProModel, y revisión de lo importado. |
| src/promodel_next/ui | Ventana, temas y cuadros. En pages, una sección por archivo; en widgets, controles; en figures, los SVG. |
| src/promodel_next/ayuda | Texto del manual, sus capturas y los modelos de ejemplo que acompañan al programa. |
| tests | Pruebas automáticas, con el tema al inicio del nombre: motor, lienzo, tablas, ui, datos, figuras e importar. |
| tests/muestras | Archivos de ProModel. Privada: Git la ignora. |
| Empaquetado | Ejecutable, instalador, icono y avisos de terceros. capturas_manual.py regenera las capturas y el PDF del manual. |
| site | Página del proyecto, con su demo, contenido (project-config.json) y roadmap. .github/workflows/pages.yml la publica en GitHub Pages al llegar a main. |
| docs | Documentos vigentes. En versions, las notas de cada versión; en historial, el registro hasta la 1.0. |

## Preparar y probar

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m src.promodel_next
python -m pytest tests -q -n auto
```

- Las pruebas no abren ventanas ni tocan los ajustes de la persona: tests/conftest.py usa la pantalla virtual de Qt. El fixture `window` da la app con el ejemplo PrensaFIFO abierto.
- Una vez antes de cerrar cada versión conviene correrlas con ventanas reales: `$env:QT_QPA_PLATFORM="windows"` antes y `Remove-Item Env:QT_QPA_PLATFORM` al terminar.
- Sin tests/muestras se omiten pruebas de importación o no se generan, así que el total es menor.

## Reglas del proyecto

- Los modelos existentes se abren y dan los mismos resultados. Un cambio en el motor que altere un resultado debe ser una opción nueva o una corrección explicada en el CHANGELOG.
- No se quitan pruebas ni se rebajan validaciones para que una ejecución pase. Cada error corregido deja su prueba.
- No se añaden dependencias sin necesidad. La app solo usa PySide6.
- Todo funciona sin internet, salvo buscar versiones nuevas: al abrir la app, desde Ayuda o con la tarea diaria de Windows (avisos.py). Las tres preguntan a GitHub, no envían datos y se pueden desactivar.
- La interfaz y los mensajes están en español.
- Nunca se publican archivos de ProModel, tareas, rutas personales ni claves.
- Robert hace los commits, el push y las etiquetas.

## Cómo funciona por dentro

### Archivos .pmnext

SCHEMA_VERSION, en models/project.py, sube cuando el archivo guarda algo que una versión anterior no entendería. La migración agrega los datos nuevos con valores que no cambian resultados. Las claves de las figuras se guardan en los modelos: no se renombran ni se quitan.

### Motor

- simulador.py ejecuta los eventos. La misma semilla da siempre el mismo resultado; cada réplica suma 1.
- piezas.py lee las instrucciones que juntan, separan o piden piezas y sigue qué lleva dentro cada una. Toda corrida cumple: generadas + creadas = salidas + unidas + las que siguen dentro.
- rutinas.py lee asignaciones, variables locales y subrutinas. Una local es una casilla más en los atributos de la pieza. models/logica.py valida los catálogos y sustituye las macros antes de compilar.
- cintas.py mueve las piezas de un transportador. Calcula posiciones solo cuando algo ocurre y la prueba las compara con una banda simulada paso a paso.
- instrucciones.py convierte la operación en pasos y expresiones.py la calcula sin usar eval.
- interbloqueos.py marca solo bloqueos permanentes. Descarta rápido los que se van a resolver y, si duda, hace el análisis completo.
- flota.py mueve los recursos por la red. paros.py detiene locaciones y recursos por turnos y fallas.
- models/movimientos.py separa el traslado de sus asignaciones: usar traslado() antes de interpretar un movimiento y cambiar() para modificarlo.
- series.py guarda 240 promedios por medida; los escenarios las omiten.

### Importar de ProModel

mod_parser.py y texto.py entregan las mismas tablas; tablas.py y catalogos.py las pasan al proyecto y logica.py traduce la lógica. io/formato_mod.py describe el .mod para leer y escribir, y io/exportar_mod.py hace la traducción inversa. revision.py convierte una copia y explica los cambios. El motor rechaza un modelo importado hasta que la persona acepta la revisión, porque U, L y ER tienen parámetros con otro significado en ProModel. Un valor desconocido del .mod detiene la lectura. Ver [FORMATO_MOD.md](FORMATO_MOD.md) e [IMPORTACION.md](IMPORTACION.md).

### Interfaz

- Una decoración de tipo Variable guarda el nombre de la variable en `text`. El motor registra solo las que se ven, y la animación busca su valor por tiempo.
- La ventana es propia: el alto mínimo es 800, y solo baja en pantallas sin ese espacio.
- Una acción de menú que necesita un modelo abierto se agrega a MainWindow.model_actions.
- Los cuadros de abrir y guardar usan en_carpeta(), de ui/carpetas.py.

## Al agregar una función

1. Datos y validación en models, con migración si cambia el archivo.
2. Cálculo en motor y pruebas contra un resultado conocido.
3. Sección o control en ui.
4. Capítulo del manual. Una sección nueva del menú se asocia en SECCIONES, en ui/manual.py. Después, `python Empaquetado/capturas_manual.py`.
5. CHANGELOG, dentro de Unreleased.

## Publicar una versión

Los números siguen las reglas del [ROADMAP](../ROADMAP.md).

1. Cambia la versión en src/promodel_next/__init__.py, con APP_STATUS en «Estable», Empaquetado/version_info.txt y Empaquetado/ProModelNext.iss.
2. Escribe docs/versions/vX.Y.Z.md, pasa Unreleased a la versión en el CHANGELOG y actualiza README y ROADMAP.
3. Ejecuta `python Empaquetado/capturas_manual.py` y todas las pruebas.
4. Crea y comprueba el instalador con [EMPAQUETADO.md](EMPAQUETADO.md).
5. Haz el commit, une feature/visual-builder a main y crea la etiqueta vX.Y.Z.
6. Publica el release en GitHub con el instalador, sin cambiarle el nombre y con Release label en Latest. En el texto del release, los enlaces deben ser completos: los relativos no funcionan ahí. Antes, instálala y úsala: no hay betas que atrapen errores.
7. Prueba Ayuda › Buscar actualizaciones desde la versión anterior.
8. Actualiza la versión, la descarga y el roadmap en site/project-config.json y site/ROADMAP.md, y en el hub (RobDev512.github.io). Hazlo después del release, para que la descarga ya exista.
