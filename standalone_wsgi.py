import json
from pathlib import Path
from urllib.parse import parse_qsl


SAMPLE = Path(__file__).with_name('fixtures') / 'sample.html'
MAX_BODY = 64 * 1024
MAX_FIELDS = 256


def dynamic_document():
    rows = ''.join(
        f'<tr><td>{number:03d}</td><td>Benchmark row {number:03d}</td>'
        f'<td>{number * number:05d}</td></tr>\n'
        for number in range(1, 81)
    )
    return (
        '<!doctype html>\n<html lang="en"><meta charset="utf-8">\n'
        '<title>AskPupkin benchmark</title>\n<h1>AskPupkin benchmark</h1>\n'
        '<table>\n<thead><tr><th>ID</th><th>Name</th><th>Square</th></tr></thead>\n'
        '<tbody>\n' + rows + '</tbody>\n</table>\n</html>\n'
    ).encode('utf-8')


def response(environ, start_response, status, body, content_type='application/json', headers=()):
    start_response(status, [
        ('Content-Type', f'{content_type}; charset=utf-8'),
        ('Content-Length', str(len(body))),
        *headers,
    ])
    return [b'' if environ['REQUEST_METHOD'] == 'HEAD' else body]


def application(environ, start_response):
    def send(status, body, **kwargs):
        return response(environ, start_response, status, body, **kwargs)

    path = environ['PATH_INFO']
    method = environ['REQUEST_METHOD']
    if path == '/':
        if method not in ('GET', 'HEAD', 'POST'):
            return send('405 Method Not Allowed', b'{}', headers=[('Allow', 'GET, HEAD, POST')])
        try:
            query = parse_qsl(environ.get('QUERY_STRING', ''), keep_blank_values=True, max_num_fields=MAX_FIELDS)
            form = []
            if method == 'POST':
                length = int(environ.get('CONTENT_LENGTH') or '0')
                if length > MAX_BODY:
                    return send('413 Content Too Large', b'{"error":"POST body is too large"}')
                if length < 0:
                    raise ValueError('negative length')
                if length:
                    content_type = environ.get('CONTENT_TYPE', '').split(';', 1)[0].strip().lower()
                    if content_type != 'application/x-www-form-urlencoded':
                        return send('415 Unsupported Media Type', b'{"error":"Expected URL-encoded form"}')
                    form = parse_qsl(
                        environ['wsgi.input'].read(length).decode('utf-8'),
                        keep_blank_values=True, max_num_fields=MAX_FIELDS,
                    )
        except ValueError:
            return send('400 Bad Request', b'{"error":"Invalid request parameters"}')
        body = json.dumps({'GET': query, 'POST': form}, ensure_ascii=False).encode('utf-8')
        return send('200 OK', body, headers=[('Cache-Control', 'no-store')])

    if path not in ('/sample.html', '/bench/dynamic/', '/bench/cached/'):
        return send('404 Not Found', b'{}')
    if method not in ('GET', 'HEAD'):
        return send('405 Method Not Allowed', b'{}', headers=[('Allow', 'GET, HEAD')])
    body = SAMPLE.read_bytes() if path == '/sample.html' else dynamic_document()
    return send('200 OK', body, content_type='text/html')
