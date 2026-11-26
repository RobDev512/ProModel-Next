# ProModel Next - Changelog

Historial de cambios y versiones de desarrollo de ProModel Next.

La primera versión pública oficial será v1.0.0.
Las versiones anteriores corresponden a hitos internos de desarrollo,
experimentación, validación y preparación del lanzamiento.

## [Unreleased]

### Planeado

- Barra de título personalizada.
- Controles personalizados de ventana.
- Logo e identidad gráfica de ProModel Next.
- Editor visual de modelos.
- Lienzo interactivo de trabajo.
- Cuadrícula de diseño.
- Zoom y desplazamiento.
- Representación visual de locaciones.
- Locaciones arrastrables.
- Conexiones y enrutamientos visuales.
- Persistencia de posiciones gráficas.

---

## [0.1.0-prealpha.2] - 2026-11-25

**Nombre:** Project Foundation  
**Estado:** Pre-Alpha #2  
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

**Nombre:** The Beginning  
**Estado:** Pre-Alpha #1  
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

## Política de versiones

ProModel Next utilizará un sistema de versiones progresivo.

### Pre-Alpha

Construcción de las bases técnicas, arquitectónicas y visuales.
Desarrollo experimental de funcionalidades.

### Alpha

Implementación progresiva de las funcionalidades principales
del simulador.

### Beta

Validación integral, corrección de errores, optimización
y pruebas de compatibilidad.

### Release Candidate (RC)

Preparación de versiones candidatas para el lanzamiento oficial.

### Stable Release

Versiones estables destinadas a distribución pública.

La primera versión pública oficial será:

**ProModel Next v1.0.0**

---

## Documentación general

- [Roadmap de desarrollo](docs/ROADMAP.md)
- [Especificación experimental MOD](research/promodel/specifications/MOD_FORMAT.md)
- [Historial detallado de versiones](docs/versions/)

## Consideraciones

ProModel Next es un proyecto independiente de simulación
de eventos discretos.

No constituye una actualización oficial de ProModel.

La compatibilidad con formatos externos se desarrolla
progresivamente mediante investigación, experimentación
y validación de modelos.