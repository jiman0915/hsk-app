"""tools/audio_manifest.json 을 읽어서 docs/app/audio/<file>.json (키 -> base64 mp3) 생성.
이미 있는 키는 건너뜀. edge-tts (Microsoft 신경망 음성) 사용."""
import asyncio, base64, json, os, sys, io
import edge_tts

VOICES = {"xx": "zh-CN-XiaoxiaoNeural", "yx": "zh-CN-YunxiNeural", "yy": "zh-CN-YunyangNeural"}
OUT = "docs/app/audio"
man = json.load(open("tools/audio_manifest.json", encoding="utf-8"))
os.makedirs(OUT, exist_ok=True)
sem = asyncio.Semaphore(6)

async def tts(v, t, rate):
    for attempt in range(4):
        try:
            async with sem:
                buf = io.BytesIO()
                c = edge_tts.Communicate(t, VOICES[v], rate=rate)
                async for ch in c.stream():
                    if ch["type"] == "audio": buf.write(ch["data"])
                b = buf.getvalue()
                if b: return base64.b64encode(b).decode()
        except Exception as e:
            print("retry", attempt, t[:20], e, file=sys.stderr)
            await asyncio.sleep(2 + attempt * 3)
    return None

async def main():
    total = miss = 0
    for f, items in man.items():
        path = f"{OUT}/{f}.json"
        cur = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
        todo = [it for it in items if it["k"] not in cur]
        keep = {it["k"] for it in items}
        cur = {k: v for k, v in cur.items() if k in keep}
        if todo:
            res = await asyncio.gather(*[tts(it["v"], it["t"], it.get("r", "-5%")) for it in todo])
            for it, b in zip(todo, res):
                if b: cur[it["k"]] = b
                else: miss += 1
        total += len(items)
        json.dump(cur, open(path, "w", encoding="utf-8"), separators=(",", ":"))
        print(f, len(cur), "/", len(items), flush=True)
    print("done", total, "missing", miss)

asyncio.run(main())
