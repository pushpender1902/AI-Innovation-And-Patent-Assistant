"""
EPO Open Patent Services (OPS) client.
Uses /published-data/search/full-cycle — returns biblio + abstract in one XML response.
Credentials: EPO_CONSUMER_KEY / EPO_CONSUMER_SECRET in .env
"""

import os
import time
import requests
import xml.etree.ElementTree as ET
from base64 import b64encode

_OPS_BASE = "https://ops.epo.org/3.2/rest-services"
_AUTH_URL = "https://ops.epo.org/3.2/auth/accesstoken"

_token        = None
_token_expiry = 0

# Namespaces present in OPS exchange-document XML
_NS  = {"ops": "http://ops.epo.org"}
_EX  = "http://www.epo.org/exchange"   # default namespace for exchange elements
_E   = f"{{{_EX}}}"                    # shorthand: {http://www.epo.org/exchange}


def _get_token():
    global _token, _token_expiry

    # Manual override: paste a Swagger Bearer token into .env as EPO_ACCESS_TOKEN
    manual = os.getenv("EPO_ACCESS_TOKEN", "").strip()
    if manual:
        return manual

    if _token and time.time() < _token_expiry - 30:
        return _token

    key    = os.getenv("EPO_CONSUMER_KEY", "")
    secret = os.getenv("EPO_CONSUMER_SECRET", "")
    if not key or not secret:
        raise ValueError("EPO_CONSUMER_KEY / EPO_CONSUMER_SECRET not set in .env")

    creds = b64encode(f"{key}:{secret}".encode()).decode()
    r = requests.post(
        _AUTH_URL,
        headers={
            "Authorization": f"Basic {creds}",
            "Content-Type":  "application/x-www-form-urlencoded",
        },
        data="grant_type=client_credentials",
        timeout=15,
    )
    if r.status_code == 401:
        raise ValueError("EPO credentials rejected (401) — check EPO_CONSUMER_KEY/SECRET in .env")
    r.raise_for_status()
    data = r.json()
    _token = data["access_token"]
    _token_expiry = time.time() + int(data.get("expires_in", 1200))
    return _token


def search_patents(query, limit=5):
    """
    Search EPO published-data/full-cycle for patents matching query keywords.
    Returns list of dicts: patent_id, title, abstract, year, url, source, score.
    """
    try:
        token = _get_token()

        import re
        _SKIP = {
            "want","make","build","create","propose","purpose","develop","design",
            "using","based","with","that","this","from","have","will","would",
            "could","should","need","into","like","also","able","some","more",
            "powered","enabled","focused","oriented","related","about",
            "platform","system","solution","approach","method","tool","technology",
            "which","their","there","where","when","what","idea","want","improve",
        }
        # Split on hyphens first so "AI-driven" → ["AI","driven"], then strip symbols
        raw_words = query.replace('\n', ' ').split()
        split_words = []
        for w in raw_words:
            split_words.extend(w.split('-'))
        words = [re.sub(r'[^a-zA-Z0-9]', '', w) for w in split_words]
        words = [w for w in words if len(w) > 3 and w.lower() not in _SKIP]

        # Try with 3 keywords AND-ed, fall back to 2 if no results
        for n in (3, 2):
            kws = words[:n]
            if not kws:
                break
            cql = ' AND '.join(f'ti={w}' for w in kws)

            r = requests.get(
                f"{_OPS_BASE}/published-data/search/full-cycle",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Accept":        "application/xml",
                },
                params={"q": cql, "Range": f"1-{min(limit * 2, 25)}"},
                timeout=15,
            )
            if r.status_code == 404:
                print(f"[EPO] no results for cql={cql!r}, trying fewer words")
                continue
            r.raise_for_status()
            results = _parse_full_cycle_xml(r.text, limit)
            print(f"[EPO] {len(results)} patents for cql={cql!r}")
            return results

        print("[EPO] no results with any keyword combination")
        return []

    except Exception as e:
        print(f"EPO OPS search error: {e}")
        return []


def _parse_full_cycle_xml(xml_text, limit):
    """Parse /published-data/search/full-cycle XML into patent dicts."""
    patents = []
    try:
        root = ET.fromstring(xml_text)

        for doc in root.iter(f"{_E}exchange-document"):
            if len(patents) >= limit:
                break

            # Patent ID from attributes (fastest path)
            country = doc.get("country", "")
            doc_num = doc.get("doc-number", "")
            if not country or not doc_num:
                pub = doc.find(f".//{_E}publication-reference/{_E}document-id[@document-id-type='docdb']")
                if pub is None:
                    pub = doc.find(f".//{_E}publication-reference/{_E}document-id")
                if pub is not None:
                    country = _t(pub.find(f"{_E}country"))
                    doc_num = _t(pub.find(f"{_E}doc-number"))
            if not country or not doc_num:
                continue

            patent_id = f"{country}{doc_num}"

            # Year from date
            date_el  = doc.find(f".//{_E}publication-reference/{_E}document-id/{_E}date")
            raw_date = _t(date_el)
            year     = raw_date[:4] if raw_date else ""

            # Title — prefer English
            title = ""
            for t_el in doc.findall(f".//{_E}invention-title"):
                if t_el.get("lang", "") == "en":
                    title = (t_el.text or "").strip()
                    break
            if not title:
                first = doc.find(f".//{_E}invention-title")
                if first is not None:
                    title = (first.text or "").strip()
            if not title:
                title = f"{patent_id} — EPO patent"

            # Abstract — prefer English
            abstract = ""
            for ab_el in doc.findall(f".//{_E}abstract"):
                if ab_el.get("lang", "") in ("en", ""):
                    paras = [p.text or "" for p in ab_el.findall(f"{_E}p")]
                    abstract = " ".join(paras).strip()
                    if abstract:
                        break
            if not abstract:
                ab_el = doc.find(f".//{_E}abstract")
                if ab_el is not None:
                    paras = [p.text or "" for p in ab_el.findall(f"{_E}p")]
                    abstract = " ".join(paras).strip()

            # IPC
            ipc_el = doc.find(f".//{_E}classification-ipcr/{_E}text")
            ipc    = (ipc_el.text or "").strip() if ipc_el is not None else ""

            url = f"https://worldwide.espacenet.com/patent/search/family/{country}/{doc_num}"

            patents.append({
                "patent_id": patent_id,
                "title":     title,
                "abstract":  abstract or (f"IPC: {ipc}" if ipc else ""),
                "year":      year,
                "url":       url,
                "source":    "EPO",
                "score":     0,
            })

    except ET.ParseError as e:
        print(f"EPO XML parse error: {e}")

    return patents


def _t(el):
    """Safely get stripped text from an XML element."""
    if el is None:
        return ""
    return (el.text or "").strip()
