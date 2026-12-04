# ============================================================================
# MÓDULO: test_sistema_rural.py
# Descripción: Pruebas unitarias automatizadas para SistemaRural-PE (v6)
# ============================================================================
import os
import unittest
from modelo import (
    Paciente,
    PersonalSalud,
    CitaMedica,
    ErrorSistemaSalud,
    cifrar_dni,
    validar_telefono,
)
from repositorio import RepositorioClinico
from servicios_funcionales import (
    filtrar_urgencias_adultos_mayores,
    buscar_pacientes_por_texto,
    generar_reporte_anonimizado,
    calcular_total_urgencias,
)


class TestSistemaRuralPE(unittest.TestCase):
    def setUp(self):
        self.archivo_test = "test_datos_santa_rosa.json"
        if os.path.exists(self.archivo_test):
            os.remove(self.archivo_test)
        self.repo = RepositorioClinico(self.archivo_test)

    def tearDown(self):
        if os.path.exists(self.archivo_test):
            os.remove(self.archivo_test)

    def test_proteccion_datos_ley_29733(self):
        dni_hash = cifrar_dni("12345678")
        self.assertEqual(len(dni_hash), 10)
        self.assertNotIn("12345678", dni_hash)

        tel_mask = validar_telefono("987654321")
        self.assertEqual(tel_mask, "*****4321")

        with self.assertRaises(ErrorSistemaSalud):
            cifrar_dni("1234")
        with self.assertRaises(ErrorSistemaSalud):
            validar_telefono("887654321")

    def test_unicidad_dni_y_persistencia_json(self):
        p1 = Paciente("45678912", "María Quispe", "987654321", 65, "El Tambo", True)
        self.repo.registrar_paciente(p1)

        with self.assertRaises(ErrorSistemaSalud):
            p_dup = Paciente("45678912", "Otra Persona", "912345678", 30, "Chugur", False)
            self.repo.registrar_paciente(p_dup)

        repo_nuevo = RepositorioClinico(self.archivo_test)
        self.assertTrue(repo_nuevo.cargar_desde_disco())
        self.assertEqual(len(repo_nuevo.listar_pacientes()), 1)
        self.assertEqual(repo_nuevo.listar_pacientes()[0].get_nombre(), "María Quispe")

    def test_emergencia_urgente_pase_directo(self):
        p_reg = Paciente("11111111", "Juan Pérez", "911111111", 28, "Chugur", False)
        p_emg = Paciente("22222222", "Rosa Díaz", "922222222", 70, "Perlamayo", False)
        med = PersonalSalud("MED-02", "33333333", "Dr. Carlos Mendoza", "COL-1002", "Medicina General")
        urg = PersonalSalud("URG-08", "44444444", "Equipo de Guardia", "COL-1008", "Tópico y Urgencias Básicas")

        self.repo.registrar_paciente(p_reg)
        self.repo.registrar_paciente(p_emg)
        self.repo.registrar_personal(med)
        self.repo.registrar_personal(urg)

        self.repo.agendar_cita("HOY - 09:00", p_reg, med)
        cita_emg = self.repo.agendar_cita("AHORA MISMO", p_emg, urg, es_emergencia=True, motivo_emergencia="Fiebre alta")

        citas = self.repo.listar_citas()
        self.assertEqual(citas[0].get_id_cita(), cita_emg.get_id_cita())
        self.assertTrue(citas[0].es_emergencia())
        self.assertTrue(p_emg.es_urgente())

    def test_servicios_funcionales_puros(self):
        p1 = Paciente("10000001", "Elena Silva", "987000001", 72, "El Tambo", True)
        p2 = Paciente("10000002", "Luis Torres", "987000002", 40, "Chugur", True)
        p3 = Paciente("10000003", "Ana Gómez", "987000003", 65, "Perlamayo", False)
        lista = [p1, p2, p3]

        self.assertEqual(calcular_total_urgencias(lista), 2)
        mayores_urg = filtrar_urgencias_adultos_mayores(lista)
        self.assertEqual(len(mayores_urg), 1)
        self.assertEqual(mayores_urg[0].get_nombre(), "Elena Silva")

        busqueda = buscar_pacientes_por_texto(lista, "perlamayo")
        self.assertEqual(len(busqueda), 1)

        reporte = generar_reporte_anonimizado(lista)
        self.assertEqual(len(reporte), 3)
        self.assertIn("ID-", reporte[0])


if __name__ == "__main__":
    unittest.main()
