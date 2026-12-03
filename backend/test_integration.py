# -*- coding: utf-8 -*-
"""Testes complets d'intégration du projet Transponder AI.
Tests RÉELS sur le backend FastAPI en cours d'exécution sur http://localhost:8000.
"""
import json
import sys
import urllib.request
import urllib.error
from pathlib import Path

BASE = "http://localhost:8000"

RESULTS = {"passed": [], "failed": []}


def test(name):
    def deco(fn):
        RESULTS[name] = {"fn": fn, "ok": None, "detail": ""}
        return fn
    return deco


def req(method, path, data=None, timeout=60, raw=False):
    url = BASE + path
    body = None
    headers = {}
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    r = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            content = resp.read()
            if raw:
                return resp.status, content
            text = content.decode("utf-8")
            try:
                return resp.status, json.loads(text)
            except json.JSONDecodeError:
                return resp.status, text
    except urllib.error.HTTPError as e:
        content = e.read()
        if raw:
            return e.code, content
        text = content.decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(text)
        except json.JSONDecodeError:
            return e.code, text
    except Exception as e:
        return None, str(e)


def assert_eq(actual, expected, msg=""):
    ok = actual == expected
    return ok, f"{msg} (got {actual!r}, expected {expected!r})" if not ok else ""


# ============================================================
# 1. Backend health
# ============================================================
@test("backend_health")
def t_backend_health():
    code, body = req("GET", "/api/health")
    ok, msg = assert_eq(code, 200, "status 200")
    if ok and isinstance(body, dict):
        ok = body.get("status") == "ok" and body.get("model_trained") is True
        msg = f"status={body.get('status')}, model_trained={body.get('model_trained')}, devices={body.get('devices')}"
    return ok, msg


# ============================================================
# 2. Dashboard (données réelles ACT.xlsx)
# ============================================================
@test("dashboard_endpoint")
def t_dashboard():
    code, body = req("GET", "/api/dashboard")
    ok, msg = assert_eq(code, 200, "status 200")
    if not ok:
        return ok, msg
    k = body.get("kpis", {})
    checks = [
        ("total", k.get("total") == 4723, f"total={k.get('total')}"),
        ("segments", k.get("segments") == 36, f"segments={k.get('segments')}"),
        ("invalid", k.get("invalid") == 377, f"invalid={k.get('invalid')}"),
        ("health_score", isinstance(k.get("health_score"), (int, float)), f"health={k.get('health_score')}"),
        ("risk_distribution", len(body.get("risk_distribution", [])) == 5,
         f"risk levels={len(body.get('risk_distribution', []))}"),
        ("top10", len(body.get("top10", [])) == 10, f"top10={len(body.get('top10', []))}"),
        ("top_resets", len(body.get("top_resets", [])) == 10, f"top_resets={len(body.get('top_resets', []))}"),
        ("anomaly_types", len(body.get("anomaly_types", [])) >= 1,
         f"anomaly_types={body.get('anomaly_types')}"),
        ("timeline", len(body.get("timeline", [])) >= 1,
         f"timeline months={len(body.get('timeline', []))}"),
        ("thresholds", "battery_low" in body.get("thresholds", {}), "battery_low threshold present"),
    ]
    allok = all(c[1] for c in checks)
    detail = "; ".join(f"{c[0]} OK" if c[1] else f"{c[0]} FAIL" for c in checks)
    return allok, detail


# ============================================================
# 3. Model info & evaluate
# ============================================================
@test("model_info")
def t_model_info():
    code, body = req("GET", "/api/model/info")
    ok, msg = assert_eq(code, 200, "status 200")
    if not ok:
        return ok, msg
    checks = [
        ("status", body.get("status") == "ready", f"status={body.get('status')}"),
        ("n_train", isinstance(body.get("n_train"), int), f"n_train={body.get('n_train')}"),
        ("n_test_holdout", isinstance(body.get("n_test_holdout"), int),
         f"n_test_holdout={body.get('n_test_holdout')}"),
        ("n_excluded", body.get("n_excluded") == 374, f"n_excluded={body.get('n_excluded')}"),
        ("contamination", isinstance(body.get("contamination"), float),
         f"contamination={body.get('contamination')}"),
        ("risk_bands", "q70" in body.get("risk_bands", {}), f"risk_bands={body.get('risk_bands')}"),
        ("stability", "kfold_std_anomaly_rate" in body.get("stability", {}), "stability present"),
        ("no_failure_labels",
         "failure" in str(body.get("note", "")).lower()
         or "panne" in str(body.get("note", "")).lower(),
         "note mentions no failure labels"),
    ]
    allok = all(c[1] for c in checks)
    detail = "; ".join(f"{c[0]} OK" if c[1] else f"{c[0]} FAIL" for c in checks)
    return allok, detail


