"""Local service. Run: uvicorn kestrel.api:app --host 127.0.0.1 --port 8000."""
from contextlib import asynccontextmanager
from datetime import datetime
import json
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from .model import Predictor, ROOT

@asynccontextmanager
async def lifespan(app):
    try:
        app.state.predictor=Predictor()
        app.state.load_error=None
    except (OSError, ValueError, KeyError) as exc:
        app.state.predictor=None
        app.state.load_error='Model artifacts unavailable. Restore artifacts/ from the submission or run python -m scripts.train with the private pack.'
    yield

app=FastAPI(title='Kestrel Returns Risk',version='1.0.0',lifespan=lifespan)

@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    # Do not echo raw input: non-finite floats are not JSON serializable, and
    # export records may contain private customer text.
    detail = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": detail})

class Order(BaseModel):
    model_config=ConfigDict(extra='ignore',allow_inf_nan=False,str_strip_whitespace=True)
    order_id: str=Field(min_length=1,max_length=80)
    order_placed_at: str
    customer_id: str=Field(min_length=1,max_length=80)
    sku: str=Field(min_length=1,max_length=50)
    sales_channel: Literal['app','web','marketplace','partner_outlet']
    payment_mode: Literal['prepaid_upi','prepaid_card','cod','emi']
    discount_pct: float=Field(strict=True,ge=0,le=100)
    qty: int=Field(strict=True,ge=1,le=100)
    order_value_inr: float=Field(strict=True,ge=0,le=1e10)
    promised_delivery_days: int=Field(strict=True,ge=0,le=365)
    delivery_pincode: str=Field(pattern=r'^\d{6}$')
    is_gift: Literal['Y','N']
    customer_prior_orders: int=Field(strict=True,ge=0,le=1000000)
    customer_prior_returns: int=Field(strict=True,ge=0,le=1000000)

    @field_validator('order_placed_at')
    @classmethod
    def valid_date(cls,value):
        try: datetime.strptime(value,'%Y-%m-%d %H:%M')
        except ValueError: raise ValueError('Use YYYY-MM-DD HH:MM in IST')
        return value

    @model_validator(mode='after')
    def plausible_history(self):
        if self.customer_prior_returns>self.customer_prior_orders:
            raise ValueError('Prior returns cannot exceed prior orders')
        return self

@app.get('/',include_in_schema=False)
def screen(): return FileResponse(ROOT/'web/index.html')

@app.get('/health')
def health():
    if app.state.predictor is None:
        raise HTTPException(status_code=503,detail=app.state.load_error)
    m=app.state.predictor.metadata
    return {'status':'ready','model_version':m['version'],'train_end':m['train_end'],
            'validation':m['holdout_metrics'],'selected_model':m['candidate']}

@app.get('/examples')
def examples(): return json.loads((ROOT/'artifacts/examples.json').read_text())

@app.post('/predict')
def predict(order: Order):
    if app.state.predictor is None:
        raise HTTPException(status_code=503,detail=app.state.load_error)
    try: return app.state.predictor.predict(order.model_dump())
    except ValueError as exc: raise HTTPException(status_code=422,detail=str(exc))
