#!/usr/bin/env bash
# Invoked over SSH by deploy.sh, as root or via sudo.
set -Eeuo pipefail
release=${1:?Missing release}
digest=${2:?Missing checksum}
[[ $release =~ ^[0-9]{8}T[0-9]{6}Z-[a-zA-Z0-9]+$ ]] || exit 2
[[ $digest =~ ^[a-f0-9]{64}$ ]] || exit 2
root=/var/www/praxis
archive="/tmp/praxis-${release}.tar.gz"
target="$root/releases/$release"
command -v flock >/dev/null
mkdir -p "$root/releases"
exec 9>"$root/.deploy.lock"
flock -n 9 || { echo 'Another deployment is running.' >&2; exit 1; }
[[ ! -e "$root/current" || -L "$root/current" ]] || { echo 'current must be a symbolic link.' >&2; exit 1; }
[[ ! -e "$root/previous" || -L "$root/previous" ]] || { echo 'previous must be a symbolic link.' >&2; exit 1; }
printf '%s  %s\n' "$digest" "$archive" | sha256sum --check --status
mkdir "$target"
trap 'rm -f -- "$archive" "$root/.current-$release" "$root/.previous-$release"' EXIT
tar -xzf "$archive" --no-same-owner --no-same-permissions -C "$target"
for page in index.html praxis/index.html leistungen/index.html ihr-besuch/index.html kontakt/index.html impressum/index.html datenschutz/index.html bfsg/index.html; do
  test -s "$target/$page"
done
find "$target" -type d -exec chmod 755 {} +
find "$target" -type f -exec chmod 644 {} +
if [[ -L "$root/current" ]]; then
  previous=$(readlink -f "$root/current")
  ln -s "$previous" "$root/.previous-$release"
  mv -Tf "$root/.previous-$release" "$root/previous"
  echo "Previous release: $previous"
fi
ln -s "$target" "$root/.current-$release"
mv -Tf "$root/.current-$release" "$root/current"
echo "Activated: $target"
