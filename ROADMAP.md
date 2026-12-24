# Plan de versiones

El plan original y el registro hasta la 1.0 están en [docs/historial/ROADMAP.md](docs/historial/ROADMAP.md).

## Numeración

| Tipo | Forma | Uso |
|---|---|---|
| Actualización | v1.1.0 a v1.9.0 | Funciones nuevas. |
| Corrección | v1.0.1, v1.0.2… | Solo errores. |
| Siguiente ciclo | v2.0.0 | Después de v1.9. |
| Alpha | vX.Y.Z-alpha.1 a alpha.4 | Integrar funciones. |
| Beta | vX.Y.Z-beta.1 a beta.3 | Corregir errores, sin funciones nuevas. |

Los límites son máximos y se puede omitir una fase. Después de una beta no se vuelve a alpha para la misma versión. Las etiquetas no se reutilizan. El esquema .pmnext se numera aparte. Robert autoriza los cierres.

## v1.0.0

| Versión | Contenido |
|---|---|
| alpha.1 | Constructor visual, motor, distribuciones, recursos, animación, resultados e interbloqueos. |
| alpha.2 | Variables, atributos, condiciones y 96 figuras. |
| alpha.3 | Redes de caminos, recursos móviles, turnos y fallas. |
| alpha.4 | Escenarios, intervalos, series, ciclos de arribo, Excel, guardado automático y actualizaciones. |
| beta.1 | Ejecutable, instalador, manual, rendimiento e importación completa de ProModel. |
| beta.2 | Licencia GPLv3, avisos de terceros y repositorio público. |
| v1.0.0 | Lanzamiento oficial, 24 de diciembre de 2026. |

## v1.1.0

Decidido por Robert el 23 de diciembre de 2026:

- Transportadores.
- Subrutinas.
- Agrupar y separar entidades.
- Costos.
- Exportar a MOD.
- Botón cuadrado, solo con icono, junto al título de la barra lateral para contraerla y expandirla.

## Ideas sin fecha

- Interfaz en inglés.
- Réplicas en paralelo, con procesos aparte. Revisar antes su efecto en el ejecutable y el antivirus.
- Ciclos WHILE y WAIT UNTIL.
- Importar de ProModel arreglos, macros, distribuciones de usuario y fallas por uso.
- Guardar en el modelo la comparación de escenarios.
- Mostrar variables en el lienzo durante la animación.
