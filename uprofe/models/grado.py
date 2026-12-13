# -*- coding: utf-8 -*-
from odoo import models, fields, api

#Un grado dura entre 3 y 6 cursos y tiene entre 180 y 360 créditos
MIN_CURSOS_GRADO = 3
MAX_CURSOS_GRADO = 6
MIN_CREDITOS_GRADO = 180 #grado de tres años
MAX_CREDITOS_GRADO = 360 #doble grado
CREDITOS_CURSO_GRADO = (45, 75)   #créditos por curso permitidos

# Ramas de conocimiento oficiales de la universidad española
RAMAS_CONOCIMIENTO = [
    ('artes_humanidades', 'Artes y Humanidades'),
    ('ciencias', 'Ciencias'),
    ('ciencias_salud', 'Ciencias de la Salud'),
    ('ciencias_sociales', 'Ciencias Sociales y Jurídicas'),
    ('ingenieria_arquitectura', 'Ingeniería y Arquitectura'),
]

def cambia(record, campo, nuevo):
    #True si el valor que llega en write es distinto del que ya tiene el registro (vale también para Many2one)
    actual = record[campo]
    if hasattr(actual, 'id'):
        return nuevo != actual.id
    return nuevo != actual

class Grado(models.Model):
    _name = 'uprofe.grado'
    _description = 'Grado'
    _order = 'name asc'

    #Herencia por delegación: cada grado es una titulacion y usa sus campos propios.
    #los datos se guardan en la tabla de uprofe.titulacion
    _inherits = {'uprofe.titulacion': 'titulacion_id'}

    titulacion_id = fields.Many2one('uprofe.titulacion', string="Titulación", required=True, ondelete='cascade')

    #campo propio. Desplegable, así solo admitimos las ramas oficiales sin necesidad de validarlas
    selRama_conocimiento = fields.Selection(RAMAS_CONOCIMIENTO, string="Rama de conocimiento", required=True)

    _sql_constraints = [
        ('titulacion_unique', 'unique(titulacion_id)', 'Esta titulación ya está registrada como grado.'),
    ]

    #reglas sobre los campos heredados.
    #se incluye el id de la titulacion para que la validacion salte también al crear el grado
    @api.constrains('iCreditos_totales', 'iDuracion_cursos', 'titulacion_id')
    def _check_creditos_duracion_grado(self):
        for record in self:
            if not MIN_CREDITOS_GRADO <= record.iCreditos_totales <= MAX_CREDITOS_GRADO:
                raise models.ValidationError(
                    f"Un grado debe tener entre {MIN_CREDITOS_GRADO} y {MAX_CREDITOS_GRADO} créditos.")
            if not MIN_CURSOS_GRADO <= record.iDuracion_cursos <= MAX_CURSOS_GRADO:
                raise models.ValidationError(
                    f"Un grado debe durar entre {MIN_CURSOS_GRADO} y {MAX_CURSOS_GRADO} cursos.")

    #una titulacion es grado o master, nunca ambas
    @api.constrains('titulacion_id')
    def _check_no_es_master(self):
        if 'uprofe.master' not in self.env:
            return
        for record in self:
            if self.env['uprofe.master'].search_count([('titulacion_id', '=', record.titulacion_id.id)]):
                raise models.ValidationError("Esta titulación ya está registrada como máster.")

    #los onchange no se heredan por delegacion, asi que los repetimos aqui
    @api.onchange('sCod_titulacion')
    def _onchange_codigo(self):
        if self.sCod_titulacion:
            self.sCod_titulacion = self.sCod_titulacion.replace(' ', '').upper()

    @api.onchange('name')
    def _onchange_nombre(self):
        if self.name:
            nombre = self.name.strip()
            self.name = nombre[:1].upper() + nombre[1:]


#reglas de negocio

#creditos por curso coherentes con los creditos totales y la duracion
    @api.constrains('iCreditos_totales','iDuracion_cursos', 'titulacion_id')
    def _check_creditos_por_curso(self):
        minimo, maximo = MAX_CREDITOS_GRADO
        for record in self:
            if record.iDuracion_cursos and not minimo <= record.iCreditos_totales / record.iDuracion_cursos <= maximo:
                raise models.ValidationError(f"Un grado debe tener entre {minimo} y {maximo} créditos por curso"
                                             f"ahora tiene {record.iCreditos_totales / record.iDuracion_cursos:1f}")

    #no puede haber dos grados con el mismo nombre
    @api.constrains('name', 'titulacion_id')
    def _check_nombre_unico(self):
        for record in self:
            if record.name and self.search_count([('id', '!=', record.id), ('name', '=ilike', record.name.strip())]):
                raise models.ValidationError(f"Ya existe un grado con el nombre {record.name}")


    def write(self, vals):
        for record in self:
            #la titulacion de un grado es la suya desde que se crea, no se cambia
            if 'titulacion_id' in vals and cambia(record, 'titulacion_id', vals['titulacion_id']):
                raise models.ValidationError("La titulacion de un grado no se puede cambiar una vez creado")
            #la rama de conocimiento no se cambia si la titulacion ya tiene planes de estudio
            if 'selRama_conocimiento' in vals and cambia(record, 'selRama_conocimiento', vals['selRama_conocimiento']) and record.titulacion_id.plan_estudio_ids:
                raise models.ValidationError(f"No se puede cambiar la rama de conocimiento de {record.name}: ya tiene planes de estudio")
        return super().write(vals) 

#al borrar un grado se borra también su titulación, salvo que tenga planes
    def unlink(self):
        for record in self:
            if record.titulacion_id.plan_estudio_ids:
                raise models.ValidationError(f"No se puede borrar {record.name}: tiene {len(record.titulacion_id.plan_estudio_ids)} planes de estudio")
        titulaciones = self.mapped('titulacion_id')
        resultado = super().unlink()
        titulaciones.unlink()
        return resultado