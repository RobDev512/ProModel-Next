"""Fallos encontrados al usar la app al azar antes de v1.0.0."""
from pathlib import Path

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

from src.promodel_next.io.project_file import load_project
from src.promodel_next.ui.textos import contar
from test_motor03 import window


def test_empty_name_does_not_block_saving(window, tmp_path):
    before, field = window.project.nombre, window.overview.name
    field.selectAll()
    QTest.keyClicks(field, " ")
    assert window.project.nombre == before
    assert window.write_project(tmp_path/"m.pmnext")
    field.editingFinished.emit()
    assert field.text() == before
    field.selectAll()
    QTest.keyClicks(field, "Taller")
    assert window.project.nombre == "Taller" and window.autosave()


def test_network_scale_has_a_limit(window, monkeypatch):
    warned = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: warned.append(a[2]))
    page = window.networks
    page.add()
    page.scale.setText("99999999999")
    page.rescale()
    assert warned and "hasta 10,000" in warned[0] and page.red["escala"] == 1 and page.scale.text() == "1"
    window.project.validar_estructura()


def test_counts_agree_in_number(window):
    assert contar(1, "registro", "registros") == "1 registro" and contar(0, "registro", "registros") == "0 registros"
    window.run_simulation()
    assert "1 réplica " in window.results.caption.text()


def test_indicators_are_never_cut(window):
    """En una pantalla de 1280 × 720 el resumen se desplaza y el cuadro se ve completo."""
    window.run_simulation()
    report = window.results.report
    window.resize(1194, 672)
    window.show()
    QApplication.processEvents()
    report.setFixedHeight(260)
    QApplication.processEvents()
    assert report.widget().height() > report.viewport().height() and report.verticalScrollBar().maximum() > 0
    assert report.table.geometry().bottom() < report.kpi.height()


def test_examples_do_not_use_internal_names():
    for path in sorted((Path(__file__).resolve().parents[1]/"examples").glob("*.pmnext")):
        assert "Motor 1" not in load_project(path).descripcion, path.name
