# -*- coding: utf-8 -*-
"""Quick end-to-end API smoke test (import / export / reports)."""
import json
import uuid
import urllib.request

BASE_URL = "http://localhost:8000"
BOUNDARY = uuid.uuid4().hex

NAME = 'name="file"; filename="test.xlsx"'


def test_import():
    data = open("data/test_import.xlsx", "rb").read()
    body = (
        f"--{BOUNDARY}\r\n"
        "Content-Disposition: form-data; name=\"file\"; filename=\"test.xlsx\"\r\n"
        "Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet\r\n\r\n"
    ).encode() + data + f"\r\n--{BOUNDARY}--\r\n".encode()
    req = urllib.request.Request(
        f"{BASE_URL}/api/import", data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={BOUNDARY}"},
        method="POST")
    return json.load(urllib.request.urlopen(req))


def activate(aid):
    req = urllib.request.Request(f"{BASE_URL}/api/analyses/{aid}/activate",
                                 data=b"", method="POST")
    return json.load(urllib.request.urlopen(req))


if __name__ == "__main__":
    resp = test_import()
    print("IMPORT stats:", resp["stats"])
    print("risk dist:", resp["risk_distribution"])
    aid = resp["analysis_id"]
    print("activate:", activate(aid))
    d = json.load(urllib.request.urlopen(f"{BASE_URL}/api/dashboard"))
    print("active total:", d["kpis"]["total"])
    print("back to base:", activate("base"))
    r = urllib.request.urlopen(f"{BASE_URL}/api/export?fmt=xlsx")
    print("EXPORT xlsx bytes:", len(r.read()))
    r = urllib.request.urlopen(f"{BASE_URL}/api/report/pdf?transponder=93136")
    print("PDF device bytes:", len(r.read()))
    r = urllib.request.urlopen(f"{BASE_URL}/api/report/pdf")
    print("PDF maintenance bytes:", len(r.read()))
