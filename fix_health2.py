with open('C:/Users/Lalit/OneDrive/Desktop/TY/EDI/Project/Corvus/Corvus/api/app.py', 'r') as f:
    content = f.read()

idx = content.find('def health():')
if idx >= 0:
    # Find the end of the health function (next @app or end of file)
    end_idx = content.find('\n@app.', idx)
    if end_idx == -1:
        end_idx = len(content)
    
    print(f'Found health function at {idx}, ends at {end_idx}')
    print(repr(content[idx:end_idx][:200]))
    
    # Insert the new endpoint after the health function
    new_endpoint = '''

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
    }

'''
    
    new_content = content[:end_idx] + new_endpoint + content[end_idx:]
    
    with open('C:/Users/Lalit/OneDrive/Desktop/TY/EDI/Project/Corvus/Corvus/api/app.py', 'w') as f:
        f.write(new_content)
    print('Successfully added detailed health endpoint')
else:
    print('Could not find def health():')