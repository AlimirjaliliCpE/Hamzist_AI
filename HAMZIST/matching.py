
from sqlalchemy.orm import Session
import models
import json
import urllib.request
import urllib.error


OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "gpt-oss:20b"


# -----------------------------
# RULE-BASED MATCHING
# -----------------------------

def calculate_match_score(waste, demand, waste_factory, demand_factory):
    score = 0
    reasons = []

    # 1. Waste category
    if waste.category.strip().casefold() != demand.category.strip().casefold():
        return None

    score += 40
    reasons.append("نوع ضایعات با نیاز کارخانه مطابقت دارد")

    # 2. Measurement unit
    if waste.unit.strip().casefold() != demand.unit.strip().casefold():
        return None

    score += 15
    reasons.append("واحد اندازه‌گیری یکسان است")

    # 3. Quantity
    if demand.quantity <= 0 or waste.quantity <= 0:
        return None

    quantity_ratio = min(waste.quantity / demand.quantity, 1)
    score += round(quantity_ratio * 20)

    if waste.quantity >= demand.quantity:
        reasons.append("مقدار عرضه برای تأمین کل نیاز کافی است")
    else:
        reasons.append("مقدار عرضه بخشی از نیاز را تأمین می‌کند")

    # 4. Geographic location
    waste_city = waste_factory.location
    demand_city = demand_factory.location if demand_factory else None

    if (
        waste_city
        and demand_city
        and waste_city.strip().casefold() == demand_city.strip().casefold()
    ):
        score += 10
        reasons.append("هر دو کارخانه در یک شهر هستند")
    else:
        score += 4
        reasons.append("نیازمند بررسی هزینه حمل‌ونقل است")

    # 5. Price
    if waste.price <= 0 or demand.max_price <= 0:
        score += 7
        reasons.append("قیمت نیازمند مذاکره است")
    elif waste.price <= demand.max_price:
        score += 15
        reasons.append("قیمت عرضه در محدوده بودجه خریدار است")
    else:
        reasons.append("قیمت عرضه بیشتر از سقف بودجه خریدار است")

    return {
        "score": score,
        "reasons": reasons
    }


# -----------------------------
# OLLAMA AI ANALYSIS
# -----------------------------

def analyze_with_ollama(demand, matches):
    if not matches:
        return {}

    candidates = matches[:10]

    candidate_data = []

    for item in candidates:
        candidate_data.append({
            "waste_id": item["waste_id"],
            "title": item["waste_title"],
            "category": item["category"],
            "quantity": item["quantity"],
            "unit": item["unit"],
            "price": item["price"],
            "supplier": item["supplier_factory"],
            "supplier_city": item["supplier_city"],
            "score": item["match_score"],
            "reasons": item["reasons"]
        })

    prompt = f"""
You are an industrial symbiosis matching assistant.

Analyze the following industrial demand and candidate waste offers.

Your tasks:
1. Rank the candidates from most suitable to least suitable.
2. Consider category, quantity, price, location and existing match score.
3. Do not invent factories, products, prices or quantities.
4. Only use waste_id values provided in the candidate list.
5. Give a short explanation in Persian for each candidate.
6. Never change the original match scores.

Industrial demand:
{json.dumps({
    "title": demand.title,
    "category": demand.category,
    "quantity": demand.quantity,
    "unit": demand.unit,
    "max_price": demand.max_price
}, ensure_ascii=False)}

Candidates:
{json.dumps(candidate_data, ensure_ascii=False)}

Return only valid JSON in this exact structure:
{{
  "ranking": [
    {{
      "waste_id": 1,
      "reason": "توضیح کوتاه فارسی"
    }}
  ]
}}
"""

    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.1
        }
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            result = json.loads(response.read().decode("utf-8"))

        ai_response = json.loads(result.get("response", "{}"))

        ranking = ai_response.get("ranking", [])

        valid_ids = {item["waste_id"] for item in candidates}

        ai_results = {}

        for item in ranking:
            waste_id = item.get("waste_id")

            if waste_id in valid_ids:
                ai_results[waste_id] = item.get("reason", "")

        return ai_results

    except Exception as error:
        print(f"Ollama AI unavailable: {error}")
        return {}


# -----------------------------
# MAIN MATCHING FUNCTION
# -----------------------------

def find_matches(db: Session, demand_id: int):

    demand = db.query(models.Demand).filter(
        models.Demand.id == demand_id
    ).first()

    if not demand:
        return None

    if demand.status != "active":
        return []

    demand_factory = db.query(models.Factory).filter(
        models.Factory.id == demand.factory_id
    ).first()

    results = []

    wastes = (
        db.query(models.Waste, models.Factory)
        .join(
            models.Factory,
            models.Waste.factory_id == models.Factory.id
        )
        .filter(models.Waste.status == "available")
        .all()
    )

    for waste, factory in wastes:

        if waste.factory_id == demand.factory_id:
            continue

        match = calculate_match_score(
            waste,
            demand,
            factory,
            demand_factory
        )

        if match is None or match["score"] < 45:
            continue

        results.append({
            "waste_id": waste.id,
            "demand_id": demand.id,
            "waste_title": waste.title,
            "category": waste.category,
            "quantity": waste.quantity,
            "unit": waste.unit,
            "price": waste.price,
            "supplier_factory": factory.name,
            "supplier_city": factory.location,
            "match_score": match["score"],
            "reasons": match["reasons"]
        })

    results.sort(
        key=lambda item: item["match_score"],
        reverse=True
    )

    # AI analysis through local Ollama
    ai_results = analyze_with_ollama(demand, results)

    if ai_results:
        for item in results:
            reason = ai_results.get(item["waste_id"])

            if reason:
                item["reasons"].append(
                    "تحلیل هوش مصنوعی: " + reason
                )

        # Rank candidates using AI ordering.
        ai_order = {
            waste_id: index
            for index, waste_id in enumerate(ai_results.keys())
        }

        results.sort(
            key=lambda item: (
                0 if item["waste_id"] in ai_order else 1,
                ai_order.get(item["waste_id"], 999),
                -item["match_score"]
            )
        )

    return results
