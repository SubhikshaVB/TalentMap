import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from dotenv import load_dotenv
from datetime import datetime
from bson import ObjectId
import json

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, "config", ".env"))

from db import jobs_col, skills_col, cache_col, search_logs_col

app = Flask(__name__,
            template_folder=os.path.join(BASE_DIR, "frontend"),
            static_folder=os.path.join(BASE_DIR, "frontend"),
            static_url_path="")
CORS(app)

def fix_doc(doc):
    if not doc: return doc
    doc["_id"] = str(doc.get("_id", ""))
    if "posted_date" in doc and doc["posted_date"]:
        doc["posted_date"] = doc["posted_date"].strftime("%Y-%m-%d")
    if "coordinates" in doc:
        del doc["coordinates"]
    return doc

def get_cache(key):
    try:
        doc = cache_col.find_one({"key": key})
        if doc:
            doc.pop("_id", None)
            doc.pop("cached_at", None)
            doc.pop("key", None)
            return doc
    except: pass
    return None

def set_cache(key, data):
    try:
        if not data.get("total_jobs") or data["total_jobs"] == 0:
            return  # never cache empty data
        cache_col.delete_one({"key": key})
        cache_col.insert_one({"key": key, "cached_at": datetime.utcnow(), **data})
    except:
        pass

# ── PAGES ──────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/explore")
def explore():
    return render_template("explore.html")

@app.route("/analytics")
def analytics_page():
    return render_template("analytics.html")

@app.route("/skills")
def skills_page():
    return render_template("skills.html")

# ── TEXT SEARCH ────────────────────────────────────────
@app.route("/api/search")
def search():
    q      = request.args.get("q", "").strip()
    page   = int(request.args.get("page", 1))
    limit  = 12
    skip   = (page - 1) * limit

    if not q:
        results = list(jobs_col.find({}, {"coordinates": 0})
                       .sort("posted_date", -1).skip(skip).limit(limit))
        total = jobs_col.count_documents({})
    else:
        search_logs_col.insert_one({"query": q, "searched_at": datetime.utcnow()})
        results = list(jobs_col.find(
            {"$text": {"$search": q}},
            {"score": {"$meta": "textScore"}, "coordinates": 0}
        ).sort([("score", {"$meta": "textScore"})]).skip(skip).limit(limit))
        total = jobs_col.count_documents({"$text": {"$search": q}})

    return jsonify({
        "results": [fix_doc(r) for r in results],
        "total":   total,
        "page":    page,
        "pages":   (total + limit - 1) // limit
    })

# ── FACETED SEARCH ─────────────────────────────────────
@app.route("/api/facet", methods=["POST"])
def facet_search():
    data      = request.json or {}
    role      = data.get("role")
    city      = data.get("city")
    min_sal   = data.get("min_salary", 0)
    max_sal   = data.get("max_salary", 10000000)
    exp       = data.get("experience")
    job_type  = data.get("job_type")
    skill     = data.get("skill")

    match = {
        "salary_min": {"$gte": int(min_sal)},
        "salary_max": {"$lte": int(max_sal)}
    }
    if role:     match["title"]    = role
    if city:     match["location"] = city
    if exp:      match["experience"] = exp
    if job_type: match["job_type"] = job_type
    if skill:    match["skills_required"] = {"$in": [skill]}

    pipeline = [
        {"$match": match},
        {"$facet": {
            "jobs": [
                {"$project": {"coordinates": 0}},
                {"$sort": {"salary_max": -1}},
                {"$limit": 20}
            ],
            "by_role": [
                {"$group": {"_id": "$title", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}}
            ],
            "by_city": [
                {"$group": {"_id": "$location", "count": {"$sum": 1}}},
                {"$sort": {"count": -1}}
            ],
            "by_type": [
                {"$group": {"_id": "$job_type", "count": {"$sum": 1}}}
            ],
            "salary_buckets": [
                {"$bucket": {
                    "groupBy":    "$salary_min",
                    "boundaries": [0, 300000, 600000, 1000000, 1500000, 2000000],
                    "default":    "2000000+",
                    "output":     {"count": {"$sum": 1}, "avg_max": {"$avg": "$salary_max"}}
                }}
            ],
            "total": [{"$count": "n"}]
        }}
    ]

    result = list(jobs_col.aggregate(pipeline))
    out    = result[0] if result else {}
    if "jobs" in out:
        out["jobs"] = [fix_doc(j) for j in out["jobs"]]
    return jsonify(out)

