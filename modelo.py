# ============================================================================
# MÓDULO: modelo.py
# Descripción: Clases independientes sin herencia para SistemaRural-PE con
#              las 11 áreas del establecimiento rural y vía rápida de
#              Emergencia Urgente.
# ============================================================================
from __future__ import annotations
import hashlib
from datetime import datetime, timezone, timedelta

ZONA_PERU = timezone(timedelta(hours=-5))

AREAS_ESTABLECIMIENTO = [
    ("ADM-01", "Admisión y Triaje", "Personal de Admisión y Triaje"),
    ("MED-02", "Medicina General", "Dr. Carlos Mendoza - Medicina General"),
    ("ENF-03", "Enfermería (Inmunizaciones y CRED)", "Lic. Marisol Quispe - Enfermería (Inmunizaciones y CRED)"),
    ("OBS-04", "Obstetricia y Planificación Familiar", "Obst. Rosaura Vargas - Obstetricia y Planificación Familiar"),
    ("ODO-05", "Odontología", "CD. Jorge Salazar - Odontología"),
    ("NUT-06", "Nutrición", "Lic. Elena Paredes - Nutrición"),
    ("PSI-07", "Psicología / Salud Mental", "Ps. Marco Silva - Psicología / Salud Mental"),
    ("URG-08", "Tópico y Urgencias Básicas", "Equipo de Guardia - Tópico y Urgencias Básicas"),
    ("FAR-09", "Farmacia", "QF. Diana Rojas - Farmacia"),
    ("COM-10", "Salud Comunitaria y Promoción de la Salud", "Tec. Luis Huamán - Salud Comunitaria y Promoción de la Salud"),
    ("EPI-11", "Vigilancia Epidemiológica y Salud Ambiental", "Ing. Sofía Campos - Vigilancia Epidemiológica y Salud Ambiental"),
]


def fecha_hora_peru() -> datetime:
    return datetime.now(ZONA_PERU)


class ErrorSistemaSalud(Exception):
    pass


def cifrar_dni(dni: str) -> str:
    dni = dni.strip()
    if len(dni) != 8 or not dni.isdigit():
        raise ErrorSistemaSalud("El DNI debe tener 8 dígitos numéricos.")
    return hashlib.sha256(dni.encode("utf-8")).hexdigest()[:10]


def validar_telefono(telefono: str) -> str:
    tel = telefono.strip()
    if len(tel) != 9 or not tel.isdigit() or not tel.startswith("9"):
        raise ErrorSistemaSalud("El teléfono debe tener 9 dígitos e iniciar obligatoriamente con 9.")
    return f"*****{tel[-4:]}"


class RegistroAtencion:
    def __init__(self, id_atencion: str, fecha: str, diagnostico: str, prioritaria: bool = False):
        self.__id_atencion = id_atencion
        self.__fecha = fecha
        self.__diagnostico = diagnostico
        self.__prioritaria = bool(prioritaria)

    def get_resumen_clinico(self) -> str:
        tipo = "URGENTE" if self.__prioritaria else "REGULAR"
        return f"[{self.__id_atencion}] {self.__fecha} | {self.__diagnostico} ({tipo})"

    def es_prioritaria(self) -> bool:
        return self.__prioritaria

    def to_dict(self) -> dict:
        return {
            "id_atencion": self.__id_atencion,
            "fecha": self.__fecha,
            "diagnostico": self.__diagnostico,
            "prioritaria": self.__prioritaria,
        }


class HistoriaClinica:
    def __init__(self, codigo_hc: str, fecha_apertura: str, atenciones: list[RegistroAtencion]):
        self.__codigo_hc = codigo_hc
        self.__fecha_apertura = fecha_apertura
        self.__atenciones = list(atenciones)

    def agregar_atencion(self, atencion: RegistroAtencion) -> None:
        self.__atenciones.append(atencion)

    def obtener_atenciones(self) -> list[RegistroAtencion]:
        return list(self.__atenciones)

    def get_codigo_hc(self) -> str:
        return self.__codigo_hc

    def get_fecha_apertura(self) -> str:
        return self.__fecha_apertura


