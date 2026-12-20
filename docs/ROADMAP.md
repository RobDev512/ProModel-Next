# ProModel Next

> La siguiente generación de la simulación.

## Información del proyecto

- Estado: Pre-Alpha
- Primera release publica objetivo: v1.0.0
- Inicio del desarrollo: 25/11/2026
- Plataforma inicial: Windows 10 y 11
- Lenguaje: Python
- Interfaz gráfica: PySide6
- Distribución: Gratuita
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

## 3. Roadmap de versiones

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

Estado: Planeada.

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

Estado: Planeada.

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

### v1.0.0 - Stable Release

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
- [ ] Figuras, textos y elementos decorativos.
- [ ] Contadores e indicadores. (Colocación gráfica en toda la tarjeta desde VB16; falta la lectura de la simulación.)
- [x] Paleta de herramientas graficas.
- [ ] Modo esquematico.
- [ ] Modo grafico.
- [ ] Modo hibrido.
- [x] Creacion y edicion de locaciones.
- [x] Creacion y edicion de entidades.
- [x] Eliminacion de elementos.
- [x] Edicion de propiedades.
- [x] Identificadores permanentes.
- [ ] Conexiones manuales.
- [ ] Graficos personalizados.

### Compatibilidad pendiente

- [ ] Ampliar la lectura del formato MOD.
- [ ] Recuperar propiedades graficas originales.
- [ ] Desarrollar el exportador MOD.
- [ ] Validar archivos generados en ProModel 2016.
- [ ] Comparar resultados de simulacion entre aplicaciones.

### Secuencia propuesta tras VB16 · 19 de diciembre de 2026

1. Validar VB15 y VB16 en Windows: gesto del touchpad, escalado al 125 y 150 %, minimizar, restaurar y dos monitores (docs/PRUEBAS_VB15.md). Además, componentes en toda la tarjeta, migración de una copia de V5 y legibilidad del nombre (docs/PRUEBAS_VB16.md). No hacer commit ni push hasta que Robert lo confirme.
2. [x] VB16 · Componentes en toda la tarjeta, esquema 7 con coordenadas normalizadas y migración sin desplazamiento. Pendiente de confirmar en Windows.
3. [x] VB17 · Tamaño de región, correa y medidor (esquema 8) y deshacer y rehacer por operación completa, con una sola entrada por arrastre. Pendiente de confirmar en Windows.
4. [x] VB18 · Redimensionar locaciones (esquema 9). La figura crece con la altura, los componentes sobre la figura la siguen y los demás conservan su posición relativa; los componentes de tamaño fijo no escalan. Pendiente de confirmar en Windows.
5. Completar el catálogo con búsqueda lateral y más figuras. Definir los modos visuales y la importación de gráficos.
6. [x] VB19 · Arribos y rutas editables en el lienzo y en las tablas, con validación de destinos, deshacer y limpieza de posiciones. Probado en Windows el 20/12/2026 construyendo Actividad0 desde cero. Falta: rutas con varias salidas (ALT, probabilidades) y lógica de movimiento estructurada.
7. Idea por evaluar · Casilla «Nuevo» como en ProModel. En ProModel, con «Nuevo» activo, cada gráfico colocado crea un registro nuevo en la tabla; sin él, se agrega a la locación seleccionada. En Next ya se distingue por zona (figura en vacío crea locación, sobre un bloque asigna; los componentes siempre pertenecen a la locación pulsada), así que no parece necesaria. Reconsiderar si aparece un caso que no se cubra, por ejemplo locaciones con varias unidades o gráficos múltiples por registro.
8. Implementar motor de eventos discretos, ejecución reproducible e indicadores vinculados al estado real. Validar con modelos pequeños calculados a mano (Actividad0 como M/M/1) antes de comparar estadísticas.

La selección de componentes y los indicadores actuales son gráficos. El contador y el medidor no leen una simulación. El cierre de Pre-Alpha 4 requiere revisar el alcance con Robert, completar pruebas de regresión y acordar versión y etiqueta.
