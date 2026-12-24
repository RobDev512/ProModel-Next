# v1.0.0-alpha.4 · Cierre

Pruebas automáticas: tests/test_alpha4.py y tests/test_motor19.py. Los ciclos al azar se comprueban como procesos de Poisson; cada serie debe promediar lo mismo que las estadísticas; el Excel se lee con un lector aparte; un proceso que muere de golpe deja una copia que la siguiente sesión recupera; y las actualizaciones se prueban contra un servidor local, incluida una descarga alterada.

Estado: 754 aprobadas y 3 omitidas en Linux y en Windows, sin ventanas. Con ventanas reales, la corrida completa dio 752 aprobadas y falló solo test_window_height, porque las pruebas no fijaban el estilo Fusion de la app; tests/conftest.py ya lo fija y test_motor19.py pasó completo con ventanas reales. Comprobado a mano en Windows el 23 de diciembre de 2026: barra de iconos, HoraPico, Series en ambos temas, edición de un ciclo y su Ctrl+Z, aviso de actualizaciones, Montacargas y TurnosYFallas. La recuperación tiene una prueba automática que termina un proceso de golpe. El diálogo de exportación ofrece Excel; el libro se revisó con LibreOffice, no con Excel.

## Pasos manuales en Windows

1. La barra bajo los menús tiene seis botones cuadrados con icono. Al pasar el ratón aparecen el nombre y el atajo.
2. Abre examples/HoraPico.pmnext y ejecuta con F5 (480 min, semilla 42). Se esperan 138 generadas, 134 salidas y media 38.40 min.
3. En Resultados, Series, elige Contenido · Fila: la fila crece entre los minutos 240 y 360.
4. Exportar en Excel: el libro abre con las hojas Resumen, Réplicas, Entidades, Locaciones y Series.
5. En Arribos pulsa Ciclos de arribo. Cambia los arribos de un tramo y la gráfica se actualiza. Ctrl+Z lo deshace al cerrar la ventana.
6. Cambia algo, espera poco más de un minuto y cierra la app desde el Administrador de tareas. Al abrirla ofrece recuperar el modelo.
7. Ayuda › Buscar actualizaciones: con el repositorio privado indica que todavía no hay versiones públicas.
8. Repite los pasos de PRUEBAS_MOTOR19 y la regresión: Montacargas 80, 68 y 32.95; TurnosYFallas 80, 70 y 28.35; ZonaProduccion 98, 94 y 13.03.
9. Ejecuta las pruebas una vez con ventanas reales, como en PRUEBAS_ALPHA3.

No guardes los ejemplos.