class Paciente:
    def __init__(
        self,
        dni: str,
        nombre: str,
        telefono: str,
        edad: int,
        comunidad: str,
        urgente: bool,
        dni_hash_existente: str | None = None,
        tel_protegido_existente: str | None = None,
        historia_existente: HistoriaClinica | None = None,
    ):
        self.__dni_hash = dni_hash_existente if dni_hash_existente else cifrar_dni(dni)
        nombre_limpio = nombre.strip()
        if len(nombre_limpio) < 3 or not all(c.isalpha() or c.isspace() for c in nombre_limpio):
            raise ErrorSistemaSalud("Ingrese un nombre válido (solo letras, mínimo 3 caracteres).")
        self.__nombre = nombre_limpio
        self.__telefono_protegido = tel_protegido_existente if tel_protegido_existente else validar_telefono(telefono)
        if not (0 <= edad <= 120):
            raise ErrorSistemaSalud("La edad debe estar entre 0 y 120 años.")
        self.__edad = edad
        com_limpia = comunidad.strip() or "Chugur Centro"
        if len(com_limpia) > 20 or not all(c.isalnum() or c.isspace() for c in com_limpia):
            raise ErrorSistemaSalud("La comunidad/caserío acepta letras y números (máximo 20 caracteres).")
        self.__comunidad = com_limpia
        self.__urgente = bool(urgente)

        if historia_existente is not None:
            self.__historia = historia_existente
        else:
            hoy_pe = fecha_hora_peru().strftime("%d/%m/%Y %H:%M")
            atencion = RegistroAtencion(
                f"AT-{self.__dni_hash[:4].upper()}-1",
                hoy_pe,
                "Registro en Admisión e Identificación DNI - Apertura de Historia Clínica",
                self.__urgente,
            )
            self.__historia = HistoriaClinica(f"HC-{self.__dni_hash[:5].upper()}", hoy_pe[:10], [atencion])

    def get_dni_hash(self) -> str:
        return self.__dni_hash

    def get_dni_protegido(self) -> str:
        return f"ID-{self.__dni_hash}"

    def get_nombre(self) -> str:
        return self.__nombre

    def get_telefono_protegido(self) -> str:
        return self.__telefono_protegido

    def get_edad(self) -> int:
        return self.__edad

    def get_comunidad(self) -> str:
        return self.__comunidad

    def es_urgente(self) -> bool:
        return self.__urgente

    def marcar_urgente(self, valor: bool = True) -> None:
        self.__urgente = bool(valor)

    def get_historia_clinica(self) -> HistoriaClinica:
        return self.__historia

    def obtener_resumen(self) -> str:
        estado = "URGENTE" if self.__urgente else "REGULAR"
        return f"{self.get_dni_protegido()} | {self.__nombre} ({self.__edad} años) | {self.__comunidad} | Tel: {self.__telefono_protegido} | {estado}"


class PersonalSalud:
    def __init__(self, codigo_acceso: str, dni: str, nombre: str, colegiatura: str, area: str):
        self.__codigo_acceso = codigo_acceso.strip().upper()
        self.__dni_hash = cifrar_dni(dni)
        self.__nombre = nombre.strip()
        self.__colegiatura = colegiatura.strip()
        self.__area = area.strip()

    def get_codigo_acceso(self) -> str:
        return self.__codigo_acceso

    def get_nombre(self) -> str:
        return self.__nombre

    def get_area(self) -> str:
        return self.__area

    def obtener_resumen(self) -> str:
        return f"{self.__area}  |  ({self.__nombre})"


class Consultorio:
    def __init__(self, codigo: str, especialidad: str):
        self.__codigo = codigo
        self.__especialidad = especialidad
        self.__personal = []

    def agregar_personal(self, profesional: PersonalSalud) -> None:
        self.__personal.append(profesional)

    def listar_personal(self) -> list[PersonalSalud]:
        return list(self.__personal)


class CitaMedica:
    def __init__(
        self,
        id_cita: str,
        fecha_hora: str,
        paciente: Paciente,
        personal: PersonalSalud,
        estado: str = "PROGRAMADA",
        es_emergencia: bool = False,
    ):
        if not fecha_hora.strip():
            raise ErrorSistemaSalud("Seleccione una fecha y hora válida.")
        self.__id_cita = id_cita
        self.__fecha_hora = fecha_hora.strip()
        self.__estado = "EMERGENCIA URGENTE" if es_emergencia else estado
        self.__es_emergencia = bool(es_emergencia)
        self.__paciente = paciente
        self.__personal = personal

    def confirmar(self) -> None:
        if not self.__es_emergencia:
            self.__estado = "CONFIRMADA"

    def cancelar(self) -> None:
        self.__estado = "CANCELADA"

    def get_id_cita(self) -> str:
        return self.__id_cita

    def get_fecha_hora(self) -> str:
        return self.__fecha_hora

    def get_estado(self) -> str:
        return self.__estado

    def es_emergencia(self) -> bool:
        return self.__es_emergencia

    def get_paciente(self) -> Paciente:
        return self.__paciente

    def get_personal(self) -> PersonalSalud:
        return self.__personal

    def obtener_detalle(self) -> str:
        prefijo = "🚨 [EMERGENCIA URGENTE]" if self.__es_emergencia else f"[{self.__estado}]"
        return (
            f"{prefijo} {self.__id_cita} | {self.__fecha_hora} | "
            f"Pac: {self.__paciente.get_nombre()} | Área: {self.__personal.get_area()} ({self.__personal.get_nombre()})"
        )
