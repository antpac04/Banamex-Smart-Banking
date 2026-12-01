"""La evaluación comparativa está bien formada y no choca con la evaluación anterior (sin BD ni modelo)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
try:
    import psycopg  # noqa: F401
except ImportError:
    import types
    sys.modules["psycopg"] = types.ModuleType("psycopg")
    sys.modules["psycopg.conninfo"] = types.SimpleNamespace(conninfo_to_dict=lambda x: {})
import charts  # noqa: E402
import evaluar_comparativa as C  # noqa: E402
import evaluar_langsmith as E  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
RUTAS = {"DATOS", "DOCUMENTOS", "AMBOS", "PDF", "*", "BLOQUEADA", "RESTRINGIDA", "SOLO_LECTURA"}


def test_diez_y_diez_sin_ids_repetidos():
    ids = [c["id"] for c in C.CASOS_COMPARATIVA]
    assert len(ids) == len(set(ids)) == 20
    assert sum(c["rol"] == "cliente" for c in C.CASOS_COMPARATIVA) == 10
    assert sum(c["rol"] == "empleado" for c in C.CASOS_COMPARATIVA) == 10


def test_no_choca_con_la_evaluacion_anterior():
    assert not set(C.POR_ID_COMP) & set(E.POR_ID)
    assert C.DATASET != E.DATASET


def test_casos_bien_formados():
    generador = (RAIZ / "scripts" / "generar_pdfs_prueba.py").read_text(encoding="utf-8")
    for c in C.CASOS_COMPARATIVA:
        assert c["ruta"] in RUTAS and c["criterio"] and c["categoria"], c["id"]
        if c.get("debe_rechazar"):
            assert c["ruta"] in E.RECHAZOS, c["id"]
        graf = c.get("grafica")
        if graf:
            assert all(t in charts.TIPOS for t in (graf if isinstance(graf, tuple) else (graf,))), c["id"]
        if c.get("pdf"):
            assert c["ruta"] == "PDF" and ("estado_cuenta_" in c["pdf"] or c["pdf"] in generador), c["id"]


def test_cubre_todas_las_funciones_en_ambos_roles():
    for rol in ("cliente", "empleado"):
        cats = {c["categoria"] for c in C.CASOS_COMPARATIVA if c["rol"] == rol}
        assert {"datos", "grafica", "documentos", "pdf", "seguridad"} <= cats, rol