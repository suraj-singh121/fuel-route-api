import math
import os
import uuid
import folium
import requests
from django.conf import settings
from .models import FuelStation
from .state_bounds import STATE_BOUNDS


FUEL_TANK_RANGE_MILES = 500


MILES_PER_GALLON = 10


def geocode_location(place_name):
   
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        "q": place_name,
        "format": "json",
        "countrycodes": "us",
        "limit": 1,
    }
    headers = {"User-Agent": "fuel-route-app"}

    response = requests.get(url, params=params, headers=headers, timeout=10)
    response.raise_for_status()
    results = response.json()

    if not results:
        return None

    lat = float(results[0]["lat"])
    lon = float(results[0]["lon"])
    return lat, lon


def get_route(start_coords, end_coords):
    
    start_lat, start_lon = start_coords
    end_lat, end_lon = end_coords

    url = (
        f"http://router.project-osrm.org/route/v1/driving/"
        f"{start_lon},{start_lat};{end_lon},{end_lat}"
    )
    params = {"overview": "full", "geometries": "geojson"}

    response = requests.get(url, params=params, timeout=15)
    response.raise_for_status()
    data = response.json()

    route = data["routes"][0]
    distance_miles = route["distance"] / 1609.34  
    duration_hours = route["duration"] / 3600     

  
    coordinates = route["geometry"]["coordinates"]

    return {
        "distance_miles": round(distance_miles, 2),
        "duration_hours": round(duration_hours, 2),
        "coordinates": coordinates,
    }


def haversine_miles(lat1, lon1, lat2, lon2):
    
    earth_radius = 3958.8
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    d_lat = lat2 - lat1
    d_lon = lon2 - lon1
    a = math.sin(d_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(d_lon / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))
    return earth_radius * c


def find_state_for_point(lat, lon):
    
    for state, box in STATE_BOUNDS.items():
        min_lon, min_lat, max_lon, max_lat = box
        if min_lon <= lon <= max_lon and min_lat <= lat <= max_lat:
            return state

    
    closest_state = None
    closest_distance = None
    for state, box in STATE_BOUNDS.items():
        min_lon, min_lat, max_lon, max_lat = box
        center_lat = (min_lat + max_lat) / 2
        center_lon = (min_lon + max_lon) / 2
        distance = haversine_miles(lat, lon, center_lat, center_lon)
        if closest_distance is None or distance < closest_distance:
            closest_distance = distance
            closest_state = state
    return closest_state


def get_points_along_route(coordinates, target_miles_list):
    
    points_found = {}

    if not target_miles_list:
        return points_found

    cumulative_distance = 0.0
    target_index = 0
    prev_lon, prev_lat = coordinates[0]

    for lon, lat in coordinates[1:]:
        cumulative_distance += haversine_miles(prev_lat, prev_lon, lat, lon)
        prev_lon, prev_lat = lon, lat

        while (target_index < len(target_miles_list)
               and cumulative_distance >= target_miles_list[target_index]):
            points_found[target_miles_list[target_index]] = (lat, lon)
            target_index += 1

        if target_index >= len(target_miles_list):
            break

    return points_found


def find_cheapest_station_in_state(state):
    
    return FuelStation.objects.filter(state=state).order_by("price").first()


def calculate_fuel_stops(coordinates, total_distance_miles):
   
    fuel_stops = []

    
    num_stops = int(total_distance_miles // FUEL_TANK_RANGE_MILES)
    if total_distance_miles % FUEL_TANK_RANGE_MILES == 0:
        num_stops -= 1  
    num_stops = max(num_stops, 0)

    target_miles_list = [FUEL_TANK_RANGE_MILES * (i + 1) for i in range(num_stops)]
    points = get_points_along_route(coordinates, target_miles_list)

    for mile_marker in target_miles_list:
        if mile_marker not in points:
            continue

        lat, lon = points[mile_marker]
        state = find_state_for_point(lat, lon)
        station = find_cheapest_station_in_state(state)

        if station:
            fuel_stops.append({
                "mile_marker": mile_marker,
                "state": state,
                "name": station.name,
                "city": station.city,
                "price_per_gallon": station.price,
                "lat": lat,
                "lon": lon,
            })

    return fuel_stops


def calculate_total_fuel_cost(total_distance_miles, fuel_stops, start_state):
    
    total_gallons = total_distance_miles / MILES_PER_GALLON

    if fuel_stops:
        prices = [stop["price_per_gallon"] for stop in fuel_stops]
        average_price = sum(prices) / len(prices)
    else:
        station = find_cheapest_station_in_state(start_state)
        average_price = station.price if station else 3.5  # fallback price

    return round(total_gallons * average_price, 2)


def build_route_map(coordinates, start_coords, end_coords, fuel_stops):
    
    start_lat, start_lon = start_coords

    fmap = folium.Map(location=[start_lat, start_lon], zoom_start=5)

   
    route_line = [[lat, lon] for lon, lat in coordinates]
    folium.PolyLine(route_line, color="blue", weight=4).add_to(fmap)

    folium.Marker(
        list(start_coords), popup="Start", icon=folium.Icon(color="green")
    ).add_to(fmap)
    folium.Marker(
        list(end_coords), popup="Destination", icon=folium.Icon(color="red")
    ).add_to(fmap)

    for stop in fuel_stops:
        folium.Marker(
            [stop["lat"], stop["lon"]],
            popup=f"{stop['name']} - ${stop['price_per_gallon']}/gal",
            icon=folium.Icon(color="orange"),
        ).add_to(fmap)

    file_name = f"route_map_{uuid.uuid4().hex[:8]}.html"
    save_dir = os.path.join(settings.MEDIA_ROOT, "route_maps")
    os.makedirs(save_dir, exist_ok=True)
    fmap.save(os.path.join(save_dir, file_name))

    return f"{settings.MEDIA_URL}route_maps/{file_name}"
