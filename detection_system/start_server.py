"""
Start the Arogyam Disease Detection Web Server
"""
import uvicorn

if __name__ == "__main__":
    print("=" * 60)
    print("🏥 Arogyam Disease Detection System")
    print("=" * 60)
    print("\nStarting server...")
    print("Access the web UI at: http://localhost:8000")
    print("API documentation at: http://localhost:8000/docs")
    print("\nPress Ctrl+C to stop the server")
    print("=" * 60)
    print()
    
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )




