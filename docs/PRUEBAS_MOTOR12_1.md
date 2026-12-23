# Motor 12.1 · Galería de distribuciones y botón ƒx

Pruebas automáticas: tests/test_motor12_1.py. Las de Motor 12 siguen sin cambios.

## Pasos manuales en Windows

Trabaja sobre una copia de examples/TallerDistribuciones.pmnext (Guardar como).

1. Abre un arribo con F4. Entre el campo Frecuencia y el botón ƒx debe verse un espacio de unos 7 px, con la misma altura y alineación que antes. Repite en un proceso con Operación y Movimiento.
2. Pulsa ƒx en Frecuencia (GAMMA(2, 2.5) min). En Distribución aparece un botón con la miniatura de Gamma, su nombre y GAMMA(k, θ). La etiqueta queda centrada respecto al botón.
3. Haz clic en el botón. Aparece debajo una galería de 4 × 2 tarjetas: Fijo, Exponencial, Uniforme, Triangular, Normal positiva, Gamma, Weibull y Lognormal. Gamma tiene borde azul y una marca de verificación.
4. Pasa el ratón sobre las tarjetas. El fondo y el borde cambian de forma gradual (unos 160 ms) y aparece la descripción como información emergente. Haz clic en Weibull: la galería se cierra, aparecen Forma y Escala con 2 y 5, y el histograma se actualiza con 512 muestras.
5. Abre de nuevo la galería y pulsa Esc. Se cierra sin cambiar la distribución y el diálogo sigue abierto. Repite y pulsa Esc una segunda vez con la galería ya cerrada: ahora se cierra el asistente sin modificar el campo.
6. Abre la galería y haz clic en el histograma o en otra parte del diálogo. Se cierra sin aplicar ese clic. Haz clic sobre el propio botón con la galería abierta: solo se cierra.
7. Teclado: con el botón enfocado (Tab), Espacio, Intro, F4 o Alt+↓ abren la galería. Dentro, las flechas, Inicio, Fin y Tab mueven el recuadro punteado; Intro o Espacio eligen. Con la galería cerrada, ↑ y ↓ cambian la distribución sin abrirla. La rueda del ratón no la cambia.
8. Abre la galería y cambia a otra ventana con Alt+Tab. Al volver, la galería está cerrada y la aplicación responde.
9. Elige Gamma con escala 0. Sigue el aviso «Forma y Escala deben ser positivos y finitos.» y Aplicar desactivado. Con valores válidos, Aplicar escribe la expresión en el campo.
10. Cambia al tema claro y repite el paso 3. Las tarjetas usan fondo claro y texto oscuro.
11. Regresión: TallerDistribuciones 480 min, 1 réplica, sin calentamiento, semilla 42 → 95 generadas, 92 salidas, media 4.68 min. PrensaFIFO → 98, 94, 13.03 min.
