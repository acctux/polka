#!/usr/bin/env bash
set -euo pipefail

dir="/etc/wireguard"
((EUID == 0)) || {
  echo "Run with sudo: sudo bash $0" >&2
  exit 1
}

lines=(
  "MTU = 1360"
  "PostUp = iptables -I OUTPUT ! -o %i -m mark ! --mark \$(wg show %i fwmark) -m addrtype ! --dst-type LOCAL -j REJECT"
  "PreDown = iptables -D OUTPUT ! -o %i -m mark ! --mark \$(wg show %i fwmark) -m addrtype ! --dst-type LOCAL -j REJECT"
  "PostUp = ip6tables -I OUTPUT ! -o %i -m mark ! --mark \$(wg show %i fwmark) -m addrtype ! --dst-type LOCAL -j REJECT"
  "PreDown = ip6tables -D OUTPUT ! -o %i -m mark ! --mark \$(wg show %i fwmark) -m addrtype ! --dst-type LOCAL -j REJECT"
)

files=()
for file in "$dir"/*.conf; do
  [[ -f "$file" ]] && files+=("$file")
done

((${#files[@]})) || {
  echo "No .conf files found in $dir"
  exit 0
}

for file in "${files[@]}"; do
  missing=()
  for line in "${lines[@]}"; do
    grep -Fqx -- "$line" "$file" || missing+=("$line")
  done

  if ((${#missing[@]} == 0)); then
    echo "No changes needed: $file"
    continue
  fi
  if ! grep -Eq '^[[:space:]]*\[Interface\][[:space:]]*$' "$file"; then
    echo "Skipping; no [Interface] section: $file" >&2
    continue
  fi

  tmp=$(mktemp "$dir/.wg-settings.XXXXXX")
  {
    printf '%s\n' "${missing[@]}" >"$tmp.add"
    awk '
      FNR == NR { add[++n] = $0; next }
      /^[[:space:]]*\[Interface\][[:space:]]*$/ && !done {
        print
        for (i = 1; i <= n; i++) print add[i]
        done = 1
        next
      }
      { print }
    ' "$tmp.add" "$file" >"$tmp"
    rm -f "$tmp.add"
  }

  cat "$tmp" >"$file"
  rm -f "$tmp"
  echo "Updated: $file"
done
