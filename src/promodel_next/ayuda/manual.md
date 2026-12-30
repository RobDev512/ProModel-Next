# Manual de ProModel Next

ProModel Next sirve para construir y simular modelos de eventos discretos: filas, máquinas, operarios, montacargas y todo lo que cambia cuando algo llega, espera, se procesa o sale. No necesita internet para trabajar.

ProModel Next es un proyecto independiente. No está afiliado a ProModel Corporation. Usa ideas y nombres conocidos en simulación, pero su sintaxis tiene diferencias que este manual explica.

<!-- id: inicio -->
## Empieza aquí

Si es tu primera vez, abre un ejemplo antes de construir algo propio.

1. En este manual, abre [HoraPico](ejemplo:HoraPico). Es una cafetería con más clientes a la hora de la comida.
2. Presiona **F5**. La app simula 480 minutos y muestra los resultados.
3. Pulsa **Ver animación** y después el botón de reproducir.

Los ejemplos se abren como copia: puedes cambiarlos sin miedo. Si quieres conservar tus cambios, usa **Guardar como**.

Presiona **F1** en cualquier sección para abrir este manual en el capítulo que le corresponde. Con las flechas de abajo pasas a la página anterior o a la siguiente.

### Las ideas básicas

| Término | Qué es | En una cafetería |
|---|---|---|
| Entidad | Lo que se mueve por el sistema | Cliente |
| Locación | Un lugar donde la entidad espera o recibe un servicio | Fila, caja, mesas |
| Arribo | Cuándo y dónde llegan las entidades | Un cliente cada 5 minutos en promedio |
| Proceso | Qué le pasa en cada locación y a dónde va después | En la caja espera 2 minutos y pasa a las mesas |
| Recurso | Algo que se comparte para trabajar | Un cajero |
| EXIT | La salida del sistema | La puerta |

<!-- id: primer-modelo -->
## Tu primer modelo

Vas a construir un taller con una fila y una prensa. Llega una pieza cada 5 minutos en promedio y la prensa tarda 4 minutos en promedio.

1. Pulsa **Nuevo modelo** (Ctrl+N) y ponle nombre en la sección **Modelo**.
2. En **Entidades**, pulsa **+** y crea `Pieza`.
3. En **Locaciones**, crea `Fila` con capacidad `INF`, que significa sin límite. Crea después `Prensa` con capacidad `1`.
4. En **Arribos**, pulsa **+**: entidad `Pieza`, locación `Fila`, cantidad `1`, primera vez `0`, ocurrencias `INF` y frecuencia `E(5) min`.
5. En **Procesos**, crea la primera ruta: `Pieza` desde `Fila` hacia `Prensa`, con la operación vacía.
6. Crea la segunda ruta: `Pieza` desde `Prensa` hacia `EXIT`, con la operación `WAIT E(4) min`.
7. En **Simulación**, revisa que la duración sea 480 minutos, el calentamiento 0, la semilla 42 y una réplica.
8. Presiona **F5**.

Debes ver **98 generadas**, **94 salidas** y un tiempo medio de **13.03 min**. Si no coincide, compara tu modelo con [PrensaFIFO](ejemplo:PrensaFIFO), que es el mismo.

### Qué te dicen esos números

La prensa tarda 4 minutos en promedio, pero cada pieza pasa unos 13 en el sistema. La diferencia es la espera en la fila. Llegadas y servicios varían: a veces llegan varias piezas juntas y se acumulan.

Prueba a cambiar la capacidad de `Prensa` a `2` y ejecuta otra vez. La espera casi desaparece.

<!-- id: ventana -->
## La ventana

- **Arriba** están los menús y seis botones: nuevo, abrir, importar, guardar, guardar como y ejecutar. Deja el puntero sobre uno para ver su nombre y su atajo.
- **A la izquierda** están las secciones del modelo, en el orden en que suelen usarse.
- **Abajo a la derecha** se indica si hay cambios sin guardar.

En las tablas, haz clic, doble clic o **F2** en una celda para editarla. **Enter** confirma, **Esc** cancela, **+** agrega una fila y **F4** abre la ficha, donde también puedes eliminarla.

En **Ver** puedes cambiar entre tema claro y oscuro, o mover la ventana a otra pantalla. Con **Archivo › Nueva ventana** abres dos modelos a la vez.

<!-- id: locaciones -->
## Entidades y locaciones

### Entidades

Una entidad tiene nombre y velocidad. La velocidad se mide en unidades de distancia por minuto y solo importa cuando el movimiento usa una distancia o una red de caminos.

### Locaciones

La **capacidad** es cuántas entidades caben a la vez. Escribe un entero, o `INF` si no hay límite. Una locación con capacidad 3 atiende hasta tres entidades al mismo tiempo, cada una con su propio tiempo.

Las entidades se atienden por orden de llegada (FIFO).

> Una entidad que ya terminó sigue ocupando su lugar hasta que haya espacio en el siguiente destino. Por eso una máquina lenta puede detener a la anterior.

<!-- id: transportadores -->
## Transportadores

Un transportador es una locación donde las entidades avanzan sobre una banda, en orden y sin rebasarse.

![Una línea con dos transportadores](img/transportadores.png)

