
from fastapi import FastAPI

app = FastAPI(
    title="CyberVision Demo"
)

@app.get("/")
def home():

    return {
        "message": "Welcome to CyberVision"
    }

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "version": "0.9"
    }

@app.get("/hello/{name}")
def greet(name: str):

    return {
        "message": f"Hello, {name}"
    }