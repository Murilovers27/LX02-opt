import sys
from pathlib import Path

from PySide6.QtCore import QLibraryInfo, QLocale, Qt, QTranslator
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from lx02coleta.config import APP_NAME
from lx02coleta.controllers.app_controller import AppController
from lx02coleta.views.main_window import MainWindow
from lx02coleta.views.theme import STYLE


def asset(name: str) -> Path:
    """Caminho de um arquivo em lx02coleta/assets (também dentro do .exe do PyInstaller)."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / "lx02coleta" / "assets" / name


def create_app() -> QApplication:
    if sys.platform == "win32":  # barra de tarefas mostra o ícone do app, não o do Python
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("LX02.Coleta")
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(QIcon(str(asset("app.ico"))))
    app.setStyle("Fusion")  # aparência igual em qualquer Windows
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)  # mantém claro mesmo com o Windows no modo escuro
    app.setStyleSheet(STYLE)
    translator = QTranslator(app)  # textos padrão do Qt (diálogos, menus) em português
    locale = QLocale(QLocale.Language.Portuguese, QLocale.Country.Brazil)
    if translator.load(locale, "qtbase", "_", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(translator)
    return app


def main() -> None:
    app = create_app()
    window = MainWindow(AppController())
    window.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
