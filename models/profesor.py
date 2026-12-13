# -*- coding: utf-8 -*-
import re

from odoo import models, fields, api

MAX_DESPACHO = 30
# Despacho con el formato edificio.planta.número. Ej: 11.2.14
REGEX_DESPACHO = r'^\d{1,2}\.\d{1,2}\.\d{1,3}$'
MAX_POR_DESPACHO = 2      # como mucho dos profesores comparten despacho
MAX_HORAS = 300           # horas de clase que puede impartir un profesor como máximo

class Profesor(models.Model):
    _name = 'uprofe.profesor'
    _description = 'UPROFE Profesor'
    _order = 'sApellidos asc, name asc'

    # Herencia por delegación: cada profesor es una persona
    _inherits = {'uprofe.persona': 'persona_id'}

    persona_id = fields.Many2one('uprofe.persona', string="Persona", required=True, ondelete='cascade') # Aquí si ponemos el ondelete. Se ha visto un caso similar en el Tema 5
    departamento_id = fields.Many2one('uprofe.departamento', string="Departamento", ondelete='restrict')
    #hola soy paco, pongo la relacion con usuario jejo
    usuario_id = fields.Many2one('uprofe.usuario',string="Usuario")
    # Campos propios de Profesor
    sDespacho = fields.Char(string="Despacho", help="Despacho del profesor. Por ejemplo: 11.2.14")
    bDoctor = fields.Boolean(string="Doctor", default=False, help="Marcar si el profesor es doctor")
    bTutor_interno = fields.Boolean(string="Tutor interno", default=False, help="Marcar si el profesor puede tutorizar alumnos internos")
    
    # Las relaciones con asignaturas y tutorías se añadirán cuando existan esos modelos.
    
    # Un profesor imparte varias sesiones (0,N) y una sesión la pueden impartir varios profesores (1,N): Many2many.
    sesion_ids = fields.Many2many('uprofe.sesion', string="Sesiones")

    # Tipos de sesión que imparte de verdad, calculado a partir de sus sesiones
    tipo_sesion_ids = fields.Many2many('uprofe.tipo_sesion', string="Tipos de sesión que imparte", compute='_compute_tipo_sesion_ids')

    selDoctor = fields.Selection([('no', 'No doctor'), ('si', 'Doctor')], string="¿Doctor?", compute='_compute_pivot', store=True)
    selTutor_interno = fields.Selection([('no', 'No es tutor interno'), ('si', 'Tutor interno')], string="¿Tutor interno?", compute='_compute_pivot', store=True)
    # Horas de clase que imparte en total
    fHoras_impartidas = fields.Float(string="Horas impartidas", compute='_compute_horas_impartidas')

    # Una persona solo puede ser un profesor una vez
    _sql_constraints = [
        ('persona_unique', 'unique(persona_id)', 'Esta persona ya está registrada como profesor.'),
    ]

    @api.depends('sesion_ids.tipo_sesion_id')
    def _compute_tipo_sesion_ids(self):
        for record in self:
            record.tipo_sesion_ids = record.sesion_ids.mapped('tipo_sesion_id') # eb, epd, ...

    @api.depends('sesion_ids.fDuracion')
    def _compute_horas_impartidas(self):
        for record in self:
            record.fHoras_impartidas = sum(record.sesion_ids.mapped('fDuracion')) # 1, 1.5, ...

    @api.depends('bDoctor', 'bTutor_interno')
    def _compute_pivot(self):
        for record in self:
            record.selDoctor = 'si' if record.bDoctor else 'no'
            record.selTutor_interno = 'si' if record.bTutor_interno else 'no'

    # Ni 0 ni mayor que 30
    @api.constrains('sDespacho')
    def _check_despacho(self):
        for record in self:
            if record.sDespacho:
                despacho = record.sDespacho.strip()
                if not despacho:
                    raise models.ValidationError("El despacho no puede estar vacío.")
                if len(despacho) > MAX_DESPACHO:
                    raise models.ValidationError(f"El despacho no puede tener más de {MAX_DESPACHO} caracteres.")

    # Despacho sin espacios a los extremos
    @api.onchange('sDespacho')
    def _onchange_despacho(self):
        if self.sDespacho:
            self.sDespacho = self.sDespacho.strip()

    #soy paco, meto esto aquí para mi modelo de tribunal_tf
    def unlink(self):
        #un profesor que está en un tribunal no se borra sin antes sustituirlo
        tribunales = self.env['uprofe.tribunal_tf'].search([('profesor_ids', 'in', self.ids)])
        if tribunales:
            raise models.ValidationError(
                f"No se puede borrar: pertenece a los tribunales {', '.join(tribunales.mapped('sNum_tribunal'))}. "
                f"Sustitúyelo primero en cada uno de ellos.")
        return super().unlink()      

    # Formato del despacho: edificio.planta.número
    @api.constrains('sDespacho')
    def _check_formato_despacho(self):
        for record in self:
            if record.sDespacho and not re.match(REGEX_DESPACHO, record.sDespacho.strip()):
                raise models.ValidationError("El despacho debe tener el formato edificio.planta.número (por ejemplo: 11.2.14).")

    # Como mucho dos profesores en el mismo despacho
    @api.constrains('sDespacho')
    def _check_ocupacion_despacho(self):
        for record in self:
            if record.sDespacho:
                companeros = self.search([('id', '!=', record.id), ('sDespacho', '=', record.sDespacho.strip())])
                if len(companeros) >= MAX_POR_DESPACHO:
                    raise models.ValidationError(f"El despacho {record.sDespacho} ya lo comparten {', '.join(companeros.mapped('name'))}.")

    # Solo un doctor puede ser tutor interno
    @api.constrains('bDoctor', 'bTutor_interno')
    def _check_tutor_doctor(self):
        for record in self:
            if record.bTutor_interno and not record.bDoctor:
                raise models.ValidationError("Solo un profesor doctor puede ser tutor interno.")

    # Un máximo de horas de clase
    @api.constrains('sesion_ids')
    def _check_horas(self):
        for record in self:
            if record.fHoras_impartidas > MAX_HORAS:
                raise models.ValidationError(f"Un profesor no puede impartir más de {MAX_HORAS} horas de clase.")

    """REGLAS DE NEGOCIO (botones de la cabecera). Como en los btn_submit del gym, pero antes de escribir
    se valida: los atributos sencillos, las claves ajenas (FK) y el estado (si el botón se puede pulsar)"""

    # Nombrar tutor interno
    def btn_hacer_tutor(self):
        for record in self:
            # Atributo sencillo: solo un doctor puede ser tutor interno
            if not record.bDoctor:
                raise models.ValidationError(f"{record.name} {record.sApellidos} no es doctor: no puede ser tutor interno.")
            # FK: tiene que ser de un departamento
            if not record.departamento_id:
                raise models.ValidationError(f"Asigna un departamento a {record.name} {record.sApellidos} antes de hacerlo tutor interno.")
            # Botón
            if record.bTutor_interno:
                raise models.ValidationError(f"{record.name} {record.sApellidos} ya es tutor interno.")
        # Todos con el mismo valor: un solo write para todos los registros (opción 3 del Tema 6)
        self.write({'bTutor_interno': True})

    # Quitar de tutor interno
    def btn_quitar_tutor(self):
        for record in self:
            if not record.bTutor_interno:
                raise models.ValidationError(f"{record.name} {record.sApellidos} no es tutor interno.")
        self.write({'bTutor_interno': False})

    # Quitar el doctorado (si se marcó por error): también deja de ser tutor interno
    def btn_quitar_doctor(self):
        for record in self:
            if not record.bDoctor:
                raise models.ValidationError(f"{record.name} {record.sApellidos} no es doctor.")
        # Los dos campos en la misma operación
        self.write({'bDoctor': False, 'bTutor_interno': False})

    # Quitar al profesor de las sesiones que aún no se han dado (como btn_submit_to_cancelado del gym en la EPD 6)
    def btn_quitar_sesiones_futuras(self):
        hoy = fields.Datetime.now()
        for record in self:
            futuras = record.sesion_ids.filtered(lambda s: s.dtInicio > hoy)
            # FK
            if not futuras:
                raise models.ValidationError(f"{record.name} {record.sApellidos} no tiene sesiones futuras.")
            # FK: las sesiones en las que es el único profesor se quedarían sin nadie
            solo_el = futuras.filtered(lambda s: len(s.profesor_ids) == 1)
            if solo_el:
                raise models.ValidationError(f"{record.name} es el único profesor de {', '.join(solo_el.mapped('name'))}: "
                                             "asigna antes otro profesor a esas sesiones.")
            # (3, id): quita la relación sin borrar la sesión. Todas las tuplas en un solo write
            record.write({'sesion_ids': [(3, sesion.id) for sesion in futuras]})

    # Abrir el calendario con las sesiones del profesor
    def btn_ver_sesiones(self):
        self.ensure_one()
        if not self.sesion_ids:
            raise models.ValidationError(f"{self.name} {self.sApellidos} no tiene sesiones.")
        return {
            'name': f"Sesiones de {self.name}",
            'type': 'ir.actions.act_window',
            'res_model': 'uprofe.sesion',
            'view_mode': 'calendar,list,form',
            'domain': [('profesor_ids', 'in', self.ids)],
        }
