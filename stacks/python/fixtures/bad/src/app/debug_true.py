# expect: pattern fastapi-debug-true
from fastapi import FastAPI

app = FastAPI(max_body_size=1_048_576, debug=True)
