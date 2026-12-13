# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class estado_acuerdo(models.Model):
    _name = 'uprofe.estado_acuerdo'
    _description = 'Estados del Acuerdo'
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
                    "Ya existe un estado de acuerdo con este nombre."
                )

    @api.constrains('name')
    def _check_name_not_empty(self):
        for record in self:
            if not record.name or not record.name.strip():
                raise ValidationError(
                    "El nombre del estado de acuerdo no puede estar vacío."
                )

    acuerdo_ids = fields.One2many('uprofe.acuerdo', 'estado_acuerdo_id', string="Acuerdos")
    iNumAcuerdos = fields.Integer(string="Número de acuerdos", compute='_compute_num_usos')

    @api.depends('acuerdo_ids')
    def _compute_num_usos(self):
        for record in self:
            record.iNumAcuerdos = len(record.acuerdo_ids)

    @api.constrains('name')
    def _check_name_longitud(self):
        for record in self:
            if record.name and len(record.name.strip()) < 3:
                raise ValidationError("El nombre debe tener al menos 3 caracteres.")

    @api.constrains('name')
    def _check_name_caracteres(self):
        for record in self:
            if record.name and not all(c.isalpha() or c.isspace() or c in '+-' for c in record.name):
                raise ValidationError("El nombre solo puede contener letras, espacios, + y -.")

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
            for record in self:
                if record.acuerdo_ids and vals['name'] != record.name:
                    raise ValidationError("No se puede renombrar %s porque está en uso." % record.name)
        return super().write(vals)

    def unlink(self):
        for record in self:
            if record.acuerdo_ids:
                raise ValidationError("No se puede eliminar %s porque está en uso." % record.name)
        return super().unlink()

    @api.onchange('name')
    def _onchange_name(self):
        nombre = (self.name or '').strip()
        if nombre and self.search_count([('id', '!=', self._origin.id or 0), ('name', '=ilike', nombre)]):
            return {
                'warning': {
                    'title': "Nombre duplicado",
                    'message': "Ya existe un registro con el nombre %s." % nombre,
                }
            }
