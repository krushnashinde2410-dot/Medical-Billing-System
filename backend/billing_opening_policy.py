# -*- coding: utf-8 -*-
"""
Billing Opening Methods Policy Engine for Aarogyam Medical Billing ERP.
Manages global and role-based billing opening configuration, validation,
resolution rules, and backend authorization enforcement.
"""
import copy
from typing import Any, Dict, List, Optional, Tuple

from python_app.core.module_management import ModuleManagementEngine

BILLING_OPENING_METHOD_IDS: Tuple[str, ...] = (
    "direct_billing",
    "patient_first",
    "billing_dashboard",
)

BILLING_OPENING_METHOD_META: Dict[str, Dict[str, Any]] = {
    "direct_billing": {
        "id": "direct_billing",
        "code": "METHOD_1",
        "number": 1,
        "name": "Direct Billing",
        "shortName": "Direct Billing",
        "description": "Open the POS billing counter immediately with medicine search, walk-in or patient selection, GST calculation, and instant checkout.",
        "requiresCreatePermission": True,
    },
    "patient_first": {
        "id": "patient_first",
        "code": "METHOD_2",
        "number": 2,
        "name": "Patient First",
        "shortName": "Patient First",
        "description": "Search and select an existing patient or register a new patient first, then open the POS billing screen linked to that patient.",
        "requiresCreatePermission": True,
    },
    "billing_dashboard": {
        "id": "billing_dashboard",
        "code": "METHOD_3",
        "number": 3,
        "name": "Billing Dashboard",
        "shortName": "Billing Dashboard",
        "description": "Open a structured Billing Hub with New Billing, Existing Bills, and Return / Refund operations.",
        "requiresCreatePermission": False,
    },
}


def get_default_billing_opening_config() -> Dict[str, Any]:
    """Return a fresh copy of the default billing opening configuration."""
    return {
        "methods": {
            "direct_billing": {"enabled": True, "order": 1},
            "patient_first": {"enabled": True, "order": 2},
            "billing_dashboard": {"enabled": True, "order": 3},
        },
        "defaultMethod": "direct_billing",
        "methodOrder": list(BILLING_OPENING_METHOD_IDS),
        "rolePolicies": {},
    }


def _clean_order_list(order_list: Optional[List[str]], methods_map: Optional[Dict[str, Any]] = None) -> List[str]:
    """Produce a deduplicated ordered list containing all 3 billing opening method IDs."""
    cleaned: List[str] = []
    if isinstance(order_list, list):
        for item in order_list:
            mid = str(item or "").strip()
            if mid in BILLING_OPENING_METHOD_IDS and mid not in cleaned:
                cleaned.append(mid)

    if len(cleaned) < len(BILLING_OPENING_METHOD_IDS):
        # Fill missing methods ordered by explicit `order` field, then canonical order
        remaining = [m for m in BILLING_OPENING_METHOD_IDS if m not in cleaned]
        if isinstance(methods_map, dict):
            remaining.sort(
                key=lambda m: (
                    int((methods_map.get(m) or {}).get("order", 99)),
                    BILLING_OPENING_METHOD_IDS.index(m),
                )
            )
        cleaned.extend(remaining)
    return cleaned