# ── ANALYTICS ──────────────────────────────────────────
@app.route("/api/analytics")
def analytics():
    try:
        cached = get_cache("main_analytics")
        if cached:
            return jsonify(cached)
    except:
        pass

    top_skills = list(jobs_col.aggregate([
        {"$unwind": "$skills_required"},
        {"$group": {"_id": "$skills_required", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 15}
    ]))

    salary_by_role = list(jobs_col.aggregate([
        {"$group": {
            "_id":       "$title",
            "avg_min":   {"$avg": "$salary_min"},
            "avg_max":   {"$avg": "$salary_max"},
            "avg_mid":   {"$avg": {"$avg": ["$salary_min","$salary_max"]}},
            "job_count": {"$sum": 1}
        }},
        {"$sort": {"avg_mid": -1}}
    ]))

    jobs_by_city = list(jobs_col.aggregate([
        {"$group": {"_id": "$location", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]))

    jobs_by_type = list(jobs_col.aggregate([
        {"$group": {"_id": "$job_type", "count": {"$sum": 1}}}
    ]))

    salary_dist = list(jobs_col.aggregate([
        {"$bucket": {
            "groupBy":    "$salary_min",
            "boundaries": [0, 300000, 600000, 1000000, 1500000, 2000000],
            "default":    "2000000+",
            "output":     {"count": {"$sum": 1}}
        }}
    ]))

    experience_dist = list(jobs_col.aggregate([
        {"$group": {"_id": "$experience", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]))

    top_companies = list(jobs_col.aggregate([
        {"$group": {"_id": "$company", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]))

    top_searches = list(search_logs_col.aggregate([
        {"$group": {"_id": "$query", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 8}
    ]))

    data = {
        "top_skills":     [{"skill": x["_id"], "count": x["count"]} for x in top_skills],
        "salary_by_role": [{"role": x["_id"],
                            "avg_min": round(x["avg_min"]),
                            "avg_max": round(x["avg_max"]),
                            "avg_mid": round(x["avg_mid"]),
                            "count":   x["job_count"]} for x in salary_by_role],
        "jobs_by_city":   [{"city": x["_id"], "count": x["count"]} for x in jobs_by_city],
        "jobs_by_type":   [{"type": x["_id"], "count": x["count"]} for x in jobs_by_type],
        "salary_dist":    [{"id": str(x.get("_id","")), "count": x["count"]} for x in salary_dist],
        "experience_dist":[{"exp": x["_id"], "count": x["count"]} for x in experience_dist],
        "top_companies":  [{"company": x["_id"], "count": x["count"]} for x in top_companies],
        "top_searches":   [{"query": x["_id"], "count": x["count"]} for x in top_searches],
        "total_jobs":     jobs_col.count_documents({})
    }

    try:
        set_cache("main_analytics", data)
    except:
        pass

    return jsonify(data)

# ── GEOSPATIAL — jobs near city ────────────────────────
@app.route("/api/nearby")
def nearby():
    city   = request.args.get("city", "Chennai")
    radius = int(request.args.get("radius", 50)) * 1000
    role   = request.args.get("role")

    CITY_COORDS = {
        "Bangalore":  [77.5946, 12.9716],
        "Chennai":    [80.2707, 13.0827],
        "Hyderabad":  [78.4867, 17.3850],
        "Mumbai":     [72.8777, 19.0760],
        "Pune":       [73.8567, 18.5204],
        "Delhi":      [77.1025, 28.7041],
        "Kolkata":    [88.3639, 22.5726],
        "Ahmedabad":  [72.5714, 23.0225],
        "Noida":      [77.3910, 28.5355],
        "Coimbatore": [76.9558, 11.0168]
    }

    coords = CITY_COORDS.get(city, CITY_COORDS["Chennai"])
    query  = {
        "coordinates": {
            "$near": {
                "$geometry":    {"type": "Point", "coordinates": coords},
                "$maxDistance": radius
            }
        }
    }
    if role: query["title"] = role

    results = list(jobs_col.find(query, {"coordinates": 0}).limit(20))
    return jsonify({
        "city":    city,
        "radius":  radius // 1000,
        "count":   len(results),
        "results": [fix_doc(r) for r in results]
    })

# ── SKILL GRAPH — $graphLookup ─────────────────────────
@app.route("/api/skill-graph")
def skill_graph():
    skill = request.args.get("skill", "Python")
    depth = int(request.args.get("depth", 2))

    pipeline = [
        {"$match": {"skill": skill}},
        {"$graphLookup": {
            "from":             "skills_graph",
            "startWith":        "$related_skills",
            "connectFromField": "related_skills",
            "connectToField":   "skill",
            "as":               "skill_tree",
            "maxDepth":         depth,
            "depthField":       "depth"
        }},
        {"$project": {
            "skill":      1,
            "related_skills": 1,
            "skill_tree": {"skill": 1, "related_skills": 1, "depth": 1},
            "_id":        0
        }}
    ]

    result = list(skills_col.aggregate(pipeline))

    demand_pipeline = [
        {"$match": {"skills_required": skill}},
        {"$group": {
            "_id":       "$title",
            "count":     {"$sum": 1},
            "avg_salary":{"$avg": {"$avg": ["$salary_min","$salary_max"]}}
        }},
        {"$sort": {"count": -1}}
    ]
    demand = list(jobs_col.aggregate(demand_pipeline))

    return jsonify({
        "skill":     skill,
        "graph":     result[0] if result else {},
        "demand":    [{"role": x["_id"], "count": x["count"],
                       "avg_salary": round(x["avg_salary"])} for x in demand],
        "total_jobs": sum(x["count"] for x in demand)
    })

# ── ALL SKILLS LIST ────────────────────────────────────
@app.route("/api/skills")
def all_skills():
    skills = list(jobs_col.aggregate([
        {"$unwind": "$skills_required"},
        {"$group": {"_id": "$skills_required", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]))
    return jsonify([{"skill": x["_id"], "count": x["count"]} for x in skills])

# ── JOB DETAIL ─────────────────────────────────────────
@app.route("/api/job/<job_id>")
def job_detail(job_id):
    try:
        job = jobs_col.find_one({"_id": ObjectId(job_id)})
        if not job:
            return jsonify({"error": "Not found"}), 404
        return jsonify(fix_doc(job))
    except:
        return jsonify({"error": "Invalid ID"}), 400

if __name__ == "__main__":
    app.run(debug=True, port=5000)