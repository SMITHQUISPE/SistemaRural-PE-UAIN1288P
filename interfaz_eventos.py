# ============================================================================
# MÓDULO: interfaz_eventos.py
# Descripción: Interfaz Tkinter limpia a PANTALLA COMPLETA con:
#              - Validación en tiempo real en los 5 campos de Admisión
#              - Las 11 áreas del establecimiento rural en Personal que atiende
#              - Botón rojo prioritario de EMERGENCIA URGENTE (sin cola)
#              - Buscador de pacientes y Fecha/Hora oficial del Perú (UTC-5)
#              - Historia Clínica editable en vivo con persistencia JSON
# ============================================================================
from __future__ import annotations
from datetime import timedelta
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from modelo import Paciente, ErrorSistemaSalud, fecha_hora_peru
from repositorio import RepositorioClinico
from servicios_funcionales import (
    filtrar_urgencias_adultos_mayores,
    buscar_pacientes_por_texto,
    generar_reporte_anonimizado,
    calcular_total_urgencias,
)

DIAS_ES = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
MESES_ES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def generar_opciones_fechas_peru(dias_adelante: int = 14) -> list[str]:
    ahora = fecha_hora_peru()
    opciones = []
    for i in range(dias_adelante + 1):
        dia_dt = ahora + timedelta(days=i)
        nom_dia = DIAS_ES[dia_dt.weekday()]
        nom_mes = MESES_ES[dia_dt.month - 1]
        etiqueta = "HOY" if i == 0 else ("MAÑANA" if i == 1 else f"En {i} días")
        opciones.append(f"{etiqueta} - {nom_dia} {dia_dt.day:02d}/{nom_mes}/{dia_dt.year}")
    return opciones


def generar_opciones_horas() -> list[str]:
    horas = []
    for h in range(7, 19):
        horas.append(f"{h:02d}:00")
        horas.append(f"{h:02d}:30")
    horas.append("19:00")
    return horas


