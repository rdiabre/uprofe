# -*- coding: utf-8 -*-
import re

from odoo import models, fields, api
from .defensa_tf import SEPARACION_DEFENSAS, formatear_hora

MAX_NUM_TRIBUNAL = 20
#letras mayúsculas, números y guiones, sin espacios. Ej: TRIB-2026-01
REGEX_NUM_TRIBUNAL = r'^[A-Z0-9-]+$'
MIN_PROFESORES = 3   #un tribunal tiene de 3 a N profesores
PRIMER_ANIO = 2000   #para evitar erratas en los años


class TribunalTF(models.Model):
    _name = 'uprofe.tribunal_tf'
    _description = 'UPROFE Tribunal de trabajo final'
    _rec_name = 'sNum_tribunal'
    _order = 'dFecha_constitucion desc, sNum_tribunal asc'

    #clave primaria
    sNum_tribunal = fields.Char(string="Nº de tribunal", size=MAX_NUM_TRIBUNAL, required=True, copy=False, help="Identificador del tribunal. Ejemplo: TRIB-2026-01") 
    dFecha_constitucion = fields.Date(string="Fecha de constitución", required=True, default=fields.Date.context_today)

    #un tribunal tiene como mínimo 3 profesores y un profesor puede estar en 0 o muchos tribunales.
    #ondelete restrict es para que no se borre un profesor que está en un tribunal, habría que sustituirlo antes
    profesor_ids = fields.Many2many('uprofe.profesor', string="Profesores", ondelete='restrict')

    #puede no haber ningún investigador en el tribunal, el ondelete es por lo mismo que el profesor
    investigador_ids = fields.Many2many('uprofe.investigador', string="Investigadores", ondelete='restrict')

    #un tribunal defiende una o muchas defensas y cada defensa tiene un solo tribunal
    defensa_tf_ids = fields.One2many('uprofe.defensa_tf', 'tribunal_tf_id', string="Defensas")

    iNum_miembros = fields.Integer(string="Nº de miembros", compute='_compute_num_miembros')

    _sql_constraints = [
        #impide que dos tribunales tengan el mismo número
        ('num_tribunal_unique', 'unique("sNum_tribunal")', 'Ya existe un tribunal con este número.'),
    ]

    @api.depends('profesor_ids', 'investigador_ids')
    def _compute_num_miembros(self):
        for record in self:
            record.iNum_miembros = len(record.profesor_ids) + len(record.investigador_ids)

    #número: no vacío, máximo de caracteres y solo mayúsculas, números y guiones
    @api.constrains('sNum_tribunal')
    def _check_num_tribunal(self):
        for record in self:
            numero = (record.sNum_tribunal or '').strip()
            if not numero:
                raise models.ValidationError("El número del tribunal no puede estar vacío.")
            if len(numero) > MAX_NUM_TRIBUNAL:
                raise models.ValidationError(f"El número no puede tener más de {MAX_NUM_TRIBUNAL} caracteres.")
            if not re.match(REGEX_NUM_TRIBUNAL, numero):
                raise models.ValidationError("El número solo puede contener letras mayúsculas, números y guiones, sin espacios.")

    @api.constrains('dFecha_constitucion')
    def _check_fecha_constitucion(self):
        hoy = fields.Date.context_today(self)
        for record in self:
            if record.dFecha_constitucion and record.dFecha_constitucion.year < PRIMER_ANIO:
                raise models.ValidationError(f"La fecha de constitución no puede ser anterior a {PRIMER_ANIO}.")
            if record.dFecha_constitucion and record.dFecha_constitucion > hoy:
                raise models.ValidationError("La fecha de constitución no puede ser posterior a la actual")

    #mínimo de profesores (3,N). Incluyo también sNum_tirbunal para que salte la validacion al crear un tribunal sin profesores
    @api.constrains('profesor_ids', 'sNum_tribunal')
    def _check_min_profesores(self):
        for record in self:
            if len(record.profesor_ids) < MIN_PROFESORES:
                raise models.ValidationError(f"Un tribunal debe tener al menos {MIN_PROFESORES} profesores.")

    #el tribunal es el mismo, solo cambian las personas que lo componen. Compruebo que los nuevos integrantes sean miembros existan y estén 'activos'
    @api.constrains('profesor_ids', 'investigador_ids')
    def _check_miembros_validos(self):
        for record in self:
            for miembros, rol in ((record.profesor_ids, 'profesores'), (record.investigador_ids, 'investigadores')):
                if len(miembros.exists()) != len(miembros):
                    raise models.ValidationError(f"Alguno de los {rol} elegidos ya no existe. Recarga la página y vuelve a elegirlo.")
                for miembro in miembros:
                    if 'active' in miembro._fields and not miembro.active:
                        raise models.ValidationError(f"{miembro.name} {miembro.sApellidos} está archivado y no puede formar parte de un tribunal.")


    #comprobamos que no haya conflicto de intereses (que el tutor no sea parte del tribunal de defensa del TFG) ni que tengan defensas a las mismas horas el mismo día
    @api.constrains('profesor_ids, investigador_ids')
    def _comprobar_miembros_vs_defensas(self):
        for record in self:
            for defensa in record.defensa_tf_ids:
                tutor = defensa.trabajo_final_id.profesor_id
                if tutor and tutor in record.profesor_ids:
                    raise models.ValidationError(
                        f"{tutor.name} {tutor.sApellidos} es el tutor del trabajo {defensa.trabajo_final_id.sNum_tf} y no puede formar parte del tribunal que lo juzga.")
                #defensas de OTROS tribunales ese mismo día que tienen algún miembro en común con este
                otras = self.env['uprofe.defensa_tf'].search([
                    ('id', '!=', defensa.id),
                    ('tribunal_tf_id', '!=', record.id),
                    ('dFecha', '=', defensa.dFecha),
                    '|',
                    ('tribunal_tf_id.profesor_ids', 'in', record.profesor_ids.ids),
                    ('tribunal_tf_id.investigador_ids', 'in', record.investigador_ids.ids),
                ])
                for otra in otras:
                    #solo cuentan las que están a menos de 45 minutos de esta
                    if abs(otra.fHora - defensa.fHora) >= SEPARACION_DEFENSAS:
                        continue
                    comunes = [f"{m.name} {m.sApellidos}" for m in otra.tribunal_tf_id.profesor_ids & record.profesor_ids]
                    comunes += [f"{m.name} {m.sApellidos}" for m in otra.tribunal_tf_id.investigador_ids & record.investigador_ids]
                    if comunes:
                        raise models.ValidationError(
                            f"{', '.join(comunes)} ya está en la defensa {otra.sNum_defensa} (tribunal "
                            f"{otra.tribunal_tf_id.sNum_tribunal}) a las {formatear_hora(otra.fHora)}. Entre dos defensas del "
                            f"mismo miembro tienen que pasar al menos {round(SEPARACION_DEFENSAS * 60)} minutos "
                            f"(esta defensa es a las {formatear_hora(defensa.fHora)}).")

    def write(self, vals):
            if 'profesor_ids' in vals or 'investigador_ids' in vals:
                for record in self:
                    if record.defensa_tf_ids.filtered('fCalificacion'):
                        raise models.ValidationError(
                            f"No se pueden cambiar los miembros del tribunal {record.sNum_tribunal}: ya tiene defensas calificadas y su composición figura en el acta.")
            return super().write(vals)

    #número en mayúsculas y sin espacios
    @api.onchange('sNum_tribunal')
    def _onchange_num_tribunal(self):
        if self.sNum_tribunal:
            self.sNum_tribunal = self.sNum_tribunal.replace(' ', '').upper()

      #regla: la fecha de constitución no puede ser posterior a la de ninguna de sus defensas
    @api.constrains('dFecha_constitucion')
    def _check_constitucion_vs_defensas(self):
        for record in self:
            for defensa in record.defensa_tf_ids:
                if defensa.dFecha < record.dFecha_constitucion:
                    raise models.ValidationError(
                        f"El tribunal {record.sNum_tribunal} no puede constituirse después de la defensa {defensa.sNum_defensa}.")

    #regla: no se borra un tribunal con defensas (mensaje claro en vez del error de clave foránea)
    def unlink(self):
        for record in self:
            if record.defensa_tf_ids:
                raise models.ValidationError(
                    f"No se puede borrar el tribunal {record.sNum_tribunal}: tiene {len(record.defensa_tf_ids)} defensas.")
        return super().unlink()