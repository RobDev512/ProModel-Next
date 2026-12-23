"""Una confirmación explícita para registros que afectan la simulación."""
from PySide6.QtWidgets import QMessageBox
from ..models.builder import eliminar, eliminar_arribo, eliminar_proceso


def confirm(parent, label):
    return QMessageBox.question(parent, "Eliminar del modelo",
        f"¿Eliminar {label}? Esta acción cambia el modelo.",
        QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes


def remove_record(parent, project, table, uid):
    i = project.indice(table, uid)
    row = getattr(project, table)[i]
    if table == "arribos":
        label = f'el arribo {i+1} de {row["entidad"]} a {row["locacion"]}'
    elif table == "procesos":
        label = f'la ruta {i+1} de {row["locacion"]} a {row["destino"]}'
    else:
        label = f'«{row["nombre"]}»'
    if not confirm(parent,label):
        return False
    try:
        if table == "arribos":
            eliminar_arribo(project,i)
        elif table == "procesos":
            eliminar_proceso(project,i)
        else:
            eliminar(project,table,i)
    except ValueError as exc:
        QMessageBox.warning(parent,"No se puede eliminar",str(exc))
        return False
    return True
