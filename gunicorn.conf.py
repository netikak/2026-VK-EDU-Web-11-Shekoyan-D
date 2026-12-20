import os


bind = os.getenv('GUNICORN_BIND', '0.0.0.0:8000')
workers = 2
worker_class = 'sync'
control_socket_disable = True
wsgi_app = 'application.wsgi:application'
