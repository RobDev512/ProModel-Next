# ProModel Next

Simulador de eventos discretos para Windows: filas, máquinas, operarios, montacargas y todo lo que cambia cuando algo llega, espera, se procesa o sale. En español, gratuito y sin necesidad de internet.

Conoce el proyecto y prueba una demo en su [página](https://robdev512.github.io/ProModel-Next/).

![Lienzo gráfico de ProModel Next](src/promodel_next/ayuda/img/lienzo-oscuro.png)

## Qué puedes hacer

- Construir el modelo en un lienzo o en tablas, con 96 figuras propias.
- Usar recursos, redes de caminos, montacargas, transportadores, turnos, descansos, fallas y costos.
- Agrupar, separar y ensamblar entidades, con variables, atributos, ciclos, subrutinas y macros.
- Ver la animación y los resultados, con intervalos de confianza y series de tiempo.
- Comparar escenarios y exportar a Excel.
- Importar modelos `.mod` de ProModel 2008 a 2016 y exportaciones `.txt` de ProModel 2016, con una revisión antes de simular, y exportar a `.mod`.

![Animación de un modelo](src/promodel_next/ayuda/img/animacion-oscuro.png)

## Instalar

Requiere Windows 10 u 11 de 64 bits.

1. Descarga el instalador más reciente desde [Releases](https://github.com/RobDev512/ProModel-Next/releases).
2. Ábrelo. No pide permisos de administrador ni necesita Python.

El instalador no está firmado, así que Windows puede mostrar un aviso. Descárgalo solo desde esta página.

Para empezar, abre **Ayuda › Manual** en la app, con ejemplos listos para simular, o el [manual en PDF](docs/Manual%20de%20ProModel%20Next.pdf).

## Estado

Versión estable. Conoce sus [límites](docs/versions/v1.1.0.md) y los [cambios de cada versión](CHANGELOG.md). Los errores se reportan en [Issues](https://github.com/RobDev512/ProModel-Next/issues), con la versión y los pasos para repetirlos.

Lo que sigue está en el [plan de versiones](ROADMAP.md): la 1.2 señala el cuello de botella, sugiere cuántas réplicas hacen falta y simula más rápido.

## Ejecutar desde el código

Con Python 3.11, desde la carpeta del proyecto:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m src.promodel_next
python -m pytest tests -q -n auto
```

Las muestras de ProModel son privadas. Sin ellas, algunas pruebas de importación se omiten. Para entender el código, agregar funciones o publicar una versión, lee la [guía de desarrollo](docs/DESARROLLO.md). El [plan de versiones](ROADMAP.md) dice qué sigue.

## Licencia

Copyright © 2026 Robert (RobDev512).

ProModel Next es software libre: puedes usarlo, estudiarlo, modificarlo y compartirlo según la [Licencia Pública General de GNU, versión 3](LICENSE). Si distribuyes una versión modificada, debe conservar esta licencia y ofrecer su código. Se ofrece sin ninguna garantía.

Los componentes de terceros conservan sus propias licencias, reunidas en [Empaquetado/AvisosTerceros](Empaquetado/AvisosTerceros).

ProModel Next es un proyecto independiente. No está afiliado a ProModel Corporation ni usa su código. ProModel es una marca de su titular.
