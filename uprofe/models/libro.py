from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError
import re
from datetime import date

class Libro(models.Model):
    _name = 'uprofe.libro'
    _description = 'Libro de la Biblioteca'

    sIsbn = fields.Char(string='ISBN', required=True)
    name = fields.Char(string='Título', required=True)
    sAutor = fields.Char(string='Autor')
    anio_publicacion = fields.Integer(string='Año de publicación', default=2020)
    ejemplares_totales = fields.Integer(string='Ejemplares totales', default=1, required=True)

    tipo = fields.Selection([
        ('texto', 'Texto'),
        ('consulta', 'Consulta'),
        ('literatura', 'Literatura')
    ], string='Tipo')


    # Relación con préstamo. 
    prestamo_ids = fields.One2many('uprofe.prestamo', 'libro_id', string='Historial de préstamos')

    esta_descatalogado = fields.Boolean(string='Descatalogado', default=False)

    estado = fields.Selection([
        ('disponible', 'Disponible'),
        ('agotado', 'Sin ejemplares'),
        ('descatalogado', 'Descatalogado')
    ], string='Estado', compute='_compute_estado', store=True)

    ejemplares_disponibles = fields.Integer(
        string='Ejemplares disponibles',
        compute='_compute_disponibilidad',
        store=True
    )
    
    total_prestamos = fields.Integer(
        string='Veces prestado',
        compute='_compute_total_prestamos',
        store=True
    )

    _sql_constraints = [
        ('isbn_unique', 'UNIQUE(sIsbn)', 'Ya existe un libro registrado con este mismo ISBN.')
    ]

    # Comprueba que el ISBN tenga exactamente 10 o 13 dígitos numéricos.
    @api.constrains('sIsbn')
    def _check_isbn_valido(self):
        for record in self:
            if record.sIsbn:
                isbn_limpio = re.sub(r'[^0-9X]', '', record.sIsbn.upper())
                if len(isbn_limpio) not in (10, 13):
                    raise ValidationError("El ISBN debe tener exactamente 10 o 13 caracteres válidos.")

    # Verifica que el año de publicación sea coherente (entre 1450 y el año actual).
    @api.constrains('anio_publicacion')
    def _check_anio_publicacion(self):
        anio_actual = date.today().year
        for record in self:
            if record.anio_publicacion and (record.anio_publicacion < 1450 or record.anio_publicacion > anio_actual):
                raise ValidationError(f"El año de publicación debe estar entre 1450 y {anio_actual}.")

    # Impide guardar un libro con 0 o menos ejemplares totales.
    @api.constrains('ejemplares_totales')
    def _check_ejemplares_positivos(self):
        for record in self:
            if record.ejemplares_totales <= 0:
                raise ValidationError("El número de ejemplares totales debe ser al menos 1.")

    @api.constrains('ejemplares_totales')
    def _check_ejemplares_prestados(self):
        for record in self:
            prestamos_activos = len(record.prestamo_ids.filtered(lambda p: not p.dFechaDevolucion))
            if record.ejemplares_totales < prestamos_activos:
                raise ValidationError(
                    f"No puedes indicar {record.ejemplares_totales} ejemplares totales: "
                    f"hay {prestamos_activos} ejemplares prestados pendientes de devolución."
                )

    # Exige que el título tenga al menos 2 caracteres.
    @api.constrains('name', 'sAutor')
    def _check_titulo_autor(self):
        for record in self:
            if record.name and len(record.name.strip()) < 2:
                raise ValidationError("El título del libro debe tener al menos 2 caracteres.")


    # Calcula ÚNICAMENTE los ejemplares disponibles
    @api.depends('ejemplares_totales', 'prestamo_ids', 'prestamo_ids.dFechaDevolucion')
    def _compute_disponibilidad(self):
        for record in self:
            prestamos_activos = len(record.prestamo_ids.filtered(lambda p: not p.dFechaDevolucion))
            disponibles = record.ejemplares_totales - prestamos_activos
            record.ejemplares_disponibles = max(disponibles, 0)

    # Calcula ÚNICAMENTE el estado basándose en los ejemplares y si está descatalogado
    @api.depends('ejemplares_disponibles', 'esta_descatalogado')
    def _compute_estado(self):
        for record in self:
            if record.esta_descatalogado:
                record.estado = 'descatalogado'
            elif record.ejemplares_disponibles == 0:
                record.estado = 'agotado'
            else:
                record.estado = 'disponible'


    # Contabiliza el histórico total de préstamos del libro.
    @api.depends('prestamo_ids')
    def _compute_total_prestamos(self):
        for record in self:
            record.total_prestamos = len(record.prestamo_ids)

    # Formatea el ISBN eliminando espacios extra al escribirlo
    # y si no se indica autor, sugiere automáticamente el tipo 'consulta'.
    @api.onchange('sIsbn', 'sAutor')
    def _onchange_limpiar_datos(self):
        if self.sIsbn:
            self.sIsbn = self.sIsbn.strip().upper()
        if not self.sAutor:
            self.tipo = 'consulta'

    # Normaliza el título y autor (formato Título)
    # antes de insertar el registro en la base de datos.
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name'):
                vals['name'] = vals['name'].strip().title()
            if vals.get('sAutor'):
                vals['sAutor'] = vals['sAutor'].strip().title()
        return super().create(vals_list)


    def action_reactivar_libro(self):
        for record in self:
            record.esta_descatalogado = False


    def action_marcar_descatalogado(self):
        for record in self:
            if record.ejemplares_disponibles < record.ejemplares_totales:
                raise UserError("No puedes descatalogar este libro mientras haya ejemplares prestados pendientes de devolución.")
            record.esta_descatalogado = True
