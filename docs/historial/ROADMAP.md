# ProModel Next

> La siguiente generación de la simulación.

## Información del proyecto

- Estado: Beta 2
- Primera release publica objetivo: v1.0.0
- Inicio del desarrollo: 25/11/2026
- Plataforma inicial: Windows 10 y 11
- Lenguaje: Python
- Interfaz gráfica: PySide6
- Distribución: Gratuita, software libre con licencia GPLv3
- Funcionamiento: Offline

## 1. Visión del proyecto

Desarrollar una aplicación de escritorio gratuita para la simulación de eventos discretos, inspirada en las funcionalidades de ProModel, con una interfaz moderna, intuitiva y ampliable.

El objetivo es cubrir progresivamente las funcionalidades de simulación industrial, facilitar la construcción visual de modelos y proporcionar resultados estadísticos confiables.

## 2. Etapas de desarrollo inicial

### v0.1.0 - Foundation Release

- [x] Etapa 0 - Project Setup
  - Creación de la estructura de carpetas.
  - Organización inicial del proyecto.

- [x] Etapa 1 - Environment Setup
  - Verificación de Python.
  - Creación del entorno virtual.
  - Instalación de PySide6.
  - Configuración de dependencias.

- [ ] Etapa 2 - Application Foundation
  - Ventana principal.
  - Identidad visual.
  - Menús y navegación.
  - Temas de interfaz.

- [ ] Etapa 3 - Project Management
  - Creación de proyectos.
  - Apertura y guardado.
  - Formato de archivo propio.
  - Validación de archivos.

- [ ] Etapa 4 - Visual Model Editor
  - Área de trabajo.
  - Cuadrícula.
  - Biblioteca de figuras.
  - Selección y movimiento de elementos.
  - Representación de rutas.

- [ ] Etapa 5 - Model Builder
  - Entidades.
  - Locaciones.
  - Arribos.
  - Procesos.
  - Enrutamiento.

- [ ] Etapa 6 - Simulation Engine
  - Motor de eventos discretos.
  - Reloj de simulación.
  - Capacidades finitas e infinitas.
  - Colas y bloqueos.
  - Distribución exponencial.
  - Tiempos constantes.
  - Instrucción WAIT.
  - Semillas reproducibles.

- [ ] Etapa 7 - Output Viewer
  - Indicadores generales.
  - Estadísticas de entidades.
  - Estadísticas de locaciones.
  - Utilización y ocupación.
  - Gráficas de resultados.

- [ ] Etapa 8 - Testing & Packaging
  - Pruebas automatizadas.
  - Validación con ejercicios de clase.
  - Comparación con resultados teóricos.
  - Corrección de errores.
  - Generación del ejecutable.
  - Finalización del primer hito interno de desarrollo.

## 3. Política de versiones y plan de lanzamiento

La primera versión pública será **v1.0.0**. Los hitos internos anteriores se conservan para trazabilidad.

| Tipo | Numeración | Uso |
|---|---|---|
| Oficial | vX.Y.Z | X empieza en 1. Y es 0 al lanzar cada ciclo y va de 1 a 9 para actualizaciones. Z empieza en 0. |
| Parche | v1.0.1, v1.0.2, … | Correcciones sobre v1.0.0. Z aumenta sin límite fijado. |
| Actualización | v1.1.0 a v1.9.0 | Nuevas funcionalidades. Z vuelve a cero. |
| Siguiente ciclo | v2.0.0 | Tras v1.9.z cambia X y se reinicia Y en 0. |
| Alpha | vX.Y.Z-alpha.1 a vX.Y.Z-alpha.4 | Hasta cuatro por versión objetivo, para integrar y probar funciones. |
| Beta | vX.Y.Z-beta.1 a vX.Y.Z-beta.3 | Hasta tres por versión objetivo, para estabilización y regresión. |

Los límites son máximos. Se puede acortar u omitir una fase. Cada serie empieza en 1 y se reinicia al cambiar la versión objetivo. Después de iniciar beta no se vuelve a alpha para el mismo objetivo. Si se agota el límite con defectos pendientes, se sigue trabajando internamente sin publicar hasta resolverlos. No se reutilizan etiquetas.

