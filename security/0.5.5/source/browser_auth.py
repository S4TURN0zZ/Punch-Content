"""OAuth authorization code with PKCE for Punch's desktop registration."""
import base64, hashlib, secrets, time, webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit, parse_qs, urlencode
import device_auth as da

REDIRECT = 'http://localhost:47831/callback'

def login(client, cancel, ready):
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
    url = da.ROOT + 'authorize?' + urlencode(dict(client_id=client, redirect_uri=REDIRECT,
        scope=da.SCOPE, prompt='select_account', response_type='code', response_mode='query',
        state=state, code_challenge=challenge, code_challenge_method='S256'))
    result = {}
    class Callback(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_GET(self):
            target = urlsplit(self.path)
            fields = parse_qs(target.query)
            valid = (self.headers.get('Host') == 'localhost:47831' and target.path == '/callback'
                     and fields.get('state') == [state] and
                     (len(fields.get('code',[])) == 1 or 'error' in fields))
            if valid:
                result.update({k:v[0] for k,v in fields.items()})
            self.send_response(200 if valid else 400)
            self.send_header('Content-Type','text/plain; charset=utf-8')
            self.send_header('Cache-Control','no-store')
            self.send_header('Referrer-Policy','no-referrer')
            self.end_headers()
            self.wfile.write(('Respuesta recibida. Vuelve a Punch Client para ver el resultado.' if valid else 'Solicitud no válida.').encode())
    class Server(HTTPServer):
        allow_reuse_address = False
        def get_request(self):
            sock, addr = super().get_request()
            sock.settimeout(2)
            return sock, addr
    try:
        server = Server(('127.0.0.1',47831), Callback)
    except OSError:
        raise da.Problem('Puerto 47831 ocupado. Cierra otras ventanas de Punch e intenta de nuevo.') from None
    with server:
        server.timeout = .25
        deadline = time.monotonic()+300
        ready(url)
        try: webbrowser.open(url)
        except webbrowser.Error: pass
        while not result:
            if cancel.is_set(): raise da.Cancelled('Inicio cancelado.')
            if time.monotonic() >= deadline: raise da.Problem('Tiempo agotado. Vuelve a entrar con Microsoft.')
            server.handle_request()
    if cancel.is_set(): raise da.Cancelled('Inicio cancelado.')
    if 'error' in result: raise da.ms_error(result)
    status, data = da.request('POST', da.TOKEN, data=dict(client_id=client, code=result['code'],
        redirect_uri=REDIRECT, grant_type='authorization_code', code_verifier=verifier, scope=da.SCOPE))
    if status != 200: raise da.ms_error(data)
    da.valid_token(data,'access_token')
    return data