@test("model_evaluate")
def t_model_evaluate():
    code, body = req("POST", "/api/model/evaluate")
    ok, msg = assert_eq(code, 200, "status 200")
    if not ok:
        return ok, msg
    checks = [
        ("folds", isinstance(body.get("folds"), int), f"folds={body.get('folds')}"),
        ("mean_rate", isinstance(body.get("mean_anomaly_rate_per_fold"), float),
         f"mean_rate={body.get('mean_anomaly_rate_per_fold')}"),
        ("rate_std", isinstance(body.get("anomaly_rate_std"), float),
         f"rate_std={body.get('anomaly_rate_std')}"),
        ("stability_note", "stability" in str(body.get("method", "")).lower(),
         "method mentions stability"),
    ]
    allok = all(c[1] for c in checks)
    detail = "; ".join(f"{c[0]} OK" if c[1] else f"{c[0]} FAIL" for c in checks)
    return allok, detail


# ============================================================
# 4. Transponders list with filters/pagination
# ============================================================
@test("transponders_list")
def t_transponders():
    code, body = req("GET", "/api/transponders?size=5&page=1")
    ok, msg = assert_eq(code, 200, "status 200")
    if not ok:
        return ok, msg
    checks = [
        ("total", body.get("total") == 4723, f"total={body.get('total')}"),
        ("page", body.get("page") == 1, f"page={body.get('page')}"),
        ("items_len", len(body.get("items", [])) == 5, f"items={len(body.get('items', []))}"),
    ]
    if body.get("items"):
        it = body["items"][0]
        checks.append(("has_fields",
                       all(k in it for k in ["transponder_id", "segment_id",
                                             "risk_score", "risk_level"]),
                       f"fields={list(it.keys())}"))
    allok = all(c[1] for c in checks)
    detail = "; ".join(f"{c[0]} OK" if c[1] else f"{c[0]} FAIL" for c in checks)
    return allok, detail


@test("transponders_filters")
def t_transponders_filters():
    code, body = req("GET", "/api/transponders?risk=Critical&size=100")
    ok, msg = assert_eq(code, 200, "status 200")
    if not ok:
        return ok, msg
    items = body.get("items", [])
    all_critical = all(it.get("risk_level") == "Critical" for it in items) if items else True
    return all_critical, f"Critical count={len(items)}, all critical={all_critical}"


@test("transponders_search")
def t_transponders_search():
    code, body = req("GET", "/api/transponders?search=93136&size=10")
    ok, msg = assert_eq(code, 200, "status 200")
    if not ok:
        return ok, msg
    items = body.get("items", [])
    found = any(it.get("transponder_id") == "93136" for it in items)
    return found, f"found 93136={found} in {len(items)} items"


@test("transponders_sort_resets")
def t_transponders_sort_resets():
    code, body = req("GET", "/api/transponders?sort=resets&order=desc&size=3")
    ok, msg = assert_eq(code, 200, "status 200")
    if not ok:
        return ok, msg
    items = body.get("items", [])
    if len(items) < 2:
        return False, "not enough items"
    resets = [it.get("resets") for it in items]
    sorted_ok = resets == sorted(resets, reverse=True)
    return sorted_ok, f"resets desc sorted={sorted_ok}, values={resets}"


@test("segments_list")
def t_segments():
    code, body = req("GET", "/api/segments")
    ok, msg = assert_eq(code, 200, "status 200")
    if not ok:
        return ok, msg
    return len(body) == 36, f"segments count={len(body)}"


