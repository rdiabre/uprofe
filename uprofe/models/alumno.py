# -*- coding: utf-8 -*-
from odoo import models, fields, api

def cambia(record, campo, nuevo):
    #True si el valor que llega en write es distinto del que ya tiene el registro (vale también para Many2one)
    actual = record[campo]
    if hasattr(actual, 'id'):
        return nuevo != actual.id
    return nuevo != actual

ANIO_MIN_INGRESO = 1990
MAX_CURSOS = 6

class Alumno(models.Model):
    
    _name='uprofe.alumno'
    _description = 'Alumno'
    _order = 'sApellidos asc, name asc'

    _inherits = {'uprofe.persona': 'persona_id'}

    dtFechaIngreso = fields.Date(string="Fecha de ingreso", required=True)
    iCursoActual = fields.Integer(string="Curso actual", required=True, default=1, help="Curso en el que está matriculado actualmente")

    persona_id = fields.Many2one('uprofe.persona', string="Persona", required=True, ondelete='cascade')
    sesion_ids = fields.Many2many('uprofe.sesion', string="Sesiones en las que se matricula")
    usuario_id = fields.Many2one('uprofe.usuario', string="Usuario", required=True, ondelete='restrict')
    prestamo_ids = fields.One2many('uprofe.prestamo', 'alumno_id', string="Préstamos de libros")
    prestamo_equipo_ids = fields.One2many('uprofe.prestamo.equipo', 'alumno_id', string="Préstamos de equipos")
    expediente_ids = fields.One2many('uprofe.expediente', 'alumno_id', string="Expedientes")
    iNum_sesiones = fields.Integer(string="Nº de sesiones", compute="_compute_num_sesiones")
    fHoras_matriculadas = fields.Float(string="Horas matriculadas", compute='_compute_horas_matriculadas')

    prestamo_ids = fields.One2many(
        "uprofe.prestamo.equipo", "equipo_id", string="Historial de préstamos"
    )

    _sql_constraints = [
        ('persona_unique', 'unique(persona_id)','Esta persona ya está registrada como alumno'),
        ('usuario_unique', 'unique(usuario_id)', 'Este usuario ya está asociado a otro alumno')
    ]

    @api.depends('sesion_ids')
    def _compute_num_sesiones(self):
        for record in self:
            record.iNum_sesiones = len(record.sesion_ids)

    #la duracion de las sesiones. fDuracion está en Sesion
    @api.depends('sesion_ids.fDuracion')
    def _compute_horas_matriculadas(self):
        for record in self:
            record.fHoras_matriculadas = sum(record.sesion_ids.mapped('fDuracion'))

    #una persona es es alumno, investigador, profesor o tutor externo
    @api.constrains('persona_id')
    def _check_no_es_otra_persona(self):
        #se parece a la comprobación hecha en grado y master, que se exluían mutuamente, pero aquí hay más opciones
        for record in self:
            if 'uprofe.investigador' in self.env and self.env['uprofe.investigador'].search_count([('persona_id', '=', record.persona_id.id)]):
                raise models.ValidationError("Esta persona ya está registrada como investigador")
            if 'uprofe.profesor' in self.env and self.env['uprofe.profesor'].search_count([('persona_id', '=', record.persona_id.id)]):
                raise models.ValidationError("Esta persona ya está registrada como profesor")
            #regla 1 (completa la exclusión de roles): tampoco puede ser tutor externo
            if 'uprofe.tutor_externo' in self.env and self.env['uprofe.tutor_externo'].search_count([('persona_id', '=', record.persona_id.id)]):
                raise models.ValidationError("Esta persona ya está registrada como tutor externo")
    
    @api.constrains('dtFechaIngreso')
    def _check_fecha_ingreso(self):
        hoy = fields.Date.context_today(self)
        for record in self:
            #no comprobamos si hay fecha de ingreso o no porque la exijo como required
            if record.dtFechaIngreso > hoy:
                raise models.ValidationError("La fecha de ingreso no puede ser futura")
            if record.dtFechaIngreso.year < ANIO_MIN_INGRESO:
                raise models.ValidationError(f"La fecha de ingreso no puede ser anterior a {ANIO_MIN_INGRESO}")

    @api.constrains('iCursoActual')
    def _check_curso_actual(self):
        for record in self:
            if not 1 <= record.iCursoActual <= MAX_CURSOS:
                raise models.ValidationError(f"El curso actual debe estar entre 1 y {MAX_CURSOS}")


    def write(self, vals):
        for record in self:
            #regla 2: la persona del alumno no se cambia una vez creado
            if 'persona_id' in vals and cambia(record, 'persona_id', vals['persona_id']):
                raise models.ValidationError("La persona de un alumno no se puede cambiar una vez creado.")
            #regla 3: el curso actual solo avanza (o se repite), no retrocede
            if 'iCursoActual' in vals and vals['iCursoActual'] < record.iCursoActual:
                raise models.ValidationError(
                    f"{record.name} {record.sApellidos} está en curso {record.iCursoActual}: no se puede bajar al curso {vals['iCursoActual']}.")
        return super().write(vals)

    #regla 4: no se borra un alumno con trabajos finales (mensaje claro en vez del error de clave foránea)
    def unlink(self):
        for record in self:
            pendientes = record.prestamo_ids.filtered(lambda p: not p.dFechaDevolucion)
            if pendientes:
                raise models.ValidationError(f"No se puede borrar a {record.name}: tiene {len(pendientes)} préstamos sin devolver.")
            if record.expediente_ids:
                raise models.ValidationError(f"No se puede borrar a {record.name}: tiene {len(record.expediente_ids)} expediente(s).")
        trabajos = self.env['uprofe.trabajo_final'].search([('alumno_id', 'in', self.ids)])
        if trabajos:
            raise models.ValidationError(
                f"No se puede borrar: tiene los trabajos finales {', '.join(trabajos.mapped('sNum_tf'))}.")
        return super().unlink()

    #regla 5: la fecha de ingreso no puede ser posterior al curso de alguno de sus trabajos finales
    @api.constrains('dtFechaIngreso')
    def _check_ingreso_vs_trabajos(self):
        for record in self:
            for trabajo in self.env['uprofe.trabajo_final'].search([('alumno_id', '=', record.id)]):
                anio_fin = int((trabajo.sCurso_academico or '0000/0000').split('/')[1])
                if record.dtFechaIngreso and record.dtFechaIngreso.year > anio_fin:
                    raise models.ValidationError(
                        f"El ingreso ({record.dtFechaIngreso.year}) es posterior al curso {trabajo.sCurso_academico} del trabajo {trabajo.sNum_tf}.")