1. En **Locaciones**, elige una y pulsa el botón **Transportador**. En el lienzo, doble clic en la locación y **Transportador**.
2. Escribe su **largo** y su **velocidad**, en la unidad de distancia del modelo por minuto.
3. Deja la capacidad en `INF`: lo que cabe depende del largo de la banda y del tamaño de cada entidad.
4. En **Entidades**, el botón **Medidas** dice cuánto espacio ocupa cada una. Sin medidas, ocupan 1.

El recorrido tarda `(largo de la banda − largo de la entidad) ÷ velocidad`. En una banda de 30 a 15 por minuto, una botella de 2 tarda 1.87 minutos.

| Tipo | Si la primera no puede salir |
|---|---|
| **Acumula** | Las demás siguen avanzando hasta juntarse, como en una banda de rodillos |
| Sin acumular | Se detiene toda la banda, como en la caja de un supermercado |

### Operación en una banda

- Lo que escribes en **Operación** ocurre al entrar, antes de avanzar, y no deja pasar a la siguiente.
- Con `MOVE` eliges el momento: lo que va antes se hace al principio y lo que va después, al final. Por ejemplo, `MOVE; USE Inspector FOR 1 min` revisa cada pieza al final de la banda.
- Sin `MOVE`, una ruta con `IF` también se decide al entrar, igual que en ProModel.
- `GROUP`, `COMBINE`, `SPLIT`, `CREATE`, `ACCUM`, `UNGROUP` y `UNLOAD` no se usan sobre una banda. Hazlo en la locación siguiente.
- Un turno o una falla detiene la banda con todo lo que lleva.

En **Resultados**, la utilización de una banda es la parte de su largo que estuvo ocupada.

Ejemplo: [Embotelladora](ejemplo:Embotelladora).

<!-- id: arribos -->
## Arribos

| Columna | Significado | Ejemplo |
|---|---|---|
| Cantidad | Entidades que llegan juntas. Admite una expresión | `1` o `U(2, 5)` |
| Primera vez | Momento de la primera llegada. Es un tiempo fijo | `0` |
| Ocurrencias | Cuántas veces se repite | `INF` |
| Frecuencia | Tiempo entre una llegada y la siguiente | `E(5) min` |
| Lógica | Asignaciones al llegar, sin consumir tiempo | `Peso = U(2, 5)` |

### Ciclos de arribo

Úsalos cuando las llegadas cambian durante el día. En **Arribos**, pulsa el botón de ciclos, junto a **+**.

![Ciclos de arribo con tres tramos](img/ciclos.png)

Un ciclo se divide en tramos, cada uno con su duración y su número de arribos. Al terminar, se repite. Con **Cantidad al azar** el número escrito es el promedio y varía en cada ciclo; sin esa opción llegan exactamente los que escribiste.

Pulsa **Usar en este arribo** para aplicarlo. En la tabla, la frecuencia dirá `CICLO "Nombre"`. En ese caso, las ocurrencias cuentan ciclos completos.

Ejemplo: [HoraPico](ejemplo:HoraPico).

<!-- id: procesos -->
## Procesos y rutas

Cada fila de **Procesos** dice qué hace una entidad en una locación y a dónde va después. Una entidad necesita una ruta en cada locación a la que puede llegar, y algún camino hasta `EXIT`.

![Tabla de procesos](img/procesos.png)

### Operación

| Instrucción | Qué hace |
|---|---|
| `WAIT 5 min` | La entidad permanece 5 minutos |
| `USE Operario FOR 5 min` | Toma un operario, espera 5 minutos y lo libera |
| `GET 2 Operario` | Toma dos operarios y los conserva |
| `FREE 2 Operario` | Los libera |
| `FREE ALL` | Libera todo lo que tiene la entidad |
| `INC Total` | Suma 1 a una variable |
| `IF Peso > 4 THEN WAIT 5 min` | Hace algo solo si se cumple la condición |
| `ACCUM 4` | Espera hasta juntar cuatro entidades iguales y siguen todas |
| `WAIT UNTIL Listas >= 4` | Espera hasta que se cumpla la condición |
| `GROUP`, `JOIN`, `LOAD`… | Juntan, separan o piden entidades. Ver el capítulo siguiente |

Separa varias instrucciones con punto y coma, o escribe una por línea en el editor amplio.

### Elegir el destino

| Regla | Cuándo se usa |
|---|---|
| `FIRST 1` | Va a ese destino |
| `ALT` | Alternativa: va al primer destino de la lista que tenga lugar |
| `PROB 70%` | Se sortea. Las probabilidades de una locación deben sumar 100 % |
| `TURN` | Una a cada destino, por turnos. Si el que toca está lleno, pasa al siguiente |
| `RANDOM` | Al azar entre los que tengan lugar |
| `MOST` | Al que tenga más lugares libres |
| `LU` | Al que lleva más tiempo vacío |
| `IF Peso > 4` | Al primero cuya condición se cumpla. `ELSE`, en la última fila, recibe a los demás |

Para usar alternativas, la primera fila lleva `FIRST 1` y las siguientes `ALT`. Las demás reglas se escriben en todas las filas del grupo y no se mezclan. La operación se escribe solo en la primera.

Con `IF` y sin `ELSE`, una entidad que no cumple ninguna condición espera hasta que alguna se cumpla.

**Sale como** cambia el tipo de entidad, por ejemplo de `Lamina` a `Puerta`.

Ejemplos: [PrensasALT](ejemplo:PrensasALT), [PrensasPROB](ejemplo:PrensasPROB) y [Reproceso](ejemplo:Reproceso).

