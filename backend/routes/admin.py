"""Admin endpoints for buses, routes, and stops."""

from flask import Blueprint, jsonify, request
from backend.services.trip_service import (
    add_stop,
    create_route,
    list_buses,
    list_routes,
    list_stops_for_route,
    register_bus,
)

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/api/buses", methods=["GET"])
def get_buses():
    return jsonify(list_buses())


@admin_bp.route("/api/buses", methods=["POST"])
def create_bus():
    data = request.get_json(silent=True) or {}
    bus_id = data.get("id")
    bus_number = data.get("bus_number")
    route_id = data.get("route_id")
    if not bus_id or not bus_number or not route_id:
        return jsonify({"error": "id, bus_number and route_id are required"}), 400

    register_bus(bus_id, bus_number, route_id)
    return jsonify({"id": bus_id, "bus_number": bus_number, "route_id": route_id}), 201


@admin_bp.route("/api/routes", methods=["GET"])
def get_routes():
    return jsonify(list_routes())


@admin_bp.route("/api/routes", methods=["POST"])
def create_route_route():
    data = request.get_json(silent=True) or {}
    name = data.get("name")
    if not name:
        return jsonify({"error": "name is required"}), 400

    route_id = create_route(name)
    return jsonify({"id": route_id, "name": name}), 201


@admin_bp.route("/api/routes/<int:route_id>/stops", methods=["GET"])
def get_route_stops(route_id):
    return jsonify(list_stops_for_route(route_id))


@admin_bp.route("/api/stops", methods=["POST"])
def create_stop():
    data = request.get_json(silent=True) or {}
    route_id = data.get("route_id")
    name = data.get("name")
    lat = data.get("lat")
    lng = data.get("lng")
    stop_order = data.get("stop_order")
    if None in (route_id, name, lat, lng, stop_order):
        return jsonify({"error": "route_id, name, lat, lng and stop_order are required"}), 400

    stop_id = add_stop(route_id, name, lat, lng, stop_order)
    return jsonify({"id": stop_id, "route_id": route_id, "name": name}), 201
