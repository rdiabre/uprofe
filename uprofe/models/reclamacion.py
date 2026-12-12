# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import models, fields, api

NOTA_APROBADO = 5
# Plazo para reclamar desde la fecha del acta y mínimo de caracteres del motivo
DIAS_PLAZO = 10
MIN_MOTIVO = 20
# Una reclamación que lleva 30 días sin resolver se rechaza
DIAS_CADUCIDAD = 30


class Reclamacion(models.Model):
    _name = 'uprofe.reclamacion'
    _description = 'UPROFE Reclamación'
    _order = 'dFecha desc, iNum_reclamacion desc'

    # Número de reclamación: el siguiente al último que existe (se usa como valor por defecto)
    def _siguiente_numero(self):
        ultima = self.search([], order='iNum_reclamacion desc', limit=1)
        return ultima.iNum_reclamacion + 1

    # PK
    iNum_reclamacion = fields.Integer(string="Número de reclamación", required=True, default=_siguiente_numero)
    dFecha = fields.Date(string="Fecha", required=True, default=fields.Date.today)
    sMotivo = fields.Text(string="Motivo", required=True)
    sResolucion = fields.Text(string="Resolución")
    selEstado = fields.Selection([('pendiente', 'Pendiente'),
                                  ('aceptada', 'Aceptada'),
                                  ('rechazada', 'Rechazada')],
                                 string="Estado", default='pendiente')
    fNota_nueva = fields.Float(string="Nota nueva", digits=(3, 1), help="Nota que se pondrá en el acta si se acepta la reclamación")

    # Se reclama la nota de un alumno (una línea) de un acta publicada
    acta_id = fields.Many2one('uprofe.acta', string="Acta", required=True, ondelete='cascade',
                              domain=[('selEstado', '=', 'publicada')])
    linea_id = fields.Many2one('uprofe.linea_acta', string="Alumno y nota", required=True, ondelete='cascade',
                               domain="[('acta_id', '=', acta_id)]")
    # Profesor que resuelve la reclamación
    profesor_id = fields.Many2one('uprofe.profesor', string="Resuelta por", ondelete='restrict')

    # Campos calculados
    alumno_id = fields.Many2one('uprofe.alumno', string="Alumno", compute='_compute_datos', store=True)
    asignatura_id = fields.Many2one('uprofe.asignatura', string="Asignatura", compute='_compute_datos', store=True)
    fNota_actual = fields.Float(string="Nota actual", digits=(3, 1), compute='_compute_nota_actual')
    # Nota que tenía el alumno al reclamar. Solo depende de la línea (no de su nota): si después
    # se cambia la nota del acta, aquí se queda la de antes
    fNota_anterior = fields.Float(string="Nota al reclamar", digits=(3, 1), compute='_compute_nota_anterior', store=True)
    name = fields.Char(string="Reclamación", compute='_compute_name', store=True)
    iDias_pendiente = fields.Integer(string="Días pendiente", compute='_compute_dias')

    _sql_constraints = [
        ('num_reclamacion_unique', 'unique("iNum_reclamacion")', 'Ya existe una reclamación con este número.'),
    ]

    @api.depends('iNum_reclamacion', 'acta_id')
    def _compute_name(self):
        for record in self:
            acta = record.acta_id.name
            if not acta:
                acta = ''
            record.name = f"Reclamación {record.iNum_reclamacion} ({acta})"

    @api.depends('linea_id.alumno_id', 'acta_id.asignatura_id')
    def _compute_datos(self):
        for record in self:
            record.alumno_id = record.linea_id.alumno_id
            record.asignatura_id = record.acta_id.asignatura_id

    @api.depends('linea_id.fNota')
    def _compute_nota_actual(self):
        for record in self:
            record.fNota_actual = record.linea_id.fNota

    @api.depends('linea_id')
    def _compute_nota_anterior(self):
        for record in self:
            record.fNota_anterior = record.linea_id.fNota

    # Días que lleva sin resolver (0 si ya está resuelta)
    def _compute_dias(self):
        hoy = fields.Date.today()
        for record in self:
            if record.selEstado == 'pendiente' and record.dFecha:
                record.iDias_pendiente = (hoy - record.dFecha).days
            else:
                record.iDias_pendiente = 0

    # Al elegir el alumno, se propone como nota nueva la que tiene ahora
    @api.onchange('linea_id')
    def _onchange_linea(self):
        if self.linea_id:
            self.fNota_nueva = self.linea_id.fNota

    # El motivo tiene que explicar algo (un mínimo de caracteres)
    @api.constrains('sMotivo')
    def _check_motivo(self):
        for record in self:
            motivo = record.sMotivo
            if not motivo or len(motivo.strip()) < MIN_MOTIVO:
                raise models.ValidationError(f"El motivo debe tener al menos {MIN_MOTIVO} caracteres.")

    # Solo se reclama sobre un acta publicada, y la nota tiene que ser de esa acta
    @api.constrains('acta_id', 'linea_id')
    def _check_acta(self):
        for record in self:
            if record.selEstado == 'pendiente' and record.acta_id.selEstado != 'publicada':
                raise models.ValidationError("Solo se puede reclamar sobre un acta publicada.")
            if record.linea_id.acta_id != record.acta_id:
                raise models.ValidationError("El alumno elegido no está en esa acta.")

    # La fecha: no futura, no anterior al acta y dentro del plazo (10 días desde la fecha del acta)
    @api.constrains('dFecha', 'acta_id')
    def _check_fecha(self):
        for record in self:
            if record.dFecha > fields.Date.today():
                raise models.ValidationError("La fecha de la reclamación no puede ser posterior a hoy.")
            if record.dFecha < record.acta_id.dFecha:
                raise models.ValidationError("La reclamación no puede ser anterior a la fecha del acta.")
            if record.dFecha > record.acta_id.dFecha + timedelta(days=DIAS_PLAZO):
                raise models.ValidationError(f"El plazo de reclamación es de {DIAS_PLAZO} días desde la fecha del acta.")

    # Una reclamación resuelta tiene que tener la resolución, y si se acepta, el profesor que la resuelve
    @api.constrains('selEstado', 'sResolucion', 'profesor_id')
    def _check_resolucion(self):
        for record in self:
            if record.selEstado != 'pendiente' and (not record.sResolucion or record.sResolucion.strip() == ''):
                raise models.ValidationError("Escribe la resolución antes de aceptar o rechazar la reclamación.")
            if record.selEstado == 'aceptada' and not record.profesor_id:
                raise models.ValidationError("Indica el profesor que resuelve la reclamación.")

    # La nota nueva entre 0 y 10
    @api.constrains('fNota_nueva')
    def _check_nota_nueva(self):
        for record in self:
            if record.fNota_nueva < 0 or record.fNota_nueva > 10:
                raise models.ValidationError("La nota nueva debe estar entre 0 y 10.")

    # Un alumno solo puede tener una reclamación pendiente de la misma nota
    @api.constrains('linea_id', 'selEstado')
    def _check_una_pendiente(self):
        for record in self:
            if record.selEstado == 'pendiente':
                otra = self.search([('id', '!=', record.id), ('linea_id', '=', record.linea_id.id),
                                    ('selEstado', '=', 'pendiente')], limit=1)
                if otra:
                    raise models.ValidationError(f"Este alumno ya tiene pendiente la {otra.name}.")

    """REGLAS DE NEGOCIO (botones de la cabecera). Como en los btn_submit del gym, pero antes de escribir
    se valida: los atributos sencillos, las claves ajenas (FK) y el estado (si el botón se puede pulsar).
    No se usa create() ni unlink(): todo se hace con write() y las tuplas del Tema 6"""

    # Aceptar la reclamación: se cambia la nota en el acta (workflow como en el gym, EPD 5)
    def btn_submit_to_aceptada(self):
        for record in self:
            # Botón
            if record.selEstado != 'pendiente':
                raise models.ValidationError(f"La {record.name} ya está resuelta.")
            # Atributos sencillos
            if not record.sResolucion or record.sResolucion.strip() == '':
                raise models.ValidationError("Escribe la resolución antes de aceptar la reclamación.")
            if record.fNota_nueva == record.fNota_actual:
                raise models.ValidationError("La nota nueva es igual a la que ya tiene.")
            # FK
            if not record.profesor_id:
                raise models.ValidationError("Indica el profesor que resuelve la reclamación.")
            if record.acta_id.selEstado == 'cerrada':
                raise models.ValidationError(f"El {record.acta_id.name} está cerrada.")
            if record.linea_id.expediente_id.selEstado == 'cerrado':
                raise models.ValidationError(f"El {record.linea_id.expediente_id.name} está cerrado.")
            # Si pasa de suspenso a aprobado (o al revés), también cambia el expediente
            cambia = (record.fNota_actual >= NOTA_APROBADO) != (record.fNota_nueva >= NOTA_APROBADO)
            record.write({'selEstado': 'aceptada'})
            # write en la línea del acta a través de la FK
            record.linea_id.write({'fNota': record.fNota_nueva})
            if cambia:
                # Regla de negocio de la línea: pone o quita la asignatura del expediente
                record.linea_id.btn_actualizar_expediente()

    # Rechazar la reclamación: la nota no cambia
    def btn_submit_to_rechazada(self):
        for record in self:
            # Botón
            if record.selEstado != 'pendiente':
                raise models.ValidationError(f"La {record.name} ya está resuelta.")
            # Atributo sencillo
            if not record.sResolucion or record.sResolucion.strip() == '':
                raise models.ValidationError("Escribe la resolución antes de rechazar la reclamación.")
        self.write({'selEstado': 'rechazada'})

    # Volver a pendiente (si se resolvió por error). Si se había aceptado, vuelve la nota que tenía al reclamar
    def btn_submit_to_pendiente(self):
        for record in self:
            # Botón
            if record.selEstado == 'pendiente':
                raise models.ValidationError(f"La {record.name} ya está pendiente.")
            # FK
            if record.acta_id.selEstado == 'cerrada':
                raise models.ValidationError(f"El {record.acta_id.name} está cerrada.")
            if record.selEstado == 'aceptada':
                cambia = (record.fNota_actual >= NOTA_APROBADO) != (record.fNota_anterior >= NOTA_APROBADO)
                record.linea_id.write({'fNota': record.fNota_anterior})
                if cambia:
                    record.linea_id.btn_actualizar_expediente()
            record.write({'selEstado': 'pendiente'})

    # Poner como profesor que resuelve al que firmó el acta
    def btn_profesor_del_acta(self):
        for record in self:
            # Botón
            if record.selEstado != 'pendiente':
                raise models.ValidationError(f"La {record.name} ya está resuelta.")
            # FK
            if not record.acta_id.profesor_id:
                raise models.ValidationError("El acta no tiene profesor.")
            # Atributo sencillo
            if record.profesor_id == record.acta_id.profesor_id:
                raise models.ValidationError("Ya está puesto el profesor que firmó el acta.")
            record.write({'profesor_id': record.acta_id.profesor_id.id})

    # Rechazar de una vez todas las reclamaciones que llevan más de 30 días pendientes
    def btn_rechazar_caducadas(self):
        limite = fields.Date.today() - timedelta(days=DIAS_CADUCIDAD)
        caducadas = self.search([('selEstado', '=', 'pendiente'), ('dFecha', '<', limite)])
        # FK
        if not caducadas:
            raise models.ValidationError(f"No hay reclamaciones con más de {DIAS_CADUCIDAD} días pendientes.")
        # Todas con los mismos valores: un solo write (opción 3 del Tema 6)
        caducadas.write({'selEstado': 'rechazada',
                         'sResolucion': f"Rechazada automáticamente: más de {DIAS_CADUCIDAD} días sin resolver."})
