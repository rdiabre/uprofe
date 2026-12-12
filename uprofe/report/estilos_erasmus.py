# -*- coding: utf-8 -*-

from markupsafe import Markup
from odoo.tools import file_open


def cargar_css(nombre):
    """Incluye CSS local del módulo en el HTML que recibe wkhtmltopdf."""
    with file_open(f'uprofe/static/src/css/{nombre}', filter_ext=('.css',)) as archivo:
        return Markup(archivo.read())
