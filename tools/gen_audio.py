"""tools/audio_manifest.json -> docs/app/audio/<file>.json (키 -> base64 mp3).
edge-tts(Microsoft 신경망 음성) 우선, 안 되면 gTTS로 대체. 이미 있는 키는 건너뜀."""
import asyncio, base64, json, os, sys, io, time

VOICES = {"xx": "zh-CN-XiaoxiaoNeural", "yx": "zh-CN-YunxiNeural", "yy": "zh-CN-YunyangNeural", "yj": "zh-CN-YunjianNeural", "kj": "ko-KR-InJoonNeural"}
OUT = "docs/app/audio"
man = json.load(open("tools/audio_manifest.json", encoding="utf-8"))
os.makedirs(OUT, exist_ok=True)
ENGINE = "edge"

async def edge(v, t, rate, pitch="+0Hz"):
    import edge_tts
    buf = io.BytesIO()
    c = edge_tts.Communicate(t, VOICES[v], rate=rate, pitch=pitch)
    async for ch in c.stream():
        if ch["type"] == "audio": buf.write(ch["data"])
    return buf.getvalue()

def shrink(b):
    import subprocess
    try:
        r = subprocess.run(["ffmpeg","-loglevel","error","-i","pipe:0","-ac","1","-ar","22050","-b:a","32k","-f","mp3","pipe:1"], input=b, capture_output=True, timeout=60)
        if r.returncode == 0 and r.stdout: return r.stdout
    except Exception as e:
        print("ffmpeg", e, flush=True)
    return b

def gtts(t):
    from gtts import gTTS
    buf = io.BytesIO(); gTTS(t, lang="zh-CN").write_to_fp(buf); return buf.getvalue()

sem = asyncio.Semaphore(8)
async def one(it):
    for attempt in range(3):
        try:
            async with sem:
                if ENGINE == "edge":
                    b = await asyncio.wait_for(edge(it["v"], it["t"], it.get("r", "-5%"), it.get("p", "+0Hz")), 30)
                else:
                    b = await asyncio.to_thread(gtts, it["t"])
            if b: return base64.b64encode(await asyncio.to_thread(shrink, b)).decode()
        except Exception as e:
            print("retry", attempt, it["t"][:15], repr(e)[:120], flush=True)
            await asyncio.sleep(1 + attempt * 2)
    return None

async def main():
    global ENGINE
    try:
        b = await asyncio.wait_for(edge("xx", "你好", "-5%"), 30)
        assert b
        print("engine: edge-tts OK", flush=True)
    except Exception as e:
        print("edge-tts 실패, gTTS로 대체:", repr(e)[:200], flush=True)
        ENGINE = "gtts"
    total = miss = 0; t0 = time.time()
    prev = open(f"{OUT}/engine.txt").read().strip() if os.path.exists(f"{OUT}/engine.txt") else ""
    fresh = prev and prev != ENGINE   # 엔진이 바뀌면 전부 다시 생성
    for f, items in man.items():
        path = f"{OUT}/{f}.json"
        cur = json.load(open(path, encoding="utf-8")) if (os.path.exists(path) and not fresh) else {}
        keep = {it["k"] for it in items}
        cur = {k: v for k, v in cur.items() if k in keep}
        todo = [it for it in items if it["k"] not in cur]
        if todo:
            res = await asyncio.gather(*[one(it) for it in todo])
            for it, b in zip(todo, res):
                if b: cur[it["k"]] = b
                else: miss += 1
        total += len(items)
        json.dump(cur, open(path, "w", encoding="utf-8"), separators=(",", ":"))
        print(f, len(cur), "/", len(items), f"{time.time()-t0:.0f}s", flush=True)
    print("done", total, "missing", miss, "engine", ENGINE)
    open(f"{OUT}/engine.txt", "w").write(ENGINE)

asyncio.run(main())
