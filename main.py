"""Punto de entrada del sistema Viajes Aventura.

Uso:  python main.py
"""
from app.registro_eventos import configurar_registro
from app.vista.app_principal import AplicacionViajes


def main() -> None:
    configurar_registro()
    aplicacion = AplicacionViajes()
    aplicacion.mainloop()


if __name__ == "__main__":
    main()
