# Posio

A multiplayer geography game built using:
- [Django](https://www.djangoproject.com/) ([GeoDjango](https://docs.djangoproject.com/en/5.0/ref/contrib/gis/)) and the [Django Channels](https://channels.readthedocs.io/en/latest/) library
- [HTMX](https://htmx.org/)
- [Leaflet](https://leafletjs.com/)

Visit [https://posio.abrenaut.com/](https://posio.abrenaut.com/) for a live demo.

![Cities game screenshot](screenshot.png)

## Quick start

### With Docker

1. Build and start the hardened local stack. Database migrations and the Cities
   and Flags seed data are applied automatically and idempotently.

```sh
docker compose up --build -d
```

2. Open [http://127.0.0.1:18080](http://127.0.0.1:18080).

3. Stop the stack when finished. The `posio-data` volume preserves the database
   and generated runtime secret between restarts.

```sh
docker compose down
```

### Without Docker

1. Follow the [GeoDjango documentation](https://docs.djangoproject.com/en/5.0/ref/contrib/gis/install/) to install the application dependencies in your environment using Spatialite as the Spatial Database
2. Install [Redis](https://redis.io/docs/latest/operate/oss_and_stack/install/install-redis/)
3. Create a virtual environment and install the Python dependencies (tested with Python 3.12)

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

4. Initialize the database

```sh
mkdir -p db
./manage.py migrate
./manage.py createcitiesgame
./manage.py createflagsgame
```

5. Start the application

```sh
./manage.py runserver
```

6. Open the following URL in your web browser: [http://127.0.0.1:8000](http://127.0.0.1:8000)

## License

This project is under the [MIT license](LICENSE.txt). The Vortex fork retains
the upstream source and map-provider notices in
[`vortex/ATTRIBUTION.md`](vortex/ATTRIBUTION.md).

The canonical Vortex integration and deployment contract is
[`vortex.manifest.json`](vortex.manifest.json). Vortex injects its public
runtime URL and hosted SDK URL when it deploys the game; the local stack runs
in standalone mode when those values are absent.

## More screenshots

![Flags game screenshot](screenshot2.png)
