# -*- coding: utf-8 -*-
from odoo import models, fields, api

def cambia(record, campo, nuevo):
    #True si el valor que llega en write es distinto del que ya tiene el registro (vale también para Many2one)
    actual = record[campo]
    if hasattr(actual, 'id'):
        return nuevo != actual.id
    return nuevo != actual

#Un máster dura entre 1 y 2 cursos y tiene entre 60 y 120 créditos
MIN_CURSOS_MASTER = 1
MAX_CURSOS_MASTER = 2
MIN_CREDITOS_MASTER = 60
MAX_CREDITOS_MASTER = 120

#Orientaciones de un máster
ORIENTACIONES = [
    ('academica', 'Académica'),
    ('profesional', 'Profesional'),
    ('investigacion', 'Investigación'),
]

#se aplican conceptos muy similares a los que he usado en el modelo de grado
class Master(models.Model):
    _name = 'uprofe.master'
    _description = 'Máster'
    _order = 'name asc'

    _inherits = {'uprofe.titulacion': 'titulacion_id'}

    titulacion_id = fields.Many2one('uprofe.titulacion', string="Titulación", required=True, ondelete='cascade')

    selOrientacion = fields.Selection(ORIENTACIONES, string="Orientación", required=True)

    _sql_constraints = [
        ('titulacion_unique', 'unique(titulacion_id)', 'Esta titulación ya está registrada como máster.'),
    ]

    @api.constrains('iCreditos_totales', 'iDuracion_cursos', 'titulacion_id')
    def _check_creditos_duracion_master(self):
        for record in self:
            if not MIN_CREDITOS_MASTER <= record.iCreditos_totales <= MAX_CREDITOS_MASTER:
                raise models.ValidationError(
                    f"Un máster debe tener entre {MIN_CREDITOS_MASTER} y {MAX_CREDITOS_MASTER} créditos.")
            if not MIN_CURSOS_MASTER <= record.iDuracion_cursos <= MAX_CURSOS_MASTER:
                raise models.ValidationError(
                    f"Un máster debe durar entre {MIN_CURSOS_MASTER} y {MAX_CURSOS_MASTER} cursos.")

    @api.constrains('titulacion_id')
    def _check_no_es_grado(self):
        if 'uprofe.grado' not in self.env:
            return
        for record in self:
            if self.env['uprofe.grado'].search_count([('titulacion_id', '=', record.titulacion_id.id)]):
                raise models.ValidationError("Esta titulación ya está registrada como grado.")

    @api.onchange('sCod_titulacion')
    def _onchange_codigo(self):
        if self.sCod_titulacion:
            self.sCod_titulacion = self.sCod_titulacion.replace(' ', '').upper()

    @api.onchange('name')
    def _onchange_nombre(self):
        if self.name:
            nombre = self.name.strip()
            self.name = nombre[:1].upper() + nombre[1:]


    #regla 1: los créditos por curso tienen que ser coherentes con los créditos totales y la duración
    @api.constrains('iCreditos_totales', 'iDuracion_cursos', 'titulacion_id')
    def _check_creditos_por_curso(self):
        minimo, maximo = MAX_CREDITOS_MASTER
        for record in self:
            if record.iDuracion_cursos and not minimo <= record.iCreditos_totales / record.iDuracion_cursos <= maximo:
                raise models.ValidationError(
                    f"Un master debe tener entre {minimo} y {maximo} créditos por curso "
                    f"(ahora tiene {record.iCreditos_totales / record.iDuracion_cursos:.1f}).")

    #regla 2: no puede haber dos másteres con el mismo nombre (sin distinguir mayúsculas)
    @api.constrains('name', 'titulacion_id')
    def _check_nombre_unico(self):
        for record in self:
            if record.name and self.search_count([('id', '!=', record.id), ('name', '=ilike', record.name.strip())]):
                raise models.ValidationError(f"Ya existe un master con el nombre {record.name}.")

    def write(self, vals):
        for record in self:
            #regla 3: la titulación de un master es la suya desde que se crea, no se cambia
            if 'titulacion_id' in vals and cambia(record, 'titulacion_id', vals['titulacion_id']):
                raise models.ValidationError("La titulación de un master no se puede cambiar una vez creado.")
            #regla 4: la orientación no se cambia si la titulación ya tiene planes de estudio
            if 'selOrientacion' in vals and cambia(record, 'selOrientacion', vals['selOrientacion']) and record.titulacion_id.plan_estudio_ids:
                raise models.ValidationError(
                    f"No se puede cambiar la orientación de {record.name}: ya tiene planes de estudio.")
        return super().write(vals)

    #regla 5: al borrar un master se borra también su titulación (si no, quedaría suelta), salvo que tenga planes
    def unlink(self):
        for record in self:
            if record.titulacion_id.plan_estudio_ids:
                raise models.ValidationError(
                    f"No se puede borrar {record.name}: tiene {len(record.titulacion_id.plan_estudio_ids)} planes de estudio.")
        titulaciones = self.mapped('titulacion_id')
        resultado = super().unlink()
        titulaciones.unlink()
        return resultado