# Plan de versiones

El plan original y el registro hasta la 1.0 están en [docs/historial/ROADMAP.md](docs/historial/ROADMAP.md).

## Numeración desde la 1.0

| Tipo | Forma | Uso |
|---|---|---|
| Actualización | v1.1.0, v1.2.0… | Funciones nuevas. |
| Corrección | v1.1.1, v1.1.2… | Solo errores. |
| Siguiente ciclo | v2.0.0 | Un cambio grande. No hace falta llegar antes a la 1.9. |

No hay alphas ni betas. Una actualización se publica cuando está completa, pasa todas las pruebas y Robert la usó desde su instalador. Las etiquetas no se reutilizan. El esquema .pmnext se numera aparte.

## De la 1.1 a la 2.0

Las fechas son orientativas. La 1.1 completó lo que faltaba de ProModel. De la 1.2 en adelante son ideas nuevas, agrupadas por tema: cada actualización reúne varias funciones que se complementan. Sale cerca de una al mes y, si algo no está listo, pasa a la siguiente. Una idea nueva se suma a la actualización de su tema; no crea otra.

### v1.1.0 · Todo lo que faltaba de ProModel · 30 de diciembre de 2026

Terminada. Se hizo por bloques.

1. Avisos y ventana
   - [x] Al abrir la app, avisar si hay una versión nueva, sin interrumpir. Se puede desactivar.
   - [x] Notificación de Windows con la app cerrada. Se elige al instalar, se cambia desde Ayuda y la desinstalación la retira.
   - [x] Botón cuadrado para contraer y expandir la barra lateral.
2. Entidades
   - [x] Agrupar, separar, combinar, dividir, ensamblar, cargar y pedir.
3. Lógica
   - [x] Subrutinas y macros.
   - [x] Ciclos WHILE y espera con WAIT UNTIL.
   - [x] Arreglos y distribuciones de usuario.
4. Transportadores
   - [x] Velocidad, longitud y acumulación, con su dibujo y animación.
5. Costos y fallas
   - [x] Costos de locaciones, recursos y entidades en Resultados.
   - [x] Fallas por uso. Ya estaban en Turnos y fallas.
6. ProModel
   - [x] Importar todo lo anterior y las fallas por uso.
   - [x] Exportar a MOD y comprobarlo en ProModel 2016. Lo abre y lo simula; editarlo allá no es posible, porque solo deja cambiar lo que guardó él.
7. Imagen
   - [x] Variables en el lienzo durante la animación.
   - [x] Acerca de con el logo centrado, más grande y girando en 3D, modelado en Blender.

### v1.2.0 · Comparar y decidir · enero de 2027

Para saber qué cambiar en el modelo y qué tan seguro es el resultado.

- [ ] Réplicas en paralelo, para simular más rápido. Revisar antes su efecto en el ejecutable y el antivirus.
- [ ] Señalar el cuello de botella en Resultados y colorear el lienzo según la ocupación.
- [ ] Sugerir cuántas réplicas hacen falta y dónde termina el calentamiento.
- [ ] Decir si la diferencia entre dos escenarios es real o puede deberse al azar.
- [ ] Análisis de sensibilidad: variar un dato en un rango y ver cómo cambia el resultado.
- [ ] Guardar en el modelo la comparación de escenarios.
- [ ] En la barra de herramientas: Deshacer, Rehacer, Configuración de simulación, Escenarios, Resultados, y mostrar u ocultar cuadrícula, redes y rutas.

### v1.3.0 · Informes y exportación · febrero de 2027

Para entregar o presentar el trabajo sin armarlo a mano.

- [ ] Informe de resultados en PDF, eligiendo qué secciones incluir.
- [ ] Animación guardada como video. Revisar antes cuánto crece el instalador.
- [ ] Gráficas y lienzo guardados como imagen.
- [ ] Histograma de tiempos en el sistema, no solo promedios.
- [ ] En la barra de herramientas: Informe PDF, Guardar imagen y Guardar video.

### v1.4.0 · Idiomas y primeros pasos · marzo de 2027

Para que cualquiera pueda empezar.

- [ ] Interfaz y manual en inglés.
- [ ] Recorrido guiado al abrir la app por primera vez.
- [ ] Plantillas para empezar un modelo.
- [ ] Ejemplos explicados paso a paso.

### v1.5.0 · Datos y biblioteca · abril de 2027

Para modelar con datos reales y reutilizar lo ya hecho.

- [ ] Ajustar distribuciones a datos medidos y decir cuál los representa mejor.
- [ ] Traer arribos y tiempos desde Excel.
- [ ] Comparar los resultados del modelo con los datos reales.
- [ ] Copiar, pegar y duplicar partes de un modelo, también entre modelos.
- [ ] Figuras propias que se reutilizan entre modelos.
- [ ] En la barra de herramientas: Ajustar distribuciones.

### v1.6.0 · Revisar y optimizar · mayo de 2027

Para entender qué hace el modelo y encontrar su mejor versión.

- [ ] Pausar la simulación cuando se cumpla una condición y ver variables y atributos en ese momento.
- [ ] Seguir una sola pieza por todo su recorrido.
- [ ] Buscar automáticamente la mejor configuración, con un objetivo y límites.
- [ ] En la barra de herramientas: Pausar por tiempo o condición, Paso a paso, Depurar y Optimizar.

### v2.0.0 · mediados de 2027

- Vista 3D del modelo y de la animación. Lo demás se define con lo aprendido en la 1.x.
- En la barra de herramientas: Vista 3D.

## v1.0.0 · 24 de diciembre de 2026

| Versión | Contenido |
|---|---|
| alpha.1 | Constructor visual, motor, distribuciones, recursos, animación, resultados e interbloqueos. |
| alpha.2 | Variables, atributos, condiciones y 96 figuras. |
| alpha.3 | Redes de caminos, recursos móviles, turnos y fallas. |
| alpha.4 | Escenarios, intervalos, series, ciclos de arribo, Excel, guardado automático y actualizaciones. |
| beta.1 | Ejecutable, instalador, manual, rendimiento e importación completa de ProModel. |
| beta.2 | Licencia GPLv3, avisos de terceros y repositorio público. |
| v1.0.0 | Lanzamiento oficial. |
