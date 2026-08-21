from fastapi import FastAPI

app = FastAPI(
    title="CultureOS API",
    version="0.1.0"
)


@app.get("/")
def root():
    return {
        "message": "CultureOS API is running"
    }