### Movimiento

| Instrucción | Qué hace |
|---|---|
| vacío | El traslado es instantáneo |
| `MOVE FOR 2 min` | Tarda ese tiempo |
| `MOVE DIST 150` | Divide la distancia entre la velocidad de la entidad |
| `MOVE ON Pasillo` | Sigue una red de caminos |
| `MOVE WITH Montacargas THEN FREE` | La lleva un recurso y luego queda libre |

La entidad aparta su lugar en el destino antes de salir.

También puedes cambiar variables en el camino: `INC Salen; MOVE FOR 2 min; INC Llegan`. Lo que va antes de `MOVE` ocurre al salir, y lo que va después, al llegar.

<!-- id: grupos -->
## Juntar, separar y ensamblar

Algunas instrucciones cambian cuántas entidades hay. En el editor amplio están en **Más**.

| Instrucción | Qué hace |
|---|---|
| `GROUP 12 AS Caja` | Junta doce entidades en una caja. Después se pueden separar |
| `UNGROUP` | Abre el grupo. Cada entidad conserva sus atributos y su hora de llegada |
| `COMBINE 2 AS Mesa` | Une dos para siempre |
| `SPLIT 3 AS Tabla` | Divide una entidad en tres |
| `CREATE 1 AS Nota` | Crea otra entidad y la original continúa |
| `RENAME AS Lista` | Cambia de nombre |

La regla es la misma en todas: **con un nombre nuevo, la entidad empieza el proceso de ese nombre en la misma locación**. Si no escribes `AS`, sigue con la instrucción siguiente.

Un empaque se escribe así:

| Entidad | Locación | Operación | Destino |
|---|---|---|---|
| Pieza | Empaque | `GROUP 12 AS Caja` | Sin salida |
| Caja | Empaque | `WAIT 3 min` | Andén |
| Caja | Andén | `UNGROUP` | Sin salida |
| Pieza | Andén | `WAIT 30 seg` | `EXIT` |

Elige **Sin salida** en **Hacia** cuando la entidad termina ahí porque pasó a ser otra.

### Pedir entidades de otra locación

La entidad que espera lleva la regla `JOIN`, `LOAD` o `SEND` en su ruta. No se mueve hasta que otra la pide.

| Quien pide escribe | Regla de quien espera | Qué pasa |
|---|---|---|
| `JOIN 4 Rueda` | `JOIN` | Llegan cuatro ruedas y se integran para siempre |
| `LOAD 6` | `LOAD` | Suben seis entidades. `UNLOAD` las baja más adelante |
| `SEND 2 Pieza TO Anden` | `SEND` | Salen dos piezas hacia el andén. Quien las envía no espera |

`ORDER 5 Pieza TO Almacen` crea cinco piezas nuevas en esa locación, como un pedido a un proveedor. Con `LOAD 6 PERMANENT` la carga ya no se puede bajar.

### Qué debes saber

- La capacidad de la locación debe alcanzar para juntar el grupo. Al cerrarse, el grupo ocupa un solo lugar.
- Lo que sale de `UNGROUP`, `UNLOAD`, `SPLIT` y `CREATE` no espera lugar: la locación puede pasar de su capacidad y no recibe más hasta que se vacíe.
- Lo que resulta de `GROUP`, `COMBINE` y `SPLIT` empieza a contar su propio tiempo en ese momento. `RENAME` conserva el que llevaba.
- Atributos: `COMBINE` lleva los de la última entidad; `GROUP`, los de la primera, o ninguno si usas `AS`; lo que nace de `SPLIT`, `CREATE` y `ORDER`, los de la original.
- Los recursos que tenía una entidad pasan a quien la une con `COMBINE` o `JOIN`. Libéralos antes de `GROUP`, `LOAD` y `SPLIT`.
- En **Resultados › Tablas**, **Creadas en el modelo** y **Unidas a otra** cuentan estos cambios.

Ejemplos: [EmpaqueEnCajas](ejemplo:EmpaqueEnCajas), [Ensamble](ejemplo:Ensamble) y [CamionDeReparto](ejemplo:CamionDeReparto).

<!-- id: tiempos -->
## Tiempos y distribuciones

Escribe un número con su unidad: `30 seg`, `5 min`, `2 h` o `1 d`. Si no pones unidad, se usa la del modelo. El separador decimal es el **punto**, y la coma separa argumentos.

| Escribe | Distribución | Cuándo conviene |
|---|---|---|
| `5 min` | Fijo | Una máquina automática |
| `E(5) min` | Exponencial: media | Tiempo entre llegadas independientes |
| `U(2, 6) min` | Uniforme: mínimo, máximo | Solo conoces los límites |
| `TRI(2, 4, 8) min` | Triangular: mínimo, moda, máximo | Tienes una estimación de un experto |
| `N(5, 1) min` | Normal: media, desviación | Variación simétrica alrededor de un valor |
| `GAMMA(2, 2) min` | Gamma: forma, escala | Servicios con cola hacia tiempos largos |
| `WEIBULL(2, 5) min` | Weibull: forma, escala | Vida útil y fallas |
| `LOGN(4, 0.35) min` | Lognormal: mediana, desviación de ln(t) | Reparaciones y tareas manuales |

El botón **ƒx** junto a un campo de tiempo abre un asistente con las ocho opciones y una gráfica de cómo se reparten los valores.

