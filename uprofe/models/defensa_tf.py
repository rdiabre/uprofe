# -*- coding: utf-8 -*-
import re
from datetime import date

from odoo import models, fields, api

MAX_NUM_DEFENSA = 20
#letras mayúsculas, números y guiones, sin espacios. Ej: DEF-2026-001
REGEX_NUM_DEFENSA = r'^[A-Z0-9-]+$'
PRIMER_ANIO = 2000 
NOTA_MIN = 0.0
NOTA_MAX = 10.0
HORA_MIN = 9.0    #las defensas empiezan a partir de las 9:00
HORA_MAX = 21.0   #y como tarde a las 21:00
SEPARACION_DEFENSAS = 0.75 #deben pasar 45 minutos como minimo entre cada defensa que se dé en la misma ubicación

def formatear_hora(hora):
    #9.75 -> "09:45" (me lo ha hecho la IA xd, no sabía lo que era divmod)
    horas, minutos = divmod(round(hora * 60), 60)
    return f"{horas:02d}:{minutos:02d}"

class DefensaTF(models.Model):
    _name = 'uprofe.defensa_tf'
    _description = 'UPROFE Defensa de trabajo final'
    _rec_name = 'sNum_defensa'
    _order = 'dFecha desc, fHora asc'

    sNum_defensa = fields.Char(string="Nº de defensa", size=MAX_NUM_DEFENSA, required=True, copy=False, help="Identificador de la defensa. Ejemplo: DEF-2026-001") 
    dFecha = fields.Date(string="Fecha", required=True, default=fields.Date.context_today)
    fHora = fields.Float(string="Hora", required=True, help="Hora de inicio. Ejemplo: 9:30")
    #opcional, la nota no existe hasta que no se celebra la defensa. Por defecto está en 0.
    fCalificacion = fields.Float(string="Calificación", default=0.0, help="Nota del 0 al 10 de la defensa")

    #cada defensa es de un solo trabajo y cada trabajo tiene como mucho una defensa
    trabajo_final_id = fields.Many2one('uprofe.trabajo_final', string="Trabajo final", required=True, ondelete='restrict')

    #cada defensa la juzga un solo tribunal y un tribunal juzga varias
    tribunal_tf_id = fields.Many2one('uprofe.tribunal_tf', string="Tribunal", required=True, ondelete='restrict')

    #cada defensa se hace en un espacio y un espacio puede acoger varias
    espacio_id = fields.Many2one('uprofe.espacio', string="Espacio", required=True, ondelete='restrict')

    #alumno de la defensa, sacado de su trabajo final; para filtrar por él
    alumno_id = fields.Many2one(related='trabajo_final_id.alumno_id', string="Alumno", store=True)

    _sql_constraints = [
        #impide que dos defensas tengan el mismo número
        ('num_defensa_unique', 'unique("sNum_defensa")', 'Ya existe una defensa con este número.'),
        #un trabajo final solo se defiende una vez
        ('trabajo_final_unique', 'unique(trabajo_final_id)', 'Este trabajo final ya tiene una defensa.'),
        #un tribunal no puede juzgar dos defensas a la vez
        ('tribunal_fecha_hora_unique', 'unique(tribunal_tf_id, "dFecha", "fHora")',
         'Este tribunal ya tiene otra defensa a esa fecha y hora.'),
        #en un espacio no puede haber dos defensas a la vez
        ('espacio_fecha_hora_unique', 'unique(espacio_id, "dFecha", "fHora")',
         'Ese espacio ya está ocupado por otra defensa a esa fecha y hora.'),
    ]

    #nombre que se muestra en los desplegables de otros modelos: "DEF-2026-001 · TF-2026-001"
    #me la ha hecho la IA
    @api.depends('sNum_defensa', 'trabajo_final_id.sNum_tf')
    def _compute_display_name(self):
        for record in self:
            if record.sNum_defensa and record.trabajo_final_id:
                record.display_name = f"{record.sNum_defensa} · {record.trabajo_final_id.sNum_tf or ''}"
            else:  #si falta algo (registro nuevo), se muestra lo que haya
                record.display_name = record.sNum_defensa or ''

    #número: no vacío, máximo de caracteres y solo mayúsculas, números y guiones
    @api.constrains('sNum_defensa')
    def _check_num_defensa(self):
        for record in self:
            numero = (record.sNum_defensa or '').strip()
            if not numero:
                raise models.ValidationError("El número de la defensa no puede estar vacío.")
            if len(numero) > MAX_NUM_DEFENSA:
                raise models.ValidationError(f"El número no puede tener más de {MAX_NUM_DEFENSA} caracteres.")
            if not re.match(REGEX_NUM_DEFENSA, numero):
                raise models.ValidationError("El número solo puede contener letras mayúsculas, números y guiones, sin espacios.")

    #la fecha no puede ser anterior al año 2000, sí pueden ser futuras porque se reservan con mucho tiempo de antelación
    @api.constrains('dFecha')
    def _check_fecha(self):
        for record in self:
            if record.dFecha and record.dFecha.year < PRIMER_ANIO:
                raise models.ValidationError(f"La fecha de la defensa no puede ser anterior a {PRIMER_ANIO}.")

    #hora entre las 9:00 y las 20:15
    @api.constrains('fHora')
    def _check_hora(self):
        for record in self:
            if not HORA_MIN <= record.fHora < HORA_MAX:
                raise models.ValidationError("La hora debe estar entre las 9:00 y las 20:15.")


    @api.constrains('tribunal_tf_id', 'espacio_id', 'dFecha', 'fHora')
    def _check_solapamiento(self):
        for record in self:
            if not record.dFecha:
                continue
            mismas_fecha = self.search([('id', '!=', record.id), ('dFecha', '=', record.dFecha)])
            for otra in mismas_fecha:
                if abs(otra.fHora - record.fHora) >= SEPARACION_DEFENSAS:
                    continue
                if otra.tribunal_tf_id == record.tribunal_tf_id:
                    raise models.ValidationError(
                        f"El tribunal {record.tribunal_tf_id.sNum_tribunal} ya tiene la defensa {otra.sNum_defensa} a las "
                        f"{formatear_hora(otra.fHora)}. Entre dos defensas del mismo tribunal tienen que pasar al menos "
                        f"{round(SEPARACION_DEFENSAS * 60)} minutos.")
                if otra.espacio_id == record.espacio_id:
                    raise models.ValidationError(
                        f"El espacio {record.espacio_id.sCod_espacio} ya está ocupado por la defensa {otra.sNum_defensa} a las "
                        f"{formatear_hora(otra.fHora)}. Entre dos defensas en el mismo espacio tienen que pasar al menos "
                        f"{round(SEPARACION_DEFENSAS * 60)} minutos.")

    #nota entre 0 y 10
    @api.constrains('fCalificacion')
    def _check_calificacion(self):
        for record in self:
            if not NOTA_MIN <= record.fCalificacion <= NOTA_MAX:
                raise models.ValidationError(f"La calificación debe estar entre {NOTA_MIN:g} y {NOTA_MAX:g}.")

    #regla entre dos campos: no se puede poner nota a una defensa que todavía no se ha celebrado.
    #(se incluye dFecha para que salte también al cambiar la fecha de una defensa que ya tenía nota)
    @api.constrains('fCalificacion', 'dFecha')
    def _check_calificacion_vs_fecha(self):
        hoy = fields.Date.context_today(self)
        for record in self:
            if record.fCalificacion and record.dFecha and record.dFecha > hoy:
                raise models.ValidationError("No se puede calificar una defensa que todavía no se ha celebrado.")

    #al crear o cambiar una defensa, el tribunal tiene que seguir cumpliendo sus reglas con ella
    # --> tutor fuera del tribunal y sin doble reserva de ningún miembro)
    @api.constrains('tribunal_tf_id', 'trabajo_final_id', 'dFecha', 'fHora')
    def _check_tribunal_vs_defensa(self):
        for record in self:
            record.tribunal_tf_id._comprobar_miembros_vs_defensas()

    #número en mayúsculas y sin espacios
    @api.onchange('sNum_defensa')
    def _onchange_num_defensa(self):
        if self.sNum_defensa:
            self.sNum_defensa = self.sNum_defensa.replace(' ', '').upper()

    #regla: la defensa no puede ser anterior a la constitución de su tribunal
    @api.constrains('dFecha', 'tribunal_tf_id')
    def _check_fecha_vs_tribunal(self):
        for record in self:
            if record.dFecha and record.dFecha < record.tribunal_tf_id.dFecha_constitucion:
                raise models.ValidationError(
                    f"La defensa no puede ser antes de que se constituyera el tribunal ({record.tribunal_tf_id.dFecha_constitucion}).")

    #regla: la defensa cae dentro del curso del trabajo: del 1 de septiembre de su inicio al 30 de septiembre de su fin
    #(el mes de septiembre se deja para la convocatoria extraordinaria)
    @api.constrains('dFecha', 'trabajo_final_id')
    def _check_fecha_vs_curso(self):
        for record in self:
            curso = record.trabajo_final_id.sCurso_academico
            if record.dFecha and curso:
                inicio, fin = (int(a) for a in curso.split('/'))
                if not date(inicio, 9, 1) <= record.dFecha <= date(fin, 9, 30):
                    raise models.ValidationError(
                        f"La defensa debe ser entre el 1/9/{inicio} y el 30/9/{fin}, que es el curso {curso} del trabajo.")

    #regla: una defensa calificada es el acta: no se cambian ni el trabajo, ni el tribunal, ni el lugar, ni el día
    def write(self, vals):
        bloqueados = ('trabajo_final_id', 'tribunal_tf_id', 'espacio_id', 'dFecha', 'fHora')
        if any(campo in vals for campo in bloqueados):
            for record in self.filtered('fCalificacion'):
                raise models.ValidationError(
                    f"La defensa {record.sNum_defensa} ya está calificada y no se puede modificar.")
        return super().write(vals)

    #regla: tampoco se borra una defensa calificada
    def unlink(self):
        calificadas = self.filtered('fCalificacion')
        if calificadas:
            raise models.ValidationError(
                f"No se pueden borrar las defensas calificadas: {', '.join(calificadas.mapped('sNum_defensa'))}.")
        return super().unlink()