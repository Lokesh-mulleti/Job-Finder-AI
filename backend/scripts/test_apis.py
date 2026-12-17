import asyncio
import httpx

async def test_live_apis():
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True, headers=headers) as client:
        # 1. Jobicy
        try:
            r1 = await client.get("https://jobicy.com/api/v2/remote-jobs?count=5&industry=engineering")
            print("Jobicy status:", r1.status_code, "Jobs found:", len(r1.json().get("jobs", [])))
        except Exception as e:
            print("Jobicy error:", e)

        # 2. Arbeitnow
        try:
            r2 = await client.get("https://www.arbeitnow.com/api/job-board-api")
            print("Arbeitnow status:", r2.status_code, "Jobs found:", len(r2.json().get("data", [])))
        except Exception as e:
            print("Arbeitnow error:", e)

        # 3. Greenhouse (Stripe & Supabase)
        try:
            r3 = await client.get("https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true")
            print("Greenhouse Stripe status:", r3.status_code, "Jobs found:", len(r3.json().get("jobs", [])))
        except Exception as e:
            print("Greenhouse Stripe error:", e)

        # 4. Lever (Spotify)
        try:
            r4 = await client.get("https://api.lever.co/v0/postings/spotify?mode=json")
            print("Lever Spotify status:", r4.status_code, "Jobs found:", len(r4.json()))
        except Exception as e:
            print("Lever Spotify error:", e)

if __name__ == "__main__":
    asyncio.run(test_live_apis())