> Los tiempos no pueden ser negativos. Con `N`, si sale un valor de cero o menos se sortea otra vez. Si la desviación es grande respecto a la media, el promedio real será un poco mayor.

> Si vienes de ProModel, revisa los argumentos de `LOGN`, `GAMMA` y `WEIBULL`: aquí significan lo que indica esta tabla.

<!-- id: recursos -->
## Recursos

Un recurso es algo que varias entidades comparten, como un operario. En **Recursos** escribes su nombre, sin espacios, y cuántas unidades hay.

- `USE Operario FOR 5 min` lo toma, trabaja y lo libera. Es lo más común.
- `GET Operario` y `FREE Operario` lo conservan entre varias instrucciones, o incluso durante un traslado a otra locación.

Si no hay unidades libres, la entidad espera. Las solicitudes se atienden en orden. Quien pide dos unidades las recibe juntas.

> Una entidad debe liberar todo lo que tomó antes de llegar a `EXIT`. Si falta un `FREE`, la app te avisa.

Ejemplos: [OperarioCompartido](ejemplo:OperarioCompartido) y [Cuadrilla](ejemplo:Cuadrilla).

<!-- id: variables -->
## Variables, atributos y condiciones

- Una **variable** tiene un solo valor para todo el modelo. Sirve para contar o acumular.
- Un **atributo** pertenece a cada entidad y viaja con ella. Sirve para su peso, su tipo o su hora de llegada.

Créalos en **Variables y lógica**. Los de tipo entero descartan los decimales.

| Uso | Ejemplo |
|---|---|
| Asignar | `Total = Total + 1` |
| Sumar o restar | `INC Total` y `DEC Total, 2` |
| Tiempo calculado | `WAIT Peso * 0.8 min` |
| Operaciones | `+ - * / ^ MOD` y paréntesis |
| Funciones | `ROUND(x) TRUNC(x) ABS(x) SQRT(x) MIN(a, b) MAX(a, b)` |
| Reloj de la simulación | `CLOCK()` o `CLOCK(h)` |
| Entidades en una locación | `CONTENTS(Fila)` o `CONTENTS("Fila 1")` |
| Capacidad y lugares libres | `CAP(Fila)` y `FREECAP(Fila)` |
| Unidades de un recurso, y las libres | `UNITS(Operario)` y `FREEUNITS(Operario)` |
| Unidades que tiene la entidad, su costo y las que lleva dentro | `RESQTY(Operario)`, `GETCOST()` y `GROUPQTY(Pieza)` |

### Condiciones

```
IF Peso > 4 THEN BEGIN
    WAIT 5 min
    INC Pesadas
END ELSE BEGIN
    WAIT 2 min
    INC Ligeras
END
```

Compara con `=`, `<>`, `<`, `>`, `<=` y `>=`. Combina con `AND`, `OR` y `NOT`. Las mayúsculas no importan.

El botón del editor amplio, junto a **ƒx**, muestra el texto con colores, revisa la sintaxis mientras escribes y ofrece plantillas.

Ejemplos: [PiezasConPeso](ejemplo:PiezasConPeso) y [ClasificacionPorPeso](ejemplo:ClasificacionPorPeso).

<!-- id: logica -->
## Repetir y reutilizar lógica

### Repetir

| Instrucción | Qué hace |
|---|---|
| `WHILE Piezas < 4 DO INC Piezas` | Repite mientras se cumpla |
| `DO INC Piezas UNTIL Piezas = 4` | Repite hasta que se cumpla. Siempre se ejecuta al menos una vez |
| `DO INC Piezas WHILE Piezas < 4` | Igual, pero repite mientras se cumpla |
| `WAIT UNTIL Listas >= 4` | Se detiene hasta que se cumpla |
| `INT Vueltas = 0` | Crea una variable local, que solo existe durante esa operación. `REAL` admite decimales |

Para repetir varias instrucciones, ponlas entre `BEGIN` y `END`. Si un ciclo se repite sin fin y sin que pase el tiempo, la app detiene la corrida y te avisa.

> `WAIT UNTIL` se revisa cada vez que algo ocurre en el modelo. Una condición que solo depende del reloj puede cumplirse un poco tarde.

### Arreglos, subrutinas, macros y distribuciones

Se crean en **Variables y lógica**, cada uno en su pestaña.

| Tipo | Para qué sirve | Cómo se usa |
|---|---|---|
| Arreglo | Una lista o tabla de valores. Se cuenta desde 1 | `WAIT Tiempo[Tipo] min` |
| Subrutina | Instrucciones que se repiten en varios procesos | `Preparar(5, Peso)` |
| Subrutina con `RETURN` | Un cálculo que se repite | `Total = Precio(Peso) * 2` |
| Macro | Un texto que cambias en un solo lugar | `WAIT Ciclo` |
| Distribución | Tus propios datos en porcentajes | `Piezas = Demanda()` |

![Una distribución con tus propios porcentajes](img/distribucion.png)

- Una subrutina que se usa dentro de una expresión solo calcula: no puede esperar ni tomar recursos.
- Una distribución **discreta** da uno de tus valores. Una **continua** da cualquier número entre un valor y el siguiente, y su primer renglón lleva 0 % y el valor mínimo.
- Los valores de un arreglo y los renglones de una distribución se pueden pegar desde Excel.

Ejemplo: [TallerDeMuebles](ejemplo:TallerDeMuebles).

