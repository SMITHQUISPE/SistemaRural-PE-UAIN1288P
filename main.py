# ============================================================================
# MÓDULO: main.py
# Descripción: Punto de entrada principal con las 11 áreas del establecimiento
#              y módulo de Emergencia Urgente.
# ============================================================================
import tkinter as tk
from modelo import Paciente, PersonalSalud, Consultorio, AREAS_ESTABLECIMIENTO, fecha_hora_peru
from repositorio import RepositorioClinico
from servicios_funcionales import calcular_total_urgencias
from interfaz_eventos import AplicacionSistemaRural, generar_opciones_fechas_peru


def inicializar_sistema() -> RepositorioClinico:
    repo = RepositorioClinico("datos_santa_rosa.json")

    cons = Consultorio("CONS-SR", "Puesto de Salud Santa Rosa - Chugur")
    for idx, (cod, area, responsable) in enumerate(AREAS_ESTABLECIMIENTO, start=1):
        dni_ficticio = f"{idx:08d}"
        prof = PersonalSalud(cod, dni_ficticio, responsable, f"COL-{1000+idx}", area)
        repo.registrar_personal(prof)
        cons.agregar_personal(prof)
    repo.registrar_consultorio(cons)

    if not repo.cargar_desde_disco():
        fechas_pe = generar_opciones_fechas_peru(3)
        p1 = Paciente("00000001", "Ana Lucía Torres", "987654321", 68, "El Tambo", True)
        p2 = Paciente("00000002", "Pedro Huamán Díaz", "912345678", 35, "Chugur", False)
        repo.registrar_paciente(p1, guardar=False)
        repo.registrar_paciente(p2, guardar=False)

        med = repo.buscar_personal_por_codigo("MED-02")
        enf = repo.buscar_personal_por_codigo("ENF-03")
        c1 = repo.agendar_cita(f"{fechas_pe[0]} a las 09:00", p1, med, guardar=False)
        c1.confirmar()
        repo.agendar_cita(f"{fechas_pe[1]} a las 10:30", p2, enf, guardar=False)
        repo.guardar_en_disco()

    print(f"Sistema iniciado (Hora Perú: {fecha_hora_peru().strftime('%d/%m/%Y %H:%M')}).")
    print(f"Áreas cargadas: {len(repo.listar_personal())} | Urgencias activas: {calcular_total_urgencias(repo.listar_pacientes())}")
    return repo


if __name__ == "__main__":
    repo_activo = inicializar_sistema()
    ventana = tk.Tk()
    app = AplicacionSistemaRural(ventana, repo_activo)
    ventana.mainloop()
