# Fuel Route API

Django REST API that takes a start and destination location within the USA,
returns the route (with a map), the cheapest fuel stops along the way
(assuming a 500-mile tank range), and the total estimated fuel cost
(assuming 10 miles/gallon).

## Local setup

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py load_fuel_prices
python manage.py runserver
```

Then POST to `http://127.0.0.1:8000/api/route/` with:

```json
{
  "start": "Chicago, IL",
  "destination": "Dallas, TX"
}
```

## Deploying to Render

See deployment steps in the project write-up. In short:

- Build command: `./build.sh`
- Start command: `gunicorn fuel_route_project.wsgi:application`
- Env vars: `SECRET_KEY`, `DEBUG=False`, `PYTHON_VERSION=3.12.7`



**Live API:** https://fuel-route-api-2z5e.onrender.com


https://fuel-route-api-2z5e.onrender.com/api/route/

Django REST API that takes a start and destination location within the USA,
...