<!-- id: redes -->
## Redes de caminos y recursos móviles

### Redes

Una red es un plano de pasillos: **nodos** unidos por **tramos**. Cada locación se conecta a un nodo, su **acceso**.

![Una red de caminos con sus tramos](img/redes.png)

1. En **Redes de caminos**, pulsa **Nueva red**.
2. Haz clic en la primera locación, en los puntos intermedios y en la última. Se crean los nodos, los tramos y los accesos.
3. Pulsa **Usar en rutas** para escribir `MOVE ON` en las rutas que ya tienen las dos locaciones conectadas.

En la tabla de tramos puedes escribir la distancia real, reducir la velocidad o limitar el sentido con un clic. La app elige siempre el camino más rápido.

El tiempo de un tramo es su distancia entre la velocidad de la entidad. Por eso la entidad necesita una velocidad.

Ejemplo: [RedDeCaminos](ejemplo:RedDeCaminos).

### Recursos móviles

Un montacargas o un operario que camina es un recurso que se mueve por una red. En **Recursos**, selecciónalo y activa **Se mueve por una red**. Indica su base, sus velocidades vacío y con carga, y cuánto tarda en recoger y dejar.

En la ruta escribe `MOVE WITH Montacargas THEN FREE`. Acude la unidad libre que pueda llegar antes, lleva la entidad y queda disponible. Cada unidad lleva una entidad a la vez.

Ejemplo: [Montacargas](ejemplo:Montacargas).

<!-- id: turnos -->
## Turnos y fallas

### Turnos

Crea el horario, sus días y sus descansos, por ejemplo `10:00-10:15, 13:00-13:30`. Después asígnalo a una locación o a un recurso. Indica también qué día y a qué hora empieza la simulación.

- Una **locación** fuera de turno no recibe entidades y pausa su trabajo. Al volver, continúa con el tiempo que faltaba. Con **Terminar las piezas antes de parar**, acaba lo que tiene y después para.
- Un **recurso** termina el servicio en curso y deja de asignarse.

### Fallas

Cada falla tiene cuánto pasa entre una y otra, y cuánto dura la reparación. Puede contar por **reloj** o por **horas de uso**, que solo avanzan mientras la máquina trabaja.

En **Contado desde** eliges si el tiempo hasta la siguiente falla empieza cuando termina la reparación o cuando empezó la falla anterior. Un mantenimiento cada 200 minutos exactos usa **La falla anterior**.

Ejemplo: [TurnosYFallas](ejemplo:TurnosYFallas).

<!-- id: simulacion -->
## Simular

En **Simulación** configuras la corrida. **F5** la ejecuta desde cualquier sección.

| Dato | Para qué sirve |
|---|---|
| Duración total | Cuánto tiempo se simula, incluido el calentamiento |
| Calentamiento | Tiempo inicial que no cuenta en los promedios |
| Semilla | Con la misma semilla se obtienen los mismos resultados |
| Réplicas | Cuántas veces se repite con otra semilla, hasta 100 |
| Nivel de confianza | Para los intervalos entre réplicas |

### ¿Cuánto calentamiento?

Un modelo suele empezar vacío, y eso baja los promedios. Si estudias una fábrica que nunca para, mira **Resultados › Series**: el calentamiento termina donde la línea deja de subir y se estabiliza. Si estudias un día completo que empieza vacío, como una tienda, déjalo en 0.

### ¿Cuántas réplicas?

Una sola réplica es una sola historia posible. Usa al menos 10 para tomar decisiones. En **Tablas**, la columna «Réplicas para ±5 %» te sugiere cuántas harían falta.

<!-- id: resultados -->
## Resultados

![Resumen de resultados](img/resultados.png)

- **Resumen**: lo más importante de un vistazo.
- **Tablas**: todo el detalle, por réplica, locación, recurso, ruta y variable.
- **Gráficas**: comparación entre réplicas.
- **Series**: cómo cambia una medida durante la simulación.
- **Ver animación**: el recorrido de cada entidad.
- **Exportar**: a Excel, con todas las tablas y series, o a CSV.

| Indicador | Significado |
|---|---|
| Generadas | Entidades que llegaron |
| Salidas o Total salidas | Entidades que terminaron |
| Salidas medidas | Las que terminaron después del calentamiento |
| Tiempo medio | De la llegada a la salida, con esperas. Si pasa de un día, se muestra también en días |
| Ocupación media | Cuántas entidades hubo en promedio en una locación |
| Utilización | Porcentaje de la capacidad ocupada. Incluye a las entidades que ya terminaron y no pueden avanzar |

El **Cuadro de indicadores** tiene los campos del de ProModel. El tiempo en operación suma los `WAIT` y `USE`, sin esperas, bloqueos ni traslados. El costo todavía no se calcula y aparece como «—».

Con varias réplicas, **Resumen** muestra el promedio por réplica, igual que ProModel. En **Tablas** está cada réplica por separado.

### Series

![Serie de piezas en el sistema](img/series.png)

Cada punto es el promedio de un intervalo corto. Deja el puntero sobre la línea para ver su valor. Una línea que sube sin parar indica que llega más de lo que el sistema puede atender.

### Intervalos de confianza

Con varias réplicas, un intervalo al 95 % de 69 a 75 salidas da el rango en el que probablemente está el promedio verdadero. Si es muy ancho, agrega réplicas.

<!-- id: animacion -->
## Animación

