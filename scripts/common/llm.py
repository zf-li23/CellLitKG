"""DeepSeek 调用封装：缓存、重试、用量与费用记录。

- API key 只从环境变量 DEEPSEEK_API_KEY 读取；没有设置时，依次尝试读取 BioLitKG/.env 和
  pubmed-spatial-tracker/.env（只读）里的 DEEPSEEK_API_KEY。key 绝不打印、绝不写入任何文件。
- 每次调用的原始返回按 (model, prompt_version, item_id) 缓存在 data/cache/llm/ 下，重跑时直接读缓存。
- 每次调用的 token 用量追加到 logs/llm_usage.jsonl，供估算费用。
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "data" / "cache" / "llm"
USAGE_LOG = ROOT / "logs" / "llm_usage.jsonl"
ENV_FILES = [ROOT / ".env", Path("/home/zf-li23/pubmed-spatial-tracker/.env")]
BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-v4-flash"
# 价格（人民币元 / 百万 token），2026-12-29 核实自 https://api-docs.deepseek.com/zh-cn/quick_start/pricing ：
# deepseek-flash 空闲时段 缓存命中 0.02、未命中 1、输出 4；高峰时段（北京时间工作日 9:00-12:00、14:00-18:00）翻倍。
# 推理 token 计入 completion_tokens，按输出计费。可用环境变量覆盖。
PRICE_IN_CACHED = float(os.environ.get("DEEPSEEK_PRICE_IN_CACHED", "0.02"))
PRICE_IN = float(os.environ.get("DEEPSEEK_PRICE_IN", "1.0"))
PRICE_OUT = float(os.environ.get("DEEPSEEK_PRICE_OUT", "4.0"))


def _api_key() -> str:
    k = os.environ.get("DEEPSEEK_API_KEY")
    if k:
        return k
    for f in ENV_FILES:
        if f.exists():
            for line in f.read_text().splitlines():
                line = line.strip()
                if line.startswith("DEEPSEEK_API_KEY"):
                    return line.split("=", 1)[1].strip().strip("'\"")
    raise RuntimeError("找不到 DEEPSEEK_API_KEY：请设置环境变量，或在 BioLitKG/.env 中写入（.env 已在 .gitignore 中）")


def cache_path(model: str, prompt_version: str, item_id: str) -> Path:
    safe = hashlib.sha1(item_id.encode()).hexdigest()[:16]
    return CACHE / model / prompt_version / f"{item_id[:40].replace('/', '_')}_{safe}.json"


def is_peak(t=None) -> bool:
    """北京时间工作日 9:00-12:00、14:00-18:00 为高峰（法定节假日不算，这里不处理节假日）。"""
    import datetime as dt
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))) if t is None else t
    return now.weekday() < 5 and (9 <= now.hour < 12 or 14 <= now.hour < 18)


def cost_cny(usage: dict) -> float:
    """按调用当时的时段计价（元）。"""
    return cost_usd(usage) * (2 if is_peak() else 1)


def cost_usd(usage: dict) -> float:
    """历史名称：实际是按空闲时段人民币价格计算的费用（元）。"""
    hit = usage.get("prompt_cache_hit_tokens", 0)
    miss = usage.get("prompt_cache_miss_tokens", usage.get("prompt_tokens", 0) - hit)
    out = usage.get("completion_tokens", 0)
    return (hit * PRICE_IN_CACHED + miss * PRICE_IN + out * PRICE_OUT) / 1e6


def chat_json(system: str, user: str, *, item_id: str, prompt_version: str, model: str = DEFAULT_MODEL,
              temperature: float = 0.0, max_tokens: int = 8192, timeout: int = 180, max_retries: int = 5,
              use_cache: bool = True, reasoning_effort: str | None = None) -> dict:
    """调用 DeepSeek，要求返回 JSON 对象。返回 {"parsed": dict|None, "raw": str, "usage": dict, "cached": bool}。"""
    cp = cache_path(model, prompt_version, item_id)
    if use_cache and cp.exists():
        d = json.loads(cp.read_text())
        d["cached"] = True
        return d
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "temperature": temperature,
        "max_tokens": max_tokens,  # v4-flash 先推理，推理 token 也计入这个上限
        "response_format": {"type": "json_object"},
    }
    if reasoning_effort:  # none 关闭思考；low / high / max 开启（默认 high）
        payload["reasoning_effort"] = reasoning_effort
    headers = {"Authorization": f"Bearer {_api_key()}", "Content-Type": "application/json"}
    last_err = None
    for attempt in range(1, max_retries + 1):
        try:
            t0 = time.time()
            r = requests.post(f"{BASE_URL}/chat/completions", headers=headers, json=payload, timeout=timeout)
            r.raise_for_status()
            data = r.json()
            raw = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = None
            out = {"parsed": parsed, "raw": raw, "usage": usage, "model": data.get("model", model),
                   "prompt_version": prompt_version, "item_id": item_id, "seconds": round(time.time() - t0, 2),
                   "finish_reason": data["choices"][0].get("finish_reason")}
            USAGE_LOG.parent.mkdir(parents=True, exist_ok=True)
            with open(USAGE_LOG, "a") as f:
                f.write(json.dumps({"item_id": item_id, "prompt_version": prompt_version, "model": out["model"],
                                    "usage": usage, "cost_cny": round(cost_cny(usage), 6),
                                    "reasoning_effort": reasoning_effort,
                                    "seconds": out["seconds"], "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")
            if parsed is None:
                last_err = f"JSON 解析失败（finish_reason={out['finish_reason']}，completion_tokens={usage.get('completion_tokens')}）"
                if attempt < max_retries:
                    continue
                out["cached"] = False
                return out  # 解析失败的结果不缓存，下次重跑会重新请求
            cp.parent.mkdir(parents=True, exist_ok=True)
            cp.write_text(json.dumps(out, ensure_ascii=False))
            out["cached"] = False
            return out
        except (requests.RequestException, KeyError, ValueError) as e:
            last_err = str(e)[:200]
            time.sleep(min(60, 2 ** attempt))
    raise RuntimeError(f"DeepSeek 调用失败（{item_id}）：{last_err}")


def usage_summary(prompt_version: str | None = None) -> dict:
    if not USAGE_LOG.exists():
        return {"calls": 0, "cost_cny": 0.0}
    rows = [json.loads(l) for l in open(USAGE_LOG) if l.strip()]
    if prompt_version:
        rows = [r for r in rows if r["prompt_version"] == prompt_version]
    tot = lambda k: sum(r["usage"].get(k, 0) for r in rows)
    return {"calls": len(rows), "prompt_tokens": tot("prompt_tokens"), "completion_tokens": tot("completion_tokens"),
            "cache_hit_tokens": tot("prompt_cache_hit_tokens"), "cost_cny": round(sum(r.get("cost_cny", r.get("cost_usd", 0)) for r in rows), 4)}
