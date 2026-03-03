from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, EmailStr
import json
import os
import uuid

app = FastAPI()
Filename = "database.json"


class Item(BaseModel):
    name: str
    email: EmailStr
    text: str

def load_data():
    if os.path.exists(Filename):
        try:
            with open(Filename, "r") as file:
                data = json.load(file)
                if isinstance(data, dict):
                    return data
        except json.JSONDecodeError:
            pass

    return {
        "users": [],
        "analyses": []
    }


def save_data(data):
    with open(Filename, "w") as file:
        json.dump(data, file, indent=2)

@app.post("/users")
def create_user(item: Item):
    data = load_data()

    user_id = len(data["users"]) + 1 

    record = {
        "user_id": user_id,
        "name": item.name,
        "email": item.email,
        "text": item.text
    }

    data["users"].append(record)
    save_data(data)

    return {"message": "User created successfully", "user": record}



@app.get("/users/{user_id}")
def get_user(user_id: int):
    data = load_data()

    for user in data["users"]:
        if user.get("user_id") == user_id:
            return user

    raise HTTPException(status_code=404, detail="User not found")



@app.put("/users/{user_id}")
def update_user(user_id: int, updated_user: Item):
    data = load_data()

    for user in data["users"]:
        if user.get("user_id") == user_id:
            user["name"] = updated_user.name
            user["email"] = updated_user.email
            user["text"] = updated_user.text

            save_data(data)
            return {"message": "User updated successfully", "user": user}

    raise HTTPException(status_code=404, detail="User not found")



@app.delete("/users/{user_id}")
def delete_user(user_id: int):
    data = load_data()

    for user in data["users"]:
        if user.get("user_id") == user_id:
            data["users"].remove(user)
            save_data(data)
            return {"message": "User deleted successfully"}

    raise HTTPException(status_code=404, detail="User not found")



@app.get("/users")
def get_users(
    limit: int = Query(10, gt=0),
    offset: int = Query(0, ge=0),
    sort: str = Query("asc")
):
    data = load_data()
    users = data["users"]

    if sort not in ["asc", "desc"]:
        raise HTTPException(status_code=400, detail="Invalid sort value")

    sorted_users = sorted(
        users,
        key=lambda x: x["user_id"],
        reverse=(sort == "desc")
    )

    total = len(sorted_users)

    if offset >= total:
        paginated = []
    else:
        paginated = sorted_users[offset: offset + limit]

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "data": paginated
    }



@app.post("/analyze/{user_id}")
def analyze_text(user_id: int):
    data = load_data()

    user = next((u for u in data["users"] if u["user_id"] == user_id), None)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    text = user.get("text", "")

    if len(text) > 200:
        raise HTTPException(status_code=400, detail="Text exceeds 200 characters")

    analysis = {
        "analysis_id": len(data["analyses"]) + 1,
        "user_id": user_id,
        "word_count": len(text.split()),
        "char_count": len(text),
        "special_char_count": sum(1 for c in text if not c.isalnum() and not c.isspace()),
        "uppercase_count": sum(1 for c in text if c.isupper()),
        "lowercase_count": sum(1 for c in text if c.islower())
    }

    data["analyses"].append(analysis)
    save_data(data)

    return analysis



@app.get("/users/{user_id}/analyses")
def get_user_analyses(
    user_id: int,
    limit: int = Query(10, gt=0),
    offset: int = Query(0, ge=0),
    sort: str = Query("asc"),
    min_words: int | None = Query(None, ge=0)
):
    data = load_data()

    user_exists = any(u["user_id"] == user_id for u in data["users"])
    if not user_exists:
        raise HTTPException(status_code=404, detail="User not found")

    analyses = [a for a in data["analyses"] if a["user_id"] == user_id]

    if min_words is not None:
        analyses = [a for a in analyses if a["word_count"] >= min_words]

    if sort not in ["asc", "desc"]:
        raise HTTPException(status_code=400, detail="Invalid sort value")

    sorted_analyses = sorted(
        analyses,
        key=lambda x: x["analysis_id"],
        reverse=(sort == "desc")
    )

    total = len(sorted_analyses)

    if offset >= total:
        paginated = []
    else:
        paginated = sorted_analyses[offset: offset + limit]

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "data": paginated
    }