![Animación de un taller con montacargas](img/animacion.png)

Usa los botones para reproducir, reiniciar o avanzar un movimiento, y la barra para ir a cualquier momento. El botón de velocidad la hace más lenta o más rápida.

La vista **Híbrido** combina fichas y figuras, **Esquemático** muestra los datos y **Gráfico** destaca los símbolos.

Para ver la animación mientras se calcula, activa la opción en **Simulación**. Los resultados son los mismos con o sin animación.

<!-- id: costos -->
## Costos

Escribe solo los que te interesen. Los que dejes vacíos valen cero.

| Dónde | Qué se paga |
|---|---|
| **Entidades** › Costo inicial | Una vez, cuando la entidad llega o se crea |
| **Locaciones** › Costo por hora | El tiempo en operación: `WAIT` y `USE`. No cuenta la espera |
| **Recursos** › Costo por hora | El tiempo que la entidad tiene el recurso, incluido el traslado |
| **Recursos** › Costo por uso | Una vez cada vez que lo toma |

**Resultados** muestra el costo promedio de cada salida. En **Tablas** están el costo de operación de cada locación y, de cada recurso, lo que costó usarlo y lo que costó sin usar durante su turno.

Al juntar entidades, los costos se suman; al dividirlas, se reparten. Un grupo suma los costos de lo que lleva solo si sale del modelo sin separarse.

<!-- id: escenarios -->
## Escenarios

Sirven para responder preguntas como «¿conviene otro montacargas?» sin crear copias del modelo.

1. En **Escenarios**, elige un dato y pulsa **Añadir dato**. Puede ser unidades de un recurso, capacidad, frecuencia o cantidad de un arribo, una operación o el valor inicial de una variable.
2. Escribe un nombre y pulsa **Añadir escenario**.
3. Escribe el valor nuevo en la tabla. Una celda vacía conserva el del modelo.
4. En **Simulación** usa 10 réplicas o más y pulsa **Ejecutar escenarios**.

![Comparación de escenarios](img/escenarios.png)

Todos usan las mismas semillas, para que la comparación sea justa. La conclusión dice **Sube** o **Baja** cuando la diferencia con el modelo actual es clara. Si no lo es, no significa que sean iguales: faltan réplicas para distinguirlos.

Ejemplo: [Escenarios](ejemplo:Escenarios).

<!-- id: lienzo -->
## Lienzo gráfico

![Lienzo gráfico](img/lienzo.png)

Muestra el modelo como un diagrama. Lo que cambias aquí cambia también en las tablas.

- **Crear una locación**: arrastra una figura de la biblioteca al fondo, o haz doble clic en el fondo.
- **Crear una entidad**: arrastra una figura a la barra inferior.
- **Crear una ruta**: elige **Nueva ruta** y arrastra de una locación a otra, o a `EXIT`.
- **Crear un arribo**: elige **Nuevo arribo** y haz clic en la locación.
- **Editar**: doble clic en una locación, entidad, arribo o ruta.
- **Zoom**: Ctrl y la rueda del ratón. **Ajustar** muestra todo.

### Mover y cambiar el tamaño

Con **Seleccionar** activo, haz clic en una locación o en una decoración. Aparecen ocho puntos a su alrededor.

- Arrastra un punto para cambiar el tamaño. El lado contrario no se mueve.
- Mantén **Shift** en una esquina para conservar la proporción.
- En un texto, las esquinas cambian también el tamaño de la letra; los lados, solo el recuadro.
- El tamaño normal de una locación es también el mínimo. Los arribos y `EXIT` se mueven, pero no cambian de tamaño.

Esto cambia el bloque completo. Para mover o ajustar la figura que está dentro de una locación, usa **Editar gráfico**.

### Indicadores y decoración

También puedes colocar contadores, medidores, etiquetas y puntos de entidad dentro de cada locación. **Decorar** añade textos, formas o imágenes, que no afectan la simulación.

### Variables en el lienzo

En **Decorar**, elige **Variable** y después la que quieras ver. En el lienzo aparece con su nombre y su valor inicial. Durante la animación muestra el valor que tiene en cada momento, también si avanzas, retrocedes o cambias de réplica.

Se mueve, se agranda y cambia de color como un texto. Con la vista **Esquemático** no se muestra. Para verlo funcionando, abre [PiezasConPeso](ejemplo:PiezasConPeso).

<!-- id: archivos -->
## Guardar, recuperar y actualizar

- Los modelos se guardan con extensión `.pmnext`. Todos los datos quedan en ese archivo.
- **Archivo › Guardado automático** guarda una copia aparte cada minuto. Si la app se cierra de golpe, al abrirla te ofrece recuperarla. No reemplaza a guardar: tu archivo no cambia hasta que tú guardas.
- Un modelo guardado en una versión nueva puede no abrirse en una anterior.

### Versiones nuevas

Buscar versiones nuevas es lo único que usa internet. La app pregunta a GitHub cuál es la última publicada y no envía datos de tus modelos.

- **Al abrir la app**, una franja avisa si hay una versión nueva. Con **Omitir esta versión** no vuelve a aparecer hasta la siguiente. Para que la app no pregunte, quita la marca de **Ayuda › Avisar de versiones nuevas al abrir**.
- **Con la app cerrada**, Windows revisa una vez al día y muestra una notificación. Se elige al instalar y se cambia en **Ayuda › Avisar también con la app cerrada**.
- **Cuando quieras**, con **Ayuda › Buscar actualizaciones**. Nada se descarga ni se instala hasta que tú lo eliges.

