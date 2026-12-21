# VB20 · Verificación en Windows

1. Abre Cuadrilla.pmnext y alterna Híbrido, Esquemático y Gráfico. Comprueba nombres, posiciones y conexiones. Cambiar de vista debe conservar el estado de guardado.
2. Ejecuta 20 minutos con una réplica y la configuración original. Espera dos salidas, 7.50 min y 50 % de uso de Operario. Comprueba que la vista elegida llegue a la animación.
3. En Resultados abre Ver animación. Pausa y cambia de vista. El reloj debe conservarse. Reanuda y comprueba los indicadores, medidores y contadores de una locación que tenga esos componentes en Híbrido.
4. Cierra la aplicación. Ejecuta python scripts/cierre_vb20.py --limpiar. Ejecuta las pruebas, verifica una copia privada en la carpeta superior y retira de Descargas solo los instaladores Motor07 a Motor11 con nombre y contenido conocidos. Sin --limpiar solo crea y verifica la copia. Excluye Git, entornos virtuales habituales, cachés, compilados, enlaces y algunos secretos comunes. Puede contener datos privados. Conserva los respaldos anteriores.
5. Al retomar, lee docs/CONTINUIDAD.md y docs/ROADMAP.md. Revisa git status -sb antes de publicar.