Ejemplo de ciclo corto para el lanzamiento

v1.0.0-alpha.1 → v1.0.0-alpha.2 → v1.0.0-beta.1 → v1.0.0 → v1.0.1

VB19 y Motor 01–02 identifican entregas de trabajo. Los antiguos códigos v0 y Pre-Alpha son referencias internas históricas. Ninguno consume una alpha o beta de v1.0.0. El esquema .pmnext se numera por separado. Solo Robert autoriza los cierres y etiquetas.

### Camino propuesto a v1.0.0 · 22 de diciembre de 2026

Plan de trabajo acordado con Robert; el contenido puede ajustarse. v1.0.0-alpha.1 cierra Pre-Alpha 4. Con un máximo de cuatro alphas, cada una agrupa un bloque completo.

| Versión | Contenido |
|---|---|
| v1.0.0-alpha.1 | Lo construido hasta Motor 13: constructor visual, motor, distribuciones, recursos, animación, resultados, interbloqueos e Inicio dinámico. |
| v1.0.0-alpha.2 | Cerrada el 22 de diciembre de 2026. Variables, atributos, expresiones, condiciones y lógica de arribo, con validación de sintaxis. Biblioteca de figuras: de 24 a 96, con las originales rediseñadas. |
| v1.0.0-alpha.3 | Cerrada el 23 de diciembre de 2026. Redes de caminos, recursos móviles, turnos, descansos y fallas. Velocidad de la animación con barra deslizable. |
| v1.0.0-alpha.4 | Cerrada el 23 de diciembre de 2026. Escenarios, intervalos de confianza, series de tiempo, ciclos de arribo, exportación a Excel, guardado automático y actualización desde la propia app a partir de los releases de GitHub. |
| v1.0.0-beta.1 | Cerrada el 24 de diciembre de 2026. Ejecutable, instalador, manual y rendimiento. Por decisión de Robert incluye además la importación completa de ProModel, con las reglas de ruta que necesita, y los ocho puntos de tamaño del lienzo. |
| v1.0.0-beta.2 | Preparada el 24 de diciembre de 2026. Licencia GPLv3, avisos completos de Qt y Python y README. Primera con release público, para probar la actualización desde beta.1. |
| v1.0.0-beta.3 | Solo si aparece un error serio. |
| v1.0.0 | Lanzamiento oficial. |

Para v1.1, según decisión de Robert del 23 de diciembre de 2026: transportadores, subrutinas, agrupación y separación de entidades, costos, exportación a MOD y un botón cuadrado, solo con icono, junto al título de la barra lateral para contraerla y expandirla. Candidata a v1.1 o posterior: interfaz en inglés.

Actualización desde la app, pedida por Robert el 23 de diciembre de 2026 como última función antes de las betas. Se usa un solo repositorio, que Robert hará público cuando haga falta para que la app lea los releases sin credenciales. Antes de publicarlo hay que revisar todo el historial de Git, no solo los archivos actuales, en busca de muestras de ProModel, instaladores, modelos y rutas personales. El reemplazo de archivos depende del ejecutable, previsto en beta. Debe verificar la descarga antes de instalarla y pedir confirmación.

### Hitos internos previos al lanzamiento

Los códigos siguientes conservan el alcance del plan original. No son versiones públicas.

### v0.1.0 - Foundation Release

Estado: En desarrollo.

Primera versión funcional de escritorio.

- Editor básico.
- Entidades y locaciones.
- Arribos y procesos.
- Enrutamiento.
- Motor de simulación.
- Resultados básicos.
- Guardado y apertura de proyectos.

### v0.2.0 - Visual Builder Update

Estado: Planeada.

- Editor gráfico avanzado.
- Arrastrar y soltar.
- Biblioteca de figuras.
- Conexiones visuales.
- Zoom y desplazamiento.
- Cuadrícula configurable.
- Selección múltiple.
- Deshacer y rehacer.

### v0.3.0 - Logic & Distributions Update

En desarrollo. Motor 12 completa las distribuciones enumeradas. Quedan expresiones generales y ampliaciones de lógica.

