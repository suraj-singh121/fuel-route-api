from django.http import JsonResponse
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from . import utils
from .serializers import RouteRequestSerializer


def home_view(request):
    """
    A simple welcome page so visiting the site root shows something
    useful instead of a 404. The real API is at /api/route/.
    """
    return JsonResponse({
        "message": "Fuel Route API is running.",
        "how_to_use": "Send a POST request to /api/route/ with a JSON body like "
                       '{"start": "Chicago, IL", "destination": "Dallas, TX"}',
    })


class FuelRouteView(APIView):

    def post(self, request):
        serializer = RouteRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        start_place = serializer.validated_data["start"]
        destination_place = serializer.validated_data["destination"]

        start_coords = utils.geocode_location(start_place)
        if not start_coords:
            return Response(
                {"error": f"Could not find location: {start_place}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        end_coords = utils.geocode_location(destination_place)
        if not end_coords:
            return Response(
                {"error": f"Could not find location: {destination_place}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        route_data = utils.get_route(start_coords, end_coords)

        start_state = utils.find_state_for_point(*start_coords)
        fuel_stops = utils.calculate_fuel_stops(
            route_data["coordinates"], route_data["distance_miles"]
        )
        total_cost = utils.calculate_total_fuel_cost(
            route_data["distance_miles"], fuel_stops, start_state
        )

        map_path = utils.build_route_map(
            route_data["coordinates"], start_coords, end_coords, fuel_stops
        )

        stops_for_response = []
        for stop in fuel_stops:
            cleaned_stop = {}
            for key, value in stop.items():
                if key != "lat" and key != "lon":
                    cleaned_stop[key] = value
            stops_for_response.append(cleaned_stop)

        response_data = {
            "route": {
                "start": start_place,
                "destination": destination_place,
                "distance_miles": route_data["distance_miles"],
                "duration_hours": route_data["duration_hours"],
            },
            "route_map_url": request.build_absolute_uri(map_path),
            "fuel_stops": stops_for_response,
            "total_fuel_cost": total_cost,
        }

        return Response(response_data, status=status.HTTP_200_OK)