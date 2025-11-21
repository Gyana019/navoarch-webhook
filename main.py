from __future__ import annotations

import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from flask import (
    Flask,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
    flash,
)


data_dir = Path(__file__).parent / "data"
data_file = data_dir / "properties.json"

default_payload: Dict[str, List[dict]] = {"properties": []}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "dev-secret")


def ensure_data_file() -> None:
    data_dir.mkdir(exist_ok=True)
    if not data_file.exists():
        save_data(default_payload)


def load_data() -> Dict[str, List[dict]]:
    ensure_data_file()
    with data_file.open() as fh:
        return json.load(fh)


def save_data(data: Dict[str, List[dict]]) -> None:
    data_dir.mkdir(exist_ok=True)
    with data_file.open("w") as fh:
        json.dump(data, fh, indent=2)


def find_property(property_id: str) -> Optional[dict]:
    data = load_data()
    for property_obj in data.get("properties", []):
        if property_obj["id"] == property_id:
            return property_obj
    return None


def update_property(updated_property: dict) -> None:
    data = load_data()
    properties = data.get("properties", [])
    for idx, property_obj in enumerate(properties):
        if property_obj["id"] == updated_property["id"]:
            properties[idx] = updated_property
            break
    save_data({"properties": properties})


@app.route("/", methods=["GET"])
def index():
    data = load_data()
    properties = sorted(data.get("properties", []), key=lambda p: p["name"].lower())
    return render_template("index.html", properties=properties)


@app.route("/properties", methods=["POST"])
def create_property():
    form = request.form
    name = form.get("name", "").strip()
    address = form.get("address", "").strip()
    manager = form.get("manager", "").strip()
    units = form.get("units", "").strip()
    occupancy = form.get("occupancy", "").strip()

    if not name or not address:
        flash("Property name and address are required.", "error")
        return redirect(url_for("index"))

    property_obj = {
        "id": uuid.uuid4().hex,
        "name": name,
        "address": address,
        "manager": manager or "Unassigned",
        "units": units or "N/A",
        "occupancy": occupancy or "N/A",
        "tenants": [],
        "maintenance": [],
        "created_at": datetime.utcnow().isoformat(),
    }

    data = load_data()
    data.setdefault("properties", []).append(property_obj)
    save_data(data)
    flash(f"Added {name} to the portfolio.", "success")
    return redirect(url_for("property_detail", property_id=property_obj["id"]))


@app.route("/properties/<property_id>", methods=["GET"])
def property_detail(property_id: str):
    property_obj = find_property(property_id)
    if not property_obj:
        return render_template("404.html", property_id=property_id), 404
    return render_template("property_detail.html", property=property_obj)


@app.route("/properties/<property_id>/tenants", methods=["POST"])
def add_tenant(property_id: str):
    property_obj = find_property(property_id)
    if not property_obj:
        flash("Property not found.", "error")
        return redirect(url_for("index"))

    form = request.form
    tenant = {
        "id": uuid.uuid4().hex,
        "name": form.get("name", "").strip(),
        "unit": form.get("unit", "").strip(),
        "contact": form.get("contact", "").strip(),
        "rent": form.get("rent", "").strip(),
        "move_in": form.get("move_in", "").strip(),
    }

    if not tenant["name"]:
        flash("Tenant name is required.", "error")
        return redirect(url_for("property_detail", property_id=property_id))

    property_obj.setdefault("tenants", []).append(tenant)
    update_property(property_obj)
    flash("Tenant added successfully.", "success")
    return redirect(url_for("property_detail", property_id=property_id))


@app.route("/properties/<property_id>/maintenance", methods=["POST"])
def add_maintenance(property_id: str):
    property_obj = find_property(property_id)
    if not property_obj:
        flash("Property not found.", "error")
        return redirect(url_for("index"))

    form = request.form
    request_entry = {
        "id": uuid.uuid4().hex,
        "summary": form.get("summary", "").strip(),
        "priority": form.get("priority", "Medium").strip() or "Medium",
        "status": form.get("status", "Open").strip() or "Open",
        "reported_on": datetime.utcnow().strftime("%Y-%m-%d"),
    }

    if not request_entry["summary"]:
        flash("Maintenance summary is required.", "error")
        return redirect(url_for("property_detail", property_id=property_id))

    property_obj.setdefault("maintenance", []).append(request_entry)
    update_property(property_obj)
    flash("Maintenance request logged.", "success")
    return redirect(url_for("property_detail", property_id=property_id))


@app.route("/api/properties", methods=["GET"])
def properties_api():
    data = load_data()
    return jsonify(data)


@app.errorhandler(404)
def not_found(_: Exception):
    return render_template("404.html", property_id=None), 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=os.getenv("FLASK_DEBUG") == "1")
