# -*- coding: utf-8 -*-
import re

from odoo import models, fields, api
from stdnum.es import nif  # Librería que ya viene instalada con Odoo, usada por el módulo base_vat

# Límites y formatos
MAX_NOMBRE = 50
MAX_APELLIDOS = 100
# Letras (con tildes, ñ y ü), espacios, guiones y apóstrofe Ej: "José Ignacio", "Pérez-Castejón", "O'Neill"
REGEX_TEXTO = r"^[A-Za-zÁÉÍÓÚáéíóúÑñÜü' -]+$"
REGEX_CORREO = r'^[\w\.-]+@[\w\.-]+\.\w+$'  
# 9 cifras empezando por 6, 7, 8 o 9, con +34 delante opcional. Ej: 612345678, +34954123456
REGEX_TELEFONO = r'^(\+34)?[6789]\d{8}$'

class Persona(models.Model):
    _name = 'uprofe.persona'
    _description = 'UPROFE Persona'
    _order = 'name asc'  # Igual que en USUARIO

    """Herencia por delegación: cada persona tiene un contacto de Odoo (res.partner) y usa sus campos como si fueran propios:
    name (nombre), email, phone (teléfono), ..."""
    _inherits = {'res.partner': 'partner_id'}

    partner_id = fields.Many2one('res.partner', string="Contacto", required=True, ondelete='cascade')

    # Campos propios de Persona
    sApellidos = fields.Char(string="Apellidos", required=True)
    sDni = fields.Char(string="DNI", size=9, required=True, help="Inserte el DNI o NIE de la persona")
    
    inventario_ids = fields.One2many('uprofe.inventario', 'responsable_id', string="Inventarios asociados")

    direccion_id = fields.Many2one('uprofe.direccion', string="Dirección", required=True)

    # Lado inverso de la herencia por delegación de Profesor, Alumno, Investigador y Tutor externo.
    # Una persona solo tiene uno de esos roles (lo comprueban Alumno e Investigador)
    profesor_ids = fields.One2many('uprofe.profesor', 'persona_id', string="Profesor")
    alumno_ids = fields.One2many('uprofe.alumno', 'persona_id', string="Alumno")
    investigador_ids = fields.One2many('uprofe.investigador', 'persona_id', string="Investigador")
    tutor_externo_ids = fields.One2many('uprofe.tutor_externo', 'persona_id', string="Tutor externo")
    # Campo computado (store=True para poder usarlo en los filtros y en el panel de búsqueda)
    selRol = fields.Selection([('ninguno', 'Sin rol'),
                               ('profesor', 'Profesor'),
                               ('alumno', 'Alumno'),
                               ('investigador', 'Investigador'),
                               ('tutor_externo', 'Tutor externo')],
                              string="Rol", compute='_compute_rol', store=True)
    
    """Unicidad del DNI: crea un índice sobre la columna, así Postgre no lee la tabla entera para comprobarlo. (El correo y el
    teléfono no se pueden hacer así porque se guardan en la tabla de res.partner, no en la de persona)"""
    _sql_constraints = [
        ('dni_unique', 'unique("sDni")', 'Ya existe una persona con este DNI.'),
    ]

    """VALIDACIONES (@api.constrains): impiden guardar si algo está mal name, email y phone vienen de res.partner: hay que añadir
    'partner_id' para que la validación salte también al crear la persona."""

    # Formato y letra del DNI
    @api.constrains('sDni')
    def _check_dni(self):
        for record in self:  # cada persona que se está creando o modificando (en caché => no hay acceso a BD)
            if not nif.is_valid(record.sDni):
                raise models.ValidationError("El DNI/NIE no es válido.")

    # Nombre: no vacío, máximo de caracteres y solo letras
    @api.constrains('name', 'partner_id')
    def _check_nombre(self):
        for record in self:
            nombre = record.name
            if not nombre or nombre.strip() == '':
                raise models.ValidationError("El nombre no puede estar vacío.")
            nombre = nombre.strip()
            if len(nombre) > MAX_NOMBRE:
                raise models.ValidationError(f"El nombre no puede tener más de {MAX_NOMBRE} caracteres.")
            if not re.match(REGEX_TEXTO, nombre):
                raise models.ValidationError("El nombre solo puede contener letras, espacios, guiones y apóstrofe.")

    # Apellidos: no vacíos, máximo de caracteres y solo letras
    @api.constrains('sApellidos')
    def _check_apellidos(self):
        for record in self:
            apellidos = record.sApellidos
            if not apellidos or apellidos.strip() == '':
                raise models.ValidationError("Los apellidos no pueden estar vacíos.")
            apellidos = apellidos.strip()
            if len(apellidos) > MAX_APELLIDOS:
                raise models.ValidationError(f"Los apellidos no pueden tener más de {MAX_APELLIDOS} caracteres.")
            if not re.match(REGEX_TEXTO, apellidos):
                raise models.ValidationError("Los apellidos solo pueden contener letras, espacios, guiones o apóstrofe.")

    # Correo: obligatorio, con formato de correo y único
    @api.constrains('email', 'partner_id')
    def _check_correo(self):
        for record in self:
            correo = (record.email or '').strip()
            if not correo:
                raise models.ValidationError("El correo electrónico no puede estar vacío.")
            if not re.match(REGEX_CORREO, correo):
                raise models.ValidationError("El correo electrónico no es válido.")
            # =ilike: no distingue mayúsculas (pepe@upo.es = PEPE@upo.es)
            if self.search([('id', '!=', record.id), ('email', '=ilike', correo)], limit=1):
                raise models.ValidationError("Ya existe una persona con este correo electrónico.")

    # Teléfono: obligatorio, solo números (9 cifras, +34 opcional) y único
    @api.constrains('phone', 'partner_id')
    def _check_telefono(self):
        for record in self:
            telefono = record.phone
            if not telefono or telefono.replace(' ', '') == '':
                raise models.ValidationError("El teléfono no puede estar vacío.")
            telefono = telefono.replace(' ', '')
            if not re.match(REGEX_TELEFONO, telefono):
                raise models.ValidationError("El teléfono debe tener 9 cifras y empezar por 6, 7, 8 o 9 (también puede empezar por +34).")
            if self.search([('id', '!=', record.id), ('phone', '=', telefono)], limit=1):
                raise models.ValidationError("Ya existe una persona con este teléfono.")

    """ONCHANGE: solo en el formulario, mientras se escribe. Dejan los datos
    limpios (así las validaciones y la unicidad comparan bien).
    Siempre con if: el onchange también se ejecuta con el campo vacío. Si no se pone, da false y False.strip(), por ejemplo, no existe """

    # DNI en mayúsculas, sin espacios ni guiones
    @api.onchange('sDni')
    def _onchange_dni(self):
        if self.sDni:
            self.sDni = nif.compact(self.sDni)

    # Nombre y apellidos sin espacios sobrantes y con la inicial en mayúscula
    @api.onchange('name')
    def _onchange_nombre(self):
        if self.name:
            self.name = self.name.strip().title()

    @api.onchange('sApellidos')
    def _onchange_apellidos(self):
        if self.sApellidos:
            self.sApellidos = self.sApellidos.strip().title()

    # Correo en minúsculas y sin espacios
    @api.onchange('email')
    def _onchange_correo(self):
        if self.email:
            self.email = self.email.strip().lower()

    # Teléfono sin espacios
    @api.onchange('phone')
    def _onchange_telefono(self):
        if self.phone:
            self.phone = self.phone.replace(' ', '')

    @api.depends('profesor_ids', 'alumno_ids', 'investigador_ids', 'tutor_externo_ids')
    def _compute_rol(self):
        for record in self:
            if record.profesor_ids:
                record.selRol = 'profesor'
            elif record.alumno_ids:
                record.selRol = 'alumno'
            elif record.investigador_ids:
                record.selRol = 'investigador'
            elif record.tutor_externo_ids:
                record.selRol = 'tutor_externo'
            else:
                record.selRol = 'ninguno'

    """REGLAS DE NEGOCIO (botones de la cabecera del formulario). Como en los btn_submit del gym, pero antes
    de escribir se valida: los atributos sencillos, las claves ajenas (FK) y el estado (si el botón se puede pulsar).
    No se usa create() ni unlink(): todo se hace con write() y las tuplas del Tema 6"""

    # Dar de alta a la persona como profesor
    def btn_hacer_profesor(self):
        for record in self:
            # Atributos sencillos
            if not record.sDni or not record.email:
                raise models.ValidationError("Rellena el DNI y el correo antes de dar de alta al profesor.")
            # FK
            if not record.direccion_id:
                raise models.ValidationError("La persona tiene que tener una dirección.")
            # Botón: solo si todavía no tiene ningún rol (alumno, profesor, investigador o tutor externo)
            if record.selRol != 'ninguno':
                raise models.ValidationError(f"{record.name} {record.sApellidos} ya tiene otro rol: una persona solo puede tener uno.")
        # (0, 0, {...}): crea el profesor desde la relación. Un solo write para todos los registros
        self.write({'profesor_ids': [(0, 0, {'bDoctor': False})]})

    # Quitar a la persona de profesores (la persona no se borra)
    def btn_quitar_profesor(self):
        for record in self:
            # Botón
            if record.selRol != 'profesor':
                raise models.ValidationError(f"{record.name} {record.sApellidos} no es profesor.")
            # FK: si imparte sesiones, antes hay que quitárselas
            if record.profesor_ids.sesion_ids:
                raise models.ValidationError(f"{record.name} {record.sApellidos} imparte sesiones: quítaselas antes.")
            # FK: si está en algún tribunal, antes hay que sacarlo
            if self.env['uprofe.tribunal_tf'].search_count([('profesor_ids', 'in', record.profesor_ids.ids)]):
                raise models.ValidationError(f"{record.name} {record.sApellidos} está en algún tribunal: sácalo antes.")
            # (2, id): borra el profesor de la base de datos (en lugar de unlink)
            record.write({'profesor_ids': [(2, record.profesor_ids.id)]})

    # Quitar a la persona de alumnos (la persona no se borra)
    def btn_quitar_alumno(self):
        for record in self:
            # Botón
            if record.selRol != 'alumno':
                raise models.ValidationError(f"{record.name} {record.sApellidos} no es alumno.")
            # FK: si está matriculado en sesiones, antes hay que desmatricularlo
            if record.alumno_ids.sesion_ids:
                raise models.ValidationError(f"{record.name} {record.sApellidos} está matriculado en sesiones: desmatricúlalo antes.")
            # (2, id): borra el alumno de la base de datos
            record.write({'alumno_ids': [(2, record.alumno_ids.id)]})

    """Los onchange solo actúan en el formulario. Este botón deja igual de limpios los datos de las personas
    que se han creado de otra forma (desde un CSV o desde Profesor y Alumno)"""
    def btn_limpiar_datos(self):
        for record in self:
            # Atributos sencillos
            if not record.name or not record.sApellidos or not record.sDni:
                raise models.ValidationError("El nombre, los apellidos y el DNI no pueden estar vacíos.")
            if not record.email or not record.phone:
                raise models.ValidationError("El correo y el teléfono no pueden estar vacíos.")
            # Cada persona tiene sus propios valores: un write por registro
            record.write({
                'sDni': nif.compact(record.sDni),
                'name': record.name.strip().title(),
                'sApellidos': record.sApellidos.strip().title(),
                'email': record.email.strip().lower(),
                'phone': record.phone.replace(' ', ''),
            })

    # Correo de la UPO: iniciales del nombre y tres letras de cada apellido (como jimunsot@alu.upo.es).
    # Los alumnos tienen @alu.upo.es, y los profesores y los investigadores @upo.es
    def btn_correo_upo(self):
        for record in self:
            # Atributos sencillos
            if not record.name or not record.sApellidos:
                raise models.ValidationError("Hacen falta el nombre y los apellidos.")
            # FK: solo tienen correo de la UPO los alumnos, los profesores y los investigadores (no los tutores externos)
            if record.selRol in ('ninguno', 'tutor_externo'):
                raise models.ValidationError(f"{record.name} {record.sApellidos} no es alumno, profesor ni investigador de la UPO.")
            # Botón: si ya lo tiene, no se cambia
            if record.email and record.email.endswith('upo.es'):
                raise models.ValidationError(f"{record.name} {record.sApellidos} ya tiene el correo de la UPO.")
            usuario = ''
            for nombre in record.name.split():
                usuario += nombre[0]
            for apellido in record.sApellidos.split():
                usuario += apellido[:3]
            usuario = usuario.lower()
            for letra, cambio in [('á', 'a'), ('é', 'e'), ('í', 'i'), ('ó', 'o'), ('ú', 'u'), ('ü', 'u'), ('ñ', 'n'), ("'", ''), ('-', '')]:
                usuario = usuario.replace(letra, cambio)
            if record.selRol == 'alumno':
                correo = usuario + '@alu.upo.es'
            else:
                correo = usuario + '@upo.es'
            # Si el correo ya lo tiene otra persona, salta la validación _check_correo
            record.write({'email': correo})
