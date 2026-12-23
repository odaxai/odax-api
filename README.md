# OdaxAI API: client and key format

Two small, dependency-free Python files from the OdaxAI analysis API (NIBUT and meibography).

| Path | What |
| --- | --- |
| `odax_client.py` | the client: `python3 odax_client.py check`, `nibut video.mp4`, `meibography image.jpg`; or `from odax_client import OdaxClient` |
| `odax_keygen.py` | how API keys are generated, stored (hash only) and checked |

```bash
export ODAX_API_KEY=odx_...        # your own key, from https://www.odaxai.com/api-keys (account approved by OdaxAI)
python3 odax_client.py check
python3 odax_client.py meibography eyelid.jpg
```
Keys are personal. Never put one in code, a repository or a chat. Research use only: not a medical device, not a diagnosis.

Tests: `python3 -m unittest -v`.

The API server, the key service and the scheduler are not part of this package.
