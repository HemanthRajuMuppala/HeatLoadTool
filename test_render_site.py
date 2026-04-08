from app import app
from flask import render_template

with app.test_request_context('/', base_url='http://localhost'):
    html = render_template('site_conditions.html', data={})
    print(html[:2000])
