# Run the Full Stack with Docker Compose

**Recommended:** Use Docker Compose to start the complete Corvus stack,
including the API, PostgreSQL, MLflow, frontend, and monitoring
services.

## 1. Create the Environment File

The `.env` file is gitignored. Create it by copying the example file:

``` powershell
Copy-Item .env.example .env
```

Edit `.env` if you need to change `SECRET_KEY`, `DATABASE_URL`, or
`VITE_API_URL`.

> For a local demo, the default values should work.

## 2. Rebase the MLflow Artifact Store (Windows Hosts)

The MLflow file store records Windows-absolute artifact URIs, which
Linux containers cannot read. Regenerate the synced copy before starting
Docker Compose for the first time:

``` powershell
.\venv\python.exe docker/sync_mlruns_container.py
```

## 3. Start the Stack

Run:

``` powershell
docker compose -f docker/docker-compose.yml up -d
```

## 4. Verify Service Health

Check the status of the services:

``` powershell
docker compose -f docker/docker-compose.yml ps
```

You should see all services as **healthy** or **running**.

  Service               Description                       Port
  --------------------- ----------------------------- --------
  `db`                  PostgreSQL                      `5432`
  `api`                 FastAPI                         `8000`
  `mlflow`              MLflow tracking server          `5000`
  `frontend`            Nginx / React frontend          `3000`
  `prometheus`          Metrics and monitoring          `9090`
  `grafana`             Monitoring dashboards           `3001`
  `alertmanager`        Alert management                   ---
  `node-exporter`       Host metrics exporter              ---
  `postgres-exporter`   PostgreSQL metrics exporter        ---

## 5. Access the Application

Once the services are running, open the following URLs:

  --------------------------------------------------------------------------------------
  Service                 URL                            Credentials
  ----------------------- ------------------------------ -------------------------------
  Frontend (React)        <http://localhost:3000>        ---

  API (FastAPI)           <http://localhost:8000>        ---

  API Documentation       <http://localhost:8000/docs>   ---
  (Swagger)                                              

  MLflow UI               <http://localhost:5000>        ---

  Prometheus              <http://localhost:9090>        ---

  Grafana                 <http://localhost:3001>        Username:
                                                         `admin``<br>`{=html}Password:
                                                         `corvus-grafana`
  --------------------------------------------------------------------------------------

## 6. Stop the Stack

To stop and remove the running containers, execute:

``` powershell
docker compose -f docker/docker-compose.yml down
```
