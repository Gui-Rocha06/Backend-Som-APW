web: python manage.py migrate --noinput && python manage.py collectstatic --noinput && python manage.py popular_filmes && gunicorn viceflix.wsgi:application --bind 0.0.0.0:$PORT
