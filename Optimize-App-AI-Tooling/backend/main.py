from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import get_connection, init_db
import os

app = FastAPI(title="Inventory Dashboard - Phase 2 (Reference Build)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    if not os.path.exists(os.path.join(os.path.dirname(__file__), "inventory.db")):
        init_db()


@app.get("/api/items")
def get_items():
    conn = get_connection()
    rows = conn.execute("SELECT id, name, category, quantity, unit_cost FROM items").fetchall()
    conn.close()
    return [dict(row) for row in rows]


# This endpoint is deliberately inefficient. It pulls every row into memory
# once (fine), then for each category re-scans that entire in-memory list in
# a Python loop to find matches and total them up, instead of either
# filtering in SQL or doing a single pass that buckets every row by category.
# With 8 categories and a large item count, that's 8 full passes over the
# whole dataset done in the Python interpreter, which is a lot slower than
# either the database or a single grouping pass would be. Everything else in
# this build is the already-fixed reference version; this is the one thing
# you're optimizing.
# @app.get("/api/summary")
# def get_summary():
#     conn = get_connection()
#     all_items = conn.execute("SELECT category, quantity, unit_cost FROM items").fetchall()
#     conn.close()

#     categories = []
#     for row in all_items:
#         c = row["category"]
#         found = False
#         for existing in categories:
#             if existing == c:
#                 found = True
#         if not found:
#             categories.append(c)

#     result = []
#     for category in categories:
#         total = 0.0
#         count = 0
#         for row in all_items:
#             if row["category"] == category:
#                 total += row["quantity"] * row["unit_cost"]
#                 count += 1
#         result.append({"category": category, "item_count": count, "total_value": round(total, 2)})

#     return result


# Trial 1: GitHub Copilot's Suggestion
@app.get("/api/summary")
def get_summary():
    conn = get_connection()

    # This query was changed to process the data before retrieval from
    # the SQL database.
    all_items = conn.execute("""SELECT category, 
                                COUNT(category) AS count, 
                                SUM(unit_cost) AS sum_unit_cost 
                                FROM items
                                GROUP BY(category)""").fetchall()
    conn.close()

    # This code block is no longer needed.
    # categories = []
    # for row in all_items:
    #     c = row["category"]
    #     found = False
    #     for existing in categories:
    #         if existing == c:
    #             found = True
    #     if not found:
    #         categories.append(c)


    result = []
    for row in all_items:
        if (row["category"] != None) & (row["category"] != ''):
            result.append({"category": row["category"],
                            "item_count": row["count"],
                            "total_value": round(row["sum_unit_cost"], 2) })

    return result

# Trial 2: Processing the data after retrieving everything 
# (This method was abandoned upon further reflection, because placing
# the data into lists first before processing them would take more time
# and be computationally more expensive than the original solution.)
# def get_summary():
#     conn = get_connection()
#     all_items = conn.execute("SELECT category, quantity, unit_cost FROM items").fetchall()
#     conn.close()

#     categories = []
#     for row in all_items:
#         c = row["category"]
#         found = False
#         for existing in categories:
#             if existing == c:
#                 found = True
#         if not found:
#             categories.append(c)

#     # Ernest's Solution: collect the records into individual category lists
#     result = []
#     electronics_list = []
#     office_supplies_list = []
#     furnture_list = []
#     kitchen_list = []
#     tools_list = []
#     outdoor_list = []
#     stationary_list = []
#     storage_list = []
#     for row in all_items:
#         if row["category"] =="Electronics":
#             electronics_list.append(row)

#         elif row["category"] =="Office Supplies":
#             office_supplies_list.append(row)

#     return result


@app.get("/api/low-stock")
def get_low_stock():
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, name, category, quantity, unit_cost FROM items WHERE quantity < 50"
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]