# ============================================================
# 5. Transponder detail (diagnostic)
# ============================================================
@test("transponder_detail")
def t_transponder_detail():
    code, body = req("GET", "/api/transponders/93136")
    ok, msg = assert_eq(code, 200, "status 200")
    if not ok:
        return ok, msg
    checks = [
        ("device_id", body.get("device", {}).get("transponder_id") == "93136",
         f"id={body.get('device', {}).get('transponder_id')}"),
        ("risk_score",
         isinstance(body.get("lifecycle", {}).get("risk_score"), (int, float)),
         f"score={body.get('lifecycle', {}).get('risk_score')}"),
        ("risk_level",
         body.get("lifecycle", {}).get("risk_level")
         in ["Critical", "High Risk", "Medium Risk", "Low Risk", "Normal"],
         f"level={body.get('lifecycle', {}).get('risk_level')}"),
        ("active_rules", isinstance(body.get("active_rules"), list),
         f"rules={body.get('active_rules')}"),
        ("feature_contrib",
         isinstance(body.get("feature_contribution"), dict),
         f"factors={body.get('feature_contribution')}"),
        ("diagnostics",
         isinstance(body.get("diagnostics"), list) and len(body.get("diagnostics", [])) > 0,
         f"diagnostics={len(body.get('diagnostics', []))}"),
        ("scientific_note",
         "anomalie" in body.get("scientific_note", "").lower()
         or "anomaly" in body.get("scientific_note", "").lower(), "note present"),
    ]
    allok = all(c[1] for c in checks)
    detail = "; ".join(f"{c[0]} OK" if c[1] else f"{c[0]} FAIL" for c in checks)
    return allok, detail


@test("transponder_not_found")
def t_transponder_not_found():
    code, body = req("GET", "/api/transponders/999999999")
    ok, msg = assert_eq(code, 404, "status 404 for unknown id")
    return ok, msg


# ============================================================
# 6. Recommendations
# ============================================================
@test("recommendations")
def t_recommendations():
    code, body = req("GET", "/api/recommendations?limit=5")
    ok, msg = assert_eq(code, 200, "status 200")
    if not ok:
        return ok, msg
    items = body.get("items", [])
    checks = [
        ("has_items", len(items) > 0, f"count={len(items)}"),
    ]
    if items:
        checks.append(("has_fields",
                       all(k in items[0] for k in
                           ["transponder_id", "risk_level", "diagnostic",
                            "solution", "anomaly_types"]), "fields present"))
    allok = all(c[1] for c in checks)
    detail = "; ".join(f"{c[0]} OK" if c[1] else f"{c[0]} FAIL" for c in checks)
    return allok, detail


# ============================================================
# 7. Statistics (scientific justification)
# ============================================================
@test("statistics_endpoint")
def t_statistics():
    code, body = req("GET", "/api/statistics")
    ok, msg = assert_eq(code, 200, "status 200")
    if not ok:
        return ok, msg
    checks = [
        ("dataset_n", body.get("dataset", {}).get("n_transponders") == 4723,
         f"n={body.get('dataset', {}).get('n_transponders')}"),
        ("univariate", "battery_voltage" in body.get("univariate_statistics", {}),
         "univariate stats present"),
        ("thresholds", "battery_low" in body.get("thresholds", {}),
         "thresholds present"),
        ("methodology", len(body.get("methodology", [])) >= 4,
         f"methodology steps={len(body.get('methodology', []))}"),
        ("model_note",
         "no failure labels" in str(body.get("model", {}).get("note", "")).lower()
         or "aucun label" in str(body.get("model", {}).get("note", "")).lower(),
         "model note present"),
    ]
    allok = all(c[1] for c in checks)
    detail = "; ".join(f"{c[0]} OK" if c[1] else f"{c[0]} FAIL" for c in checks)
    return allok, detail


# ============================================================
# 8. Config thresholds
# ============================================================
@test("config_get_set")
def t_config():
    code, body = req("GET", "/api/config")
    ok, msg = assert_eq(code, 200, "GET status 200")
    if not ok:
        return ok, msg
    original = dict(body)
    mod = {"thresholds": {"battery_low": 3.30, "risk_high": 70}}
    code2, body2 = req("POST", "/api/config", mod)
    ok2, msg2 = assert_eq(code2, 200, "POST status 200")
    # restore original
    req("POST", "/api/config", original)
    checks = [
        ("post_ok", ok2, msg2),
        ("thresholds_returned", "battery_low" in body2.get("thresholds", {}),
         "battery_low in response"),
    ]
    allok = all(c[1] for c in checks)
    detail = "; ".join(f"{c[0]} OK" if c[1] else f"{c[0]} FAIL" for c in checks)
    return allok, detail