class AplicacionSistemaRural:
    def __init__(self, root: tk.Tk, repo: RepositorioClinico):
        self.repo = repo
        self.root = root
        self.root.title("SistemaRural-PE | Puesto de Salud Santa Rosa (Chugur, Cajamarca)")
        self.root.configure(bg="#F1F5F9")

        try:
            self.root.state("zoomed")
        except Exception:
            w = self.root.winfo_screenwidth()
            h = self.root.winfo_screenheight()
            self.root.geometry(f"{w}x{h}+0+0")

        self.pacientes_filtrados: list[Paciente] = []

        # --- BARRA SUPERIOR CON RELOJ OFICIAL DE PERÚ ---
        top_bar = tk.Frame(root, bg="#1B365D", pady=8, padx=18)
        top_bar.pack(fill="x")

        tk.Label(
            top_bar,
            text="SistemaRural-PE — Puesto de Salud Rural “Santa Rosa” (Chugur, Cajamarca)",
            bg="#1B365D",
            fg="white",
            font=("Segoe UI", 12, "bold"),
        ).pack(side="left")

        self.lbl_reloj_peru = tk.Label(
            top_bar,
            text="",
            bg="#0F4C81",
            fg="#E0F2FE",
            font=("Consolas", 10, "bold"),
            padx=12,
            pady=4,
        )
        self.lbl_reloj_peru.pack(side="right")
        self._actualizar_reloj_peru()

        # --- CONTENEDOR PRINCIPAL DE 3 COLUMNAS ---
        cuerpo = tk.Frame(root, bg="#F1F5F9", padx=14, pady=10)
        cuerpo.pack(fill="both", expand=True)

        # ======================================================================
        # COLUMNA 1: ADMISIÓN / REGISTRO DE PACIENTE + EMERGENCIA URGENTE
        # ======================================================================
        col1 = tk.LabelFrame(
            cuerpo,
            text=" 1. Admisión de Paciente ",
            bg="#F1F5F9",
            fg="#1B365D",
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=8,
            width=310,
        )
        col1.pack(side="left", fill="y", padx=(0, 8))
        col1.pack_propagate(False)

        # Registrar validaciones en tiempo real
        vcmd_dni = (self.root.register(self._validar_dni_input), "%P")
        vcmd_nombre = (self.root.register(self._validar_nombre_input), "%P")
        vcmd_tel = (self.root.register(self._validar_tel_input), "%P")
        vcmd_edad = (self.root.register(self._validar_edad_input), "%P")
        vcmd_comunidad = (self.root.register(self._validar_comunidad_input), "%P")

        self.ent_dni = self._campo(col1, "DNI (8 dígitos):", vcmd_dni)
        self.ent_nombre = self._campo(col1, "Nombre Completo (solo letras):", vcmd_nombre)
        self.ent_tel = self._campo(col1, "Celular (9 dígitos, inicia con 9):", vcmd_tel)
        self.ent_edad = self._campo(col1, "Edad (máx. 3 dígitos):", vcmd_edad)
        self.ent_comunidad = self._campo(col1, "Comunidad / Caserío (máx. 20 car.):", vcmd_comunidad)

        self.var_urgente = tk.BooleanVar()
        tk.Checkbutton(
            col1,
            text="Marcar como Atención Prioritaria",
            variable=self.var_urgente,
            bg="#F1F5F9",
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=8)

        tk.Button(
            col1,
            text="Guardar Paciente",
            command=self.guardar_paciente,
            bg="#065F46",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            pady=8,
            cursor="hand2",
        ).pack(fill="x", pady=(0, 8))

        tk.Button(
            col1,
            text="🚨 EMERGENCIA URGENTE (Pase Directo)",
            command=self.registrar_emergencia_urgente,
            bg="#DC2626",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            pady=9,
            cursor="hand2",
        ).pack(fill="x", pady=(0, 8))

        tk.Button(
            col1,
            text="Reporte Urgencias >= 60 años",
            command=self.ver_reporte,
            bg="#0F4C81",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            pady=8,
            cursor="hand2",
        ).pack(fill="x")

        # ======================================================================
        # COLUMNA 2: GESTIÓN DE CITAS Y ÁREAS DE ATENCIÓN
        # ======================================================================
        col2 = tk.LabelFrame(
            cuerpo,
            text=" 2. Citas y Áreas de Atención del Establecimiento ",
            bg="#F1F5F9",
            fg="#1B365D",
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=8,
        )
        col2.pack(side="left", fill="both", expand=True, padx=(0, 8))

        tk.Label(
            col2,
            text="Buscar Paciente (nombre, ID o comunidad):",
            bg="#F1F5F9",
            fg="#0F4C81",
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w")

        frame_busq = tk.Frame(col2, bg="#F1F5F9")
        frame_busq.pack(fill="x", pady=(2, 6))

        self.var_busqueda = tk.StringVar()
        self.var_busqueda.trace_add("write", lambda *_: self._filtrar_pacientes())
        self.ent_buscar = tk.Entry(
            frame_busq,
            textvariable=self.var_busqueda,
            font=("Consolas", 10),
            bg="#FFFBEB",
            relief="solid",
            bd=1,
        )
        self.ent_buscar.pack(side="left", fill="x", expand=True, ipady=3)

        tk.Button(
            frame_busq,
            text="Limpiar",
            command=lambda: self.var_busqueda.set(""),
            bg="#64748B",
            fg="white",
            font=("Segoe UI", 8, "bold"),
            relief="flat",
            padx=8,
            pady=4,
            cursor="hand2",
        ).pack(side="right", padx=(5, 0))

        tk.Label(col2, text="Paciente Seleccionado:", bg="#F1F5F9", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.cb_paciente = ttk.Combobox(col2, state="readonly", font=("Consolas", 9))
        self.cb_paciente.pack(fill="x", pady=(2, 6))
        self.cb_paciente.bind("<<ComboboxSelected>>", lambda *_: self._cargar_historial_paciente())

        tk.Label(col2, text="Área / Personal que Atiende (11 Servicios del Puesto):", bg="#F1F5F9", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.cb_personal = ttk.Combobox(col2, state="readonly", font=("Consolas", 9))
        self.cb_personal.pack(fill="x", pady=(2, 6))

        frame_dt = tk.Frame(col2, bg="#F1F5F9")
        frame_dt.pack(fill="x", pady=(0, 6))

        f_dia = tk.Frame(frame_dt, bg="#F1F5F9")
        f_dia.pack(side="left", fill="x", expand=True, padx=(0, 6))
        tk.Label(f_dia, text="Día de Cita (Perú):", bg="#F1F5F9", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.cb_dia = ttk.Combobox(f_dia, state="readonly", font=("Consolas", 9), values=generar_opciones_fechas_peru(14))
        self.cb_dia.pack(fill="x", pady=2)
        self.cb_dia.current(0)

        f_hora = tk.Frame(frame_dt, bg="#F1F5F9", width=130)
        f_hora.pack(side="right", fill="y")
        tk.Label(f_hora, text="Hora:", bg="#F1F5F9", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.cb_hora = ttk.Combobox(f_hora, state="readonly", font=("Consolas", 9), values=generar_opciones_horas(), width=11)
        self.cb_hora.pack(fill="x", pady=2)
        self._seleccionar_proxima_hora_peru()

        botones = tk.Frame(col2, bg="#F1F5F9")
        botones.pack(fill="x", pady=8)
        tk.Button(
            botones,
            text="Agendar Cita",
            command=self.agendar_cita,
            bg="#1E3A8A",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            pady=7,
            cursor="hand2",
        ).pack(side="left", expand=True, fill="x", padx=(0, 3))
        tk.Button(
            botones,
            text="Confirmar",
            command=self.confirmar_cita,
            bg="#047857",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            pady=7,
            cursor="hand2",
        ).pack(side="left", expand=True, fill="x", padx=3)
        tk.Button(
            botones,
            text="Cancelar",
            command=self.cancelar_cita,
            bg="#64748B",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            pady=7,
            cursor="hand2",
        ).pack(side="left", expand=True, fill="x", padx=3)
        tk.Button(
            botones,
            text="🚨 Emergencia Ya",
            command=self.registrar_emergencia_urgente,
            bg="#DC2626",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            pady=7,
            cursor="hand2",
        ).pack(side="right", expand=True, fill="x", padx=(3, 0))

        tk.Label(
            col2,
            text="Lista de Citas y Emergencias (Rojo = Emergencia | Verde = Confirmada | Amarillo = Programada):",
            bg="#F1F5F9",
            fg="#1B365D",
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", pady=(2, 3))

        frame_lista = tk.Frame(col2, bg="white", bd=1, relief="solid")
        frame_lista.pack(fill="both", expand=True)

        scroll_y = tk.Scrollbar(frame_lista, orient="vertical")
        scroll_x = tk.Scrollbar(frame_lista, orient="horizontal")
        self.lista_citas = tk.Listbox(
            frame_lista,
            font=("Consolas", 9),
            bg="white",
            selectbackground="#DBEAFE",
            selectforeground="#1E3A8A",
            relief="flat",
            yscrollcommand=scroll_y.set,
            xscrollcommand=scroll_x.set,
        )
        scroll_y.config(command=self.lista_citas.yview)
        scroll_x.config(command=self.lista_citas.xview)
        scroll_y.pack(side="right", fill="y")
        scroll_x.pack(side="bottom", fill="x")
        self.lista_citas.pack(side="left", fill="both", expand=True)

        # ======================================================================
        # COLUMNA 3: HISTORIA CLÍNICA Y MOVIMIENTOS EN VIVO
        # ======================================================================
        col3 = tk.LabelFrame(
            cuerpo,
            text=" 3. Historia Clínica y Registro de Consulta ",
            bg="#F1F5F9",
            fg="#1B365D",
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=8,
            width=370,
        )
        col3.pack(side="right", fill="y")
        col3.pack_propagate(False)

        self.lbl_hc_titulo = tk.Label(
            col3,
            text="Seleccione un paciente para ver su Historia Clínica",
            bg="#E2E8F0",
            fg="#1B365D",
            font=("Segoe UI", 9, "bold"),
            pady=6,
            padx=8,
            justify="left",
        )
        self.lbl_hc_titulo.pack(fill="x", pady=(0, 8))

        tk.Label(
            col3,
            text="Anotar Signos Vitales (Triaje) o Diagnóstico Médico:",
            bg="#F1F5F9",
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w")
        self.ent_diagnostico = tk.Entry(col3, font=("Consolas", 9), relief="solid", bd=1)
        self.ent_diagnostico.pack(fill="x", ipady=4, pady=(2, 6))

        tk.Button(
            col3,
            text="+ Guardar en Historia Clínica",
            command=self.agregar_atencion_hc,
            bg="#0F4C81",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            pady=6,
            cursor="hand2",
        ).pack(fill="x", pady=(0, 8))

        tk.Label(
            col3,
            text="Historial Cronológico del Paciente (se guarda en JSON):",
            bg="#F1F5F9",
            fg="#1B365D",
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=(0, 3))

        frame_hc = tk.Frame(col3, bg="white", bd=1, relief="solid")
        frame_hc.pack(fill="both", expand=True)

        hc_scroll_y = tk.Scrollbar(frame_hc, orient="vertical")
        hc_scroll_x = tk.Scrollbar(frame_hc, orient="horizontal")
        self.lista_historial = tk.Listbox(
            frame_hc,
            font=("Consolas", 8),
            bg="#F8FAFC",
            fg="#0F172A",
            relief="flat",
            yscrollcommand=hc_scroll_y.set,
            xscrollcommand=hc_scroll_x.set,
        )
        hc_scroll_y.config(command=self.lista_historial.yview)
        hc_scroll_x.config(command=self.lista_historial.xview)
        hc_scroll_y.pack(side="right", fill="y")
        hc_scroll_x.pack(side="bottom", fill="x")
        self.lista_historial.pack(side="left", fill="both", expand=True)

        self.lbl_estado = tk.Label(
            root,
            text="Sistema listo (Hora Oficial Perú UTC-5) — 11 áreas activas y módulo de Emergencia Urgente habilitado.",
            bg="#E2E8F0",
            fg="#1B365D",
            font=("Consolas", 9, "bold"),
            pady=7,
        )
        self.lbl_estado.pack(fill="x", padx=14, pady=(0, 8))

        self.actualizar_vista()

    # ==========================================================================
    # MÉTODOS DE VALIDACIÓN DE ENTRADA EN TIEMPO REAL
    # ==========================================================================
    def _validar_dni_input(self, nuevo_texto: str) -> bool:
        if nuevo_texto == "":
            return True
        return nuevo_texto.isdigit() and len(nuevo_texto) <= 8

    def _validar_nombre_input(self, nuevo_texto: str) -> bool:
        if nuevo_texto == "":
            return True
        # Permite solo letras (incluyendo tildes y ñ) y espacios
        return all(c.isalpha() or c.isspace() for c in nuevo_texto)

    def _validar_tel_input(self, nuevo_texto: str) -> bool:
        if nuevo_texto == "":
            return True
        return nuevo_texto.isdigit() and nuevo_texto.startswith("9") and len(nuevo_texto) <= 9

    def _validar_edad_input(self, nuevo_texto: str) -> bool:
        if nuevo_texto == "":
            return True
        return nuevo_texto.isdigit() and len(nuevo_texto) <= 3

    def _validar_comunidad_input(self, nuevo_texto: str) -> bool:
        if nuevo_texto == "":
            return True
        # Permite letras, números y espacios, con máximo 20 caracteres
        return all(c.isalnum() or c.isspace() for c in nuevo_texto) and len(nuevo_texto) <= 20

    def _actualizar_reloj_peru(self):
        ahora = fecha_hora_peru()
        dia_nom = DIAS_ES[ahora.weekday()]
        self.lbl_reloj_peru.configure(
            text=f"PERÚ (UTC-5): {dia_nom} {ahora.strftime('%d/%m/%Y %H:%M:%S')}"
        )
        self.root.after(1000, self._actualizar_reloj_peru)

    def _seleccionar_proxima_hora_peru(self):
        ahora = fecha_hora_peru()
        horas = generar_opciones_horas()
        actual_str = f"{ahora.hour:02d}:{'30' if ahora.minute >= 30 else '00'}"
        if actual_str in horas:
            self.cb_hora.current(horas.index(actual_str))
        else:
            self.cb_hora.current(2)

    def _campo(self, parent, texto, vcmd=None):
        tk.Label(parent, text=texto, bg="#F1F5F9", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(3, 1))
        if vcmd:
            entry = tk.Entry(parent, font=("Consolas", 9), relief="solid", bd=1, validate="key", validatecommand=vcmd)
        else:
            entry = tk.Entry(parent, font=("Consolas", 9), relief="solid", bd=1)
        entry.pack(fill="x", ipady=3)
        return entry

    def _filtrar_pacientes(self):
        texto = self.var_busqueda.get()
        self.pacientes_filtrados = buscar_pacientes_por_texto(self.repo.listar_pacientes(), texto)
        self.cb_paciente["values"] = [
            f"{p.get_dni_protegido()} - {p.get_nombre()} ({p.get_comunidad()})"
            for p in self.pacientes_filtrados
        ]
        if self.pacientes_filtrados:
            self.cb_paciente.current(0)
            self._cargar_historial_paciente()
        else:
            self.cb_paciente.set("Sin coincidencias")
            self.lista_historial.delete(0, tk.END)

    def _paciente_actual(self) -> Paciente | None:
        idx = self.cb_paciente.current()
        if idx < 0 or idx >= len(self.pacientes_filtrados):
            return None
        return self.pacientes_filtrados[idx]

    def _cargar_historial_paciente(self):
        pac = self._paciente_actual()
        self.lista_historial.delete(0, tk.END)
        if not pac:
            self.lbl_hc_titulo.configure(text="Ningún paciente seleccionado")
            return
        hc = pac.get_historia_clinica()
        prio = "URGENTE" if pac.es_urgente() else "REGULAR"
        titulo = f"HC: {hc.get_codigo_hc()} ({prio}) | {pac.get_nombre()} | {pac.get_edad()} años | {pac.get_comunidad()}"
        self.lbl_hc_titulo.configure(text=titulo)
        for at in hc.obtener_atenciones():
            self.lista_historial.insert(tk.END, at.get_resumen_clinico())

    def actualizar_vista(self):
        self._filtrar_pacientes()
        if self.pacientes_filtrados and not self.var_busqueda.get().strip():
            self.cb_paciente.current(len(self.pacientes_filtrados) - 1)
            self._cargar_historial_paciente()

        personal = self.repo.listar_personal()
        self.cb_personal["values"] = [p.obtener_resumen() for p in personal]
        if personal and self.cb_personal.current() < 0:
            self.cb_personal.current(1)

        self.lista_citas.delete(0, tk.END)
        for idx, c in enumerate(self.repo.listar_citas()):
            self.lista_citas.insert(tk.END, c.obtener_detalle())
            if c.es_emergencia():
                self.lista_citas.itemconfig(idx, bg="#FECACA", fg="#7F1D1D")
            elif c.get_estado() == "CONFIRMADA":
                self.lista_citas.itemconfig(idx, bg="#DCFCE7", fg="#166534")
            elif c.get_estado() == "CANCELADA":
                self.lista_citas.itemconfig(idx, bg="#E2E8F0", fg="#475569")
            else:
                self.lista_citas.itemconfig(idx, bg="#FEF9C3", fg="#854D0E")

    def mensaje(self, texto, error=False):
        bg = "#FEE2E2" if error else "#DCFCE7"
        fg = "#991B1B" if error else "#166534"
        self.lbl_estado.configure(text=texto, bg=bg, fg=fg)

    def guardar_paciente(self):
        try:
            p = Paciente(
                dni=self.ent_dni.get(),
                nombre=self.ent_nombre.get(),
                telefono=self.ent_tel.get(),
                edad=int(self.ent_edad.get().strip()),
                comunidad=self.ent_comunidad.get(),
                urgente=self.var_urgente.get(),
            )
            self.repo.registrar_paciente(p)
            self.ent_dni.delete(0, tk.END)
            self.ent_nombre.delete(0, tk.END)
            self.ent_tel.delete(0, tk.END)
            self.ent_edad.delete(0, tk.END)
            self.ent_comunidad.delete(0, tk.END)
            self.var_urgente.set(False)
            self.var_busqueda.set("")
            self.actualizar_vista()
            self.mensaje(f"Admisión completada: {p.get_nombre()} ({p.get_historia_clinica().get_codigo_hc()}).")
        except ValueError:
            self.mensaje("Error: La edad debe ser un número entero.", error=True)
        except ErrorSistemaSalud as e:
            self.mensaje(f"Error: {e}", error=True)

    def registrar_emergencia_urgente(self):
        try:
            pac = self._paciente_actual()
            if not pac:
                raise ErrorSistemaSalud("Seleccione primero un paciente (o regístrelo en Admisión).")
            motivo = simpledialog.askstring(
                "EMERGENCIA URGENTE - Atención Inmediata",
                f"Paciente: {pac.get_nombre()}\nIngrese el motivo de la emergencia (ej. Fiebre alta, herida, dificultad respiratoria):",
                parent=self.root,
            )
            if motivo is None:
                return
            area_urg = self.repo.buscar_personal_por_codigo("URG-08") or self.repo.listar_personal()[0]
            ahora_pe = f"AHORA MISMO ({fecha_hora_peru().strftime('%d/%m/%Y %H:%M')})"
            cita_emg = self.repo.agendar_cita(
                ahora_pe, pac, area_urg, es_emergencia=True, motivo_emergencia=motivo
            )
            self.actualizar_vista()
            self._cargar_historial_paciente()
            self.mensaje(
                f"🚨 EMERGENCIA {cita_emg.get_id_cita()}: {pac.get_nombre()} pasó DIRECTO a Tópico y Urgencias Básicas sin espera.",
                error=True,
            )
        except ErrorSistemaSalud as e:
            self.mensaje(f"Error: {e}", error=True)

    def agendar_cita(self):
        try:
            pac = self._paciente_actual()
            if not pac:
                raise ErrorSistemaSalud("Seleccione un paciente válido para agendar la cita.")
            per = self.repo.listar_personal()[self.cb_personal.current()]
            fecha_hora_sel = f"{self.cb_dia.get()} a las {self.cb_hora.get()}"
            cita = self.repo.agendar_cita(fecha_hora_sel, pac, per)
            self.actualizar_vista()
            self._cargar_historial_paciente()
            self.mensaje(f"Cita {cita.get_id_cita()} asignada en {per.get_area()} para {pac.get_nombre()}.")
        except ErrorSistemaSalud as e:
            self.mensaje(f"Error: {e}", error=True)

    def confirmar_cita(self):
        sel = self.lista_citas.curselection()
        if not sel:
            self.mensaje("Seleccione una cita de la lista antes de presionar Confirmar.", error=True)
            return
        cita = self.repo.cambiar_estado_cita(sel[0], "CONFIRMADA")
        self.actualizar_vista()
        self._cargar_historial_paciente()
        self.mensaje(f"Cita {cita.get_id_cita()} CONFIRMADA.")

    def cancelar_cita(self):
        sel = self.lista_citas.curselection()
        if not sel:
            self.mensaje("Seleccione una cita de la lista antes de presionar Cancelar.", error=True)
            return
        cita = self.repo.cambiar_estado_cita(sel[0], "CANCELADA")
        self.actualizar_vista()
        self._cargar_historial_paciente()
        self.mensaje(f"Cita {cita.get_id_cita()} CANCELADA.", error=True)

    def agregar_atencion_hc(self):
        try:
            pac = self._paciente_actual()
            if not pac:
                raise ErrorSistemaSalud("Seleccione un paciente para agregar una atención.")
            self.repo.agregar_consulta_clinica(pac, self.ent_diagnostico.get(), pac.es_urgente())
            self.ent_diagnostico.delete(0, tk.END)
            self._cargar_historial_paciente()
            self.mensaje(f"Registro clínico guardado en la Historia de {pac.get_nombre()}.")
        except ErrorSistemaSalud as e:
            self.mensaje(f"Error: {e}", error=True)

    def ver_reporte(self):
        pacientes = self.repo.listar_pacientes()
        total = calcular_total_urgencias(pacientes)
        mayores = filtrar_urgencias_adultos_mayores(pacientes)
        sep = chr(10)
        texto = sep.join(generar_reporte_anonimizado(mayores)) or "No hay urgencias en adultos mayores."
        messagebox.showinfo("Reporte de Urgencias", f"Total de urgencias: {total}{sep}{sep}{texto}")
