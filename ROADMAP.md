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

Las fechas son orientativas. La 1.1 completa lo que faltaba de ProModel. De la 1.2 en adelante son ideas nuevas: cerca de una actualización al mes y, si algo no está listo, pasa a la siguiente.

### v1.1.0 · Todo lo que faltaba de ProModel · diciembre de 2026

Se hace por bloques. Se publica cuando estén todos.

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

### v1.2.0 · Comparar mejor · enero de 2027

- Réplicas en paralelo. Revisar antes su efecto en el ejecutable y el antivirus.
- Guardar en el modelo la comparación de escenarios.

### v1.3.0 · Informes · febrero de 2027

- Informe de resultados en PDF.

### v1.4.0 · Idiomas · marzo de 2027

- Interfaz y manual en inglés.

### v1.5.0 · Biblioteca · abril de 2027

- Figuras propias que se reutilizan entre modelos.
- Plantillas para empezar un modelo.

### v1.6.0 · Optimizar · mayo de 2027

- Buscar automáticamente la mejor configuración entre escenarios.

### v2.0.0 · mediados de 2027

- Vista 3D del modelo y de la animación. Lo demás se define con lo aprendido en la 1.x.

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
