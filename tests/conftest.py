"""Pytest fixtures providing an in-memory relational store matching schema.sql and seed.py."""

from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import pymysql
import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.config import TestingConfig
import app.services.services as svc
import seed as seed_module


class InMemoryMySQLStore:
    """In-memory relational emulator backing app.services.services during tests."""

    def __init__(self) -> None:
        now = datetime.now()

        self.users: List[Dict[str, Any]] = []
        for idx, (full_name, email, plain_pw, role) in enumerate(seed_module.USERS_SEED, start=1):
            self.users.append(
                {
                    "user_id": idx,
                    "full_name": full_name,
                    "email": email.lower(),
                    "password_hash": generate_password_hash(plain_pw),
                    "role": role,
                    "created_at": now,
                }
            )

        self.pharmacies: List[Dict[str, Any]] = []
        for idx, pharm in enumerate(seed_module.PHARMACIES_SEED, start=1):
            self.pharmacies.append({"pharmacy_id": idx, **pharm})

        catalog = seed_module.build_seed_catalog()
        self.medicines: List[Dict[str, Any]] = [dict(m) for m in catalog["medicines"]]
        self.inventory: List[Dict[str, Any]] = [
            {**inv, "last_updated": now} for inv in catalog["inventory"]
        ]
        self.alternatives: List[Dict[str, Any]] = [dict(a) for a in catalog["alternatives"]]

    def _summarize_medicine(self, med: Dict[str, Any]) -> Dict[str, Any]:
        inv_rows = [r for r in self.inventory if r["medicine_id"] == med["medicine_id"]]
        prices = [r["price"] for r in inv_rows]
        qtys = [r["quantity"] for r in inv_rows]
        return {
            **med,
            "total_pharmacies": len(inv_rows),
            "available_pharmacies": sum(1 for q in qtys if q > 0),
            "min_price": min(prices) if prices else 0,
            "max_price": max(prices) if prices else 0,
            "max_qty": max(qtys) if qtys else 0,
            "total_qty": sum(qtys),
        }

    def _join_inventory(self, inv: Dict[str, Any]) -> Dict[str, Any]:
        med = next(m for m in self.medicines if m["medicine_id"] == inv["medicine_id"])
        pharm = next(p for p in self.pharmacies if p["pharmacy_id"] == inv["pharmacy_id"])
        return {
            **inv,
            "medicine_name": med.get("medicine_name"),
            "brand_name": med["brand_name"],
            "generic_name": med["generic_name"],
            "strength": med["strength"],
            "dosage_form": med["dosage_form"],
            "category": med["category"],
            "is_active": med["is_active"],
            "pharmacy_name": pharm["pharmacy_name"],
            "address": pharm["address"],
            "area": pharm["area"],
            "phone": pharm["phone"],
            "opening_hours": pharm["opening_hours"],
            "license_no": pharm["license_no"],
            "distance_km": pharm["distance_km"],
        }

    def query_all(self, sql: str, params: Any = None) -> List[Dict[str, Any]]:
        params = tuple(params or ())
        norm = " ".join(sql.split())

        if "FROM `MEDICINE` m LEFT JOIN `INVENTORY` i" in norm:
            if "LOWER(m.brand_name) LIKE LOWER(%s)" in norm:
                term = params[0].strip("%").lower()
                matched = [
                    m
                    for m in self.medicines
                    if m["is_active"]
                    and (
                        term in m["brand_name"].lower()
                        or term in m["generic_name"].lower()
                        or term in (m.get("medicine_name") or "").lower()
                    )
                ]
                matched.sort(key=lambda m: m["brand_name"])
                return [self._summarize_medicine(m) for m in matched]

            active_only = "WHERE m.is_active = TRUE" in norm
            meds = [m for m in self.medicines if not active_only or m["is_active"]]
            return [self._summarize_medicine(m) for m in meds]

        if "FROM `INVENTORY` i INNER JOIN `MEDICINE` m" in norm:
            joined = [self._join_inventory(r) for r in self.inventory]
            joined = [r for r in joined if r["is_active"]]

            if "WHERE i.medicine_id = %s AND m.is_active = TRUE" in norm:
                med_id = int(params[0])
                rows = [r for r in joined if r["medicine_id"] == med_id]
                rows.sort(key=lambda r: (r["quantity"] <= 0, r["price"], r["pharmacy_name"]))
                return rows

            idx = 0
            if "i.pharmacy_id = %s" in norm:
                pharm_id = int(params[idx])
                idx += 1
                joined = [r for r in joined if r["pharmacy_id"] == pharm_id]
            if "i.quantity > %s" in norm:
                thr = int(params[idx])
                joined = [r for r in joined if r["quantity"] > thr]
            elif "i.quantity BETWEEN 1 AND %s" in norm:
                thr = int(params[idx])
                joined = [r for r in joined if 1 <= r["quantity"] <= thr]
            elif "i.quantity = 0" in norm:
                joined = [r for r in joined if r["quantity"] == 0]

            today = date.today()
            if "i.expiry_date < CURDATE()" in norm:
                joined = [r for r in joined if r["expiry_date"] < today]
            elif "i.expiry_date BETWEEN CURDATE() AND DATE_ADD" in norm:
                days = int(params[idx])
                joined = [r for r in joined if today <= r["expiry_date"] <= today + timedelta(days=days)]
            elif "i.expiry_date > DATE_ADD" in norm:
                days = int(params[idx])
                joined = [r for r in joined if r["expiry_date"] > today + timedelta(days=days)]
            elif "i.expiry_date <= DATE_ADD" in norm:
                days = int(params[idx])
                joined = [r for r in joined if r["expiry_date"] <= today + timedelta(days=days)]

            if "ORDER BY i.expiry_date ASC" in norm:
                joined.sort(key=lambda r: (r["expiry_date"], r["pharmacy_name"]))
            else:
                joined.sort(key=lambda r: (r["medicine_id"], r["pharmacy_id"]))
            return joined

        if "FROM `ALTERNATIVE` a" in norm:
            med_id = int(params[0])
            results = []
            for alt in self.alternatives:
                if alt["medicine_id"] != med_id:
                    continue
                target_id = alt.get("alternative_medicine_id")
                target_med = next(
                    (m for m in self.medicines if m["medicine_id"] == target_id and m["is_active"]),
                    None,
                )
                inv_rows = (
                    [r for r in self.inventory if r["medicine_id"] == target_med["medicine_id"]]
                    if target_med
                    else []
                )
                results.append(
                    {
                        **alt,
                        "target_brand_name": target_med["brand_name"] if target_med else None,
                        "target_strength": target_med["strength"] if target_med else None,
                        "target_category": target_med["category"] if target_med else None,
                        "target_is_active": target_med["is_active"] if target_med else None,
                        "min_price": min((r["price"] for r in inv_rows), default=0),
                        "max_qty": max((r["quantity"] for r in inv_rows), default=0),
                        "total_qty": sum((r["quantity"] for r in inv_rows), 0),
                    }
                )
            return results

        if "FROM `PHARMACY` p LEFT JOIN `INVENTORY` i" in norm:
            thr = int(params[0])
            out = []
            for p in self.pharmacies:
                rows = [r for r in self.inventory if r["pharmacy_id"] == p["pharmacy_id"]]
                out.append(
                    {
                        **p,
                        "total_items": len(rows),
                        "in_stock_items": sum(1 for r in rows if r["quantity"] > 0),
                        "alert_items": sum(1 for r in rows if r["quantity"] <= thr),
                    }
                )
            return out

        raise AssertionError(f"Unhandled query_all SQL in test store: {norm}")

    def query_one(self, sql: str, params: Any = None) -> Optional[Dict[str, Any]]:
        params = tuple(params or ())
        norm = " ".join(sql.split())

        if "FROM `USER` WHERE user_id = %s" in norm:
            uid = int(params[0])
            return next((dict(u) for u in self.users if u["user_id"] == uid), None)

        if "FROM `USER` WHERE LOWER(email) = %s" in norm:
            email = str(params[0]).lower()
            return next((dict(u) for u in self.users if u["email"] == email), None)

        if "FROM `MEDICINE` m LEFT JOIN `INVENTORY` i" in norm and "WHERE m.medicine_id = %s" in norm:
            med_id = int(params[0])
            active_only = "AND m.is_active = TRUE" in norm
            med = next(
                (
                    m
                    for m in self.medicines
                    if m["medicine_id"] == med_id and (not active_only or m["is_active"])
                ),
                None,
            )
            return self._summarize_medicine(med) if med else None

        if "SELECT COUNT(*) AS total_active_medicines FROM `MEDICINE`" in norm:
            return {"total_active_medicines": sum(1 for m in self.medicines if m["is_active"])}

        if "SELECT COUNT(*) AS total_pharmacies FROM `PHARMACY`" in norm:
            return {"total_pharmacies": len(self.pharmacies)}

        if "COUNT(*) AS total_inventory" in norm:
            thr = int(params[0])
            soon_days = int(params[3])
            today = date.today()
            active_ids = {m["medicine_id"] for m in self.medicines if m["is_active"]}
            rows = [r for r in self.inventory if r["medicine_id"] in active_ids]
            return {
                "total_inventory": len(rows),
                "available_items": sum(1 for r in rows if r["quantity"] > thr),
                "low_stock_items": sum(1 for r in rows if 1 <= r["quantity"] <= thr),
                "out_of_stock_items": sum(1 for r in rows if r["quantity"] == 0),
                "low_or_out_stock": sum(1 for r in rows if r["quantity"] <= thr),
                "expired_items": sum(1 for r in rows if r["expiry_date"] < today),
                "near_expiry_items": sum(
                    1 for r in rows if today <= r["expiry_date"] <= today + timedelta(days=soon_days)
                ),
                "expiring_soon": sum(
                    1 for r in rows if r["expiry_date"] <= today + timedelta(days=soon_days)
                ),
            }

        if "FROM `PHARMACY` WHERE pharmacy_id = %s" in norm:
            pid = int(params[0])
            return next((dict(p) for p in self.pharmacies if p["pharmacy_id"] == pid), None)

        if "FROM `INVENTORY` WHERE inventory_id = %s" in norm:
            iid = int(params[0])
            return next((dict(r) for r in self.inventory if r["inventory_id"] == iid), None)

        if "FROM `INVENTORY` i INNER JOIN `MEDICINE` m" in norm and "WHERE i.inventory_id = %s" in norm:
            iid = int(params[0])
            inv = next((r for r in self.inventory if r["inventory_id"] == iid), None)
            return self._join_inventory(inv) if inv else None

        if "FROM `INVENTORY` i INNER JOIN `MEDICINE` m" in norm and "WHERE i.medicine_id = %s AND i.pharmacy_id = %s" in norm:
            mid, pid = int(params[0]), int(params[1])
            inv = next(
                (r for r in self.inventory if r["medicine_id"] == mid and r["pharmacy_id"] == pid),
                None,
            )
            return self._join_inventory(inv) if inv else None

        raise AssertionError(f"Unhandled query_one SQL in test store: {norm}")

    def execute_query(self, sql: str, params: Any = None) -> Tuple[int, int]:
        params = tuple(params or ())
        norm = " ".join(sql.split())

        if "INSERT INTO `USER`" in norm:
            full_name, email, pw_hash = params
            if any(u["email"] == email for u in self.users):
                raise pymysql.err.IntegrityError(1062, "Duplicate email")
            new_id = max((u["user_id"] for u in self.users), default=0) + 1
            self.users.append(
                {
                    "user_id": new_id,
                    "full_name": full_name,
                    "email": email,
                    "password_hash": pw_hash,
                    "role": "customer",
                    "created_at": datetime.now(),
                }
            )
            return 1, new_id

        if "INSERT INTO `MEDICINE`" in norm:
            med_name, brand, generic, strength, d_form, cat, mfg, rx, desc = params
            new_id = max((m["medicine_id"] for m in self.medicines), default=0) + 1
            self.medicines.append(
                {
                    "medicine_id": new_id,
                    "medicine_name": med_name,
                    "brand_name": brand,
                    "generic_name": generic,
                    "strength": strength,
                    "dosage_form": d_form,
                    "category": cat,
                    "manufacturer": mfg,
                    "prescription_required": bool(rx),
                    "description": desc,
                    "is_active": True,
                }
            )
            return 1, new_id

        if "UPDATE `MEDICINE`" in norm:
            brand, generic, strength, d_form, cat, mfg, rx, desc, is_active, med_id = params
            for m in self.medicines:
                if m["medicine_id"] == int(med_id):
                    m.update(
                        {
                            "brand_name": brand,
                            "generic_name": generic,
                            "strength": strength,
                            "dosage_form": d_form,
                            "category": cat,
                            "manufacturer": mfg,
                            "prescription_required": bool(rx),
                            "description": desc,
                            "is_active": bool(is_active),
                        }
                    )
                    return 1, 0
            return 0, 0

        if "INSERT INTO `PHARMACY`" in norm:
            name, addr, area, phone, hours, lic, dist = params
            new_id = max((p["pharmacy_id"] for p in self.pharmacies), default=0) + 1
            self.pharmacies.append(
                {
                    "pharmacy_id": new_id,
                    "pharmacy_name": name,
                    "address": addr,
                    "area": area,
                    "phone": phone,
                    "opening_hours": hours,
                    "license_no": lic,
                    "distance_km": dist,
                }
            )
            return 1, new_id

        if "UPDATE `PHARMACY`" in norm:
            name, addr, area, phone, hours, lic, dist, pid = params
            for p in self.pharmacies:
                if p["pharmacy_id"] == int(pid):
                    p.update(
                        {
                            "pharmacy_name": name,
                            "address": addr,
                            "area": area,
                            "phone": phone,
                            "opening_hours": hours,
                            "license_no": lic,
                            "distance_km": dist,
                        }
                    )
                    return 1, 0
            return 0, 0

        if "UPDATE `INVENTORY`" in norm:
            price, qty, exp_date, batch_no, inv_id = params
            for r in self.inventory:
                if r["inventory_id"] == int(inv_id):
                    r.update(
                        {
                            "price": float(price),
                            "quantity": int(qty),
                            "expiry_date": exp_date,
                            "batch_no": batch_no,
                            "last_updated": datetime.now(),
                        }
                    )
                    return 1, 0
            return 0, 0

        if "INSERT INTO `INVENTORY`" in norm:
            med_id, pharm_id, batch_no, price, qty, exp_date = params
            existing = next(
                (r for r in self.inventory if r["medicine_id"] == med_id and r["pharmacy_id"] == pharm_id),
                None,
            )
            if existing:
                existing.update(
                    {
                        "batch_no": batch_no,
                        "price": float(price),
                        "quantity": int(qty),
                        "expiry_date": exp_date,
                        "last_updated": datetime.now(),
                    }
                )
                return 2, existing["inventory_id"]
            new_id = max((r["inventory_id"] for r in self.inventory), default=0) + 1
            self.inventory.append(
                {
                    "inventory_id": new_id,
                    "medicine_id": int(med_id),
                    "pharmacy_id": int(pharm_id),
                    "batch_no": batch_no,
                    "price": float(price),
                    "quantity": int(qty),
                    "expiry_date": exp_date,
                    "last_updated": datetime.now(),
                }
            )
            return 1, new_id

        raise AssertionError(f"Unhandled execute_query SQL in test store: {norm}")


@pytest.fixture
def store(monkeypatch):
    """Patch services DAL calls with a fresh in-memory MySQL-equivalent store per test."""
    mem = InMemoryMySQLStore()
    monkeypatch.setattr(svc, "query_all", mem.query_all)
    monkeypatch.setattr(svc, "query_one", mem.query_one)
    monkeypatch.setattr(svc, "execute_query", mem.execute_query)
    return mem


@pytest.fixture
def client(store):
    """Create a Flask test client backed by the isolated in-memory store."""
    app = create_app(TestingConfig)
    with app.test_client() as test_client:
        yield test_client
