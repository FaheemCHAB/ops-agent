from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.database import Base, engine
from app.core.config import settings
from app.apis import  payment_history_router, product_router, category_router,auth_router,stock_router,order_router,order_item_router,invoice_router,invoice_item_router,payment_router,receivables_router,agent_monitor


async def init_models():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Tables created successfully!")


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
)


@app.on_event("startup")
async def on_startup():
    await init_models()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://192.168.1.18:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(stock_router.router, prefix=settings.API_V1_STR)
app.include_router(product_router.router, prefix=settings.API_V1_STR)
app.include_router(category_router.router, prefix=settings.API_V1_STR)
app.include_router(order_router.router, prefix=settings.API_V1_STR)
app.include_router(order_item_router.router, prefix=settings.API_V1_STR)
app.include_router(auth_router.router,prefix=settings.API_V1_STR)
app.include_router(invoice_router.router,prefix=settings.API_V1_STR)
app.include_router(invoice_item_router.router,prefix=settings.API_V1_STR)
app.include_router(payment_router.router,prefix=settings.API_V1_STR)
app.include_router(payment_history_router.router,prefix=settings.API_V1_STR)
app.include_router(receivables_router.router,prefix=settings.API_V1_STR)
app.include_router(agent_monitor.router,prefix=settings.API_V1_STR)


@app.get("/")
async def root():
    return {"message": "Welcome to Order Pro API (DDD Lite)"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