### Importar de ProModel

**Archivo › Importar ProModel** lee modelos `.mod` de ProModel 2008 a 2016 y las exportaciones `.txt` de ProModel 2016. El archivo original no se modifica.

| Se importa | Del `.mod` | Del `.txt` |
|---|---|---|
| Entidades, locaciones, arribos, procesos, recursos, redes, variables y atributos | Sí | Sí |
| Arreglos, macros, subrutinas, distribuciones de usuario y ciclos de arribo | Sí | Sí |
| Costos, fallas por reloj y por uso, y turnos | Sí | Sí |
| Transportadores y medidas de las entidades | Sí | No los escribe |
| Duración, réplicas, reloj, posiciones, figuras y variables que se ven en el diseño | Sí | No los escribe |

- Si tu modelo usa turnos, deja su archivo `.pmcal` o `.sft` en la misma carpeta.
- Si un `.mod` no se puede leer, expórtalo desde ProModel con **Archivo › Imprimir Texto › A un archivo de Texto** y abre ese `.txt`. Si tiene el mismo nombre y está en la misma carpeta, la app lo usa sola.

Antes de simular, la app muestra una revisión:

1. La unidad de tiempo se lee del archivo. Si no se reconoce, la revisión la pregunta. La duración sin unidad se toma en horas, como en ProModel.
2. Lee **Se convertirá**. ProModel escribe algunas distribuciones de otra forma: su `U(5, 2)` es media y semirrango, y aquí queda como `U(3, 7)`.
3. Fíjate en **Reloj**. ProModel redondea cada tiempo a la precisión de su reloj, y aquí se usa la misma. Con `0.001 día` todo avanza de 1.44 en 1.44 minutos, así que `E(2) min` dura en promedio 1.96. Para no redondear, elige **Exacto** en **Simulación**.
4. Lee **Revisa por tu cuenta**. Es lo que no se pudo leer o no funciona igual, como una lógica de inicio o una regla que aquí no existe.
5. Elige **Ya lo revisé, permitir simular**. Si falta algo, la revisión dice qué corregir.

Con **Después** el modelo queda abierto para consultarlo y editarlo. Vuelve cuando quieras con **Archivo › Revisar importación**.

> Los resultados no serán idénticos a los de ProModel, porque cada programa genera sus números al azar de otra manera. Compara promedios de varias réplicas.

Algunas cosas se escriben aquí de otra forma, y la revisión lo dice. `ROUTE 2` guarda el número del bloque en el atributo `Bloque_ruta` y las rutas lo revisan con `IF`. Una ruta que entrega varias entidades usa `CREATE` o `SPLIT` en la operación. Una tabla de funciones es una subrutina con los mismos valores.

Hay instrucciones que no tienen equivalente, como `MATCH`, `READ`, las grúas y las reglas `UNTIL FULL`, `BACKUP`, `EMPTY`, `DEP` y `CONTINUE`. En ese caso la revisión señala la fila.

### Exportar a ProModel

**Archivo › Exportar a ProModel** escribe el modelo como `.mod` de ProModel 2016, con la duración, el calentamiento y las réplicas de **Simulación**. El modelo debe poder simularse aquí.

Al terminar, la app muestra lo que cambia. Lo más común:

- ProModel **abre y simula** el archivo, pero **no deja editarlo**: solo permite cambiar los que guardó él mismo. Haz los cambios aquí y vuelve a exportar.
- Los nombres van sin espacios ni acentos.
- ProModel pierde las llegadas que no caben en la primera locación. Aquí esperan afuera. Con capacidad `INF` los dos dan lo mismo.
- Los turnos, los escenarios y lo que agregaste con **Decorar** no se exportan. Las variables del lienzo sí, cada una en un solo lugar.
- La versión de estudiantes abre hasta 20 locaciones, 8 tipos de entidad, 8 tipos de recurso y 5 atributos.

<!-- id: problemas -->
## Problemas frecuentes

| Qué ves | Qué hacer |
|---|---|
| «Agrega al menos un arribo» | Sin arribos no hay nada que simular. Créalo en **Arribos** |
| «Hay una ruta incompleta» | Una entidad llega a una locación donde no tiene ruta. Agrégala en **Procesos** |
| «Ciclo sin camino a EXIT» | Las entidades dan vueltas sin salir. Agrega una ruta a `EXIT` |
| «Las probabilidades deben sumar 100%» | Revisa los `PROB` de esa locación |
| «Tiempo no admitido» | Usa punto decimal y una unidad: `2.5 min` |
| «No existe. Decláralo en Variables y lógica» | El nombre está mal escrito o falta crearlo |
| «Ninguna ruta lleva… con la regla JOIN» | Alguien pide entidades y falta la ruta que las hace esperar. Agrégala en **Procesos** |
| «Falta el destino» | Solo puede quedar **Sin salida** una entidad que se agrupa, se divide o cambia de nombre |
| «Faltan instrucciones FREE» | Una entidad quiere salir con un recurso tomado |
| «Falta revisarlo para simular» | El modelo viene de ProModel. Usa **Archivo › Revisar importación** |
| No hay salidas | Revisa el horario del turno y que la duración alcance |
| La fila crece sin parar | Llega más de lo que se atiende. Compara la frecuencia con el tiempo de servicio y la capacidad |

