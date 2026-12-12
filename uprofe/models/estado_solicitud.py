# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class estado_solicitud(models.Model):
    _name = 'uprofe.estado_solicitud'
    _description = 'Estados de la solicitud'
    _order = 'name asc'

    name = fields.Char(string="Nombre", size=50, required=True)
    sDescripcion = fields.Text(string="Descripción")

    @api.constrains('name')
    def _check_name_unique(self):
        for record in self:
            if record.name and self.search_count([
                ("id", "!=", record.id),
                ("name", "=ilike", record.name.strip())
            ]):
                raise ValidationError(
                    "Ya existe un estado de solicitud con este nombre."
                )

    @api.constrains('name')
    def _check_name_not_empty(self):
        for record in self:
            if len(record.name.strip()) == 0:
                raise ValidationError("El nombre del estado de solicitud no puede estar vacío.")


    solicitud_ids = fields.One2many('uprofe.solicitud', 'estado_solicitud_id', string="Solicitudes")
    iNumSolicitudes = fields.Integer(string="Número de solicitudes", compute='_compute_num_solicitudes')

    @api.depends('solicitud_ids')
    def _compute_num_solicitudes(self):
        for record in self:
            record.iNumSolicitudes = len(record.solicitud_ids)

    @api.constrains('name')
    def _check_name_longitud(self):
        for record in self:
            if record.name and len(record.name.strip()) < 3:
                raise ValidationError("El nombre del estado debe tener al menos 3 caracteres.")

    @api.constrains('name')
    def _check_name_solo_letras(self):
        for record in self:
            if record.name and not all(c.isalpha() or c.isspace() for c in record.name):
                raise ValidationError("El nombre del estado solo puede contener letras y espacios.")

    @api.constrains('sDescripcion')
    def _check_descripcion_longitud(self):
        for record in self:
            if record.sDescripcion and len(record.sDescripcion) > 500:
                raise ValidationError("La descripción no puede superar los 500 caracteres.")

    def write(self, vals):
        if vals.get('name'):
            nombre = vals['name'].strip()
            vals['name'] = nombre[:1].upper() + nombre[1:]
        if 'name' in vals:
            protegidos = self.env['uprofe.estado_solicitud']
            for xmlid in ('uprofe.estado_sol_presentada', 'uprofe.estado_sol_revision',
                          'uprofe.estado_sol_aceptada', 'uprofe.estado_sol_rechazada'):
                estado = self.env.ref(xmlid, raise_if_not_found=False)
                if estado:
                    protegidos |= estado
            for record in self & protegidos:
                if vals['name'] != record.name:
                    raise ValidationError("No se puede renombrar el estado %s porque es un estado del sistema." % record.name)
        return super().write(vals)

    def unlink(self):
        for record in self:
            if self.env['uprofe.solicitud'].search_count([('estado_solicitud_id', '=', record.id)]):
                raise ValidationError("No se puede eliminar el estado %s porque hay solicitudes que lo usan." % record.name)
        return super().unlink()

    @api.onchange('name')
    def _onchange_name(self):
        nombre = (self.name or '').strip()
        if nombre and self.search_count([('id', '!=', self._origin.id or 0), ('name', '=ilike', nombre)]):
            return {
                'warning': {
                    'title': "Nombre duplicado",
                    'message': "Ya existe un estado de solicitud con el nombre %s." % nombre,
                }
            }