- Distribución uniforme.
- Distribución normal.
- Distribución triangular.
- Distribución gamma.
- Distribución Weibull.
- Distribución lognormal.
- Expresiones matemáticas.
- Instrucciones de operación.
- Reglas de enrutamiento.
- Validación de sintaxis.

### v0.4.0 - Resources Update

En desarrollo. Motor 10 cubre recursos estáticos, catálogo, USE, cola FIFO, liberación automática y estadísticas. Motor 11 añade GET y FREE, cantidades y visualización de recursos. Pendientes redes y movilidad. Ver [pruebas](PRUEBAS_MOTOR10.md).

- Recursos.
- Operadores.
- Recursos estáticos y móviles.
- Redes de caminos.
- Desplazamiento de entidades.
- Asignación y liberación de recursos.
- Instrucciones GET, FREE y USE.
- Estadísticas de recursos.

### v0.5.0 - Advanced Modeling Update

Estado: Planeada.

- Variables.
- Atributos.
- Condiciones.
- Subrutinas.
- Agrupación de entidades.
- Separación de entidades.
- Transformación de entidades.
- Lógica avanzada de procesos.

### v0.6.0 - Live Simulation Update

Estado: Planeada.

- Animaciones durante la simulación.
- Movimiento visual de entidades.
- Reloj en tiempo real.
- Pausa y reanudación.
- Control de velocidad.
- Contadores dinámicos.
- Indicadores de estado.
- Ejecución sin animación.

### v0.7.0 - Operations Update

Estado: Planeada.

- Turnos de trabajo.
- Calendarios.
- Descansos.
- Fallas de maquinaria.
- Mantenimiento.
- Tiempos muertos.
- Transportadores.
- Restricciones operativas.

### v0.8.0 - Analytics Update

Estado: Planeada.

- Output Viewer avanzado.
- Histogramas.
- Gráficas de barras.
- Gráficas circulares.
- Series de tiempo.
- Estadísticas detalladas.
- Filtros de resultados.
- Exportación CSV y Excel.
- Generación de reportes.

### v0.9.0 - Experimentation Update

Estado: Planeada.

- Escenarios.
- Réplicas.
- Configuración de semillas.
- Intervalos de confianza.
- Comparación de escenarios.
- Análisis estadístico.
- Experimentación con parámetros.
- Ejecuciones múltiples.

### v1.0.0 - Lanzamiento oficial

Estado: Planeada.

- Integración de funcionalidades.
- Optimización de rendimiento.
- Mejoras de estabilidad.
- Documentación completa.
- Manual de usuario.
- Instalador para Windows.
- Pruebas finales.
- Publicación de la primera versión estable.

## 4. Compatibilidad con ProModel

La compatibilidad se investigará de manera paralela al desarrollo.

- [ ] C1 - Obtener archivos MOD originales.
- [ ] C2 - Analizar su estructura.
- [ ] C3 - Desarrollar un lector experimental.
- [ ] C4 - Importar modelos en ProModel Next.
- [ ] C5 - Investigar la exportación al formato MOD.
- [ ] C6 - Validar archivos en ProModel original.

La compatibilidad no está garantizada hasta completar las investigaciones y pruebas correspondientes.

## 5. Características generales

- Aplicación nativa de escritorio.
- Funcionamiento sin internet.
- Interfaz moderna.
- Modo claro y oscuro.
- Español e inglés.
- Editor visual interactivo.
- Guardado automático.
- Validación de modelos.
- Deshacer y rehacer.
- Estadísticas avanzadas.
- Biblioteca de figuras.
- Ejemplos integrados.
- Sin límites artificiales de entidades o locaciones.
- Instalador para Windows.

## 6. Tecnologías

| Tecnología | Finalidad |
|---|---|
| Python | Lenguaje principal |
| PySide6 | Interfaz gráfica |
| SimPy o motor propio | Motor de simulación |
| NumPy | Operaciones matemáticas |
| PyQtGraph | Gráficas interactivas |
| JSON | Almacenamiento inicial de proyectos |
| Pytest | Pruebas automatizadas |
| PyInstaller | Generación de ejecutables |
| Inno Setup | Instalador de Windows |
| Git | Control de versiones |
| GitHub | Repositorio y releases |

Las tecnologías se incorporarán progresivamente.

## 7. Modelos de validación

