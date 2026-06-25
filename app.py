import os
import requests
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse, PlainTextResponse
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

SHOP = os.getenv("SHOP")
CLIENT_ID = os.getenv("SHOPIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SHOPIFY_CLIENT_SECRET")

SCOPES = "read_products,write_products"
REDIRECT_URI = "http://localhost:8000/callback"


@app.get("/")
@app.get("/install")
def install():
    url = (
        f"https://{SHOP}/admin/oauth/authorize"
        f"?client_id={CLIENT_ID}"
        f"&scope={SCOPES}"
        f"&redirect_uri={REDIRECT_URI}"
    )
    return RedirectResponse(url)


@app.get("/callback")
def callback(request: Request):
    code = request.query_params.get("code")

    if not code:
        return PlainTextResponse("ERRORE: manca il code Shopify", status_code=400)

    r = requests.post(
        f"https://{SHOP}/admin/oauth/access_token",
        json={
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "code": code,
        },
    )

    data = r.json()
    token = data.get("access_token")

    if not token:
        return PlainTextResponse(str(data), status_code=400)

    with open("shopify_token.txt", "w", encoding="utf-8") as f:
        f.write(token)

    return PlainTextResponse("OK: token ottenuto. Ora torna su PowerShell.")


@app.post("/create-test-product")
def create_test_product():
    try:
        token = open("shopify_token.txt", encoding="utf-8").read().strip()
    except FileNotFoundError:
        return {"error": "Token mancante. Prima apri http://127.0.0.1:8000/install"}

    r = requests.post(
        f"https://{SHOP}/admin/api/2025-04/products.json",
        headers={
            "X-Shopify-Access-Token": token,
            "Content-Type": "application/json",
        },
        json={
            "product": {
                "title": "Prodotto test creato dall'agente AI",
                "body_html": "<p>Prodotto di prova creato via API.</p>",
                "vendor": "Emporium Art",
                "product_type": "Opera d'arte",
                "status": "draft",
            }
        },
    )

    return r.json()

@app.post("/duplicate-product/{product_id}")
def duplicate_product(product_id: int):

    token = open("shopify_token.txt").read().strip()

    # Legge prodotto originale
    original = requests.get(
        f"https://{SHOP}/admin/api/2025-04/products/{product_id}.json",
        headers={
            "X-Shopify-Access-Token": token,
        },
    ).json()["product"]

    new_product = {
        "product": {
            "title": original["title"] + " (COPIA)",
            "body_html": original.get("body_html", ""),
            "vendor": original.get("vendor", ""),
            "product_type": original.get("product_type", ""),
            "tags": original.get("tags", ""),
            "status": "draft",
        }
    }

    result = requests.post(
        f"https://{SHOP}/admin/api/2025-04/products.json",
        headers={
            "X-Shopify-Access-Token": token,
            "Content-Type": "application/json",
        },
        json=new_product,
    )

    return result.json()

@app.get("/find-product")
def find_product(q: str):

    token = open("shopify_token.txt").read().strip()

    r = requests.get(
        f"https://{SHOP}/admin/api/2025-04/products.json?limit=250",
        headers={
            "X-Shopify-Access-Token": token,
        },
    )

    products = r.json().get("products", [])

    results = []

    for p in products:
        if q.lower() in p["title"].lower():
            results.append({
                "id": p["id"],
                "title": p["title"]
            })

    return results