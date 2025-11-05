import requests
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.automap import automap_base
import math
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

# ---- Database Setup ----
DATABASE_URL = 'mysql://username:password@host/databasename'
engine = create_engine(DATABASE_URL)
Base = automap_base()
Base.prepare(engine, reflect=True)

MoviesTable = Base.classes.movies2
TorrentTable = Base.classes.torrent2
CastTable = Base.classes.moviescast2

Session = sessionmaker(bind=engine)

# Persistent session for connection reuse
session_http = requests.Session()

def safe_get(d, key, default=None):
    return d.get(key, default) if isinstance(d, dict) else default

def robust_request(url, retries=5, timeout=30, delay=2):
    """Request with retry + exponential backoff."""
    for attempt in range(1, retries + 1):
        try: 
            resp = session_http.get(url, timeout=timeout)
            resp.raise_for_status()
            return resp
        except Exception as e:
            print(f"     Error ({attempt}/{retries}) for {url}: {e}")
            time.sleep(delay * attempt)  # exponential-ish backoff
    return None

def fetch_movie_details(imdb_code):
    """Fetch detailed movie info (including cast) from YTS API."""
    url = f"https://yts.mx/api/v2/movie_details.json?imdb_id={imdb_code}&with_cast=true&with_images=true"
    resp = robust_request(url, retries=5, timeout=40)
    if resp:
        return safe_get(resp.json(), "data", {}).get("movie", {})
    return {}

def update_missing_fields(obj, data):
    for key, value in data.items():
        if hasattr(obj, key) and (getattr(obj, key) is None or getattr(obj, key) == ""):
            setattr(obj, key, value)

def save_movie_data(ses, m):
    genre_str = ",".join(m.get('genres', []))
    imdb_code = safe_get(m, "imdb_code")
    movie = ses.query(MoviesTable).filter_by(imdb_code=imdb_code).first()

    details = fetch_movie_details(imdb_code)
    m.update(details)

    if movie:
        print(f"Updating missing fields: {m.get('title')} ({imdb_code})")
        update_missing_fields(movie, {
            "yts_movie_id": safe_get(m, 'id'),
            "title": safe_get(m, 'title'),
            "release_year": safe_get(m, 'year'),
            "rating": safe_get(m, 'rating'),
            "genre": genre_str,
            "lang": safe_get(m, 'language'),
            "movie_url": safe_get(m, 'url'),
            "background_image": safe_get(m, 'background_image'),
            "background_image_original": safe_get(m, 'background_image_original'),
            "small_cover_image": safe_get(m, 'small_cover_image'),
            "medium_cover_image": safe_get(m, 'medium_cover_image'),
            "large_cover_image": safe_get(m, 'large_cover_image'),
            "medium_screenshot_image1": safe_get(m, 'medium_screenshot_image1'),
            "medium_screenshot_image2": safe_get(m, 'medium_screenshot_image2'),
            "medium_screenshot_image3": safe_get(m, 'medium_screenshot_image3'),
            "large_screenshot_image1": safe_get(m, 'large_screenshot_image1'),
            "large_screenshot_image2": safe_get(m, 'large_screenshot_image2'),
            "large_screenshot_image3": safe_get(m, 'large_screenshot_image3')
        })
    else:
        print(f"Inserting: {m.get('title')} ({imdb_code})")
        movie = MoviesTable(
            yts_movie_id=safe_get(m, 'id'),
            title=safe_get(m, 'title'),
            imdb_code=imdb_code,
            release_year=safe_get(m, 'year'),
            rating=safe_get(m, 'rating'),
            genre=genre_str,
            lang=safe_get(m, 'language'),
            movie_url=safe_get(m, 'url'),
            background_image=safe_get(m, 'background_image'),
            background_image_original=safe_get(m, 'background_image_original'),
            small_cover_image=safe_get(m, 'small_cover_image'),
            medium_cover_image=safe_get(m, 'medium_cover_image'),
            large_cover_image=safe_get(m, 'large_cover_image'),
            medium_screenshot_image1=safe_get(m, 'medium_screenshot_image1'),
            medium_screenshot_image2=safe_get(m, 'medium_screenshot_image2'),
            medium_screenshot_image3=safe_get(m, 'medium_screenshot_image3'),
            large_screenshot_image1=safe_get(m, 'large_screenshot_image1'),
            large_screenshot_image2=safe_get(m, 'large_screenshot_image2'),
            large_screenshot_image3=safe_get(m, 'large_screenshot_image3')
        )
        ses.add(movie)
        ses.flush()

    for t in m.get('torrents', []):
        torrent = ses.query(TorrentTable).filter_by(movie_id=movie.id, quality=safe_get(t, 'quality')).first()
        if torrent:
            update_missing_fields(torrent, {
                "torrent_url": safe_get(t, 'url'),
                "movie_size": safe_get(t, 'size')
            })
        else:
            ses.add(TorrentTable(
                movie_id=movie.id,
                torrent_url=safe_get(t, 'url'),
                quality=safe_get(t, 'quality'),
                movie_size=safe_get(t, 'size')
            ))

    for c in m.get('cast', []):
        cast_member = ses.query(CastTable).filter_by(movie_id=movie.id, cast_name=safe_get(c, 'name')).first()
        if cast_member:
            update_missing_fields(cast_member, {
                "character_name": safe_get(c, 'character_name'),
                "cast_img": safe_get(c, 'url_small_image'),
                "cast_imdb_code": safe_get(c, 'imdb_code')
            })
        else:
            ses.add(CastTable(
                movie_id=movie.id,
                cast_name=safe_get(c, 'name'),
                character_name=safe_get(c, 'character_name'),
                cast_img=safe_get(c, 'url_small_image'),
                cast_imdb_code=safe_get(c, 'imdb_code')
            ))

def fetch_movies_from_yts(page):
    url = f"https://yts.mx/api/v2/list_movies.json?limit=50&page={page}&with_images=true"
    resp = robust_request(url, retries=5, timeout=25)
    if not resp:
        print(f"Page {page} failed after retries.")
        return
    movies = resp.json().get("data", {}).get("movies", [])
    if not movies:
        print(f"Page {page} returned no movies.")
        return
    with Session() as ses:
        for m in movies:
            save_movie_data(ses, m)
        ses.commit()
    print(f"Page {page} done.")

def get_total_pages():
    url = "https://yts.mx/api/v2/list_movies.json?limit=50&page=1"
    resp = robust_request(url, retries=5, timeout=20)
    if not resp:
        return 0
    data = resp.json().get("data", {})
    movie_count = data.get("movie_count", 0)
    limit = data.get("limit", 50)
    total_pages = math.ceil(movie_count / limit)
    print(f"Found {movie_count} movies in total, {total_pages} pages.")
    return total_pages

if __name__ == "__main__":
    total_pages = get_total_pages()
    if total_pages == 0:
        print("No pages available.")
        exit()

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(fetch_movies_from_yts, i) for i in range(1, total_pages + 1)]
        for _ in as_completed(futures):
            pass

    print("All movies, torrents, and cast updated!")
