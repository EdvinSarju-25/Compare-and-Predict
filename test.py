# test.py - SUPER SIMPLE TEST
from fastapi import FastAPI
import uvicorn

app = FastAPI()

@app.get("/")
def home():
    return {"message": "Hello World! Server is WORKING!"}

@app.get("/test")
def test():
    return {"status": "OK", "api": "working"}

if __name__ == "__main__":
    print("🚀 Starting SIMPLE TEST server...")
    print("📍 Open: http://localhost:8000")
    print("📍 Test: http://localhost:8000/test")
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)