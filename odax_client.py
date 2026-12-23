#!/usr/bin/env python3
"""Minimal client for the OdaxAI analysis API. Standard library only.

    export ODAX_API_KEY=odx_...
    python3 odax_client.py nibut recording.mp4 [--maps]
    python3 odax_client.py meibography image.jpg [--maps]
    python3 odax_client.py nibut recording.mp4 --async     # background job: submit, then wait for the result
    python3 odax_client.py check              # connects, shows the service status and what your key may do

As a library:
    from odax_client import OdaxClient
    r = OdaxClient().nibut("recording.mp4")
    print(r["result"]["first_breakup_s"])

    # long video or many files: start in the background, collect later (your file waits in our queue; it is erased when the job ends)
    job = OdaxClient().submit("nibut", "recording.mp4")      # returns at once: job["id"], job["status"] == "queued"
    r = OdaxClient().wait(job["id"])                          # polls until done; same content as nibut()
"""
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.request


UA = "odax-client/1.1 (python)"      # the API refuses the default python-urllib agent


class OdaxError(Exception):
    def __init__(self, status, code, message, request_id=None):
        super().__init__(f"{status} {code}: {message} (request {request_id})")
        self.status, self.code, self.message, self.request_id = status, code, message, request_id


class OdaxClient:
    def __init__(self, key=None, base_url=None, retries=3, timeout=300):
        self.key = key or os.environ.get("ODAX_API_KEY", "")
        self.base = (base_url or os.environ.get("ODAX_API_URL", "https://api.odaxai.com")).rstrip("/")
        self.retries, self.timeout = retries, timeout
        if not self.key:
            raise ValueError("set ODAX_API_KEY or pass key=")

    def _request(self, method, path, data=None, ctype=None):
        for attempt in range(self.retries + 1):
            headers = {"Authorization": "Bearer " + self.key, "User-Agent": UA}
            if ctype:
                headers["Content-Type"] = ctype
            req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return json.loads(r.read())
            except urllib.error.HTTPError as e:
                body = json.loads(e.read() or b"{}").get("error", {})
                if e.code in (429, 503) and attempt < self.retries:
                    time.sleep(min(int(e.headers.get("Retry-After", 5)), 60))      # honour Retry-After, then try again
                    continue
                raise OdaxError(e.code, body.get("code", "error"), body.get("message", ""), body.get("request_id"))
            except urllib.error.URLError as e:
                raise OdaxError(0, "unreachable", "cannot reach %s (%s)" % (self.base, e.reason))

    def _upload(self, path, file_path, maps):
        with open(file_path, "rb") as f:
            data = f.read()
        b = "----odax" + secrets.token_hex(8)
        body = (f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{os.path.basename(file_path)}"\r\n'
                "Content-Type: application/octet-stream\r\n\r\n").encode() + data + f"\r\n--{b}--\r\n".encode()
        return self._request("POST", path + ("?include=maps" if maps else ""), body, "multipart/form-data; boundary=" + b)

    def health(self):
        req = urllib.request.Request(self.base + "/v1/health", headers={"User-Agent": UA})
        return json.loads(urllib.request.urlopen(req, timeout=15).read())

    def me(self):
        return self._request("GET", "/v1/me")

    def check(self):
        """Connect, read the service status and your key's scopes and limits. Raises OdaxError if the key is wrong or the server cannot be reached."""
        h = self.health()
        return {"health": h, "me": self.me(), "async_jobs": "jobs" in h.get("features", [])}

    # ----- background jobs: the call returns at once, you fetch the result when it is ready
    def submit(self, kind, file_path, maps=False):
        """Start an analysis in the background. kind: 'nibut' or 'meibography'. Returns the job (its 'id' is what you poll)."""
        return self._upload("/v1/jobs?type=" + kind, file_path, maps)

    def job(self, job_id):
        return self._request("GET", "/v1/jobs/" + job_id)

    def cancel(self, job_id):
        return self._request("DELETE", "/v1/jobs/" + job_id)

    def wait(self, job_id, timeout=1800, poll=3.0):
        """Poll until the job is finished. Returns the analysis result (same content as nibut()/meibography()); raises OdaxError if it failed."""
        end = time.time() + timeout
        while True:
            j = self.job(job_id)
            if j["status"] == "succeeded":
                return j["result"]
            if j["status"] in ("failed", "cancelled"):
                e = j.get("error", {"code": j["status"], "message": ""})
                raise OdaxError(200, e["code"], e["message"], job_id)
            if time.time() > end:
                raise OdaxError(0, "timeout", "job %s still %s after %d s (it keeps running; call wait again)" % (job_id, j["status"], timeout))
            time.sleep(poll)

    def nibut(self, video_path, maps=False):
        return self._upload("/v1/nibut", video_path, maps)

    def meibography(self, image_path, maps=False):
        return self._upload("/v1/meibography", image_path, maps)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("nibut", "meibography", "check") or (sys.argv[1] != "check" and len(sys.argv) < 3):
        sys.exit(__doc__)
    c = OdaxClient()
    if sys.argv[1] == "check":
        print(json.dumps(c.check(), indent=2))
        sys.exit(0)
    if "--async" in sys.argv:
        job = c.submit(sys.argv[1], sys.argv[2], maps="--maps" in sys.argv)
        print("job", job["id"], "accepted, waiting...", file=sys.stderr)
        out = c.wait(job["id"])
    else:
        out = getattr(c, sys.argv[1])(sys.argv[2], maps="--maps" in sys.argv)
    print(json.dumps(out, indent=2))
