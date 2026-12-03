import uvicorn

from agents.hotel_agent.hotel_agent import app, HOST, PORT

if __name__ == "__main__":
    uvicorn.run(app, host=HOST, port=PORT, proxy_headers=False)