### Modelo 1 - Prensa automatizada

- Llegadas: E(5) min.
- Procesamiento: WAIT E(4) min.
- Fila de capacidad infinita.
- Prensa de capacidad 1.
- Simulación de 100 días.
- Utilización teórica aproximada: 80%.

### Modelo 2 - Centro de maquinado

- Tres tipos de piezas.
- Almacén de capacidad infinita.
- Diferentes frecuencias de llegada.
- Diferentes tiempos de procesamiento.
- Centro de maquinado compartido.

### Modelo 3 - Engranes y placas

- Dos tipos de entidades.
- Llegadas exponenciales de 13 y 12 minutos.
- Rectificadora y prensa.
- Lavado con capacidad 2.
- Empaque con capacidad 2.
- Simulación de 320 horas.
- Bloqueos y colas de espera.

## 8. Publicación en el hub personal

La página pública del proyecto se publicará con la v1.0.0.

- Descripción.
- Identidad visual.
- Capturas de pantalla.
- Descarga de la aplicación.
- Requisitos del sistema.
- Roadmap.
- Historial de actualizaciones.
- Documentación.
- Enlace al repositorio.

## 9. Consideraciones

ProModel Next es un proyecto independiente inspirado en herramientas de simulación de eventos discretos.

No es una actualización oficial de ProModel.

Antes de su distribución pública se revisará la disponibilidad del nombre y las condiciones de uso de las tecnologías incorporadas.

## 10. Registro de desarrollo

### 25/11/2026

- Definición del nombre ProModel Next.
- Creación de la estructura de carpetas.
- Definición del roadmap.
- Finalización de la Etapa 0.
- Finalización de la Etapa 1.
- Inicio de la Etapa 2.

---

ProModel Next - Development Roadmap

### Laboratorio de compatibilidad - 25/11/2026

- [x] Identificación de ProModel 2016 v9.3.0.2051.
- [x] Inventario de 520 archivos originales.
- [x] Identificación de 232 modelos de referencia.
- [x] Análisis inicial del formato binario MOD.
- [x] Desarrollo del importador TXT.
- [x] Primera ronda de experimentos R00-R06.
- [x] Segunda ronda de experimentos R07-R15.
- [x] Desarrollo del lector binario experimental.
- [x] Desarrollo del importador MOD experimental.
- [x] Documentación inicial del formato MOD.
- [x] Validación de 20 modelos binarios.
- [x] Comparación con 4 exportaciones JSON.
- [x] Validación de 16 variantes controladas.
- [ ] Compatibilidad con modelos avanzados.
- [ ] Recuperación completa de propiedades gráficas.
- [ ] Integración de importadores con la aplicación.
- [ ] Exportación directa al formato MOD.

Resultado de pruebas: 20/20, sin fallos.

La compatibilidad sigue siendo experimental y parcial.


## Pre-Alpha #3 - Model Workspace (2026-11-26)

- [x] Barra de titulo personalizada.
- [x] Controles vectoriales de ventana.
- [x] Esquinas redondeadas.
- [x] Animaciones de ventana.
- [x] Desplazamiento suave.
- [x] Identidad grafica.
- [x] Interfaz responsiva.
- [x] Lienzo grafico interactivo.
- [x] Cuadricula de trabajo.
- [x] Zoom y desplazamiento.
- [x] Locaciones arrastrables.
- [x] Conexiones dinamicas.
- [x] Persistencia grafica.
- [x] Esquema PMNEXT 2.
- [x] Migracion desde esquema 1.
- [x] 28 pruebas automatizadas exitosas.

## Pre-Alpha #4 - Visual Builder

- [x] Biblioteca de elementos graficos originales.
- [x] Iconos industriales modernos.
- [x] Figuras, textos y elementos decorativos (VB21).
- [x] Validar en Windows los contadores, medidores e indicadores de estado en vivo y en reproducción. Validado el 22 de diciembre de 2026 sobre c8096cc con ZonaProduccion.
- [x] Paleta de herramientas graficas.
- [x] Modo esquematico.
- [x] Modo grafico.
- [x] Modo hibrido.
- [x] Creacion y edicion de locaciones.
- [x] Creacion y edicion de entidades.
- [x] Eliminacion de elementos.
- [x] Edicion de propiedades.
- [x] Identificadores permanentes.
- [x] Conexiones manuales de una salida (VB19).
- [x] Gráficos personalizados de fondo PNG/JPEG (VB21).

