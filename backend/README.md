# SignBridge backend

Install Python 3.10 or later. No third-party Python packages are required.

1. Extract the complete ZIP. On Windows, run `start_server.bat` from the extracted folder. The first run creates `backend/.env` with a random connection token. It never replaces an existing configuration.
2. Enter your NVIDIA key in `NVIDIA_API_KEY`, or use `LLM_MODE=mock` for local tests. Keep the key on the PC. To connect over a trusted private network, set `HOST=0.0.0.0`. Save and close the editor. Restart the server after any changes.
3. Check `http://127.0.0.1:8000/health` on the PC. For LAN use, run `ipconfig` and use the PC's private IPv4 address on your phone. For USB debugging, run `adb reverse tcp:8000 tcp:8000` and keep the loopback address.
4. In the updated Android app, open Settings → Server connection (설정 → 서버 연결 설정). Enter the server origin, e.g. `http://192.168.0.10:8000`, and the value of `ASSISTANT_ACCESS_TOKEN`. Tap 연결 확인 및 저장. The app checks the token without calling NVIDIA. Test the alarm example separately.

HTTP does not encrypt traffic. Use a trusted LAN or USB for local testing, and HTTPS for remote access. Never distribute your .env file or expose the local test server directly to the Internet. Stop the server with Ctrl+C.

For manual setup on any platform, copy `backend/.env.example` to `backend/.env` if missing, generate a token with `python -c "import secrets; print(secrets.token_urlsafe(32))"`, and run `python -m backend.server` from the extracted folder.
