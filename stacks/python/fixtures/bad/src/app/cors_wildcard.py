# expect: pattern cors-wildcard-credentials
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(max_body_size=1_048_576)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True)