### Revisión de cierre de Pre-Alpha 4

La aplicación mostró 1.0.0-alpha.1 en su cierre, 1.0.0-alpha.2 desde el 22 de diciembre de 2026, y 1.0.0-alpha.3 y 1.0.0-alpha.4 desde el 23 de diciembre de 2026. La lista de Pre-Alpha 3 está completa. VB20 implementa los tres modos. VB21 añade decoración e imágenes. VB22 añade formas, edición visual, historial y transiciones. Robert confirmó VB22 en Windows con 334 aprobadas y 3 omitidas. Ver [pruebas](PRUEBAS_VB21.md).

Validación del 22 de diciembre de 2026 en Windows (c8096cc, ZonaProduccion, 480 min, semilla 42, sin calentamiento): 98 generadas, 94 salidas y 13.03 min de media; con dos réplicas, 199, 195 y 12.18 min. En vivo, al pausar, al saltar con la barra, al reiniciar y al cambiar de réplica, el contador, la luz de estado y el medidor de Prensa coinciden con la ocupación. Durante el movimiento el contador cambia al instante y la luz y el medidor completan su transición de 160 ms. Al cambiar de vista en pausa se conserva el reloj. En la vista Gráfico los componentes de Prensa quedaban encima de la figura porque el ejemplo los colocaba en esa zona; se movieron a la izquierda de la figura. Con esto la lista de Pre-Alpha 4 está completa y se cierra con v1.0.0-alpha.1. La etiqueta la crea Robert. Motor 11 es un hito interno.

### Compatibilidad pendiente

- [x] Ampliar la lectura del formato MOD: recursos, redes, variables, atributos, fallas por reloj, turnos y rutas múltiples.
- [ ] Leer del MOD arreglos, macros, subrutinas, costos y fallas por uso.
- [ ] Recuperar propiedades graficas originales.
- [ ] Desarrollar el exportador MOD.
- [ ] Validar archivos generados en ProModel 2016.
- [ ] Comparar resultados de simulacion entre aplicaciones.

### Secuencia propuesta tras VB19 · 20 de diciembre de 2026