def normalize_billing_opening_config(raw: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Normalize persisted or partial billingOpening config into a canonical dictionary."""
    base = get_default_billing_opening_config()
    if not isinstance(raw, dict):
        return base

    raw_methods = raw.get("methods") if isinstance(raw.get("methods"), dict) else {}
    raw_order = raw.get("methodOrder") if isinstance(raw.get("methodOrder"), list) else None
    ordered_ids = _clean_order_list(raw_order, raw_methods)

    methods: Dict[str, Dict[str, Any]] = {}
    for idx, mid in enumerate(ordered_ids, start=1):
        entry = raw_methods.get(mid) if isinstance(raw_methods.get(mid), dict) else {}
        default_enabled = base["methods"][mid]["enabled"]
        methods[mid] = {
            "enabled": bool(entry.get("enabled", default_enabled)),
            "order": idx,
        }

    raw_default = raw.get("defaultMethod", base["defaultMethod"])
    if raw_default in (None, "", "none", "NONE"):
        default_method: Optional[str] = None
    elif raw_default in BILLING_OPENING_METHOD_IDS:
        default_method = raw_default
    else:
        default_method = None

    # Ensure global default is never pointing to a globally disabled method
    if default_method and not methods[default_method]["enabled"]:
        default_method = None

    role_policies: Dict[str, Dict[str, Any]] = {}
    raw_roles = raw.get("rolePolicies") if isinstance(raw.get("rolePolicies"), dict) else {}
    for raw_role_key, r_val in raw_roles.items():
        role_key = str(raw_role_key or "").upper().strip()
        if not role_key or not isinstance(r_val, dict):
            continue
        use_global = bool(r_val.get("useGlobal", True))
        raw_allowed = r_val.get("allowedMethods")
        if isinstance(raw_allowed, list):
            allowed = [m for m in raw_allowed if m in BILLING_OPENING_METHOD_IDS]
            # Deduplicate preserving order
            allowed = list(dict.fromkeys(allowed))
        else:
            allowed = [m for m in ordered_ids if methods[m]["enabled"]]

        role_order = _clean_order_list(r_val.get("methodOrder"), None) if r_val.get("methodOrder") else list(ordered_ids)
        r_default = r_val.get("defaultMethod", "inherit")
        if r_default in (None, "", "none", "NONE"):
            norm_r_default: Optional[str] = None
        elif r_default == "inherit":
            norm_r_default = "inherit"
        elif r_default in BILLING_OPENING_METHOD_IDS:
            norm_r_default = r_default
        else:
            norm_r_default = "inherit"

        role_policies[role_key] = {
            "useGlobal": use_global,
            "allowedMethods": allowed,
            "defaultMethod": norm_r_default,
            "methodOrder": role_order,
        }

    return {
        "methods": methods,
        "defaultMethod": default_method,
        "methodOrder": ordered_ids,
        "rolePolicies": role_policies,
    }


def validate_billing_opening_update(
    payload: Dict[str, Any],
    known_role_ids: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Validate an admin update to billingOpening configuration.
    Raises ValueError on invalid method IDs, ordering, or inconsistent defaults.
    """
    if not isinstance(payload, dict):
        raise ValueError("Configuration payload must be a JSON object.")

    raw_methods = payload.get("methods")
    if raw_methods is not None:
        if not isinstance(raw_methods, dict):
            raise ValueError("'methods' must be an object keyed by method ID.")
        for mid in raw_methods.keys():
            if mid not in BILLING_OPENING_METHOD_IDS:
                raise ValueError(f"Unknown billing opening method '{mid}'.")

    raw_order = payload.get("methodOrder")
    if raw_order is not None:
        if not isinstance(raw_order, list) or len(raw_order) != len(BILLING_OPENING_METHOD_IDS):
            raise ValueError(f"'methodOrder' must contain all {len(BILLING_OPENING_METHOD_IDS)} methods.")
        if set(raw_order) != set(BILLING_OPENING_METHOD_IDS):
            raise ValueError("'methodOrder' must contain each billing opening method exactly once.")

    # Compute normalized global methods & order first
    normalized = normalize_billing_opening_config(payload)
    methods = normalized["methods"]

    # Check raw defaultMethod before normalization silently clears it
    raw_default = payload.get("defaultMethod")
    if raw_default not in (None, "", "none", "NONE"):
        if raw_default not in BILLING_OPENING_METHOD_IDS:
            raise ValueError(f"Unknown defaultMethod '{raw_default}'.")
        if not methods[raw_default]["enabled"]:
            raise ValueError(f"Default opening method '{BILLING_OPENING_METHOD_META[raw_default]['name']}' cannot be disabled.")
        normalized["defaultMethod"] = raw_default

    # Validate rolePolicies
    raw_roles = payload.get("rolePolicies")
    if raw_roles is not None:
        if not isinstance(raw_roles, dict):
            raise ValueError("'rolePolicies' must be a dictionary keyed by role code.")
        known_upper = {str(r).upper().strip() for r in (known_role_ids or [])}
        for raw_role, r_cfg in raw_roles.items():
            role_code = str(raw_role or "").upper().strip()
            if not role_code:
                raise ValueError("Role code in 'rolePolicies' cannot be empty.")
            if known_upper and role_code not in known_upper:
                raise ValueError(f"Unknown role '{role_code}' in rolePolicies.")
            if not isinstance(r_cfg, dict):
                raise ValueError(f"Policy for role '{role_code}' must be an object.")

            use_global = bool(r_cfg.get("useGlobal", True))
            allowed = r_cfg.get("allowedMethods", [])
            if not isinstance(allowed, list):
                raise ValueError(f"'allowedMethods' for role '{role_code}' must be a list.")
            for mid in allowed:
                if mid not in BILLING_OPENING_METHOD_IDS:
                    raise ValueError(f"Unknown method '{mid}' in allowedMethods for role '{role_code}'.")

            if r_cfg.get("methodOrder") is not None:
                r_ord = r_cfg.get("methodOrder")
                if not isinstance(r_ord, list) or set(r_ord) != set(BILLING_OPENING_METHOD_IDS):
                    raise ValueError(f"Invalid 'methodOrder' for role '{role_code}'.")

            r_def = r_cfg.get("defaultMethod", "inherit")
            if r_def not in (None, "", "none", "NONE", "inherit"):
                if r_def not in BILLING_OPENING_METHOD_IDS:
                    raise ValueError(f"Unknown defaultMethod '{r_def}' for role '{role_code}'.")
                if not use_global:
                    if not methods[r_def]["enabled"]:
                        raise ValueError(
                            f"Role '{role_code}' defaultMethod '{r_def}' is globally disabled."
                        )
                    if r_def not in allowed:
                        raise ValueError(
                            f"Role '{role_code}' defaultMethod '{r_def}' is not in that role's allowedMethods."
                        )

    return normalized


def resolve_user_billing_opening_policy(
    db,
    settings_manager,
    user: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Resolve the effective billing opening policy for the authenticated user.
    Combines admin global config, role-specific rules, module enablement, and RBAC permissions.
    """
    raw_cfg = settings_manager.get_category("billingOpening")
    config = normalize_billing_opening_config(raw_cfg)

    if not user or not isinstance(user, dict):
        return {
            "canAccessBilling": False,
            "reason": "Authentication required.",
            "role": None,
            "resolution": "blocked",
            "targetMethod": None,
            "showSelector": False,
            "defaultMethod": None,
            "allowedMethods": [],
            "methods": [],
            "allMethods": {},
            "capabilities": {},
        }

    user_id = user.get("userId") or user.get("id") or ""
    role = (user.get("role") or "").upper().strip()
    is_active = bool(user.get("isActive", False))

    can_view_billing, view_reason = ModuleManagementEngine.evaluate_permission(
        db=db,
        user_id=user_id,
        user_role=role,
        is_user_active=is_active,
        module_id="billing",
        action="view",
    )

    if not can_view_billing:
        return {
            "canAccessBilling": False,
            "reason": view_reason,
            "role": role,
            "resolution": "blocked",
            "targetMethod": None,
            "showSelector": False,
            "defaultMethod": None,
            "allowedMethods": [],
            "methods": [],
            "allMethods": {},
            "capabilities": {
                "canCreateBill": False,
                "canViewBills": False,
                "canViewBillingReports": False,
                "canViewPatients": False,
                "canAddPatients": False,
                "canAccessReturns": False,
            },
        }

    can_create_bill, _ = ModuleManagementEngine.evaluate_permission(
        db=db, user_id=user_id, user_role=role, is_user_active=is_active, module_id="billing", action="add"
    )
    can_view_reports_billing, _ = ModuleManagementEngine.evaluate_permission(
        db=db, user_id=user_id, user_role=role, is_user_active=is_active, module_id="reports", action="view"
    )
    can_view_patients, _ = ModuleManagementEngine.evaluate_permission(
        db=db, user_id=user_id, user_role=role, is_user_active=is_active, module_id="customers", action="view"
    )
    can_add_patients, _ = ModuleManagementEngine.evaluate_permission(
        db=db, user_id=user_id, user_role=role, is_user_active=is_active, module_id="customers", action="add"
    )
    can_view_returns, _ = ModuleManagementEngine.evaluate_permission(
        db=db, user_id=user_id, user_role=role, is_user_active=is_active, module_id="patient_returns", action="view"
    )
    can_add_returns, _ = ModuleManagementEngine.evaluate_permission(
        db=db, user_id=user_id, user_role=role, is_user_active=is_active, module_id="patient_returns", action="add"
    )

    capabilities = {
        "canCreateBill": can_create_bill,
        "canViewBills": can_view_billing,
        "canViewBillingReports": can_view_billing or can_view_reports_billing,
        "canViewPatients": can_view_patients,
        "canAddPatients": can_add_patients,
        "canAccessReturns": can_view_returns or can_add_returns,
    }

    role_policy = config["rolePolicies"].get(role)
    use_global = True if not role_policy else bool(role_policy.get("useGlobal", True))

    method_order = (
        list(config["methodOrder"])
        if use_global
        else list(role_policy.get("methodOrder") or config["methodOrder"])
    )

    all_methods_status: Dict[str, Dict[str, Any]] = {}
    ordered_permitted_methods: List[Dict[str, Any]] = []
    allowed_ids: List[str] = []

    for mid in method_order:
        meta = copy.deepcopy(BILLING_OPENING_METHOD_META[mid])
        globally_enabled = bool(config["methods"][mid]["enabled"])
        role_allowed = True if use_global else (mid in (role_policy.get("allowedMethods") or []))

        denied_reason = None
        if not globally_enabled:
            denied_reason = f"{meta['name']} is disabled by administrator settings."
        elif not role_allowed:
            denied_reason = f"{meta['name']} is not permitted for role '{role}'."
        elif meta["requiresCreatePermission"] and not can_create_bill:
            denied_reason = f"Role '{role}' lacks 'billing:add' permission required for {meta['name']}."

        is_allowed = denied_reason is None
        entry = {
            **meta,
            "order": len(ordered_permitted_methods) + 1 if is_allowed else method_order.index(mid) + 1,
            "globallyEnabled": globally_enabled,
            "roleAllowed": role_allowed,
            "allowed": is_allowed,
            "deniedReason": denied_reason,
        }
        all_methods_status[mid] = entry
        if is_allowed:
            allowed_ids.append(mid)
            ordered_permitted_methods.append(entry)

    # Resolve effective default method
    effective_default: Optional[str] = None
    if use_global:
        if config["defaultMethod"] in allowed_ids:
            effective_default = config["defaultMethod"]
    else:
        r_def = role_policy.get("defaultMethod", "inherit")
        if r_def == "inherit":
            if config["defaultMethod"] in allowed_ids:
                effective_default = config["defaultMethod"]
        elif r_def in allowed_ids:
            effective_default = r_def

    # Apply resolution rules:
    # - 0 enabled -> blocked
    # - 1 enabled -> direct
    # - >1 enabled & default selected -> direct to default
    # - >1 enabled & no default -> method selection screen
    if len(allowed_ids) == 0:
        resolution = "blocked"
        target_method = None
        show_selector = False
        res_reason = f"No billing opening methods are enabled for role '{role}'."
    elif len(allowed_ids) == 1:
        resolution = "direct"
        target_method = allowed_ids[0]
        show_selector = False
        res_reason = f"Single enabled method '{target_method}' opens directly."
    elif effective_default is not None:
        resolution = "direct"
        target_method = effective_default
        show_selector = False
        res_reason = f"Default method '{target_method}' opens directly."
    else:
        resolution = "selector"
        target_method = None
        show_selector = True
        res_reason = "Multiple methods enabled with no default; selection screen required."

    return {
        "canAccessBilling": True,
        "reason": res_reason,
        "role": role,
        "resolution": resolution,
        "targetMethod": target_method,
        "showSelector": show_selector,
        "defaultMethod": effective_default,
        "allowedMethods": allowed_ids,
        "methods": ordered_permitted_methods,
        "allMethods": all_methods_status,
        "capabilities": capabilities,
    }


def authorize_billing_method(
    db,
    settings_manager,
    user: Optional[Dict[str, Any]],
    method_id: str,
    log_denial: bool = True,
) -> Tuple[bool, str, Dict[str, Any]]:
    """
    Validate that the current user is allowed to open or execute a specific billing method.
    Logs an audit entry if denied.
    """
    policy = resolve_user_billing_opening_policy(db, settings_manager, user)

    if method_id not in BILLING_OPENING_METHOD_IDS:
        reason = f"Unknown billing opening method '{method_id}'."
        if log_denial and user:
            ModuleManagementEngine.log_audit(
                db=db,
                user_id=user.get("userId") or user.get("id") or "",
                username=user.get("username") or "",
                action="UNAUTHORIZED_BILLING_METHOD_ACCESS",
                module_id="billing",
                result="DENIED",
                reason=reason,
            )
        return False, reason, policy

    if not policy["canAccessBilling"]:
        reason = policy["reason"]
        if log_denial and user:
            ModuleManagementEngine.log_audit(
                db=db,
                user_id=user.get("userId") or user.get("id") or "",
                username=user.get("username") or "",
                action="UNAUTHORIZED_BILLING_METHOD_ACCESS",
                module_id="billing",
                result="DENIED",
                reason=reason,
            )
        return False, reason, policy

    if method_id not in policy["allowedMethods"]:
        method_info = policy["allMethods"].get(method_id) or {}
        reason = method_info.get("deniedReason") or f"Billing method '{method_id}' is disabled or not allowed for your role."
        if log_denial and user:
            ModuleManagementEngine.log_audit(
                db=db,
                user_id=user.get("userId") or user.get("id") or "",
                username=user.get("username") or "",
                action="UNAUTHORIZED_BILLING_METHOD_ACCESS",
                module_id="billing",
                result="DENIED",
                reason=f"Method '{method_id}': {reason}",
            )
        return False, reason, policy

    return True, "Authorized.", policy
