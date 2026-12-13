
/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const MODELO_ESPACIO = "uprofe.espacio";
const MODELO_FRANJA = "resource.calendar.attendance";
const MODELO_RESERVA = "uprofe.reserva.horario";

function obtenerFechaLocal() {
    const hoy = new Date();
    const anio = hoy.getFullYear();
    const mes = String(hoy.getMonth() + 1).padStart(2, "0");
    const dia = String(hoy.getDate()).padStart(2, "0");

    return `${anio}-${mes}-${dia}`;
}

function minutos(hora) {
    return Math.round(hora * 60);
}

function formatearHora(hora) {
    const total = minutos(hora);
    const horas = Math.floor(total / 60);
    const mins = total % 60;

    return `${String(horas).padStart(2, "0")}:${String(mins).padStart(2, "0")}`;
}

export class ConsultaDisponibilidad extends Component {
    static template = "uprofe.ConsultaDisponibilidad";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");

        this.state = useState({
            espacios: [],
            espacioId: false,
            fecha: obtenerFechaLocal(),
            franjas: [],
            cargando: false,
            cargandoEspacios: true,
            mensaje: "",
        });

        onWillStart(async () => {
            await this.cargarEspacios();
        });
    }

    // Recuperar espacios y sus horarios asociados
    async cargarEspacios() {
        try {
            this.state.espacios = await this.orm.searchRead(
                MODELO_ESPACIO,
                [],
                ["name", "edificio_id", "horario_disponibilidad_ids"],
                { order: "name asc" }
            );
        } catch (error) {
            this.mostrarError(error);
        } finally {
            this.state.cargandoEspacios = false;
        }
    }

    get espacioSeleccionado() {
        return this.state.espacios.find(
            (espacio) => espacio.id === this.state.espacioId
        );
    }

    get totalFranjas() {
        return this.state.franjas.length;
    }

    get totalDisponibles() {
        return this.state.franjas.filter((franja) => franja.disponible).length;
    }

    get totalOcupadas() {
        return this.totalFranjas - this.totalDisponibles;
    }

    // Seleccionar espacio
    async onEspacioChange(ev) {
        this.state.espacioId = Number(ev.target.value) || false;
        await this.cargarDisponibilidad();
    }

    // Seleccionar fecha
    async onFechaChange(ev) {
        this.state.fecha = ev.target.value;
        await this.cargarDisponibilidad();
    }

    // Consultar disponibilidad
    async cargarDisponibilidad() {
        this.state.franjas = [];
        this.state.mensaje = "";

        const espacio = this.espacioSeleccionado;

        if (!espacio || !this.state.fecha) {
            return;
        }

        const calendarios = espacio.horario_disponibilidad_ids || [];

        if (!calendarios.length) {
            this.state.mensaje =
                "Este espacio no tiene horarios de disponibilidad asociados.";
            return;
        }

        this.state.cargando = true;

        try {
            // Obtener el día de la semana.
            // Odoo utiliza 0 para lunes y 6 para domingo.
            const [anio, mes, dia] = this.state.fecha.split("-").map(Number);
            const diaJS = new Date(Date.UTC(anio, mes - 1, dia)).getUTCDay();
            const diaSemana = String((diaJS + 6) % 7);

            // Buscar franjas válidas para el espacio y la fecha elegidos.
            const dominioFranjas = [
                ["calendar_id", "in", calendarios],
                ["dayofweek", "=", diaSemana],
                "|",
                ["date_from", "=", false],
                ["date_from", "<=", this.state.fecha],
                "|",
                ["date_to", "=", false],
                ["date_to", ">=", this.state.fecha],
            ];

            const franjas = await this.orm.searchRead(
                MODELO_FRANJA,
                dominioFranjas,
                [
                    "name",
                    "dayofweek",
                    "hour_from",
                    "hour_to",
                    "calendar_id",
                ],
                { order: "hour_from asc" }
            );

            if (!franjas.length) {
                this.state.mensaje =
                    "No hay franjas de disponibilidad configuradas para esta fecha.";
                return;
            }

            // Buscar reservas activas del mismo espacio y día.
            const reservas = await this.orm.searchRead(
                MODELO_RESERVA,
                [
                    ["espacio_id", "=", espacio.id],
                    ["dFecha_uso", "=", this.state.fecha],
                    ["state", "in", ["pendiente", "confirmada"]],
                ],
                ["name", "state", "franja_ids"]
            );

            // Obtener todas las franjas utilizadas en esas reservas.
            const reservasPorFranja = new Map();
            const idsFranjasReservadas = new Set();

            for (const reserva of reservas) {
                for (const franjaId of reserva.franja_ids || []) {
                    idsFranjasReservadas.add(franjaId);

                    if (!reservasPorFranja.has(franjaId)) {
                        reservasPorFranja.set(franjaId, []);
                    }

                    reservasPorFranja.get(franjaId).push(reserva);
                }
            }

            let franjasReservadas = [];

            if (idsFranjasReservadas.size) {
                franjasReservadas = await this.orm.searchRead(
                    MODELO_FRANJA,
                    [["id", "in", [...idsFranjasReservadas]]],
                    ["hour_from", "hour_to"]
                );
            }

            const reservadasPorId = new Map();

            for (const franja of franjasReservadas) {
                reservadasPorId.set(franja.id, franja);
            }

            // Calcular qué franjas están disponibles.
            this.state.franjas = franjas.map((franja) => {
                const inicio = minutos(franja.hour_from);
                const fin = minutos(franja.hour_to);

                const reservasSolapadas = [];

                for (const [franjaId, reservasAsociadas] of reservasPorFranja) {
                    const ocupada = reservadasPorId.get(franjaId);

                    if (!ocupada) {
                        continue;
                    }

                    const inicioOcupado = minutos(ocupada.hour_from);
                    const finOcupado = minutos(ocupada.hour_to);

                    if (inicio < finOcupado && fin > inicioOcupado) {
                        for (const reserva of reservasAsociadas) {
                            if (!reservasSolapadas.some((r) => r.id === reserva.id)) {
                                reservasSolapadas.push(reserva);
                            }
                        }
                    }
                }

                const reserva = reservasSolapadas[0] || false;

                return {
                    id: franja.id,
                    nombre: franja.name,
                    calendario: franja.calendar_id[1],
                    horaInicio: formatearHora(franja.hour_from),
                    horaFin: formatearHora(franja.hour_to),
                    disponible: reservasSolapadas.length === 0,
                    reservaId: reserva ? reserva.id : false,
                    reservaNombre: reserva ? reserva.name : "",
                    reservaEstado: reserva ? reserva.state : "",
                };
            });

        } catch (error) {
            this.mostrarError(error);
        } finally {
            this.state.cargando = false;
        }
    }

    // Actualizar consulta
    async actualizar() {
        await this.cargarDisponibilidad();
    }

    // Abrir una reserva existente
    abrirReserva(id) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Reserva",
            res_model: MODELO_RESERVA,
            res_id: id,
            views: [[false, "form"]],
            target: "current",
        });
    }

    formatearFecha(fecha) {
        if (!fecha) {
            return "-";
        }

        const [anio, mes, dia] = fecha.split("-");
        return `${dia}/${mes}/${anio}`;
    }

    mostrarError(error) {
        const mensaje =
            (error && error.data && error.data.message) ||
            (error && error.message) ||
            String(error);

        this.notification.add(mensaje, {
            title: "Error",
            type: "danger",
        });
    }
}

registry.category("actions").add(
    "uprofe.action_consulta_disponibilidad",
    ConsultaDisponibilidad
);
