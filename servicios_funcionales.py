# ============================================================================
# MÓDULO: servicios_funcionales.py
# Descripción: Consultas funcionales usando filter, map y reduce.
# ============================================================================
from __future__ import annotations
from functools import reduce
from modelo import Paciente


def filtrar_urgencias_adultos_mayores(pacientes: list[Paciente]) -> list[Paciente]:
    return list(filter(lambda p: p.es_urgente() and p.get_edad() >= 60, pacientes))


def buscar_pacientes_por_texto(pacientes: list[Paciente], texto: str) -> list[Paciente]:
    q = texto.strip().lower()
    if not q:
        return list(pacientes)
    return list(
        filter(
            lambda p: q in p.get_nombre().lower()
            or q in p.get_dni_protegido().lower()
            or q in p.get_comunidad().lower(),
            pacientes,
        )
    )


def generar_reporte_anonimizado(pacientes: list[Paciente]) -> list[str]:
    return list(map(lambda p: p.obtener_resumen(), pacientes))


def calcular_total_urgencias(pacientes: list[Paciente]) -> int:
    urgentes = filter(lambda p: p.es_urgente(), pacientes)
    return reduce(lambda acc, _: acc + 1, urgentes, 0)