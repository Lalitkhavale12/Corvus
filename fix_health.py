with open('C:/Users/Lalit/OneDrive/Desktop/TY/EDI/Project/Corvus/Corvus/api/app.py', 'r') as f:
    content = f.read()

old = '''def health():
    """Serve readiness plus the startup-pinned version of both serving slots."""
    return HealthResponse(
        status="ok",
        model_version=app.state.model_version,
        model_version_v2=getattr(app.state, "v2_model_version", ""),
    )'''

new = '''def health():
    """Serve readiness plus the pinned versions of both serving slots."""
    return HealthResponse(
        status="ok",
        model_version=app.state.model_version,
        model_version_v2=getattr(app.state, "v2_model_version", ""),
    )


@app.get("/health/detailed", response_model=dict)
def health_detailed():
    """Detailed health check with system information."""
    from api import db
    from src.auth.security import get_secret_key

    # Check database connectivity
    db_status = "unknown"
    try:
        engine = db.get_engine()
        if engine:
            # Try a simple query
            with engine.connect() as conn:
                conn.execute("SELECT 1")
            db_status = "healthy"
        else:
            db_status = "unavailable"
    except Exception as e:
        db_status = f"error: {str(e)}"

    # Check MLflow
    mlflow_status = "unknown"
    try:
        import mlflow
        mlflow.set_tracking_uri(str(load_config()["mlflow"]["tracking_uri"]))
        client = mlflow.tracking.MlflowClient()
        # Try to list experiments
        client.list_experiments()
        mlflow_status = "healthy"
    except Exception as e:
        mlflow_status = f"error: {str(e)}"

    # Check secrets
    secrets_status = "unknown"
    try:
        get_secret_key()
        secrets_status = "configured"
    except Exception as e:
        secrets_status = f"missing: {str(e)}"

    return {
        "status": "ok" if db_status == "healthy" and mlflow_status == "healthy" and secrets_status == "configured" else "degraded",
        "components": {
            "database": db_status,
            "mlflow": mlflow_status,
            "secrets": secrets_status,
        },
        "model": {
            "name": "corvus-ckd",
            "version": app.state.model_version,
            "version_v2": getattr(app.state, "v2_model_version", ""),
        },
    }'''

if old in content:
    content = content.replace(old, new)
    with open('C:/Users/Lalit/OneDrive/Desktop/TY/EDI/Project/Corvus/Corvus/api/app.py', 'w') as f:
        f.write(content)
    print('Successfully updated api/app.py')
else:
    print('Could not find the text to replace')
    # Debug: show what's around def health():
    idx = content.find('def health():')
    if idx >= 0:
        print(repr(content[idx:idx+300]))