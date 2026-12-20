"""Demostración de agenda, sin leer ni modificar proyectos."""
from argparse import ArgumentParser

from . import Motor


def main():
    parser = ArgumentParser(description="Motor 02 · Simulación por minutos")
    parser.add_argument("--semilla", type=int, default=42)
    parser.add_argument("modelo", nargs="?", help="Archivo .pmnext")
    parser.add_argument("--minutos", type=float, default=480)
    parser.add_argument("--calentamiento", type=float, default=0)
    args = parser.parse_args()
    if args.modelo:
        from ..io.project_file import load_project
        from .simulador import simular, LimiteEventos
        import json
        try:
            resultado = simular(load_project(args.modelo), args.minutos,
                                args.semilla, args.calentamiento)
        except (OSError, ValueError, LimiteEventos, KeyError) as exc:
            parser.error(str(exc))
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
        return
    motor = Motor(args.semilla)
    motor.programar(5, "Llegada", "B")
    motor.programar(0, "Llegada", "A")

    def atender(evento):
        print(f"t={evento.instante:g}  {evento.tipo} {evento.datos}")
        if evento.tipo == "Llegada":
            motor.en(5, "Fin", evento.datos, prioridad=-1)

    total = motor.ejecutar(10, atender)
    print(f"{total} eventos, {motor.pendientes} pendientes.")
    print(f"Muestra reproducible independiente del calendario: {motor.flujo('demo').random():.8f}")


if __name__ == "__main__":
    main()
