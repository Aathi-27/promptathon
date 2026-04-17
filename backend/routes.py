from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from backend.services import ai_service, user_store, cart_store, order_store
import uuid

router = APIRouter()


class LoginRequest(BaseModel):
    email: str
    password: str


class SignupRequest(BaseModel):
    name: str
    email: str
    password: str


class RecommendRequest(BaseModel):
    query: str
    budget: float
    preferences: List[str] = []


class CartAddRequest(BaseModel):
    session_id: str
    product: str
    price: float
    category: str = ""
    brand: str = ""
    reason: str = ""
    quantity: int = 1


class CartRemoveRequest(BaseModel):
    session_id: str
    index: int


class CheckoutRequest(BaseModel):
    session_id: str


@router.get("/health")
async def health():
    return {"status": "healthy", "service": "AURUM", "version": "1.0.0"}


@router.post("/auth/signup")
async def signup(req: SignupRequest):
    if req.email in user_store:
        raise HTTPException(status_code=400, detail="Email already registered")
    session_id = str(uuid.uuid4())
    user_store[req.email] = {
        "name": req.name,
        "password": req.password,
        "session": session_id,
    }
    return {"session_id": session_id, "name": req.name, "email": req.email}


@router.post("/auth/login")
async def login(req: LoginRequest):
    user = user_store.get(req.email)
    if not user or user["password"] != req.password:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    session_id = str(uuid.uuid4())
    user["session"] = session_id
    return {"session_id": session_id, "name": user["name"], "email": req.email}


@router.post("/recommend")
async def recommend(req: RecommendRequest):
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    if req.budget <= 0:
        raise HTTPException(status_code=400, detail="Budget must be positive")
    result = await ai_service.get_recommendations(req.query, req.budget, req.preferences)
    return result


@router.post("/cart/add")
async def add_to_cart(req: CartAddRequest):
    if req.session_id not in cart_store:
        cart_store[req.session_id] = []
    cart_store[req.session_id].append({
        "product": req.product,
        "price": req.price,
        "category": req.category,
        "brand": req.brand,
        "reason": req.reason,
        "quantity": req.quantity,
    })
    return {"cart": cart_store[req.session_id], "count": len(cart_store[req.session_id])}


@router.post("/cart/remove")
async def remove_from_cart(req: CartRemoveRequest):
    cart = cart_store.get(req.session_id, [])
    if 0 <= req.index < len(cart):
        cart.pop(req.index)
    return {"cart": cart, "count": len(cart)}


@router.get("/cart/{session_id}")
async def get_cart(session_id: str):
    cart = cart_store.get(session_id, [])
    total = sum(item["price"] * item["quantity"] for item in cart)
    return {"cart": cart, "count": len(cart), "total": round(total, 2)}


@router.post("/checkout")
async def checkout(req: CheckoutRequest):
    cart = cart_store.get(req.session_id, [])
    if not cart:
        raise HTTPException(status_code=400, detail="Cart is empty")
    total = sum(item["price"] * item["quantity"] for item in cart)
    order_id = "AUR-" + str(uuid.uuid4())[:8].upper()
    order = {
        "order_id": order_id,
        "items": list(cart),
        "total": round(total, 2),
        "item_count": len(cart),
        "status": "confirmed",
    }
    if req.session_id not in order_store:
        order_store[req.session_id] = []
    order_store[req.session_id].append(order)
    cart_store[req.session_id] = []
    return order


@router.get("/orders/{session_id}")
async def get_orders(session_id: str):
    return {"orders": order_store.get(session_id, [])}
