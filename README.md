# gearboxDataModel
SQL data model for gearbox

### Shared utils functions that are unrelated to the model
- gearboxdatamodel/util/bucket_utils.py

### Running the migrations from a service
`migrations/env.py` is standalone: it only imports `gearboxdatamodel`, never the
service that runs it. Any service that depends on this package can therefore run
the migrations with its own `alembic.ini` (`script_location = migrations`,
`version_locations = migrations/versions`) after copying this `migrations/`
folder next to it at the pinned `rev` (see `build.py` in gearbox-middleware).

Configuration is read from environment variables, then a `.env` file in the
working directory:

| Variable | Default | Notes |
|---|---|---|
| `DB_HOST`, `DB_USER`, `DB_DATABASE` | none | required |
| `DB_PASSWORD` | none | |
| `DB_PORT` | `5432` | |
| `DB_DRIVER` | `postgresql+psycopg2` | must be a sync driver |
| `DB_CONNECT_RETRIES` | `32` | one attempt per second |
| `TESTING` | `False` | if true: database `test_<DB_DATABASE>` on `DB_PORT_TESTING` |

A PostgreSQL advisory lock serialises concurrent runs, so several pods can start
at once and only one applies the migrations. The consuming service must provide
`alembic` and a sync PostgreSQL driver (`psycopg2-binary`).

### To access migrations from gearbox-matching modify gearbox-matching/alembic.ini as follows:
- for building image \
script_location = %(here)s/.venv/src/gearboxDataModel/migrations \
version_locations = %(here)s/.venv/src/gearboxDataModel/migrations/versions

- for local testing \
script_location = %(here)s/env/src/gearboxDataModel/migrations \
version_locations = %(here)s/env/src/gearboxDataModel/migrations/versions 

### for local testing you should modify the gearbox-matching pyproject.toml by adding "develop=true" as follows which will copy the migrations into the env/src directory 
gearboxdatamodel = { git = "https://github.com/chicagopcdc/gearboxDataModel", branch = "<branch>", develop=true }
