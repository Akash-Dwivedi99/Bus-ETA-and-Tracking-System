"""Save driver GPS updates and build student bus tracking data."""

from datetime import datetime
from math import atan2, cos, radians, sin, sqrt

from backend.config import AVG_SPEED_KMPH, REACHED_RADIUS_KM
from backend.database.db import (
    fetch_latest_location,
    fetch_route_stops,
    get_conn,
    insert_bus_location,
)


def record_location(bus_id, lat, lng):
    """Save one GPS point reported by the driver's browser."""
    connection = get_conn()
    try:
        cursor = connection.cursor()
        insert_bus_location(cursor, bus_id, lat, lng, datetime.utcnow())
        connection.commit()
        cursor.close()
    finally:
        connection.close()


def get_latest_location(bus_id):
    """Return the latest saved GPS point for a bus, or None."""
    connection = get_conn()
    try:
        cursor = connection.cursor(dictionary=True)
        location = fetch_latest_location(cursor, bus_id)
        cursor.close()
        return location
    finally:
        connection.close()


def haversine_km(lat1, lng1, lat2, lng2):
    """Return the straight-line distance between two coordinates in km."""
    earth_radius_km = 6371.0
    lat1, lat2 = radians(lat1), radians(lat2)
    delta_lat = radians(lat2 - lat1)
    delta_lng = radians(lng2 - lng1)
    value = sin(delta_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(delta_lng / 2) ** 2
    return earth_radius_km * 2 * atan2(sqrt(value), sqrt(1 - value))


def build_stop_payload(stops, bus_lat, bus_lng):
    """Mark reached/next stops and estimate arrival times from distance."""
    if not stops:
        return []

    distances = [haversine_km(bus_lat, bus_lng, stop["lat"], stop["lng"]) for stop in stops]
    closest_index = min(range(len(stops)), key=lambda index: distances[index])
    result = []
    next_stop_found = False
    distance_to_stop = None

    for index, stop in enumerate(stops):
        if index < closest_index:
            reached, is_next, eta_min = True, False, None
        elif index == closest_index:
            reached = distances[index] <= REACHED_RADIUS_KM
            is_next = not reached
            eta_min = round(distances[index] / AVG_SPEED_KMPH * 60, 1) if is_next else None
            if is_next:
                distance_to_stop = distances[index]
                next_stop_found = True
        else:
            reached = False
            if not next_stop_found:
                is_next = True
                next_stop_found = True
                distance_to_stop = distances[index]
            else:
                is_next = False
                previous_stop = stops[index - 1]
                distance_to_stop += haversine_km(
                    previous_stop["lat"], previous_stop["lng"], stop["lat"], stop["lng"]
                )
            eta_min = round(distance_to_stop / AVG_SPEED_KMPH * 60, 1)

        result.append({
            "name": stop["name"],
            "lat": stop["lat"],
            "lng": stop["lng"],
            "reached": reached,
            "next": is_next,
            "eta_min": eta_min,
        })

    return result


def get_tracking_data(bus_id):
    """Return location, ordered stops, and basic ETA for the student page."""
    location = get_latest_location(bus_id)
    if not location:
        return None

    connection = get_conn()
    try:
        cursor = connection.cursor(dictionary=True)
        stops = fetch_route_stops(cursor, bus_id)
        cursor.close()
    finally:
        connection.close()

    stop_data = build_stop_payload(stops, location["lat"], location["lng"])
    next_stop = next((stop for stop in stop_data if stop["next"]), None)
    return {
        "bus": {"lat": location["lat"], "lng": location["lng"]},
        "stops": stop_data,
        "eta_min": next_stop["eta_min"] if next_stop else None,
        "next_stop_name": next_stop["name"] if next_stop else None,
        "distance_km": round(
            haversine_km(location["lat"], location["lng"], next_stop["lat"], next_stop["lng"]), 2
        ) if next_stop else None,
        "last_updated": location["recorded_at"].isoformat(),
    }
