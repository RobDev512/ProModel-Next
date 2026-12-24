# v1.0.0-alpha.3 · Cierre

Pruebas automáticas: tests/test_alpha3.py combina redes, recursos móviles, turnos, fallas, atributos y condiciones en modelos al azar y revisa que las cuentas cuadren. Los bloques anteriores están en PRUEBAS_MOTOR16, PRUEBAS_MOTOR17 y PRUEBAS_MOTOR18.

Estado: 687 aprobadas y 3 omitidas en Windows con ventanas reales. Pasos manuales validados el 23 de diciembre de 2026.

1. Ejecuta las pruebas una vez con ventanas reales, que aparecerán en pantalla durante unos dos minutos:

   $env:QT_QPA_PLATFORM="windows"
   python -m pytest tests -q
   Remove-Item Env:QT_QPA_PLATFORM

2. Abre la aplicación. La versión es 1.0.0-alpha.3 y Ayuda › Acerca de muestra Estado: Alpha 3.
3. En Turnos y fallas escribe «un rato» como reparación de una falla. El aviso incluye ejemplos y se conserva el valor anterior.
4. Regresión con 480 min y semilla 42: RedDeCaminos 80, 68 y 39.62 min; Montacargas 80, 68 y 32.95; TurnosYFallas 80, 70 y 28.35; ZonaProduccion 98, 94 y 13.03.

No guardes los ejemplos.
