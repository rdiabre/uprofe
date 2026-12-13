# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError


class PrestamoEquipo(models.Model):
    _name = "uprofe.prestamo.equipo"
    _description = "Préstamos de equipos UPO"
    _order = "dFecha_prestamo desc"

    name = fields.Char(string="Código prestamo", required=True)

    equipo_id = fields.Many2one(
        "maintenance.equipment",
        string="Equipo",
        required=True,
        ondelete="restrict",
        domain=[("sTipo_objeto", "=", "equipo")],
    )

    alumno_id = fields.Many2one(
        "uprofe.alumno", string="Alumno", required=True, ondelete="restrict"
    )

    dFecha_prestamo = fields.Date(
        string="Fecha de préstamo", required=True, default=fields.Date.context_today
    )

    dFecha_devolucion = fields.Date(string="Fecha de devolución")

    _sql_constraints = [
        (
            "codigo_prestamo_unique",
            "UNIQUE(name)",
            "El código del préstamo ya existe.",
        )
    ]

    def action_registrar_devolucion(self):
        for record in self:

            if record.dFecha_devolucion:
                raise UserError("Este préstamo ya tiene registrada su devolución.")

            hoy = fields.Date.context_today(record)

            if hoy < record.dFecha_prestamo:
                raise UserError(
                    "No se puede devolver un equipo antes de "
                    "la fecha prevista para su préstamo."
                )

            record.write({"dFecha_devolucion": hoy})

    @api.constrains("name")
    def _check_codigo_prestamo(self):
        for record in self:
            if not record.name or not record.name.strip():
                raise ValidationError("El código de prestamo no puede estar vacío.")

    @api.constrains("equipo_id")
    def _check_equipo(self):
        for record in self:
            if record.equipo_id.sTipo_objeto != "equipo":
                raise ValidationError("Solo se pueden realizar préstamos de equipos.")

            if record.equipo_id.state in ("averiado", "desaparecido"):
                raise ValidationError(
                    "No se puede prestar un equipo averiado o desaparecido."
                )

    @api.constrains("dFecha_prestamo", "dFecha_devolucion")
    def _check_fechas(self):
        for record in self:
            if (
                record.dFecha_devolucion
                and record.dFecha_devolucion < record.dFecha_prestamo
            ):
                raise ValidationError(
                    "La fecha de devolución no puede ser anterior "
                    "a la fecha del préstamo."
                )

    @api.constrains("equipo_id", "dFecha_devolucion")
    def _check_prestamo_activo(self):
        for record in self:

            # Solo comprobamos los préstamos que todavía no se han devuelto.
            if record.dFecha_devolucion:
                continue

            otro_prestamo = self.search(
                [
                    ("id", "!=", record.id),
                    ("equipo_id", "=", record.equipo_id.id),
                    ("dFecha_devolucion", "=", False),
                ],
                limit=1,
            )

            if otro_prestamo:
                raise ValidationError(
                    "Este equipo ya tiene un préstamo activo. "
                    "Debe registrarse primero su devolución."
                )
