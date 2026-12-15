# -*- coding: utf-8 -*-
"""
Settings Routes — full CRUD for all application settings categories
"""
import os
import json
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from backend.database_adapter import get_db, settings_to_dict
from backend.module_security import require_module_access, require_admin
from backend.settings_manager import get_settings_manager
from backend.billing_opening_policy import (
    BILLING_OPENING_METHOD_META,
    normalize_billing_opening_config,
    validate_billing_opening_update,
)
from python_app.core.models import Settings
from python_app.core.module_management import ModuleManagementEngine

router = APIRouter(prefix="/api/settings", tags=["Settings"])

THEME_FILE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "data", "theme_settings.json"
)


# ── Theme File Helpers ────────────────────────────────────────────────────────

def load_theme_file() -> dict:
    if os.path.exists(THEME_FILE_PATH):
        try:
            with open(THEME_FILE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_theme_file(data: dict):
    os.makedirs(os.path.dirname(THEME_FILE_PATH), exist_ok=True)
    temp_path = THEME_FILE_PATH + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    if os.path.exists(THEME_FILE_PATH):
        os.replace(temp_path, THEME_FILE_PATH)
    else:
        os.rename(temp_path, THEME_FILE_PATH)


# ── Pydantic Models ───────────────────────────────────────────────────────────

class SettingsUpdateRequest(BaseModel):
    shopName: str
    shopAddress: Optional[str] = ""
    shopPhone: Optional[str] = ""
    shopEmail: Optional[str] = ""
    shopGstin: Optional[str] = ""
    shopDrugLicense: Optional[str] = ""
    defaultGstRate: Optional[float] = 12.0
    invoicePrefix: Optional[str] = "INV-"
    thermalPrinterWidth: Optional[str] = "80mm"
    printHeader: Optional[str] = ""
    printFooter: Optional[str] = "Thank you for visiting! Get well soon."
    autoBackupEnabled: Optional[bool] = True
    backupDirectory: Optional[str] = "backups"
    lowStockThreshold: Optional[int] = 15
    expiryAlertDays: Optional[int] = 60


# ── Core Settings (legacy-compatible) ────────────────────────────────────────

@router.get("")
def get_settings(current_user: Dict[str, Any] = Depends(require_module_access("settings", "view"))):
    db = get_db()
    s = db.get_settings()
    return {"success": True, "settings": settings_to_dict(s)}


@router.put("")
def update_settings(req: SettingsUpdateRequest, current_user: Dict[str, Any] = Depends(require_module_access("settings", "edit"))):
    db = get_db()
    s = db.get_settings()
    s.shopName = req.shopName.strip()
    s.shopAddress = req.shopAddress or ""
    s.shopPhone = req.shopPhone or ""
    s.shopEmail = req.shopEmail or ""
    s.shopGstin = req.shopGstin or ""
    s.shopDrugLicense = req.shopDrugLicense or ""
    s.defaultGstRate = req.defaultGstRate if req.defaultGstRate is not None else 12.0
    s.invoicePrefix = req.invoicePrefix or "INV-"
    s.paperSize = req.thermalPrinterWidth or "80mm"
    s.receiptFooter = req.printFooter or ""
    s.autoBackupEnabled = bool(req.autoBackupEnabled)
    s.backupDirectory = req.backupDirectory or "backups"
    s.lowStockAlertThreshold = req.lowStockThreshold or 15
    s.expiryWarningDaysTier2 = req.expiryAlertDays or 60
    saved = db.save_settings(s)
    return {"success": True, "message": "Store configuration saved successfully", "settings": settings_to_dict(saved)}


# ── App Settings (New Extended System) ───────────────────────────────────────

@router.get("/app")
def get_app_settings(current_user: Dict[str, Any] = Depends(require_module_access("settings", "view"))):
    """Get all application settings grouped by category."""
    sm = get_settings_manager()
    return {"success": True, "settings": sm.get_all()}


@router.put("/app")
def update_app_settings(payload: Dict[str, Any], current_user: Dict[str, Any] = Depends(require_module_access("settings", "edit"))):
    """Bulk update settings (all categories at once)."""
    sm = get_settings_manager()
    data = dict(payload or {})
    if "billingOpening" in data:
        role = (current_user.get("role") or "").upper().strip()
        if role not in ("ADMIN", "SUPER_ADMIN"):
            raise HTTPException(status_code=403, detail="Administrative privileges required to modify billing opening settings.")
        db = get_db()
        roles = ModuleManagementEngine.get_all_roles(db)
        try:
            data["billingOpening"] = validate_billing_opening_update(
                data["billingOpening"],
                known_role_ids=[r.id for r in roles],
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
    updated = sm.update_all(data)
    return {"success": True, "message": "Settings saved successfully", "settings": updated}


@router.get("/billing-opening")
def get_billing_opening_settings(current_user: Dict[str, Any] = Depends(require_admin)):
    """Get admin configuration for billing opening methods and available roles."""
    sm = get_settings_manager()
    db = get_db()
    roles = ModuleManagementEngine.get_all_roles(db)
    config = normalize_billing_opening_config(sm.get_category("billingOpening"))
    return {
        "success": True,
        "config": config,
        "methodsMeta": list(BILLING_OPENING_METHOD_META.values()),
        "roles": [r.to_dict() for r in roles],
    }


@router.put("/billing-opening")
def update_billing_opening_settings(payload: Dict[str, Any], current_user: Dict[str, Any] = Depends(require_admin)):
    """Validate and save admin billing opening method configuration (global + per-role)."""
    sm = get_settings_manager()
    db = get_db()
    roles = ModuleManagementEngine.get_all_roles(db)
    raw_cfg = payload.get("config", payload) if isinstance(payload, dict) else payload
    try:
        validated = validate_billing_opening_update(
            raw_cfg,
            known_role_ids=[r.id for r in roles],
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    sm.update_category("billingOpening", validated)
    # Persist full normalized structure (including empty rolePolicies dict replacement)
    sm._settings["billingOpening"] = validated
    sm.save()

    ModuleManagementEngine.log_audit(
        db=db,
        user_id=current_user.get("userId", ""),
        username=current_user.get("username", "ADMIN"),
        action="BILLING_OPENING_CONFIG_UPDATED",
        module_id="billing",
        new_value=json.dumps({
            "defaultMethod": validated.get("defaultMethod"),
            "methodOrder": validated.get("methodOrder"),
            "enabledMethods": [k for k, v in validated.get("methods", {}).items() if v.get("enabled")],
            "customRoles": [rk for rk, rv in validated.get("rolePolicies", {}).items() if not rv.get("useGlobal", True)],
        }),
        result="SUCCESS",
        reason="Updated billing opening methods configuration",
    )

    return {
        "success": True,
        "message": "Billing opening methods configuration saved successfully",
        "config": validated,
    }


@router.get("/app/{category}")
def get_category_settings(category: str, current_user: Dict[str, Any] = Depends(require_module_access("settings", "view"))):
    """Get a single settings category."""
    sm = get_settings_manager()
    data = sm.get_category(category)
    if not data and category not in sm.get_all():
        raise HTTPException(status_code=404, detail=f"Settings category '{category}' not found")
    return {"success": True, "category": category, "settings": data}


@router.put("/app/{category}")
def update_category_settings(category: str, payload: Dict[str, Any], current_user: Dict[str, Any] = Depends(require_module_access("settings", "edit"))):
    """Update a single settings category."""
    sm = get_settings_manager()
    # payload may be wrapped as {"settings": {...}} or just the dict directly
    updates = payload.get("settings", payload)
    if category == "billingOpening":
        role = (current_user.get("role") or "").upper().strip()
        if role not in ("ADMIN", "SUPER_ADMIN"):
            raise HTTPException(status_code=403, detail="Administrative privileges required to modify billing opening settings.")
        db = get_db()
        roles = ModuleManagementEngine.get_all_roles(db)
        try:
            validated = validate_billing_opening_update(updates, known_role_ids=[r.id for r in roles])
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        sm._settings["billingOpening"] = validated
        sm.save()
        return {"success": True, "category": category, "settings": validated}
    updated = sm.update_category(category, updates)
    return {"success": True, "category": category, "settings": updated}


@router.post("/app/reset")
def reset_app_settings(payload: Dict[str, Any] = {}, current_user: Dict[str, Any] = Depends(require_module_access("settings", "edit"))):
    """Reset all settings or a specific category to defaults."""
    category = payload.get("category") if payload else None
    sm = get_settings_manager()
    result = sm.reset_to_defaults(category=category)
    return {"success": True, "message": f"{'Category' if category else 'All'} settings reset to defaults", "settings": result}


@router.get("/app/export/json")
def export_app_settings(current_user: Dict[str, Any] = Depends(require_module_access("settings", "view"))):
    """Export all settings as JSON."""
    sm = get_settings_manager()
    return {"success": True, "settings": sm.get_all()}


# ── Theme Settings ────────────────────────────────────────────────────────────

@router.get("/theme")
def get_theme_settings():
    return {"success": True, "theme": load_theme_file()}


@router.put("/theme")
def update_theme_settings(payload: Dict[str, Any]):
    data = payload.get("theme") if "theme" in payload and isinstance(payload.get("theme"), dict) else payload
    save_theme_file(data)
    return {"success": True, "message": "Theme preferences saved successfully", "theme": data}


@router.post("/theme/reset")
def reset_theme_settings():
    if os.path.exists(THEME_FILE_PATH):
        try:
            os.remove(THEME_FILE_PATH)
        except Exception:
            pass
    return {"success": True, "message": "Theme restored to default appearance"}
