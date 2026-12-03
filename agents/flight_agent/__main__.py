import uvicorn

from agents.flight_agent.flight_agent import app, HOST, PORT

if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT, proxy_headers=False)
