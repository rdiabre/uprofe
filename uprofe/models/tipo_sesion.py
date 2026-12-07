# -*- coding: utf-8 -*-
import re
from datetime import timedelta

from odoo import models, fields, api

MAX_NOMBRE = 50
# Solo letras (con tildes, ñ y ü) y espacios. Ej: "Seminario", "Tutoría colectiva"
REGEX_NOMBRE = r"^[A-Za-zÁÉÍÓÚáéíóúÑñÜü ]+$"
# Nombres de los tipos predefinidos del desplegable
NOMBRES = {'eb': 'Enseñanzas Básicas', 'epd': 'Enseñanzas Prácticas y de Desarrollo'}
# Duración máxima de una sesión de este tipo (en horas), igual que en Sesión
DURACION_MIN = 0.5
DURACION_MAX = 6.0
DURACION_ESTANDAR = 2.0

class TipoSesion(models.Model):
    _name = 'uprofe.tipo_sesion'
    _description = 'UPROFE Tipo de sesión'
    _order = 'name asc'

    # Desplegable para elegir el tipo. Si se elige "Otro", el tipo se escribe a mano en "name".
    selTipo = fields.Selection([('eb', 'Enseñanzas Básicas'),
                                ('epd', 'Enseñanzas Prácticas y de Desarrollo'),
                                ('otro', 'Otro'),
                                ], string="Tipo", required=True, default='eb')

    name = fields.Char(string="Tipo de sesión", required=True, default='Enseñanzas Básicas')

    # Lista de todas las sesiones de un tipo de sesión
    sesion_ids = fields.One2many('uprofe.sesion', 'tipo_sesion_id', string="Sesiones")

    # Lo que puede durar como mucho una sesión de este tipo
    fDuracion_max = fields.Float(string="Duración máxima (horas)", default=DURACION_ESTANDAR)
    
    # Unicidad de la clave primaria con índice en la base de datos
    _sql_constraints = [
        ('name_unique', 'unique(name)', 'Ya existe este tipo de sesión.'),
    ]

    @api.onchange('selTipo')
    def onchange_tipo(self):
        if self.selTipo == 'eb': 
            self.name = 'Enseñanzas Básicas'
        elif self.selTipo == 'epd':
            self.name = 'Enseñanzas Prácticas y de Desarrollo'
        else:
            self.name = ''
    
    # Por si no entran por formulario los datos, para que no haya incoherencia entre los tipos predfinidos y el nombre puesto
    @api.constrains('selTipo', 'name')
    def _check_tipo(self):
        for record in self: # Si no ponemos esto y los datos se reciben por un CSV = petardazo, porque self no es un registro sino varios
            if record.selTipo == 'eb' and record.name != 'Enseñanzas Básicas': 
                raise models.ValidationError('Si el tipo es "Enseñanzas Básicas", el nombre debe ser "Enseñanzas Básicas".')
            if record.selTipo == 'epd' and record.name != 'Enseñanzas Prácticas y de Desarrollo':
                raise models.ValidationError('Si el tipo es "Enseñanzas Prácticas y de Desarrollo", el nombre debe ser "Enseñanzas Prácticas y de Desarrollo".')
            
    # Tipo de sesión: no vacío, con máximo de caracteres y único sin distinguir mayúsculas
    @api.constrains('name')
    def _check_nombre(self):
        for record in self:
            nombre = record.name
            if not nombre or nombre.strip() == '':
                raise models.ValidationError("El tipo de sesión no puede estar vacío.")
            nombre = nombre.strip()
            if len(nombre) > MAX_NOMBRE:
                raise models.ValidationError(f"El tipo de sesión no puede tener más de {MAX_NOMBRE} caracteres.")
            if self.search([('id', '!=', record.id), ('name', '=ilike', nombre)], limit=1): # Variante de lo que hemos visto en clase (ilike). Con ilike, "Prácticas" está contenido en "Enseñanzas Prácticas ...", por tanto no se guardaría
                raise models.ValidationError("Ya existe este tipo de sesión.")

    """Sin espacios sobrantes y con la primera letra en mayúscula, respetando
    el resto tal como se escribe ("enseñanzas Básicas" -> "Enseñanzas Básicas")
    Siempre con "if": el onchange también se ejecuta con el campo vacío."""
    @api.onchange('name')
    def _onchange_nombre(self):
        if self.name:
            nombre = self.name.strip()
            self.name = nombre[:1].upper() + nombre[1:] # Solo cambia la primera letra
            
    # Campo computado (store=True para poder usarlo en la vista Graph)
    iNum_sesiones = fields.Integer( compute='_compute_estadisticas', string="Nº de sesiones", store=True)
    fHoras = fields.Float(compute='_compute_estadisticas', string="Horas programadas", store=True)
    
    @api.depends('sesion_ids', 'sesion_ids.fDuracion') # Si cambia el numero de sesiones o la duración de una de ellas, recalcula
    def _compute_estadisticas(self):
        for record in self:
            record.iNum_sesiones = len(record.sesion_ids) # Cuántas sesiones hay
            record.fHoras = sum(record.sesion_ids.mapped('fDuracion'))

    # Campos calculados que no se guardan
    iNum_profesores = fields.Integer(string="Nº de profesores", compute='_compute_profesores')
    fDuracion_media = fields.Float(string="Duración media (horas)", compute='_compute_profesores')

    @api.depends('sesion_ids.profesor_ids', 'sesion_ids.fDuracion')
    def _compute_profesores(self):
        for record in self:
            # mapped() junta los profesores de todas las sesiones sin repetirlos
            record.iNum_profesores = len(record.sesion_ids.mapped('profesor_ids'))
            if record.sesion_ids:
                record.fDuracion_media = sum(record.sesion_ids.mapped('fDuracion')) / len(record.sesion_ids)
            else:
                record.fDuracion_media = 0

    # El nombre solo puede tener letras y espacios
    @api.constrains('name')
    def _check_solo_letras(self):
        for record in self:
            if record.name and not re.match(REGEX_NOMBRE, record.name.strip()):
                raise models.ValidationError("El tipo de sesión solo puede tener letras y espacios.")

    # Si se elige "Otro", no se puede escribir el nombre de un tipo predefinido
    @api.constrains('selTipo', 'name')
    def _check_otro(self):
        for record in self:
            if record.selTipo == 'otro' and record.name:
                for nombre in NOMBRES.values():
                    if record.name.strip().lower() == nombre.lower():
                        raise models.ValidationError(f'"{nombre}" ya está en el desplegable: elígelo ahí en lugar de "Otro".')

    # La duración máxima entre media hora y 6 horas
    @api.constrains('fDuracion_max')
    def _check_duracion_max(self):
        for record in self:
            if record.fDuracion_max < DURACION_MIN or record.fDuracion_max > DURACION_MAX:
                raise models.ValidationError(f"La duración máxima debe estar entre {DURACION_MIN} y {DURACION_MAX} horas.")

    """REGLAS DE NEGOCIO (botones de la cabecera). Como en los btn_submit del gym, pero antes de escribir
    se valida: los atributos sencillos, las claves ajenas (FK) y el estado (si el botón se puede pulsar)"""

    # Ajustar la duración máxima a la de la sesión más larga
    def btn_ajustar_duracion(self):
        for record in self:
            # FK
            if not record.sesion_ids:
                raise models.ValidationError(f"No hay sesiones de {record.name}.")
            # sorted() del Tema 6: ordenadas por duración, la más larga es la última
            larga = record.sesion_ids.sorted(key=lambda s: s.fDuracion)[-1]
            # Atributo sencillo
            if larga.fDuracion == record.fDuracion_max:
                raise models.ValidationError(f"La duración máxima ya es la de la sesión más larga ({larga.fDuracion} horas).")
            record.write({'fDuracion_max': larga.fDuracion})

    # Volver a la duración estándar (2 horas) si ninguna sesión futura dura más
    def btn_restablecer_duracion(self):
        hoy = fields.Datetime.now()
        for record in self:
            # Botón
            if record.fDuracion_max == DURACION_ESTANDAR:
                raise models.ValidationError(f"La duración máxima ya es de {DURACION_ESTANDAR} horas.")
            # FK
            largas = record.sesion_ids.filtered(lambda s: s.dtInicio > hoy and s.fDuracion > DURACION_ESTANDAR)
            if largas:
                raise models.ValidationError(f"Hay {len(largas)} sesiones futuras de más de {DURACION_ESTANDAR} horas: recórtalas antes.")
        # Todos con el mismo valor: un solo write (opción 3 del Tema 6)
        self.write({'fDuracion_max': DURACION_ESTANDAR})

    # Recortar las sesiones futuras que duran más que la duración máxima
    def btn_recortar_sesiones(self):
        hoy = fields.Datetime.now()
        for record in self:
            largas = record.sesion_ids.filtered(lambda s: s.dtInicio > hoy and s.fDuracion > record.fDuracion_max)
            # FK
            if not largas:
                raise models.ValidationError(f"No hay sesiones futuras de más de {record.fDuracion_max} horas.")
            # Cada sesión acaba a una hora distinta: un write por sesión (timedelta, Tema 6)
            for sesion in largas:
                sesion.write({'dtFin': sesion.dtInicio + timedelta(hours=record.fDuracion_max)})

    # Pasar las sesiones de un tipo "Otro" a Enseñanzas Básicas (por ejemplo, si ese tipo ya no se usa)
    def btn_pasar_a_eb(self):
        eb = self.search([('selTipo', '=', 'eb')], limit=1)
        # FK
        if not eb:
            raise models.ValidationError("No existe el tipo Enseñanzas Básicas.")
        for record in self:
            # Botón
            if record.selTipo != 'otro':
                raise models.ValidationError('Solo se pueden pasar las sesiones de un tipo "Otro".')
            # FK
            if not record.sesion_ids:
                raise models.ValidationError(f"{record.name} no tiene sesiones.")
            # Todas las sesiones con el mismo valor: un solo write (opción 3 del Tema 6)
            record.sesion_ids.write({'tipo_sesion_id': eb.id})

    # Abrir las sesiones de este tipo
    def btn_ver_sesiones(self):
        self.ensure_one()
        if not self.sesion_ids:
            raise models.ValidationError(f"No hay sesiones de {self.name}.")
        return {
            'name': self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'uprofe.sesion',
            'view_mode': 'list,calendar,form',
            'domain': [('tipo_sesion_id', '=', self.id)],
        }
