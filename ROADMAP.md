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

Las fechas son orientativas: cerca de una actualización al mes. Si algo no está listo, pasa a la siguiente.

### v1.1.0 · Avisos e imagen · enero de 2027

- Al abrir la app, avisar si hay una versión nueva, sin interrumpir. Se puede desactivar.
- Notificación de Windows cuando hay una actualización, también con la app cerrada. Se elige al instalar, se puede desactivar y la desinstalación la retira.
- Botón cuadrado junto al título de la barra lateral para contraerla y expandirla.
- Acerca de con el logo centrado, más grande y girando en 3D, modelado en Blender.
- Mostrar variables en el lienzo durante la animación.

### v1.2.0 · Agrupar y costos · febrero de 2027

- Agrupar y separar entidades.
- Costos de locaciones, recursos y entidades, con su columna en Resultados.
- Importar las dos cosas de ProModel.

### v1.3.0 · Lógica avanzada · marzo de 2027

- Subrutinas y macros.
- Ciclos WHILE y espera con WAIT UNTIL.
- Arreglos y distribuciones de usuario.
- Importar todo lo anterior de ProModel.

### v1.4.0 · Transportadores · abril de 2027

- Transportadores con velocidad, longitud y acumulación.
- Su dibujo en el lienzo, la animación y la importación de ProModel.

### v1.5.0 · Análisis y rendimiento · mayo de 2027

- Réplicas en paralelo. Revisar antes su efecto en el ejecutable y el antivirus.
- Guardar en el modelo la comparación de escenarios.
- Informe de resultados en PDF.
- Fallas por uso importadas de ProModel.

### v1.6.0 · Exportar a ProModel · junio de 2027

- Exportar a MOD y comprobar los archivos en ProModel 2016. Es lo más incierto, porque el formato no está publicado.
- Interfaz en inglés.

### v2.0.0 · a partir de julio de 2027

Por definir con lo aprendido en la 1.x. Candidatas:

- Vista 3D del modelo y de la animación.
- Buscar automáticamente la mejor configuración entre escenarios.
- Biblioteca de figuras y modelos propios.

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
