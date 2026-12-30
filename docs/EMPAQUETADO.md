# Ejecutable e instalador

Pruebas automáticas: tests/test_ejecutable.py. Empaquetado/comprobar.py compara el ejecutable con el código fuente: figuras, traducción, imágenes JPG, conexión segura y la simulación de todos los ejemplos (480 min, semilla 42), con todos los decimales.

Con Python 3.11 y PyInstaller 6.20.0 para Windows, ejecutados con Wine, el ejecutable dio resultados idénticos en los 17 ejemplos, y el instalador instaló, actualizó y desinstaló. Validado en Windows 11 el 23 de diciembre de 2026: ejecutable idéntico en los 17 ejemplos, instalación, animación, figuras, Nueva ventana, conexión con GitHub, doble clic en un .pmnext, Excel abierto sin avisos y recuperación después de un cierre forzado. La actualización y la desinstalación se probaron en Windows el 24 de diciembre de 2026.

## Archivos

La estructura es la misma de TecNet Finder.

- principal.py: punto de entrada.
- Empaquetado/ProModelNext.spec: configuración de PyInstaller.
- Empaquetado/ProModelNext.iss: configuración de Inno Setup.
- Empaquetado/ProModelNext.ico: icono del programa y del instalador.
- Empaquetado/version_info.txt: datos de versión del ejecutable.
- Empaquetado/AvisosTerceros: licencias que acompañan al programa.
- Empaquetado/avisos.py: reúne los avisos de Qt y de Python desde su código fuente.
- Empaquetado/capturas_manual.py: capturas y PDF del manual.
- Empaquetado/logo3d.py: modelo del logo para Blender y su animación. Solo se repite si cambia el logo. El instalador no lo incluye.
- Empaquetado/comprobar.py: comparación con el código fuente.

Al cambiar la versión se cambian también version_info.txt y ProModelNext.iss. Una prueba lo vigila.

## Crear el ejecutable y el instalador

Requiere Python 3.11, PyInstaller e Inno Setup 6 o 7. Desde la raíz del proyecto, fuera de OneDrive:

```powershell
python -m pip install -r requirements-build.txt
$build = "$HOME\Downloads\PMN-Build"
python -m PyInstaller --noconfirm --clean --workpath "$build\build" --distpath "$build\dist" ".\Empaquetado\ProModelNext.spec"
python Empaquetado/comprobar.py "$build\dist\ProModelNext\ProModelNext.exe"
$iscc = Get-ChildItem $env:ProgramFiles, ${env:ProgramFiles(x86)}, "$env:LOCALAPPDATA\Programs" -Filter ISCC.exe -Recurse -Depth 2 -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty FullName
& $iscc "/DMyAppFilesDir=$build\dist\ProModelNext" "/DMyAppOutputDir=$build\Instalador" ".\Empaquetado\ProModelNext.iss"
```

Comprueba el resultado de cada comando antes de seguir. El ejecutable necesita toda su carpeta; para compartirlo se usa el instalador.

## Pasos manuales en Windows

1. comprobar.py termina con «Listo» y 22 modelos idénticos.
2. El instalador muestra los avisos, no pide permisos de administrador y crea el acceso del menú Inicio.
3. El programa abre sin consola y el icono se distingue en la barra de tareas.
4. Doble clic en una copia de HoraPico.pmnext, en src/promodel_next/ayuda/ejemplos, la abre. Con F5 da 138, 134 y 38.40.
5. En Lienzo gráfico, la galería muestra las 96 figuras. Ver animación funciona.
6. Archivo › Nueva ventana abre otra ventana.
7. Exporta a Excel y abre el libro.
8. Ayuda › Buscar actualizaciones se conecta con GitHub.
9. Con la opción de avisos marcada, el Programador de tareas muestra «ProModel Next - Buscar actualizaciones». Al ejecutarla con una versión nueva publicada aparece la notificación. Ayuda la quita y la vuelve a poner.
10. Instalar otra vez encima conserva las preferencias. Desinstalar retira el programa, la asociación y la tarea, pero no los modelos.

## Actualizar y desinstalar

Comprobado el 24 de diciembre de 2026.

- En Windows, el instalador de beta.1 sobre alpha.4, con la app abierta: abre beta.1 y conserva tema y recientes.
- En Wine, la actualización retira las bibliotecas de la versión anterior y la app instalada da los 17 resultados idénticos. La desinstalación quita el programa, su registro y la asociación de .pmnext, y deja los modelos.

## Límites

- No está firmado: Windows puede mostrar un aviso de SmartScreen y un antivirus puede retenerlo.
- Comparte preferencias, recientes y copias de recuperación con la versión que se abre desde Python.
- La actualización desde Ayuda necesita un release público: se prueba desde la versión anterior al publicar la nueva.
