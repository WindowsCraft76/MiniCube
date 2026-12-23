import http.server
import socketserver
import threading
import time
import urllib.parse
import webbrowser
from tkinter import messagebox
import requests
import SkinManager
from Config import (
    API_MCSERVICES_URL,
    AUTH_URL,
    CLIENT_ID,
    COOLDOWN_TOKEN_REFRESH,
    REDIRECT_URI,
    SCOPE,
    TOKEN_URL,
    XBOX_USER_AUTH_URL,
    XBOX_XSTS_URL,
)
from i18n import t


class MicrosoftAuth:
    HTML_SUCCESS = """
    <html>
        <head><title>Connection successful !</title></head>
        <body style="font-family:sans-serif; text-align:center; margin-top:50px;">
            <img src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAALQAAAC0CAYAAAA9zQYyAAAHQ0lEQVR4nOzdv4scZRjA8Wd0rXKYkIDEQiFgOgXFxvJstJf8AZaChY12Qi5oaWufPyCBFAFBLBaLpAhoTCwkRIJ4xEgulwvcGS9q1tu92+SZzb678+N9Z973eb/fZt6dnZtpPix7M+/sDISC9fn1D9bGy1Ehp0WKYTEqzoxff/nGuaFQkAohr5URuwJ3qADtoWqIXYHbZ4BuWDvErsDdNkDXKAxiV+BuEqCX1C1iV+CuGqDnFAdiV+BeFKAPihuxK3DPljXoNBG7Ave47EDbQuwqX9xZgM4Dsau8cJsFnTdiV/ZxmwIN4jrZxJ08aBD7yA7uJEGDOGRp404G9Pn7Z9YmA4X4h/WfhPx3ZGXlYFQM5QD3ZyfODiWBogY9D7ErcLfrKWJXaeCODnQdxK7AXa3liF3FizsK0D4QuwJ3ueaIXcWFuzfQIRG7yhW3f8Su+sfdKeg+ELuyjrs7xK76wR0cdEyIXVnB3T9iV93hDgI6BcSuUsMdL2JXYXF7A50yYlex4k4PsSv/uFuBtojYVd+47SB25Qd3bdA5IXbVFW77iF01x10JNIjd+cadL2JX9XA7QYO4fk1xg7hqy3GXQIPYX8twg7ht83EXIA7fjbu/yuAFoWDt4x7DLj4Zvj86snJYXj3+yt6nxotCftv8537p9dbOppC/th+elOs/XpTLl3+R0ah4dzBeubX9QLZuPphsAO72zSLWHTl09MkY3M3SiGcbzK4Ad7MWIXYF7uotQqwbLHoT3ItrgtgVuJ+tKmLdoOqG4N7PJ2JXOeNuglhXGbQuN9xdIHaVA+62iHWNQOus4u4TsStLuH0i1rUGrUsdd4yIXaWIOxRinVfQulRwp4TYVcy4u0CsCwZaFxtuC4hdxYC7a8S6TkDr+sJtGbGrLnH3iVjXOWhdaNw5InYVAncsiHW9gtb5wg3i5bXBHSNiXTSgdXVxg7h5VXDHjlgXJWidCzeI/adxr28cSwaxLnrQuinuK5duyfGXj8lbb5/cWx4V8tPW9gm5du2CfH/pqjz667GkWFKgdXf+uCffXLw3GYO7eRqxhZIFrQN3vawh1pkArQP3/Cwj1pkDrcsddy6IdaZB63LBnSNiXTagddZw545YlyVoXaq4QTy/7EHrYscN4uUB2lEsuEFcL0BXqGvcIG4eoGsWCjeI/QToFrXFDWL/AdpTVXGDOGyADtA83Ddu/Q7iDgJ04Ma4L1y4Ixs7W0LhAzSZCtBkKkCTqQBNpgI0mQrQZCpAk6kATaYCNJkK0GQqQJOpAE2mAjSZCtBkKkCTqQBNpgI0mQrQZCpAk6kATaYCNJkK0GQqQJOpAE2mAjSZCtBkKkCTqQBNpgI0mWpw7OsHk8G9jw8LUYq9dO6/ybIYqU/oKexx4KbYmyKebe5XDnBTjLkQ65Z+hwY39VkVxLpa/xSCm7qoLmJd47Mc4CaftUGs83LaDtzUJF+Idd7PQ4ObFhUCsS7ohRVw07jQiHWdXSkEd151iVjXy6VvcNusL8S63udygDvtYkCsi2pyErjTKDbEumhn24E7rmJGrEti+qjGvbnyr8hJocAd/+15eXzlkaRWcvOhj24P5PVvD03GP7+3I+S3184Xk+XGTnqYxyU9wX8Kexy4mzdFbCEzd6yAu16WEOtM3oIF7vlZRawzf09h7rhzQKzL6ibZXHDnhliX7V3f1nDnjFjHzxhIurhB/GyAnil23CBeHKAXFAtuEFcP0BXrGjeImwXoBoXCDeL2AbplbXGD2G+A9lhV3CAOF6ADpXE/3P1bbt8FcRcBmkwFaDIVoMlUgCZTAZpMBWgyFaDJVIAmUwGaTAVoMhWgyVSAJlMBmkwFaDIVoMlUgCZTAZpMBWgyFaDJVIAmUwGaTAVoMhWgyVSAJlMBmkwFaDIVoMlUgCZTAZpM9VwhMhSixCsKOTNZTld8ceqd1b1Xp0ciqxJ563d3JaX2f073T0mpFB5eP0V89fb22pN18zaMHTegwxcr6HmIS+8v20GMuAEdvphAL0Nc2lZqFAtuQIevb9B1EJf+ThrWJ25Ah68P0E0Rl/YhHuoaN6DD1xVoH4hL+xPPdYEb0OELCdo34tK+JWChcAM6fL5Bh0RcOo50lE/cgA6fD9BdIS4dU3qoLW5Ah68p6D4Ql44vPdcEN6DDVwd034h1UT3etCpuQIdvGeiYEOuifV7vItyADt880LEi1iXxAOpZ3IAO3xR0Coh1yT1RfYx7fWM3iVmB01IDvYdigvi7m5trkljJgdZ9tPrm6kiK6HGnADplxLqkQetixh0raCuIdWZA62LDHRNoi4h1JkHrYsDdN2jriHXmQev6wt0H6JwQ67ICresSd1egc0Wsyxa0LjTukKBBXA7QM4XA7Rs0iN0BekG+cPsADeJqAbpibXA3BQ3i+gG6QXVx1wEN4nYBumVVcC8DDWJ/AdpjLtzzQIM4TIAOlMY9BQ3i8AG6g059+OnqubNfDYWC9z8AAAD//6iv/VQAAAAGSURBVAMA1UFDv1Y6d+kAAAAASUVORK5CYII=" alt="Icon" style="width:100px;height:100px;">
            <h1 style="color:green;">Connection successful !</h1>
            <p>You can close this window.</p>
        </body>
    </html>
    """

    HTML_ERROR = """
    <html>
        <head><title>Authentication error</title></head>
        <body style="font-family:sans-serif; text-align:center; margin-top:50px;">
            <img src="data:image/png;base64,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" alt="Icon" style="width:100px;height:100px;">
            <h1 style="color:red;">Authentication failed</h1>
            <p>{error}</p>
        </body>
    </html>
    """

    def __init__(self, app=None):
        self.app = app
        self.auth_code = None
        self.auth_failed = False

    def login(self):
        self.auth_code = None
        self.auth_failed = False

        params = {
            "client_id": CLIENT_ID,
            "response_type": "code",
            "redirect_uri": REDIRECT_URI,
            "scope": SCOPE,
            "response_mode": "query"
        }

        auth_url = f"{AUTH_URL}?" + urllib.parse.urlencode(params)
        webbrowser.open(auth_url)

        self._start_local_server()

        if self.app:
            self.app.log("Waiting for Microsoft login in browser...", "info")

        start = time.time()
        while self.auth_code is None and not self.auth_failed and time.time() - start < 120:
            time.sleep(0.5)

        if self.auth_failed or not self.auth_code:
            if self.app:
                self.app.log("Authentication failed or canceled.", "error")
            return None

        try:
            ms_access, ms_refresh = self._get_microsoft_token(self.auth_code)
            xbl_token = self._get_xbox_live_token(ms_access)
            xsts_token, uhs = self._get_xsts_token(xbl_token)
            mc_token = self._get_minecraft_token(xsts_token, uhs)
            profile = self._get_minecraft_profile(mc_token)

            skin_url = self._get_skin_url(profile)
            SkinManager.fetch_and_cache_head(profile["id"], skin_url, app=self.app)

            if self.app:
                self.app.log(f"Authentication successful! Welcome {profile['name']}", "success")

            return {
                "username": profile["name"],
                "uuid": profile["id"],
                "access_token": mc_token,
                "refresh_token": ms_refresh
            }

        except Exception as e:
            self.auth_failed = True
            error_str = str(e)
            if self.app:
                self.app.log(f"Authentication failed!: {error_str}", "error")
                self.app.root.after(0, lambda: messagebox.showerror(t("microsoft_auth.error_box.auth_fail.title"), t("microsoft_auth.error_box.auth_fail.detail")))
            return None

    def _start_local_server(self):
        auth = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                parsed = urllib.parse.urlparse(self.path)

                if parsed.path != urllib.parse.urlparse(REDIRECT_URI).path:
                    self.send_response(404)
                    self.end_headers()
                    return

                query = urllib.parse.parse_qs(parsed.query)

                self.send_response(200)
                self.send_header("Content-type", "text/html; charset=utf-8")
                self.end_headers()

                if "error" in query:
                    auth.auth_failed = True
                    error_msg = query.get("error_description", ["Unknown error"])[0]
                    html = auth.HTML_ERROR.format(error=error_msg)
                    self.wfile.write(html.encode("utf-8"))

                    if auth.app:
                        auth.app.log(f"Authentication failed: {error_msg}", "error")

                elif "code" in query:
                    auth.auth_code = query["code"][0]
                    self.wfile.write(auth.HTML_SUCCESS.encode("utf-8"))

                else:
                    auth.auth_failed = True
                    html = auth.HTML_ERROR.format(error="Invalid request.")
                    self.wfile.write(html.encode("utf-8"))

            def log_message(self, format, *args):
                pass

        def run_server():
            socketserver.TCPServer.allow_reuse_address = True
            with socketserver.TCPServer(("127.0.0.1", 8080), Handler) as httpd:
                httpd.timeout = 1
                deadline = time.time() + 150
                while auth.auth_code is None and not auth.auth_failed and time.time() < deadline:
                    httpd.handle_request()

        threading.Thread(target=run_server, daemon=True).start()

    def _get_microsoft_token(self, code):
        url = f"{TOKEN_URL}"
        data = {
            "client_id": CLIENT_ID,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": REDIRECT_URI,
            "scope": SCOPE
        }

        r = requests.post(url, data=data)
        r.raise_for_status()
        js = r.json()

        return js["access_token"], js.get("refresh_token", "")

    def _get_xbox_live_token(self, ms_access):
        url = f"{XBOX_USER_AUTH_URL}"
        payload = {
            "Properties": {
                "AuthMethod": "RPS",
                "SiteName": "user.auth.xboxlive.com",
                "RpsTicket": f"d={ms_access}"
            },
            "RelyingParty": "http://auth.xboxlive.com",
            "TokenType": "JWT"
        }

        r = requests.post(url, json=payload)
        r.raise_for_status()
        return r.json()["Token"]

    def _get_xsts_token(self, xbl_token):
        url = f"{XBOX_XSTS_URL}"
        payload = {
            "Properties": {
                "SandboxId": "RETAIL",
                "UserTokens": [xbl_token]
            },
            "RelyingParty": "rp://api.minecraftservices.com/",
            "TokenType": "JWT"
        }

        r = requests.post(url, json=payload)
        r.raise_for_status()
        js = r.json()

        uhs = js["DisplayClaims"]["xui"][0]["uhs"]
        return js["Token"], uhs

    def _get_minecraft_token(self, xsts_token, uhs):
        url = f"{API_MCSERVICES_URL}/authentication/login_with_xbox"
        payload = {
            "identityToken": f"XBL3.0 x={uhs};{xsts_token}"
        }

        r = requests.post(url, json=payload)
        r.raise_for_status()
        return r.json()["access_token"]

    def _get_minecraft_profile(self, mc_token):
        headers = {
            "Authorization": f"Bearer {mc_token}"
        }

        r = requests.get(
            f"{API_MCSERVICES_URL}/minecraft/profile",
            headers=headers
        )
        r.raise_for_status()
        return r.json()

    def _get_skin_url(self, profile: dict):
        skins = profile.get("skins") or []
        for skin in skins:
            if skin.get("state") == "ACTIVE" and skin.get("url"):
                return skin["url"]
        if skins and skins[0].get("url"):
            return skins[0]["url"]
        return None

    def refresh_token(self, account_data: dict, force=False):
        refresh_tok = account_data.get("refresh_token")
        if not refresh_tok:
            if self.app:
                self.app.log("No refresh token found for this account. Please log in again.", "error")
            return None

        expires_at = account_data.get("access_token_expires_at", 0)
        if not force and account_data.get("access_token") and expires_at > time.time():
            return account_data

        try:
            if self.app:
                self.app.log(f"Refreshing token for {account_data.get('username')}...", "info")
                if self.app:
                    self.app.root.after(
                        0,
                        lambda: self.app.update_progress(t("progress_label.refresh_token"))
                    )

            url = f"{TOKEN_URL}"
            data = {
                "client_id": CLIENT_ID,
                "grant_type": "refresh_token",
                "refresh_token": refresh_tok,
                "redirect_uri": REDIRECT_URI,
                "scope": SCOPE
            }

            r = requests.post(url, data=data)
            r.raise_for_status()
            js = r.json()

            new_ms_access = js["access_token"]
            new_ms_refresh = js.get("refresh_token", refresh_tok)

            xbl_token = self._get_xbox_live_token(new_ms_access)
            xsts_token, uhs = self._get_xsts_token(xbl_token)
            mc_token = self._get_minecraft_token(xsts_token, uhs)

            account_data["access_token"] = mc_token
            account_data["refresh_token"] = new_ms_refresh
            account_data["access_token_expires_at"] = time.time() + COOLDOWN_TOKEN_REFRESH

            try:
                profile = self._get_minecraft_profile(mc_token)
                skin_url = self._get_skin_url(profile)
                SkinManager.fetch_and_cache_head(account_data.get("uuid"), skin_url, app=self.app)
            except Exception as e:
                if self.app:
                    self.app.log(f"Could not refresh cached player head: {e}", "warn")

            if self.app:
                self.app.log(f"Token refreshed successfully for {account_data.get('username')}.", "success")
                self.app.update_progress(t("progress_label.token_refreshed"))

            return account_data

        except Exception as e:
            if self.app:
                self.app.log(f"Token refresh failed: {e}", "error")
            return None