# ============================================================
# 9. Import (structure check + invalid data)
# ============================================================
@test("import_invalid_structure")
def t_import_invalid():
    boundary = "----WebKitFormBoundary"
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
            f"filename=\"bad.txt\"\r\nContent-Type: text/plain\r\n\r\n"
            f"not an excel\r\n--{boundary}--\r\n").encode()
    r = urllib.request.Request(BASE + "/api/import", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST")
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return False, f"expected error, got {resp.status}"
    except urllib.error.HTTPError as e:
        return e.code in (400, 422), f"rejected bad file with {e.code}"


# ============================================================
# 10. Export (binary)
# ============================================================
@test("export_xlsx")
def t_export_xlsx():
    code, body = req("GET", "/api/export?fmt=xlsx", timeout=120, raw=True)
    ok, msg = assert_eq(code, 200, "status 200")
    if not ok:
        return ok, msg
    return isinstance(body, (bytes, bytearray)) and len(body) > 1000, \
        f"xlsx size={len(body)} bytes"


# ============================================================
# 11. Reports PDF (binary)
# ============================================================
@test("report_pdf_device")
def t_report_pdf_device():
    code, body = req("GET", "/api/report/pdf?transponder=93136", timeout=120, raw=True)
    ok, msg = assert_eq(code, 200, "status 200")
    if not ok:
        return ok, msg
    return isinstance(body, (bytes, bytearray)) and body[:4] == b"%PDF", \
        f"PDF starts with %PDF, size={len(body)} bytes"


@test("report_pdf_maintenance")
def t_report_pdf_maint():
    code, body = req("GET", "/api/report/pdf", timeout=120, raw=True)
    ok, msg = assert_eq(code, 200, "status 200")
    if not ok:
        return ok, msg
    return isinstance(body, (bytes, bytearray)) and body[:4] == b"%PDF", \
        f"PDF starts with %PDF, size={len(body)} bytes"


# ============================================================
# 12. Compare
# ============================================================
@test("compare_transponders")
def t_compare():
    code, body = req("GET", "/api/compare?ids=93136,170089")
    ok, msg = assert_eq(code, 200, "status 200")
    if not ok:
        return ok, msg
    items = body if isinstance(body, list) else []
    return len(items) == 2, f"compared {len(items)} transponders"


# ============================================================
# 13. Missing data / INVALID handling
# ============================================================
@test("missing_data_handling")
def t_missing_data():
    code, body = req("GET", "/api/dashboard")
    if code != 200:
        return False, f"dashboard {code}"
    k = body.get("kpis", {})
    ok = k.get("invalid") == 377 and k.get("total") == 4723
    return ok, f"invalid={k.get('invalid')}, total={k.get('total')}"


# ============================================================
# Run all tests
# ============================================================
if __name__ == "__main__":
    test_names = [
        "backend_health", "dashboard_endpoint", "model_info", "model_evaluate",
        "transponders_list", "transponders_filters", "transponders_search",
        "transponders_sort_resets", "segments_list", "transponder_detail",
        "transponder_not_found", "recommendations", "statistics_endpoint",
        "config_get_set", "import_invalid_structure", "export_xlsx",
        "report_pdf_device", "report_pdf_maintenance", "compare_transponders",
        "missing_data_handling",
    ]
    passed = failed = 0
    for name in test_names:
        entry = RESULTS[name]
        try:
            ok, detail = entry["fn"]()
            entry["ok"] = ok
            entry["detail"] = detail
            if ok:
                passed += 1
                print(f"[PASS] {name}: {detail}")
            else:
                failed += 1
                print(f"[FAIL] {name}: {detail}")
        except Exception as e:
            failed += 1
            entry["ok"] = False
            entry["detail"] = f"exception: {e}"
            print(f"[ERROR] {name}: {e}")
    print("\n" + "=" * 60)
    print(f"TOTAL: {passed} passed, {failed} failed out of {len(test_names)}")
    print("=" * 60)
    sys.exit(0 if failed == 0 else 1)
