import os
import uvicorn
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pymongo import MongoClient
from datetime import datetime
from typing import List, Optional
import uuid

# Environment variables
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'test_database')
CORS_ORIGINS = os.environ.get('CORS_ORIGINS', '*')

# MongoDB connection
client = MongoClient(MONGO_URL)
db = client[DB_NAME]
listings_collection = db.listings

# FastAPI app
app = FastAPI(title="Доска объявлений API")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS.split(',') if CORS_ORIGINS != '*' else ['*'],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class ListingCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, max_length=2000)
    price: Optional[float] = Field(None, ge=0)
    category: str
    subcategory: Optional[str] = None
    city: str
    phone: Optional[str] = None
    email: Optional[str] = None
    seller_name: str = Field(..., min_length=1, max_length=100)

class ListingResponse(BaseModel):
    id: str
    title: str
    description: str
    price: Optional[float]
    category: str
    subcategory: Optional[str]
    city: str
    phone: Optional[str]
    email: Optional[str]
    seller_name: str
    created_at: datetime
    views: int = 0

class ListingUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    city: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    seller_name: Optional[str] = None

# Categories configuration
CATEGORIES = {
    "недвижимость": ["продажа квартир", "аренда квартир", "дома", "коммерческая", "участки"],
    "транспорт": ["легковые авто", "грузовые авто", "мотоциклы", "запчасти", "аренда авто"],
    "работа": ["ищу работу", "предлагаю работу", "резюме", "вакансии"],
    "товары": ["электроника", "одежда", "мебель", "спорт", "дети", "дом и сад"],
    "услуги": ["ремонт", "красота", "образование", "перевозки", "клининг"],
    "животные": ["собаки", "кошки", "птицы", "другие животные"],
    "хобби": ["коллекционирование", "музыка", "книги", "игры"]
}

# API Routes
@app.get("/")
async def root():
    return {"message": "API доски объявлений работает!"}

@app.get("/api/categories")
async def get_categories():
    """Получить список всех категорий"""
    return CATEGORIES

@app.post("/api/listings", response_model=ListingResponse)
async def create_listing(listing: ListingCreate):
    """Создать новое объявление"""
    listing_dict = listing.dict()
    listing_dict["id"] = str(uuid.uuid4())
    listing_dict["created_at"] = datetime.utcnow()
    listing_dict["views"] = 0
    
    # Validate category
    if listing.category not in CATEGORIES:
        raise HTTPException(status_code=400, detail="Неверная категория")
    
    if listing.subcategory and listing.subcategory not in CATEGORIES[listing.category]:
        raise HTTPException(status_code=400, detail="Неверная подкатегория")
    
    result = listings_collection.insert_one(listing_dict)
    
    if result.inserted_id:
        return ListingResponse(**listing_dict)
    else:
        raise HTTPException(status_code=500, detail="Ошибка создания объявления")

@app.get("/api/listings", response_model=List[ListingResponse])
async def get_listings(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    category: Optional[str] = Query(None),
    subcategory: Optional[str] = Query(None),
    city: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0)
):
    """Получить список объявлений с фильтрацией"""
    query = {}
    
    if category:
        query["category"] = category
    if subcategory:
        query["subcategory"] = subcategory
    if city:
        query["city"] = {"$regex": city, "$options": "i"}
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}}
        ]
    if min_price is not None:
        query["price"] = {"$gte": min_price}
    if max_price is not None:
        if "price" in query:
            query["price"]["$lte"] = max_price
        else:
            query["price"] = {"$lte": max_price}
    
    cursor = listings_collection.find(query).sort("created_at", -1).skip(skip).limit(limit)
    listings = []
    
    for doc in cursor:
        # Convert MongoDB ObjectId to string if present
        if "_id" in doc:
            doc.pop("_id")  # Remove MongoDB _id
        # Use the UUID id that was stored during creation
        listings.append(ListingResponse(**doc))
    
    return listings

@app.get("/api/listings/{listing_id}", response_model=ListingResponse)
async def get_listing(listing_id: str):
    """Получить конкретное объявление по ID"""
    listing = listings_collection.find_one({"id": listing_id})
    
    if not listing:
        raise HTTPException(status_code=404, detail="Объявление не найдено")
    
    # Increment views
    listings_collection.update_one(
        {"id": listing_id},
        {"$inc": {"views": 1}}
    )
    listing["views"] += 1
    
    # Convert MongoDB ObjectId to string if present
    if "_id" in listing:
        listing.pop("_id")  # Remove MongoDB _id
    # Use the UUID id that was stored during creation
    return ListingResponse(**listing)

@app.put("/api/listings/{listing_id}", response_model=ListingResponse)
async def update_listing(listing_id: str, listing_update: ListingUpdate):
    """Обновить объявление"""
    # Check if listing exists
    existing_listing = listings_collection.find_one({"id": listing_id})
    if not existing_listing:
        raise HTTPException(status_code=404, detail="Объявление не найдено")
    
    # Prepare update data
    update_data = {k: v for k, v in listing_update.dict().items() if v is not None}
    
    if update_data:
        result = listings_collection.update_one(
            {"id": listing_id},
            {"$set": update_data}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=500, detail="Ошибка обновления объявления")
    
    # Return updated listing
    updated_listing = listings_collection.find_one({"id": listing_id})
    # Convert MongoDB ObjectId to string if present
    if "_id" in updated_listing:
        updated_listing.pop("_id")  # Remove MongoDB _id
    # Use the UUID id that was stored during creation
    return ListingResponse(**updated_listing)

@app.delete("/api/listings/{listing_id}")
async def delete_listing(listing_id: str):
    """Удалить объявление"""
    result = listings_collection.delete_one({"id": listing_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Объявление не найдено")
    
    return {"message": "Объявление успешно удалено"}

@app.get("/api/stats")
async def get_stats():
    """Получить статистику"""
    total_listings = listings_collection.count_documents({})
    categories_stats = []
    
    for category in CATEGORIES.keys():
        count = listings_collection.count_documents({"category": category})
        categories_stats.append({"category": category, "count": count})
    
    return {
        "total_listings": total_listings,
        "categories_stats": categories_stats
    }

@app.get("/api/cities")
async def get_cities():
    """Получить список городов"""
    cities = listings_collection.distinct("city")
    return sorted(cities)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)