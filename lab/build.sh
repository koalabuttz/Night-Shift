set -eu
cd "$(dirname "$0")"
for folder in baseline candidate; do
 ( cd "$folder" && mkdir -p block/.build output/game && python3 block/build.py && python3 block/tests/storefront.py )
done
