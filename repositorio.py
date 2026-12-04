# ============================================================================
# MÓDULO: repositorio.py
# Descripción: Almacenamiento en memoria + persistencia en datos_santa_rosa.json
#              con atención inmediata de Emergencia Urgente.
# ============================================================================
from __future__ import annotations
import json
import os
from modelo import (
    Paciente,
    PersonalSalud,
    Consultorio,
    CitaMedica,
    HistoriaClinica,
    RegistroAtencion,
    ErrorSistemaSalud,
    fecha_hora_peru,
)


class RepositorioClinico:
    def __init__(self, ruta_archivo: str = "datos_santa_rosa.json"):
        self.__ruta_archivo = ruta_archivo
        self.__pacientes: list[Paciente] = []
        self.__dnis: set[str] = set()
        self.__personal: list[PersonalSalud] = []
        self.__consultorios: list[Consultorio] = []
        self.__citas: list[CitaMedica] = []

    def guardar_en_disco(self) -> None:
        data = {
            "pacientes": [
                {
                    "dni_hash": p.get_dni_hash(),
                    "nombre": p.get_nombre(),
                    "telefono_protegido": p.get_telefono_protegido(),
                    "edad": p.get_edad(),
                    "comunidad": p.get_comunidad(),
                    "urgente": p.es_urgente(),
                    "codigo_hc": p.get_historia_clinica().get_codigo_hc(),
                    "fecha_apertura": p.get_historia_clinica().get_fecha_apertura(),
                    "atenciones": [a.to_dict() for a in p.get_historia_clinica().obtener_atenciones()],
                }
                for p in self.__pacientes
            ],
            "citas": [
                {
                    "id_cita": c.get_id_cita(),
                    "fecha_hora": c.get_fecha_hora(),
                    "estado": c.get_estado(),
                    "es_emergencia": c.es_emergencia(),
                    "paciente_hash": c.get_paciente().get_dni_hash(),
                    "personal_codigo": c.get_personal().get_codigo_acceso(),
                }
                for c in self.__citas
            ],
        }
        with open(self.__ruta_archivo, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def cargar_desde_disco(self) -> bool:
        if not os.path.exists(self.__ruta_archivo):
            return False
        try:
            with open(self.__ruta_archivo, "r", encoding="utf-8") as f:
                data = json.load(f)

            mapa_pac: dict[str, Paciente] = {}
            for item in data.get("pacientes", []):
                atenciones = [
                    RegistroAtencion(
                        a["id_atencion"], a["fecha"], a["diagnostico"], a.get("prioritaria", False)
                    )
                    for a in item.get("atenciones", [])
                ]
                hc = HistoriaClinica(item["codigo_hc"], item["fecha_apertura"], atenciones)
                pac = Paciente(
                    dni="00000000",
                    nombre=item["nombre"],
                    telefono="900000000",
                    edad=item["edad"],
                    comunidad=item["comunidad"],
                    urgente=item["urgente"],
                    dni_hash_existente=item["dni_hash"],
                    tel_protegido_existente=item["telefono_protegido"],
                    historia_existente=hc,
                )
                self.__pacientes.append(pac)
                self.__dnis.add(pac.get_dni_hash())
                mapa_pac[pac.get_dni_hash()] = pac

            mapa_per = {per.get_codigo_acceso(): per for per in self.__personal}
            for c_item in data.get("citas", []):
                pac = mapa_pac.get(c_item["paciente_hash"])
                per = mapa_per.get(c_item["personal_codigo"])
                if pac and per:
                    cita = CitaMedica(
                        c_item["id_cita"],
                        c_item["fecha_hora"],
                        pac,
                        per,
                        estado=c_item.get("estado", "PROGRAMADA"),
                        es_emergencia=c_item.get("es_emergencia", False),
                    )
                    self.__citas.append(cita)
            return True
        except Exception:
            return False

    def registrar_paciente(self, paciente: Paciente, guardar: bool = True) -> None:
        if paciente.get_dni_hash() in self.__dnis:
            raise ErrorSistemaSalud("Este DNI ya está registrado.")
        self.__pacientes.append(paciente)
        self.__dnis.add(paciente.get_dni_hash())
        if guardar:
            self.guardar_en_disco()

    def listar_pacientes(self) -> list[Paciente]:
        return list(self.__pacientes)

    def registrar_personal(self, profesional: PersonalSalud) -> None:
        self.__personal.append(profesional)

    def listar_personal(self) -> list[PersonalSalud]:
        return list(self.__personal)

    def buscar_personal_por_codigo(self, codigo: str) -> PersonalSalud | None:
        for p in self.__personal:
            if p.get_codigo_acceso() == codigo.upper():
                return p
        return None

    def registrar_consultorio(self, consultorio: Consultorio) -> None:
        self.__consultorios.append(consultorio)

    def agendar_cita(
        self,
        fecha_hora: str,
        paciente: Paciente,
        personal: PersonalSalud,
        es_emergencia: bool = False,
        motivo_emergencia: str = "",
        guardar: bool = True,
    ) -> CitaMedica:
        id_cita = f"EMG-{len(self.__citas) + 1:03d}" if es_emergencia else f"CITA-{len(self.__citas) + 1:03d}"
        cita = CitaMedica(id_cita, fecha_hora, paciente, personal, es_emergencia=es_emergencia)

        if es_emergencia:
            paciente.marcar_urgente(True)
            self.__citas.insert(0, cita)
        else:
            self.__citas.append(cita)

        hc = paciente.get_historia_clinica()
        num_at = len(hc.obtener_atenciones()) + 1
        if es_emergencia:
            desc = (
                f"EMERGENCIA URGENTE ({id_cita}) -> Pase directo sin cola a {personal.get_area()} | "
                f"Motivo: {motivo_emergencia or 'Atención de urgencia inmediata'}"
            )
        else:
            desc = f"Cita ({id_cita}) agendada en {personal.get_area()} ({personal.get_nombre()})"

        hc.agregar_atencion(
            RegistroAtencion(
                f"AT-{paciente.get_dni_hash()[:4].upper()}-{num_at}",
                fecha_hora,
                desc,
                es_emergencia or paciente.es_urgente(),
            )
        )
        if guardar:
            self.guardar_en_disco()
        return cita

    def cambiar_estado_cita(self, indice: int, nuevo_estado: str) -> CitaMedica:
        cita = self.__citas[indice]
        if nuevo_estado == "CONFIRMADA":
            cita.confirmar()
        elif nuevo_estado == "CANCELADA":
            cita.cancelar()

        pac = cita.get_paciente()
        hc = pac.get_historia_clinica()
        num_at = len(hc.obtener_atenciones()) + 1
        ahora_pe = fecha_hora_peru().strftime("%d/%m/%Y %H:%M")
        hc.agregar_atencion(
            RegistroAtencion(
                f"AT-{pac.get_dni_hash()[:4].upper()}-{num_at}",
                ahora_pe,
                f"Estado de {cita.get_id_cita()} actualizado a [{nuevo_estado}]",
                pac.es_urgente(),
            )
        )
        self.guardar_en_disco()
        return cita

    def agregar_consulta_clinica(self, paciente: Paciente, diagnostico: str, prioritaria: bool) -> None:
        if not diagnostico.strip():
            raise ErrorSistemaSalud("Escriba el diagnóstico o motivo de atención.")
        hc = paciente.get_historia_clinica()
        num_at = len(hc.obtener_atenciones()) + 1
        ahora_pe = fecha_hora_peru().strftime("%d/%m/%Y %H:%M")
        hc.agregar_atencion(
            RegistroAtencion(
                f"AT-{paciente.get_dni_hash()[:4].upper()}-{num_at}",
                ahora_pe,
                diagnostico.strip(),
                prioritaria,
            )
        )
        self.guardar_en_disco()

    def listar_citas(self) -> list[CitaMedica]:
        return list(self.__citas)