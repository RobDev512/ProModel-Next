# PMNEXT 3 · Identificadores permanentes

Cada fila de entidades, locaciones, arribos y procesos tiene un campo interno
`id` de 32 caracteres hexadecimales en minúscula (UUID4 sin guiones).
Debe ser único dentro del proyecto. Crear un registro genera una identidad
nueva. Editarlo conserva la identidad. Las tablas omiten este campo.

Las posiciones usan las claves `location:<id>` y `arrival:<id>`. La salida
compartida conserva `exit:0`. Solo se guardan posiciones explícitas.
Las referencias de los procesos y arribos todavía emplean nombres.
Las expresiones de lógica no se reescriben automáticamente.

Los esquemas 1 y 2 se convierten en memoria al abrirlos. Se asignan identificadores
nuevos en cada apertura del original o importación independiente de MOD/TXT.
Guardar como crea una copia con identidades persistentes. Los lectores anteriores
no admiten el esquema 3. Conserva el original para volver a una versión anterior.
