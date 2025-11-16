# database.py
from pymongo import MongoClient
from config import MONGO_URL

client = MongoClient(MONGO_URL)
db = client["premiumbot"]

pending_payments = db["pending"]
subscriptions = db["subscriptions"]