- [x] VB16–19. Componentes normalizados, tamaños ajustables, historial, arribos y rutas editables. Actividad0 construida en Windows. Mantener pruebas de gestos, escalado y monitores.
- [x] Motor 01. Reloj, agenda, prioridades, pasos, horizonte y flujos reproducibles. Ver [pruebas](PRUEBAS_MOTOR01.md).
- [x] Motor 02 acumulativo. Agenda, arribos, FIFO, bloqueo, capacidad finita e INF, FIRST 1, EXIT, constantes, exponencial, WAIT y métricas por consola. Ver [pruebas y comparación M/M/1](PRUEBAS_MOTOR02.md).
- [x] Motor 03 · Simulación y resultados desde Qt. Configuración de duración, calentamiento y semilla, ejecución desde Qt y visor básico de resultados con errores de validación.
- [x] Motor 04. Cinco gráficas, reproducción posterior de la primera réplica, indicadores de ocupación, nombre de ejecución, decimales visuales, pausa inicial, F10 y Guardar y ejecutar.
- [x] Motor 05. Panel combinado adaptable, filtros por formato, velocidades directas y cancelación por bloques. Ver [pruebas](PRUEBAS_MOTOR05.md).
- [x] Motor 06. Selector animado y trayectos entre puntos en la reproducción. Ver [pruebas](PRUEBAS_MOTOR06.md).
- [x] Motor 07. ALT y PROB, reservas, traslados temporizados y conteos por ruta. Ver [pruebas](PRUEBAS_MOTOR07.md).
- [x] Motor 08. Reproceso, U y TRI, distancia, animación en vivo, edición de celdas, resumen y CSV. Ver [pruebas](PRUEBAS_MOTOR08.md).
- [x] Motor 09. Indicadores por entidad y tres gráficas horizontales. Selección, reproducción y vista en vivo de todas las réplicas. Ver [pruebas](PRUEBAS_MOTOR09.md).
- [x] Motor 09.1. Corrección de selectores y fluidez de animación. Ver [pruebas](PRUEBAS_MOTOR09_1.md).
- [x] Motor 09.2. Cierre gradual de réplicas y selectores de flujo. Ver [pruebas](PRUEBAS_MOTOR09_2.md).
- [x] Motor 09.3. Reloj y barra uniformes en ambas vistas. Ver [pruebas](PRUEBAS_MOTOR09_3.md).
- [x] Motor 09.4. Ajuste por réplica. Ver [pruebas](PRUEBAS_MOTOR09_4.md).
- [x] Motor 10. Recursos estáticos compartidos y estadísticas por réplica.
- [x] Motor 11. GET, FREE, solicitudes múltiples e indicadores. Ver [pruebas](PRUEBAS_MOTOR11.md).
- [x] Motor 12. Distribuciones positivas y asistente de tiempos. [Pruebas](PRUEBAS_MOTOR12.md).
- [x] Motor 12.1. Galería visual de distribuciones y separación del botón ƒx. Validado en Windows. [Pruebas](PRUEBAS_MOTOR12_1.md).
- [x] Motor 13. Detección y diagnóstico de interbloqueos. Validado en Windows el 22 de diciembre de 2026. [Pruebas](PRUEBAS_MOTOR13.md).
- [x] Motor 14. Variables, atributos, expresiones y lógica de arribo. Validado en Windows. [Pruebas](PRUEBAS_MOTOR14.md).
- [x] Motor 15. Condiciones IF, THEN y ELSE en operaciones y lógica de arribo, y editor de operaciones de varias líneas. Validado en Windows el 22 de diciembre de 2026. [Pruebas](PRUEBAS_MOTOR15.md).
- [x] Biblioteca de 96 figuras: originales rediseñadas y 72 nuevas, con filtro en el lienzo. Validada en Windows el 22 de diciembre de 2026. [Pruebas](PRUEBAS_FIGURAS96.md).
- [x] Motor 16. Redes de caminos y MOVE ON. Validado en Windows el 23 de diciembre de 2026. [Pruebas](PRUEBAS_MOTOR16.md).
- [x] Motor 17. Recursos móviles y MOVE WITH. Validado en Windows el 23 de diciembre de 2026. [Pruebas](PRUEBAS_MOTOR17.md).
- [x] Velocidad de la animación de 0.1× a 10× con panel y barra deslizable. Validado en Windows el 23 de diciembre de 2026.
- [x] Motor 18. Turnos, descansos y fallas. Validado en Windows el 23 de diciembre de 2026. [Pruebas](PRUEBAS_MOTOR18.md).
- [x] Motor 19. Escenarios e intervalos de confianza. Validado en Windows el 23 de diciembre de 2026. [Pruebas](PRUEBAS_MOTOR19.md).
- [x] Ciclos de arribo, series, Excel, guardado automático y actualizaciones. Validado en Windows el 23 de diciembre de 2026. [Pruebas](PRUEBAS_ALPHA4.md).
- [ ] Manual de uso en la app y en PDF. Implementado; falta validar en Windows. [Pruebas](PRUEBAS_MANUAL.md).
- [x] Ejecutable e instalador para Windows. Validado en Windows el 23 de diciembre de 2026. [Pruebas](PRUEBAS_EJECUTABLE.md).
- [x] VB20. Vistas del lienzo y animación. Ver [pruebas](PRUEBAS_VB20.md).
- [ ] Configuración avanzada de referencia. Formatos adicionales al CSV, reportes periódicos y por lotes, calendario semanal, precisión numérica del motor, series temporales, rastreo y comparación de escenarios con números aleatorios comunes.
- [ ] Estado operativo detallado. Incorporar costos, turnos y redes cuando existan sus modelos. Revisar integraciones externas por separado.

Agrupar funcionalidades que puedan probarse de principio a fin en una misma actualización. Los pasos técnicos se registran dentro de la entrega.

Pendientes transversales: editor avanzado de rutas, búsqueda lateral, más figuras, modos visuales e importación de gráficos. La casilla Nuevo se aplaza porque el lienzo decide según la zona.