### Interbloqueos

Ocurre cuando varias entidades se esperan entre sí y ninguna puede avanzar. Por ejemplo, una ocupa el torno y espera la fresa, y otra ocupa la fresa y espera el torno. La app lo detecta y explica quién espera a quién.

Aumentar la capacidad suele solo retrasarlo. Lo mejor es evitar que una entidad regrese a una locación que puede estar llena: envíala a una fila.

Ejemplo: [Interbloqueo](ejemplo:Interbloqueo).

<!-- id: atajos -->
## Atajos de teclado

| Atajo | Acción |
|---|---|
| F1 | Manual, en el capítulo de la sección |
| F5 o F10 | Ejecutar la simulación |
| Ctrl+N | Nuevo modelo |
| Ctrl+O | Abrir modelo |
| Ctrl+I | Importar de ProModel |
| Ctrl+E | Exportar a ProModel |
| Ctrl+S | Guardar |
| Ctrl+Shift+S | Guardar como |
| Ctrl+W | Cerrar modelo |
| Ctrl+Shift+N | Nueva ventana |
| Ctrl+Shift+O | Abrir en otra ventana |
| Ctrl+B | Contraer o expandir la barra lateral |
| Ctrl+Shift+M | Mover la ventana a la siguiente pantalla |
| Ctrl+Z | Deshacer |
| Ctrl+Y o Ctrl+Shift+Z | Rehacer |
| F2 | Editar una celda |
| F4 | Abrir la ficha de una fila |
| Ctrl+Enter | Aplicar, en el editor amplio |
| Alt+Left o Alt+Right | Página anterior o siguiente del manual |

<!-- id: ejemplos -->
## Ejemplos incluidos

Todos los resultados son con 480 minutos, sin calentamiento, semilla 42 y una réplica.

| Ejemplo | Qué enseña | Generadas | Salidas | Tiempo medio |
|---|---|---|---|---|
| [PrensaFIFO](ejemplo:PrensaFIFO) | Una fila y una prensa | 98 | 94 | 13.03 min |
| [PrensasALT](ejemplo:PrensasALT) | Dos prensas: va a la primera con lugar | 10 | 10 | 12.00 min |
| [PrensasPROB](ejemplo:PrensasPROB) | Dos prensas elegidas por probabilidad | 20 | 20 | 22.80 min |
| [Reproceso](ejemplo:Reproceso) | Piezas rechazadas que vuelven a la fila | 10 | 10 | 5.03 min |
| [ZonaProduccion](ejemplo:ZonaProduccion) | Figuras y componentes en el lienzo | 98 | 94 | 13.03 min |
| [OperarioCompartido](ejemplo:OperarioCompartido) | Dos piezas y un operario | 2 | 2 | 7.50 min |
| [Cuadrilla](ejemplo:Cuadrilla) | Recursos que viajan con la pieza | 2 | 2 | 7.50 min |
| [TallerDistribuciones](ejemplo:TallerDistribuciones) | Tiempos con distribuciones | 95 | 92 | 4.68 min |
| [PiezasConPeso](ejemplo:PiezasConPeso) | Variables y atributos | 98 | 97 | 4.22 min |
| [ClasificacionPorPeso](ejemplo:ClasificacionPorPeso) | Condiciones IF | 98 | 97 | 4.81 min |
| [Interbloqueo](ejemplo:Interbloqueo) | Piezas que se esperan entre sí | 98 | 52 | 4.38 min |
| [RedDeCaminos](ejemplo:RedDeCaminos) | Pasillos con sentido y velocidad | 80 | 68 | 39.62 min |
| [Montacargas](ejemplo:Montacargas) | Recursos móviles | 80 | 68 | 32.95 min |
| [TurnosYFallas](ejemplo:TurnosYFallas) | Turnos, descansos y fallas | 80 | 70 | 28.35 min |
| [Escenarios](ejemplo:Escenarios) | Comparación de alternativas | 80 | 68 | 32.95 min |
| [HoraPico](ejemplo:HoraPico) | Ciclos de arribo y series | 138 | 134 | 38.40 min |
| [EmpaqueEnCajas](ejemplo:EmpaqueEnCajas) | Agrupar y separar | 226 | 216 | 21.74 min |
| [Ensamble](ejemplo:Ensamble) | Ensamblar con `JOIN` | 237 | 36 | 10.66 min |
| [CamionDeReparto](ejemplo:CamionDeReparto) | Cargar, descargar y esperar una condición | 116 | 102 | 43.58 min |
| [Embotelladora](ejemplo:Embotelladora) | Transportadores y costos | 310 | 308 | 9.76 min |
| [TallerDeMuebles](ejemplo:TallerDeMuebles) | Arreglos, subrutinas, macros y distribuciones | 49 | 49 | 13.83 min |

<!-- id: limites -->
## Lo que todavía no hace

- Reglas distintas de FIFO, prioridades y varias unidades por locación.
- Días festivos o turnos que cambian cada semana.

### Licencia

ProModel Next es software libre con licencia GPLv3. Puedes usarlo, modificarlo y compartirlo. Si distribuyes una versión modificada, debe conservar la licencia y ofrecer su código. Se ofrece sin ninguna garantía: comprueba los resultados antes de tomar decisiones importantes.

El texto completo está en `LICENSE.txt`, en la carpeta del programa. Los modelos y resultados que creas son tuyos.
