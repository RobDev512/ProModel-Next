# Motor 11 · Recursos compartidos

1. Abrir examples/Cuadrilla.pmnext. En Recursos editar Nombre y Unidades con F2 o doble clic. Confirmar que se ven los caracteres completos. Esc cancela. Probar al 100 %, 125 % y 150 % en Windows.
2. En Procesos, Fila solicita GET 2 Operario y viaja un minuto. Prensa ejecuta WAIT 4 min; FREE 2 Operario. La asignación permanece durante el viaje. El lienzo muestra la capacidad de cada grupo.
3. Simular 20 minutos, semilla 42, una réplica, calentamiento 0. En vivo y en Ver animación comprobar dos unidades ocupadas y una solicitud en cola antes del minuto 5. De 5 a 10 siguen ocupadas las dos unidades, sin cola. Al terminar quedan libres. Retroceder y comprobar los indicadores.
4. Esperar dos salidas, media 7.50 min, utilización 50 %, cuatro unidades capturadas y cuatro liberadas. La espera de 2.50 min se promedia por solicitud atendida. Cambiar a cuatro unidades. Ahora ambas piezas terminan en el minuto 5, media 5 min, utilización 25 % y espera cero.
5. Renombrar Operario a Tecnico, guardar como y reabrir. Verificar ambas referencias. Intentar eliminar el recurso usado. Cambiar la solicitud a GET 5 Tecnico con solo cuatro unidades para comprobar el aviso. Deshacer el cambio manualmente.
6. Probar OperarioCompartido y PrensaFIFO con sus parámetros anteriores.

## Alcance

Escribir las instrucciones en Operación, separadas por punto y coma. Se admite GET, FREE, WAIT y USE, por ejemplo GET 2 Operario; WAIT 3 min; FREE Operario; WAIT 1 min; FREE Operario. La cantidad omitida es una. USE 2 Operario FOR 5 min equivale a tomar dos unidades, esperar y liberarlas. El selector rápido conserva el caso USE simple. Las secuencias y cantidades se editan como texto.

Una solicitud recibe todas las unidades juntas por orden FIFO. Cada pieza conserva la asignación aunque cambie el tipo de entidad. Al alcanzar EXIT debe haber liberado todo. Se informa un bloqueo de recursos si hay solicitudes pendientes y se agota la agenda. Esto no detecta todos los ciclos posibles con futuros arribos. No hay desplazamiento físico de operarios ni turnos. Se mantiene el esquema 10, aunque las nuevas instrucciones requieren Motor 11 para ejecutarse.
