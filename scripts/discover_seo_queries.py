#!/usr/bin/env python3
"""Adaptive GSC-Driven Query Sensor, Commercial Intent Guard & FinOps Subpage Expander (v5.5)."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from gsc_autopilot import evaluate_indexation_gate, fetch_dual_autocomplete, fetch_gsc_search_signals

ROOT_DIR = Path(__file__).resolve().parent.parent
PUBLIC_DIR = ROOT_DIR / "public"
FEES_PATH = PUBLIC_DIR / "egress_fees.json"
TARGETS_PATH = PUBLIC_DIR / "seo_targets.json"
SIGNALS_PATH = PUBLIC_DIR / "live_search_signals.json"
SITEMAP_PATH = PUBLIC_DIR / "sitemap.xml"
SITE_PROP = "sc-domain:cloudegressfees.com"
SITE_URL = "https://cloudegressfees.com/"

CORE_SEEDS: tuple[str, ...] = (
    "cloud egress ",
    "cloud egress charges",
    "cdn pricing",
    "no egress object storage",
    "zero egress ",
    "aws s3 egress ",
    "gcp egress ",
    "azure egress ",
    "backblaze b2 vs ",
    "wasabi vs ",
    "cloudflare r2 vs ",
    "hetzner storage ",
    "storj pricing",
    "ovhcloud ",
    "digitalocean spaces ",
    "tigris ",
)

COMMERCIAL_TOKENS: tuple[str, ...] = (
    "price", "pricing", "cost", "costs", "fee", "fees", "charge", "charges",
    "egress", "bandwidth", "storage", "s3", "cdn", "vs", "compare", "comparison",
    "calculator", "free",
)

NOISE_SUBSTRINGS: tuple[str, ...] = (
    "stock price", "share price", "stock", "outage", "status", "login", "sign in",
    "horseradish", "sushi", "recipe", "sauce", "paste", "euphrates",
    "computer backup", "storage box", "storage share", "google drive", "icloud", "onedrive", "dropbox",
    "careers", "jobs", "meaning", "definition", "what is",
)

CLOUD_ANCHORS: tuple[str, ...] = (
    "aws", "s3", "gcp", "google cloud", "azure", "blob", "cloudflare", "r2",
    "backblaze", "b2", "wasabi", "hetzner", "storj", "tigris", "digitalocean",
    "spaces", "ovh", "scaleway", "bunny", "fastly", "vultr", "linode", "akamai",
    "gcore", "impossible cloud", "egress", "cdn", "object storage", "cloud storage",
)

def _cs(slug: str, badge: str, label: str, h1: str, triggers: list[str], pids: list[str], focus: list[str], angle: str) -> dict[str, object]:
    return {"slug": slug, "badge": badge, "label": label, "h1": h1, "triggers": triggers, "pids": pids, "focus": focus, "angle": angle}


CANDIDATE_SPECS: tuple[dict[str, object], ...] = (
    _cs("backblaze-b2-vs-cloudflare-r2", "B2 VS R2 · 3× CAP", "Backblaze B2 vs Cloudflare R2",
        "Backblaze B2 vs Cloudflare R2 Pricing & 3x Egress Cap Calculator",
        ["backblaze b2 vs cloudflare r2", "cloudflare r2 vs backblaze b2", "backblaze b2 vs"],
        ["backblaze_b2", "cloudflare_r2", "wasabi", "tigris", "aws_s3"], ["backblaze_b2", "cloudflare_r2", "wasabi"],
        "Crossover Alert: Backblaze B2 ($0.006/GB) beats R2 ($0.015/GB) below a 3.9x egress-to-storage ratio (or at any ratio behind Cloudflare CDN), while R2 wins on uncached >4x direct reads."),
    _cs("hetzner-vs-aws-s3", "HETZNER VS AWS S3", "Hetzner vs AWS S3 Pricing",
        "Hetzner Object Storage vs AWS S3 Pricing & Egress Calculator",
        ["hetzner object storage", "hetzner storage", "hetzner s3", "hetzner vs"],
        ["hetzner", "impossible_cloud", "cloudflare_r2", "ovhcloud", "aws_s3"], ["hetzner", "impossible_cloud", "cloudflare_r2"],
        "EU Cost Advantage: Hetzner bundles 1 TB/mo free outbound transfer and ~$0.0011/GB overage across FSN1/HEL1/NBG1—cutting 50 TB/mo egress ~98.8% below AWS S3 Standard."),
    _cs("storj-vs-aws-s3-pricing", "STORJ VS AWS S3", "Storj vs AWS S3 Pricing",
        "Storj Distributed S3 vs AWS S3 Egress & Bandwidth Pricing",
        ["storj pricing", "storj vs", "storj s3", "storj egress"],
        ["storj", "backblaze_b2", "wasabi", "cloudflare_r2", "aws_s3"], ["storj", "backblaze_b2", "cloudflare_r2"],
        "Distributed Throughput & Segment Sizing: Storj delivers multi-region parallel downloads at $0.004/GB storage + $0.007/GB egress; consolidate tiny objects into >=64 MB archives to minimize per-segment fees."),
    _cs("tigris-vs-cloudflare-r2", "TIGRIS VS R2 · EDGE", "Tigris Data vs Cloudflare R2",
        "Tigris Data vs Cloudflare R2 Zero-Egress S3 Storage Benchmark",
        ["tigris", "tigris data", "tigris vs", "tigris storage"],
        ["tigris", "cloudflare_r2", "fastly", "backblaze_b2", "aws_s3"], ["tigris", "cloudflare_r2", "fastly"],
        "Global Geo-Caching vs Region Pinning: Tigris automatically caches hot objects near readers worldwide with $0 egress, whereas Cloudflare R2 saves 25% on base storage ($0.015 vs $0.020/GB)."),
    _cs("digitalocean-spaces-vs-s3", "DO SPACES VS S3", "DigitalOcean Spaces vs S3",
        "DigitalOcean Spaces vs Vultr vs Linode S3 Bandwidth Pricing",
        ["digitalocean spaces", "spaces pricing", "digitalocean egress", "digitalocean vs"],
        ["digitalocean", "vultr", "akamai_linode", "cloudflare_r2", "aws_s3"], ["digitalocean", "akamai_linode", "cloudflare_r2"],
        "Developer Cloud Transfer Pools: DigitalOcean Spaces ($5 base, $0.01/GB over 1 TB), Vultr ($0.01/GB), and Akamai/Linode ($0.005/GB) pool or bundle 1 TB/mo outbound CDN transfer."),
    _cs("ovhcloud-vs-scaleway-s3", "OVH VS SCALEWAY · EU", "OVHcloud vs Scaleway S3",
        "OVHcloud vs Scaleway vs Hetzner European S3 Egress Calculator",
        ["ovhcloud", "scaleway", "ovh object storage", "scaleway storage"],
        ["ovhcloud", "scaleway", "hetzner", "impossible_cloud", "aws_s3"], ["ovhcloud", "scaleway", "hetzner"],
        "vRack & Multi-AZ Sovereignty: OVHcloud ($0 internal vRack) and Scaleway Multi-AZ (Paris/Amsterdam/Warsaw) keep European workloads immune to US CLOUD Act jurisdiction."),
    _cs("bunny-cdn-vs-cloudflare-r2", "BUNNY CDN VS R2", "Bunny.net CDN vs Cloudflare R2",
        "Bunny.net CDN & Edge Storage vs Cloudflare R2 Bandwidth Pricing",
        ["bunny cdn", "bunny.net", "bunny storage", "cdn pricing"],
        ["bunny_net", "cloudflare_r2", "fastly", "gcore", "aws_s3"], ["bunny_net", "cloudflare_r2", "gcore"],
        "Video & Large Media Delivery: Bunny.net waives origin egress into Bunny CDN ($0.01/GB NA/EU, $0.005/GB volume tier) with per-zone edge replication for video streaming."),
    _cs("wasabi-vs-cloudflare-r2", "WASABI VS R2 · $0/GB", "Wasabi vs Cloudflare R2",
        "Wasabi vs Cloudflare R2 Zero-Egress Cloud Storage Comparison",
        ["wasabi vs cloudflare r2", "cloudflare r2 vs wasabi", "wasabi vs", "wasabi pricing"],
        ["wasabi", "cloudflare_r2", "backblaze_b2", "impossible_cloud", "aws_s3"], ["wasabi", "cloudflare_r2", "backblaze_b2"],
        "Retention & Read-Ratio Boundary: Wasabi cuts raw storage cost 53% below R2 ($0.00699 vs $0.015/GB) with $0 API fees, while R2 removes Wasabi's 90-day retention and 1:1 fair-use ceiling."),
    _cs("gcp-egress-vs-cloudflare-r2", "GCP $0.12/GB ESCAPE", "GCP Storage Egress Escape",
        "Google Cloud Storage Egress ($0.12/GB) Escape Calculator",
        ["gcp egress", "google cloud egress", "google cloud storage pricing", "gcs egress"],
        ["gcp_gcs", "cloudflare_r2", "backblaze_b2", "tigris", "aws_s3"], ["gcp_gcs", "cloudflare_r2", "backblaze_b2"],
        "Highest Hyperscaler Egress Alert: Google Cloud Storage Standard bills $0.12/GB on public internet egress (33% higher than AWS S3)—making dual-write R2/B2 offload high-ROI."),
    _cs("azure-blob-egress-calculator", "AZURE BLOB EGRESS", "Azure Blob Egress Calculator",
        "Azure Blob Storage Egress Fees vs R2, B2 & Wasabi Calculator",
        ["azure egress", "azure blob egress", "azure bandwidth", "azure storage pricing"],
        ["azure_blob", "cloudflare_r2", "backblaze_b2", "wasabi", "aws_s3"], ["azure_blob", "cloudflare_r2", "wasabi"],
        "Azure API & Egress Offload: Azure Blob Hot bills $0.087/GB after 100 GB/mo free and uses Azure REST API natively; S3 gateways or R2/B2 mirrors slash public download spend by 94%–97%."),
    _cs("fastly-vs-cloudflare-r2", "FASTLY VS R2 · EDGE", "Fastly vs Cloudflare R2",
        "Fastly Object Storage vs Cloudflare R2 Zero-Egress Edge Pricing",
        ["fastly object storage", "fastly pricing", "fastly vs cloudflare", "fastly cdn"],
        ["fastly", "cloudflare_r2", "tigris", "bunny_net", "aws_s3"], ["fastly", "cloudflare_r2", "tigris"],
        "CDN Origin Shield Parity: Both Fastly Object Storage and Cloudflare R2 price storage at $0.015/GB with $0 origin egress; Fastly waives S3 request charges behind Fastly CDN."),
    _cs("vultr-vs-digitalocean-storage", "VULTR VS DO SPACES", "Vultr vs DigitalOcean Storage",
        "Vultr Object Storage vs DigitalOcean Spaces & AWS S3 Pricing",
        ["vultr object storage", "vultr vs digitalocean", "vultr storage", "vultr pricing"],
        ["vultr", "digitalocean", "akamai_linode", "backblaze_b2", "aws_s3"], ["vultr", "digitalocean", "backblaze_b2"],
        "Predictable $0.01/GB Developer Storage: Vultr ($0.018/GB storage) and DigitalOcean Spaces ($0.020/GB + $5 base) both include 1 TB/mo egress and bill $0.01/GB overage—89% below AWS S3."),
    _cs("akamai-linode-vs-aws-s3", "AKAMAI LINODE VS S3", "Akamai Linode vs AWS S3",
        "Akamai Linode Object Storage vs AWS S3 $0.005/GB Egress Calculator",
        ["linode object storage", "akamai object storage", "linode egress", "linode pricing"],
        ["akamai_linode", "vultr", "digitalocean", "cloudflare_r2", "aws_s3"], ["akamai_linode", "cloudflare_r2", "vultr"],
        "Pooled $0.005/GB Bandwidth: Akamai/Linode pools outbound transfer across compute and storage nodes with $0.005/GB ($5/TB) overage—cutting metered bandwidth 94% below AWS S3."),
    _cs("no-egress-object-storage", "NO-EGRESS AI & MEDIA", "No-Egress S3 Object Storage",
        "No-Egress S3 Object Storage Benchmark for AI Weights & Media",
        ["no egress object storage", "no egress storage", "free egress s3", "cloud egress charges"],
        ["cloudflare_r2", "tigris", "fastly", "backblaze_b2", "wasabi", "aws_s3"], ["cloudflare_r2", "tigris", "backblaze_b2"],
        "AI Checkpoints & Multi-Cloud Training: Serving 50+ TB/mo of model weights to GPU clusters from no-egress S3 origins eliminates cross-cloud bandwidth tax without vendor lock-in."),
    _cs("gcore-vs-bunny-cdn-storage", "GCORE VS BUNNY CDN", "Gcore vs Bunny.net Storage",
        "Gcore vs Bunny.net vs Cloudflare R2 Global CDN Storage Pricing",
        ["gcore", "gcore cdn", "gcore storage", "edge object storage"],
        ["gcore", "bunny_net", "cloudflare_r2", "fastly", "aws_s3"], ["gcore", "bunny_net", "cloudflare_r2"],
        "EU-Incorporated Edge Delivery: Gcore (Luxembourg) and Bunny.net (Slovenia) combine S3/edge origin storage (~$0.01/GB) with $0 origin-to-CDN transfer and global PoP caching."),
    _cs("impossible-cloud-vs-wasabi", "IMPOSSIBLE VS WASABI", "Impossible Cloud vs Wasabi",
        "Impossible Cloud vs Wasabi & Hetzner GDPR Zero-Egress S3 Pricing",
        ["impossible cloud", "gdpr s3", "eu zero egress", "european s3 pricing"],
        ["impossible_cloud", "wasabi", "hetzner", "cloudflare_r2", "aws_s3"], ["impossible_cloud", "wasabi", "hetzner"],
        "GDPR Backup & Immutable Object Lock: Impossible Cloud ($0.0079/GB, EU-incorporated) and Wasabi ($0.00699/GB) both waive egress and S3 API fees for Veeam/immutable backup lakes."),
)


def _short_brand(name: str) -> str:
    cleaned = re.sub(r"\s+(Hot Cloud Storage|Cloud Storage|Object Storage|Edge Storage \+ CDN|Standard|Blob Hot)$", "", name).strip()
    return cleaned.replace("Akamai / Linode", "linode").replace("Microsoft Azure", "azure blob")


def _build_dynamic_seeds(providers: list[dict[str, object]]) -> list[str]:
    seeds: list[str] = list(CORE_SEEDS)
    seen = {s.strip().lower() for s in seeds}
    brands = [_short_brand(str(p.get("name") or "")).lower() for p in providers if p.get("id") != "aws_s3"]
    for b in brands[:10]:
        cand = f"{b} pricing"
        if cand not in seen:
            seen.add(cand)
            seeds.append(cand)
    pairs = [
        ("tigris", "cloudflare r2"), ("hetzner", "aws s3"), ("storj", "aws s3"),
        ("bunny cdn", "cloudflare r2"), ("ovhcloud", "scaleway"), ("vultr", "digitalocean"),
        ("fastly", "cloudflare r2"), ("azure blob egress", "calculator"),
    ]
    for left, right in pairs:
        cand = f"{left} vs {right}" if right != "calculator" else f"{left} {right}"
        if cand not in seen:
            seen.add(cand)
            seeds.append(cand)
    return seeds[:28]


def _has_commercial_intent(query: str) -> bool:
    q = query.strip().lower()
    if not q or any(bad in q for bad in NOISE_SUBSTRINGS):
        return False
    words = set(re.findall(r"[a-z0-9]+", q))
    if not any(tok in words for tok in COMMERCIAL_TOKENS):
        return False
    return any(anc in q for anc in CLOUD_ANCHORS)


def _fmt_rate(val: object) -> str:
    return "$" + f"{float(val or 0.0):.4f}".rstrip("0").rstrip(".")


def _synthesize_candidate_pool(by_id: dict[str, dict[str, object]]) -> list[dict[str, object]]:
    pool: list[dict[str, object]] = []
    for sp in CANDIDATE_SPECS:
        pids = [str(x) for x in list(sp["pids"]) if str(x) in by_id]  # type: ignore[arg-type]
        if "aws_s3" not in pids and "aws_s3" in by_id:
            pids.append("aws_s3")
        focus = [str(x) for x in list(sp["focus"]) if str(x) in pids and str(x) != "aws_s3"][:3]  # type: ignore[arg-type]
        if len(pids) < 4 or len(focus) < 3:
            continue
        k0, k1, k2 = focus[0], focus[1], focus[2]
        p0, p1, p2 = by_id[k0], by_id[k1], by_id[k2]
        r0, r1 = _fmt_rate(p0["storage_per_gb"]), _fmt_rate(p1["storage_per_gb"])
        h1, label = str(sp["h1"]), str(sp["label"])
        title = f"{h1} (2026)" if len(h1) <= 58 else h1
        page = {
            "slug": str(sp["slug"]),
            "hub_badge": str(sp["badge"]),
            "hub_label": label,
            "hub_summary": f"Compare {p0['name']} ({r0}/GB, {p0['egress_label']}) vs {p1['name']} ({r1}/GB) & AWS S3 ($0.09/GB).",
            "target_keyword": h1,
            "title": title,
            "h1": h1,
            "meta_description": f"Live FinOps TCO calculator for {p0['name']} ({r0}/GB, {p0['egress_label']}) vs {p1['name']} ({r1}/GB, {p1['egress_label']}) and AWS S3 bandwidth bills.",
            "hero_subtitle": f"Side-by-side S3 storage & outbound bandwidth benchmark comparing {p0['name']}, {p1['name']}, {p2['name']}, and AWS S3 Standard (Offer v{{aws_offer_version}}).",
            "filter_mode": "explicit_ids",
            "provider_ids": pids,
            "sort_mode": "monthly_asc",
            "default_stored_tb": 20,
            "default_egress_tb": 50,
            "focus_kpis": focus,
            "caveats": [
                f"{p0['name']} ({r0}/GB storage, {p0['egress_label']}): {p0['policy_note']} Reference 20 TB + 50 TB/mo annual bill: {{{k0}_yr}}/yr vs {{aws_yr}}/yr on AWS S3.",
                f"{p1['name']} ({r1}/GB storage, {p1['egress_label']}): {p1['policy_note']} Reference 20 TB + 50 TB/mo annual bill: {{{k1}_yr}}/yr.",
                f"{sp['angle']} {p2['name']} ({{{k2}_yr}}/yr) is included as a live cross-check tier.",
            ],
            "faqs": [
                {
                    "q": f"How much does {p0['name']} vs {p1['name']} cost compared to AWS S3 at 20 TB stored and 50 TB/mo egress?",
                    "a": f"At 20 TB stored + 50 TB/mo outbound transfer, {p0['name']} costs {{{k0}_mo}}/mo ({{{k0}_yr}}/yr) and {p1['name']} costs {{{k1}_mo}}/mo ({{{k1}_yr}}/yr), versus {{aws_yr}}/yr on AWS S3 Standard. Migrating to {{page_best_name}} ({{page_best_yr}}/yr) saves {{page_max_save_yr}}/yr.",
                },
                {
                    "q": f"What egress caps, minimum retention windows, or CDN rules differ between {p0['name']} and {p1['name']}?",
                    "a": f"{p0['name']}: {p0['policy_note']} By contrast, {p1['name']}: {p1['policy_note']} Adjust the Stored TB and Monthly Egress TB sliders above to test 1:1 through 5x read ratios.",
                },
                {
                    "q": f"Which provider has the lowest verified annual TCO in this {label} comparison?",
                    "a": f"Across this benchmark group at 20 TB stored + 50 TB/mo egress, {{page_best_name}} delivers the lowest annual TCO at {{page_best_yr}}/yr—capturing {{page_max_save_yr}}/yr in savings vs AWS S3 ({{aws_yr}}/yr).",
                },
            ],
        }
        pool.append({"trigger_tokens": list(sp["triggers"]), "min_providers": 4, "page": page})  # type: ignore[arg-type]
    return pool


def _map_queries_by_slug(
    pages: list[dict[str, object]],
    gsc_by_slug: dict[str, list[str]],
    commercial_signals: list[dict[str, object]],
) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    if gsc_by_slug.get("__home__"):
        out["__home__"] = [q for q in gsc_by_slug["__home__"] if _has_commercial_intent(q)][:6]
    stop = {"vs", "and", "the", "for", "cloud", "storage", "egress", "pricing", "costs", "cost", "fees", "calculator", "s3"}
    for pg in pages:
        slug = str(pg.get("slug") or "")
        if not slug:
            continue
        merged: list[str] = [q for q in gsc_by_slug.get(slug, []) if _has_commercial_intent(q)]
        toks = {t for t in re.findall(r"[a-z0-9]+", slug.lower()) if len(t) >= 2 and t not in stop}
        for pid in list(pg.get("provider_ids") or []) + list(pg.get("focus_kpis") or []):
            toks.update(t for t in str(pid).lower().split("_") if len(t) >= 2 and t not in {"aws", "s3", "net", "cloud", "blob", "gcs"})
        for sig in commercial_signals:
            q = str(sig.get("query") or "")
            if q and q not in merged and (not toks or any(t in q for t in toks)):
                merged.append(q)
            if len(merged) >= 6:
                break
        if merged:
            out[slug] = merged[:6]
    return out


def run_discovery() -> dict[str, object]:
    now_dt = datetime.now(timezone.utc)
    iso_week = f"{now_dt.isocalendar()[0]}-W{now_dt.isocalendar()[1]:02d}"
    now_utc = now_dt.strftime("%Y-%m-%d %H:%M UTC")

    providers = list(json.loads(FEES_PATH.read_text(encoding="utf-8")).get("providers") or [])
    by_id = {str(p["id"]): p for p in providers if p.get("id")}
    live_ids = {pid for pid, p in by_id.items() if p.get("verified_live", True)}
    seeds = _build_dynamic_seeds(providers)

    seen: dict[str, dict[str, object]] = {}
    for item in fetch_dual_autocomplete(seeds):
        seen[str(item["query"])] = item
    gsc_res = fetch_gsc_search_signals(SITE_PROP, SITE_URL)
    for item in list(gsc_res.get("queries") or []):
        q = str(item["query"])
        if q not in seen or int(item["score"]) >= int(seen[q]["score"]):
            seen[q] = item

    ranked_signals = sorted(seen.values(), key=lambda x: int(x.get("score") or 0), reverse=True)
    commercial_signals = [s for s in ranked_signals if _has_commercial_intent(str(s.get("query") or ""))]

    targets_cfg = json.loads(TARGETS_PATH.read_text(encoding="utf-8"))
    guard = dict(targets_cfg.get("anti_spam_guardrails") or {})
    baseline_audit = dict(targets_cfg.get("baseline_gsc_audit") or {"verified_date": "2026-12-01", "indexed_count": 8, "sitemap_urls": 8})
    pages = list(targets_cfg.get("pages") or [])
    existing_slugs = {str(p.get("slug")) for p in pages}
    promotions = list(targets_cfg.get("auto_promotions") or [])

    if SITEMAP_PATH.exists():
        current_sitemap_urls = list(dict.fromkeys(re.findall(r"<loc>\s*(https?://[^<\s]+)\s*</loc>", SITEMAP_PATH.read_text(encoding="utf-8"))))
    else:
        current_sitemap_urls = [SITE_URL] + [f"{SITE_URL}{p['slug']}/" for p in pages]

    max_weekly = int(guard.get("max_new_pages_per_week") or 2)
    max_total = int(guard.get("max_total_pages") or 30)
    gate = evaluate_indexation_gate(SITE_PROP, current_sitemap_urls, baseline_audit, promotions, iso_week, max_weekly)
    budget = min(int(gate.get("allowed_this_run") or 0), max(0, max_total - len(pages)))

    candidate_pool = _synthesize_candidate_pool(by_id)
    scored_candidates: list[tuple[int, int, dict[str, object], dict[str, object], int]] = []
    for bp in candidate_pool:
        page_def = dict(bp["page"])  # type: ignore[arg-type]
        slug = str(page_def["slug"])
        if slug in existing_slugs:
            continue
        req_ids = [str(x) for x in list(page_def.get("provider_ids") or []) if str(x) in live_ids]
        if len(req_ids) < int(bp.get("min_providers") or 3):
            continue
        toks = [str(t).lower() for t in list(bp.get("trigger_tokens") or [])]
        matched = [s for s in commercial_signals if any(tok in str(s["query"]) for tok in toks) and int(s.get("score") or 0) >= 520]
        if not matched:
            continue
        best = matched[0]
        rank_score = int(best["score"]) + min(300, 35 * (len(matched) - 1))
        scored_candidates.append((rank_score, int(best["score"]), page_def, best, len(req_ids)))

    scored_candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    newly_promoted: list[dict[str, object]] = []
    for _, _, page_def, best, live_cnt in scored_candidates[:budget]:
        slug = str(page_def["slug"])
        pages.append(page_def)
        existing_slugs.add(slug)
        rec = {
            "slug": slug,
            "iso_week": iso_week,
            "promoted_at_utc": now_utc,
            "trigger_query": best["query"],
            "trigger_score": best["score"],
            "trigger_source": best["source"],
            "live_providers_verified": live_cnt,
        }
        promotions.append(rec)
        newly_promoted.append(rec)

    ready_remaining = sum(1 for bp in candidate_pool if str(bp["page"]["slug"]) not in existing_slugs)  # type: ignore[index]
    queries_by_slug = _map_queries_by_slug(pages, dict(gsc_res.get("queries_by_slug") or {}), commercial_signals)

    targets_cfg["version"] = "5.5"
    targets_cfg["updated_at"] = now_dt.strftime("%Y-%m-%d")
    targets_cfg["pages"] = pages
    targets_cfg["auto_promotions"] = promotions
    targets_cfg["queries_by_slug"] = queries_by_slug
    targets_cfg["observed_gsc_queries"] = commercial_signals[:30]
    TARGETS_PATH.write_text(json.dumps(targets_cfg, indent=2) + "\n", encoding="utf-8")

    SIGNALS_PATH.write_text(
        json.dumps(
            {
                "version": "5.5",
                "site": "CloudEgressFees.com",
                "updated_at_utc": now_utc,
                "iso_week": iso_week,
                "gsc_auth_mode": gsc_res.get("auth_mode", "unconfigured"),
                "seeds_polled": len(seeds),
                "total_signals_collected": len(ranked_signals),
                "commercial_signals_verified": len(commercial_signals),
                "candidate_pool_total": len(candidate_pool),
                "candidate_pool_ready": ready_remaining,
                "adaptive_gate": gate,
                "active_subpages_count": len(pages),
                "newly_promoted_this_run": newly_promoted,
                "top_live_queries": commercial_signals[:30],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return {
        "version": "5.5",
        "signals": len(commercial_signals),
        "candidate_pool_total": len(candidate_pool),
        "candidate_pool_ready": ready_remaining,
        "gate_state": gate["gate_state"],
        "active_pages": len(pages),
        "newly_promoted": newly_promoted,
    }


if __name__ == "__main__":
    print(json.dumps(run_discovery(), indent=2))
