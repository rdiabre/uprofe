from odoo import http
from odoo.http import request


class EspaciosController(http.Controller):

    @http.route("/uprofe/espacios", type="http", auth="user", methods=["GET"])
    def listar_espacios(self, **kw):
        dominio = []

        edificio_param = (request.params.get("edificio_id") or "").strip()
        planta_param = (request.params.get("planta") or "").strip()

        edificio_actual = False
        planta_actual = ""

        if edificio_param:
            try:
                edificio_actual = int(edificio_param)
                dominio.append(("edificio_id", "=", edificio_actual))
            except ValueError:
                return request.make_response(
                    "El identificador del edificio no es válido.", status=400
                )

        if planta_param:
            try:
                planta_actual = int(planta_param)
                dominio.append(("iPlanta", "=", planta_actual))
            except ValueError:
                return request.make_response(
                    "La planta indicada no es válida.", status=400
                )

        espacios = request.env["uprofe.espacio"].search(
            dominio, order="edificio_id, iPlanta, name"
        )

        edificios = request.env["uprofe.edificio"].search([], order="name")

        return request.render(
            "uprofe.espacios_web_template",
            {
                "espacios": espacios,
                "edificios": edificios,
                "edificio_actual": edificio_actual,
                "planta_actual": planta_actual,
                "usuario": request.env.user,
            },
        )
