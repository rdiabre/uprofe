from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError


class ObjetoInventariable(models.Model):
    _inherit = "maintenance.equipment"

    sTipo_objeto = fields.Selection(
        [
            ("mobiliario", "Mobiliario"),
            ("equipo", "Equipo"),
        ],
        string="Tipo de objeto",
        required=True,
    )

    state = fields.Selection(
        [
            ("nuevo", "Nuevo"),
            ("seminuevo", "Seminuevo"),
            ("desgastado", "Desgastado"),
            ("averiado", "Averiado"),
            ("desaparecido", "Desaparecido"),
        ],
        string="Estado",
        required=True,
        default="nuevo",
    )

    prestamo_ids = fields.One2many(
        "uprofe.prestamo.equipo", "equipo_id", string="Historial de préstamos"
    )

    inventario_linea_ids = fields.One2many(
        "uprofe.inventario.linea", "objeto_id", string="Historial de inventarios"
    )

    @api.ondelete(at_uninstall=False)
    def _check_eliminar_objeto(self):
        for record in self:

            if record.inventario_linea_ids:
                raise UserError(
                    "No puedes eliminar un objeto que tiene "
                    "registros en el historial de inventarios."
                )

            if record.prestamo_ids:
                raise UserError(
                    "No puedes eliminar un objeto que tiene "
                    "registros en el historial de préstamos."
                )

    @api.constrains("sTipo_objeto")
    def _check_tipo_objeto_prestamos(self):
        for record in self:
            if record.prestamo_ids and record.sTipo_objeto != "equipo":
                raise ValidationError(
                    "No puedes cambiar a mobiliario un objeto "
                    "que tiene historial de préstamos."
                )