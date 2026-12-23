# Biblioteca de 96 figuras

Pruebas automáticas: tests/test_figures96.py. Revisan que cada archivo exista, se dibuje completo y no toque los bordes, que la biblioteca las muestre todas y que el filtro del lienzo funcione.

Estado: 584 aprobadas y 3 omitidas, en Linux sin pantalla y en Windows. Figuras, biblioteca, filtro, arrastre, deshacer, tema claro y animación validados en Windows el 22 de diciembre de 2026. El ancho del texto del filtro se ajustó después de esa prueba.

| Categoría | Total | Figuras |
|---|---|---|
| Planta | 16 | Montacargas, Operario, Supervisor, Banco de trabajo, Silo, Depósito, Carrito, Caja de herramientas, Generador, Bomba, Válvula, Ventilador, Tablero eléctrico, Extintor, Cono vial, Contenedor de basura |
| Producción | 18 | Prensa hidráulica, Horno industrial, Brazo robótico, Inspección, Centro CNC, Torno, Fresadora, Taladro de columna, Sierra circular, Esmeril, Cortadora láser, Soldadora, Inyectora de plástico, Mezcladora, Crisol de fundición, Cabina de pintura, Impresora 3D, Compresor |
| Logística | 11 | Estantería, Transportador, Banda con rodillos, Carga en tarima, Grúa pórtico, Báscula, Puerta de andén, Vehículo guiado, Transpaleta, Mesa elevadora, Lector de código |
| Transporte | 10 | Camión, Tráiler, Camioneta de reparto, Automóvil, Autobús, Ambulancia, Tren, Barco de carga, Avión, Dron de reparto |
| Embalaje | 9 | Caja, Tarima, Tambor, Contenedor, Botella, Lata, Costal, Huacal, Rollo de película |
| Componentes | 12 | Engrane, Rodamiento, Microchip, Batería, Tornillo, Tuerca, Resorte, Motor eléctrico, Rueda, Tubos, Rollo de lámina, Foco |
| Edificios | 5 | Fábrica, Almacén, Oficinas, Computadora, Impresora |
| Servicios | 15 | Cliente, Personal de salud, Cocinero, Mesero, Mostrador, Caja registradora, Cajero automático, Sala de espera, Cama de hospital, Silla de ruedas, Estufa, Refrigerador, Mesa y sillas, Carrito de compras, Bomba de gasolina |

Las originales están rediseñadas, salvo Tarima, y todas conservan su clave. Tras la revisión de Robert se corrigieron Prensa hidráulica, Depósito, Inspección, Engrane, Transportador y Estantería, y por el mismo motivo Válvula, Banda con rodillos y Sierra circular.

## Pasos manuales en Windows

1. Abre examples/ZonaProduccion.pmnext y entra a Lienzo gráfico. Las figuras del modelo aparecen con el dibujo nuevo.
2. En la lista sobre la barra de figuras elige Transporte: quedan 10. Elige Todas: vuelven las 96.
3. Pulsa Biblioteca: indica 96 figuras. Busca «grua» y «bascula» sin acentos.
4. Arrastra Torno a la locación Prensa. La figura cambia y Ctrl+Z la restaura.
5. Cambia a tema claro y revisa que se distingan.
6. Ejecuta y pulsa Ver animación. La corrida da 98, 94 y 13.03 min.

No guardes el ejemplo.

## Límites

- Los textos decorativos guardan un color fijo. Los de ZonaProduccion son claros y se leen mal con el tema claro.
- v1.0.0-alpha.1 no conoce las 72 figuras nuevas.
