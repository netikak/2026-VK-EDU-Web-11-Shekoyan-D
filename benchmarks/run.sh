#!/bin/sh
set -eu

export LC_ALL=C
nginx_url=${NGINX_URL:-http://127.0.0.1}
gunicorn_url=${GUNICORN_URL:-http://127.0.0.1:8081}
requests=${REQUESTS:-3000}
concurrency=${CONCURRENCY:-20}
output=${1:-benchmarks/results.txt}
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
cache_url="$nginx_url/bench/cached/?run=$(date +%s)-$$"

curl -fsS "$nginx_url/sample.html" -o "$scratch/sample"
curl -fsS "$gunicorn_url/sample.html" -o "$scratch/gunicorn-static"
curl -fsS "$gunicorn_url/bench/dynamic/" -o "$scratch/gunicorn-dynamic"
curl -fsS "$nginx_url/bench/dynamic/" -o "$scratch/proxy-dynamic"
curl -fsS -D "$scratch/miss" "$cache_url" -o "$scratch/cached-dynamic"
curl -fsS -D "$scratch/hit" "$cache_url" -o "$scratch/cached-hit"

for name in gunicorn-static gunicorn-dynamic proxy-dynamic cached-dynamic cached-hit; do
    cmp "$scratch/sample" "$scratch/$name"
done
grep -qi '^X-Cache: MISS' "$scratch/miss"
grep -qi '^X-Cache: HIT' "$scratch/hit"

{
    date -u '+Measured at %Y-%m-%d %H:%M:%S UTC'
    printf 'Host architecture: %s\n' "$(uname -m)"
    printf 'Body size: %s bytes (identical for all five routes)\n' "$(wc -c < "$scratch/sample" | tr -d ' ')"
    printf 'Cache warmup: MISS -> HIT\n'
    printf 'Requests: %s, concurrency: %s, gzip off for all five measurements\n' "$requests" "$concurrency"
} > "$output"

measure() {
    label=$1
    url=$2
    printf '\n=== %s ===\nURL: %s\n\n' "$label" "$url" >> "$output"
    ab -n "$requests" -c "$concurrency" "$url" > "$scratch/ab.txt"
    cat "$scratch/ab.txt" >> "$output"
    awk -v expected="$requests" '
        /^Complete requests:/ { complete = $3 }
        /^Failed requests:/ { failed = $3 }
        /^Non-2xx responses:/ { non2xx = $3 }
        END { exit !(complete == expected && failed == 0 && non2xx == 0) }
    ' "$scratch/ab.txt"
    awk '/^Requests per second:/ {print $4 " req/s"}' "$scratch/ab.txt"
}

measure '1. Nginx static' "$nginx_url/sample.html"
measure '2. Gunicorn static' "$gunicorn_url/sample.html"
measure '3. Gunicorn dynamic' "$gunicorn_url/bench/dynamic/"
measure '4. Nginx -> Gunicorn dynamic (no cache)' "$nginx_url/bench/dynamic/"
measure '5. Nginx -> Gunicorn dynamic (proxy cache)' "$cache_url"

curl -fsS -D "$scratch/hit" "$cache_url" -o /dev/null
grep -qi '^X-Cache: HIT' "$scratch/hit"
printf '\nCache after measurement: HIT\n' >> "$output"
