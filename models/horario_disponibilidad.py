from odoo import models, fields, api
from odoo.exceptions import ValidationError


class HorarioDisponibilidad(models.Model):
    _inherit = "resource.calendar"

    espacio_ids = fields.Many2many(
        "uprofe.espacio",
        "uprofe_espacio_horario_rel",
        "calendar_id",
        "espacio_id",
        string="Espacios"
    )

    @api.constrains("espacio_ids")
    def _check_reservas_activas(self):
        Reserva = self.env["uprofe.reserva.horario"]

        for calendario in self:
            franjas_ids = calendario.attendance_ids.ids

            if not franjas_ids:
                continue

            reservas = Reserva.search([
                ("state", "in", ["pendiente", "confirmada"]),
                ("franja_ids", "in", franjas_ids)
            ])

            for reserva in reservas:
                if calendario not in reserva.espacio_id.horario_disponibilidad_ids:
                    raise ValidationError(
                        "No puedes desvincular este horario del espacio "
                        "porque existen reservas pendientes o confirmadas "
                        "que utilizan alguna de sus franjas."
                    )