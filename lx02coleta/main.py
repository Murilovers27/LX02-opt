from lx02coleta.controllers.app_controller import AppController
from lx02coleta.views.main_window import MainWindow


def main() -> None:
    controller = AppController()
    MainWindow(controller).mainloop()


if __name__ == "__main__":
    main()
